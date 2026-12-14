# Architecture

For a step-by-step explanation of the ROS 2, Gazebo, SLAM, Nav2, perception, mission, safety and evaluation concepts used here, see the [comprehensive Turkish system guide](ROBOTICS_SYSTEM_GUIDE_TR.md).

The workspace contains six ament packages. `pushing_description` owns Xacro, `pushing_simulation` owns the SDF and bridge configuration, `pushing_navigation` owns SLAM/Nav2 configurations and the map, and `pushing_bringup` provides the launch entry points. `pushing_perception` estimates cube poses from RGB. `pushing_mission` sequences the goals and arbitrates the velocity sources.

Gazebo provides physical integration and sensor output. The ROS bridge carries simulation time, odometry, joint state, LiDAR and RGB data, and forwards bounded drive commands. Robot State Publisher owns robot link transforms. Gazebo odometry owns `odom → base_footprint`. SLAM Toolbox or AMCL owns `map → odom` exclusively. Workspace commands source the Jazzy underlay before the local overlay and use ROS domain 74, localhost discovery and Gazebo partition `istun_object_pushing_412`.

The mission controller uses camera observations, TF, Nav2 actions and bounded velocity commands. Independent tests and scoring read Gazebo cube poses. Mapping and AMCL initialization precede the 480-second competition timer.

## Runtime interfaces

| Interface | Type | Ownership |
| --- | --- | --- |
| `/cmd_vel` | geometry_msgs/Twist | Active ROS command source |
| `/pushing/drive/cmd_vel` | geometry_msgs/Twist | Velocity guard, then bridge to Gazebo |
| `/odom` | nav_msgs/Odometry | Gazebo DiffDrive via bridge |
| `/scan` | sensor_msgs/LaserScan | Gazebo GPU LiDAR, frame `lidar_link` |
| `/camera/image_raw`, `/camera/camera_info` | sensor_msgs/Image, CameraInfo | Gazebo RGB camera, frame `camera_optical_frame` |
| `/joint_states` | sensor_msgs/JointState | Gazebo joint state system, including passive caster |
| `/tf`, `/tf_static` | tf2_msgs/TFMessage | DiffDrive owns `odom → base_footprint`; Robot State Publisher owns robot joints |
| `/clock` | rosgraph_msgs/Clock | Gazebo simulation clock |

The chassis has two directly driven 0.10 m tires and a freely swiveling rear caster with a 0.050 m diameter wheel. The 0.24 m wide pusher is a fixed collision box projecting to x = 0.270 m relative to `base_footprint`. The modeled wheel/body envelope extends to y = ±0.166 m. The camera faces forward with a 0.14 rad downward pitch. The velocity guard runs at 30 Hz simulation time and stops stale commands after 0.35 s.

## Mapping frame

Online asynchronous SLAM Toolbox creates the occupancy grid from simulated LiDAR, odometry and robot TF. The initial map pose is the robot's official start. An arena coordinate `(x, y, yaw)` therefore maps to approximately `(x + 2.4, y + 1.4, yaw)`. The image origin in the YAML locates its bottom-left grid corner in the map frame. Nav2 Map Saver subscribes to the live `/map` topic and exports a 0.03 m/cell occupancy grid. All geometry comparisons and ground-truth pose checks run as independent tests.

## Navigation

Map Server loads the checked-in SLAM image and AMCL initializes at `(0, 0, 0)` in the map frame. A lifecycle manager activates Map Server, AMCL, NavFn, the Regulated Pure Pursuit controller, behavior server and BT Navigator in dependency order. AMCL supplies `map → odom` while Gazebo continues to supply `odom → base_footprint`. BT Navigator serves `/navigate_to_pose` with `nav2_msgs/action/NavigateToPose`.

The global costmap uses the saved grid. The rolling local costmap uses LiDAR marking and clearing. Both use the six-vertex robot footprint with the pusher, 0.012 m padding and a 0.36 m inflation radius. The controller checks the footprint along its local motion projection. The 0.42 m/s cruising setpoint and stop behavior are bounded by the velocity guard. Navigation treats the LiDAR scan as a wall sensor. The automated acceptance route uses an additional return pose to stay clear of the low green cube, with cube positions inspected independently after the run.

## Camera perception

`cube_vision` segments HSV with separate red hue bands, cleans contours, and fits a projected upright 0.18 m cube to each observed silhouette. The fit uses CameraInfo intrinsics and the camera optical transform to the ground plane of `base_footprint`. The algorithm rejects incompatible dimensions, low silhouette overlap, ambiguous same-color candidates, a silhouette clipped on both lateral sides and estimates outside the 2.0 m operating range. Timestamped map/base positions, cube yaw and confidence are published as `pushing_perception/CubeObservation` on `/pushing/cube_observation`. Debug frames and expiring RViz markers use `/pushing/camera/debug` and `/pushing/cube_markers`. The node receives camera and ROS TF data only.

## Competition control and scoring

The mission uses the surveyed, camera-derived cube centers to populate transient Nav2 keepout masks. The global mask adds a planning envelope around each observed cube, while the local mask uses a smaller object envelope so Regulated Pure Pursuit can check its actual robot footprint. For close approach goals, the planner can stage a straight final leg when a rotation could sweep another cube or wall. Nav2's position goal checker completes the approach before the clearance-checked rotation and visual alignment. The motion controller computes each pre-push pose from the most recent estimate of the active cube and checks the anticipated footprint against the fixed walls and other observed cubes.

During contact, the camera can lose the complete silhouette. The controller stops after short measured odometry increments, retreats until it can reacquire useful imagery and validates the new position from the camera. Segment directions and observed progress are reevaluated after retreat. Nav2 and the push controller feed separate endpoints. A single watchdog-backed arbiter owns `/cmd_vel`, followed by the existing simulation velocity guard.

The full course delivers green first to open the western lane. Red and blue use the same lane through the two openings, turn west of the delivered green cube and approach their targets along the correct rows. Before the survey goal the starting camera view supplies a blue estimate. The primary survey uses Nav2 for position and a clearance-checked rotation for the camera. A close approach to the north or south boundary can require a new, centered camera estimate and a different staging side. Near-contact odometry increments are limited to 0.245 m when vision is lost, with a 0.320 m limit on long, axis-aligned full-course segments. A timeout on Nav2 goal acceptance or cancellation prevents a subsequent handover to direct motion when action ownership is uncertain.

The evaluation process can read Gazebo world poses and observes mission telemetry on ROS. It does not supply poses, steering commands or delivery results to the controller. Its scorer projects all eight cube vertices and requires containment after separation and a dwell interval. A separate shell runner checks evaluator readiness and sends the start trigger.
