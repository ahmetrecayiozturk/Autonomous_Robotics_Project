# Autonomous Object-Pushing Challenge

15 minutes presentation followed by 5 minutes of questions. Emirhan Keven speaks on slides 1–5, Volkan Yılmaz on slides 6–7, and Ahmet Recai Öztürk on slides 8–12. These are presentation assignments. Describe individual development work only after verification.

## 01 Autonomous Object-Pushing Challenge (00:00–00:55)

Open with the course, confirmed team names and objective. Point to the final run frame. All three colored cubes had to be fully within their correct target before 480 seconds. Explain that the robot acts autonomously after an explicit start while a separate program verifies placement.

## 02 Project brief and presentation roles (00:55–02:00)

Introduce Emirhan Keven for robot design, simulation environment and SLAM. Introduce Volkan Yılmaz for navigation, localization and vision. Introduce Ahmet Recai Öztürk for mission control, pushing and testing. Each team member should describe only development contributions they can verify.

## 03 Arena and passive robot (02:00–03:10)

Point to the 6 by 4 metre layout. Indicate both offset passages and explain why the robot cannot push all cubes straight from start to target. Show the two driven wheels, passive caster and fixed pusher. The LiDAR at 0.25 metres clears the 0.18 metre cubes. The RGB camera fills that sensing gap.

## 04 ROS 2 architecture and TF (03:10–04:35)

Trace the three flows from left to right. Gazebo uses the bridge to supply sensor, odometry and clock data. SLAM or AMCL owns map to odom, and DiffDrive owns odom to base footprint. Robot State Publisher supplies the sensor frames. Describe the single arbiter and independent velocity guard. The evaluator subscribes to telemetry and Gazebo truth separately.

## 05 Map from LiDAR scans (04:35–05:45)

Show the two wall openings on the live RViz image. The robot visited 18 waypoints in online asynchronous SLAM. The PGM matched all 27,472 cells of the live map at 0.03 metres per cell. Explain that a pinned upstream Jazzy fix restores positive map edges. The timer starts only after mapping and localization are complete.

## 06 AMCL and Nav2 approach (05:45–07:05)

Explain that Map Server publishes the saved grid and AMCL aligns scans with that map. NavFn plans at map scale and Regulated Pure Pursuit tracks at 20 Hz. The footprint includes the pusher. In the competition, camera-derived keepouts protect cubes absent from the laser scan. Six regression goals passed and the robot crossed both openings in each direction.

## 07 From RGB pixels to cube position (07:05–08:20)

Use the blue overlay to explain HSV thresholding, red hue wrap, contour cleanup and projected cuboid fitting. CameraInfo and optical-frame TF determine metric coordinates. The final sweep reported 55 timestamped samples against the independent pose probe. Explain why the output is limited to two metres after a long-range blue error. The largest tested blue distance in this sweep was 1.58 metres.

## 08 Controlled pushing through both openings (08:20–10:00)

Walk through approach, alignment, contact, retreat and reacquisition. Green clears the central lane. Red is measured again face-on, then red and blue follow separate axis-aligned turns on the east. Short odometry increments bound movement if the silhouette disappears near contact. The arbiter only passes commands from one source. Mention the changed staging side after a failed approach.

## 09 Independent scoring and safety (10:00–11:10)

Explain why the scoring probe reads the full orientation and checks every vertex on a rotated cube. Show the camera marker and distinguish the operator visualization from the evaluator pose source. The dwell verifies the cube stayed inside after the robot retreats. Cover measured command bounds and the expected safe-state tests for timeout, stale vision and unavailable Nav2.

## 10 Five final-revision successes (11:10–12:55)

Read the results from the final cohort and distinguish mission duration from the time of the last verified placement. Mention that the development record includes previous failures. We preserved these to show why diagonal pushes and repeated near-wall approaches were revised. All five final starts were verified independently and all scored 3/3.

## 11 Reproduce and demonstrate (12:55–14:20)

Show the exact terminal entry points. The academic archive contains all six ROS 2 packages, the PGM and YAML, and the dependency recipe. On the test host we used Jazzy, Gazebo Harmonic Sim 8.15.0, Nav2 1.3.13 and OpenCV 4.6.0. Explain that the ready evaluator verifies the official start before sending Trigger. The recording is continuous through COMPLETE.

## 12 Conclusion and questions (14:20–15:00)

Close with the result: five verified 3/3 runs. Name the two most important engineering choices: camera-based obstacles for the low cubes and feedback with physical retreat. Mention the fixed-arena validation boundary and near-contact occlusion. Transition to five minutes of questions.

## Question practice

- **Why are cubes free in the SLAM map?** The plane is at 0.25 m, above the 0.18 m cubes. RGB supplies their dynamic positions.
- **How are the two command sources separated?** The arbiter selects an owner, requires a fresh heartbeat and commands, and forwards to an independent limit.
- **What happens when the camera loses a cube near contact?** The robot bounds the odometric step, stops, retreats and requires a fresh position.
- **Does scoring use the control estimate?** The independent Gazebo pose probe verifies the entire rotated cube after retreat. The control estimate comes from RGB and TF.
- **What caused the largest early failures?** End-of-approach turns near walls could abort, diagonal pushes could drift, and the initial route used too much of the 480 s budget.
