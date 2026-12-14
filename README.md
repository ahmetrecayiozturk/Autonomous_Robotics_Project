# Autonomous Object-Pushing Challenge

CSE412 / BYM412 Robotics, Istanbul Health and Technology University. Fall 2026–2027.

An autonomous differential-drive robot maps a fixed 6 × 4 m Gazebo arena, localizes on the saved LiDAR map, and uses RGB cube estimates and Nav2 to push three cubes into matching target zones. The final revision passed five independent official-layout trials with 3/3 deliveries within 480 seconds.

## Architecture and robot

Gazebo simulates dynamics, contact and sensors. `ros_gz_bridge` publishes camera, LiDAR, odometry and clock data. SLAM Toolbox supplies the map during mapping. AMCL and Nav2 use the saved map during the timed mission. OpenCV estimates cube color and position. The mission selects approach poses and controls bounded pushes with a fixed pusher. A velocity arbiter separates Nav2 and push commands. A separate evaluator uses Gazebo poses to score complete cube containment after retreat. [Architecture and ROS interfaces](docs/ARCHITECTURE.md)

| Item | Specification |
| --- | --- |
| Chassis and drive | 0.40 × 0.30 × 0.20 m, two driven wheels, passive rear caster |
| Wheels | 0.10 m diameter, 0.30 m center separation |
| Sensors | 2D LiDAR at 0.25 m, forward 640 × 480 RGB camera, odometry |
| Manipulation | Fixed passive pusher, rigid-body contact |
| Limits | 0.8 m/s linear, 1.5 rad/s angular, 480 s per mission |

## Installation and build

Use Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic, ros_gz, SLAM Toolbox, Nav2, RViz2, OpenCV, cv_bridge, Xacro, colcon and rosdep. Run from the repository root with Bash. The audited host uses Docker. An existing validated project image can be reused directly.

```bash
export PUSHING_BACKEND=docker
scripts/project doctor
scripts/project build
scripts/project stop
```

On another compatible Docker host, use the public dependency recipe. Its fully clean end-to-end build remains unverified. The recipe and the project-local Jazzy SLAM fix are documented separately. [Reproducibility and image provenance](docs/REPRODUCIBILITY.md)

```bash
docker build -t istun-pushing-dependencies:jazzy -f docker/Dockerfile.compatible docker
export PUSHING_BACKEND=docker
PUSHING_BASE_IMAGE=istun-pushing-dependencies:jazzy scripts/project setup
scripts/project doctor
scripts/project build
```

On a native Ubuntu installation with all compatible packages present, set `PUSHING_BACKEND=native`, then run `scripts/project setup`, `scripts/project doctor` and `scripts/project build`. Native execution was unavailable on the acceptance host. The standard launchers support both modes. The optional live recording layout uses the audited Docker and X11 workflow.

## Verified runtime versions

| Component | Version |
| --- | --- |
| Host / container Ubuntu | 24.04.4 LTS / 24.04.5 LTS |
| ROS 2 | Jazzy, ros-base 0.11.0 |
| Gazebo | Harmonic, Gazebo Sim 8.15.0 |
| ros_gz bridge / sim | 1.0.24 |
| SLAM Toolbox | 2.8.5 |
| Navigation2 / AMCL | 1.3.13 |
| RViz2 | 14.1.24 |
| Python / OpenCV / cv_bridge | 3.12.3 / 4.6.0 / 4.1.0 |
| Xacro / colcon-core / rosdep | 2.1.1 / 0.21.3 / 0.27.0 |
| Docker / NVIDIA driver | 29.9.0 / 580.196.07 |

Full package revisions and tooling output are in [the environment log](artifacts/logs/m00-environment.log). The project uses ROS domain 74, the Gazebo partition `istun_object_pushing_412`, and localhost DDS discovery. The Docker backend uses its own network namespace, bind mounts this repository, and uses the caller's UID. GUI mode uses the current X11 display and read-only X authorization. Set `PUSHING_GPU=0` before starting a fresh container to use CPU rendering.

## Arena

```bash
scripts/project start arena gui:=true
scripts/project exec python3 tests/arena_runtime.py
scripts/project stop
```

Omit `gui:=true` for headless mode. The inner boundary faces are exactly at ±3 m and ±2 m. The [Gazebo overview](artifacts/screenshots/m01-arena.png) shows the official wall openings and floor markings.

## Robot simulation

```bash
scripts/project start simulation gui:=true
scripts/project exec python3 tests/robot_runtime.py
scripts/project stop
```

The integration test moves the blue cube in the development session. Starting a new session restores the official configuration. Add `--initial-only` to the test to check the fresh robot and cube poses without driving.

## Live demonstration and student video

Use the [Turkish live demo guide](docs/LIVE_DEMO_GUIDE_TR.md) for the recording layout, a separate live SLAM export and the official start procedure. The [English narration with Turkish translation](docs/LIVE_DEMO_NARRATION_EN_TR.md) includes command cues for all three students.

## Mapping

```bash
scripts/project start mapping gui:=true rviz:=true
mkdir -p .runtime/demo
scripts/project explore --trajectory .runtime/demo/survey.csv
scripts/project save-map .runtime/demo/arena
scripts/project exec python3 tests/mapping_runtime.py --map .runtime/demo/arena.yaml
scripts/project exec python3 tests/check_map.py .runtime/demo/arena.yaml --result .runtime/demo/map-check.json
scripts/project stop
```

The survey follows 18 arena waypoints using SLAM's live `map → base_footprint` transform. Nav2 Map Saver writes the live grid to the requested path stem. Nav2 and the competition use the checked-in `ros2_ws/src/pushing_navigation/maps/competition.pgm` and `competition.yaml`. Wait until the survey finishes before saving.

The packaged SLAM Toolbox 2.8.5 in the audited image has a Karto raster-boundary bug. If the installed underlay lacks the fix, `scripts/project setup` fetches and builds the pinned Jazzy revision `f84dad92a6579aeff4fe0c2590bbc74d3348e5af` under `.runtime/slam`, using existing C++ dependencies. The first setup needs network access to fetch that source. The overlay is reused on subsequent launches. [Upstream fix](https://github.com/SteveMacenski/slam_toolbox/commit/f84dad92a6579aeff4fe0c2590bbc74d3348e5af)

## AMCL and Nav2

```bash
scripts/project start navigation gui:=true rviz:=true
scripts/project validate m04 --prefix "navigation-$(date +%Y%m%d-%H%M%S)"
scripts/project stop
```

Omit the GUI arguments for headless execution. The saved map loads automatically and AMCL initializes at the official start. Run the validation once per fresh launch so that each run starts with the official robot and cube poses. Use `scripts/project validate m04 --prefix my-run` to write navigation evidence under a separate prefix. The route uses NavigateToPose actions for both wall openings, the right-hand target area and the return.

You can send an individual goal from a fresh localization session as follows. The pose is in the map frame, with `map_x = arena_x + 2.4` and `map_y = arena_y + 1.4`. This example selects the west staging point.

```bash
scripts/project exec ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  '{pose: {header: {frame_id: map}, pose: {position: {x: 0.05, y: 1.01}, orientation: {w: 1.0}}}}' \
  --feedback
```

The [validation status](docs/STATUS.md) lists the accepted evidence. Gazebo Transport 13.6.0, SDFormat 14.9.0, Fast DDS RMW 8.4.4 and NVIDIA OpenGL 4.5.0 were also verified. [Detailed versions](artifacts/logs/m03-stack-libraries.log)

## RGB cube perception

```bash
scripts/project start navigation vision:=true
scripts/project exec python3 tests/perception_runtime.py --prefix "vision-$(date +%Y%m%d-%H%M%S)"
scripts/project stop
```

The acceptance sweep commands Nav2 viewpoints and compares timestamped cube estimates with an independent Gazebo probe. The camera node uses RGB, camera intrinsics and TF. Its debug image topic is `/pushing/camera/debug`.

## Autonomous competition

The competition launcher uses the official world, the saved LiDAR map, AMCL, Nav2, camera perception and a command arbiter. The controller waits in READY for a start request, then delivers green, red and blue in that order.

```bash
scripts/project start competition gui:=true rviz:=true
scripts/project trial "official-demo-$(date +%Y%m%d-%H%M%S)"
scripts/project stop
```

For a headless run, omit the two GUI arguments. To release the terminal during a long run, use `scripts/project trial-detached official-demo` and follow `artifacts/logs/official-demo.log`. Use a fresh run name and fresh simulation each time. The independent evaluator records its result under `artifacts/results/official-demo/`. The start command does not provide cube state or scoring data to the controller.

For single-cube development tests, pass `order:=red` to the competition launcher and `red` as the second argument to the trial command. The other two cubes spawn at their official positions. `scripts/benchmark` accepts one or more new run names and starts a fresh headless official run for each.

## Tests and verified results

Read the historical acceptance evidence without starting a simulator:

```bash
cat artifacts/results/m08-final-acceptance.json
```

For an initial-state smoke test, start `simulation`, run `scripts/project exec python3 tests/robot_runtime.py --initial-only`, then run `scripts/project stop`. Use a disposable checkout for `scripts/regressions` because its fixed output names are used by the recorded regression suite. The archived fault cases cover timeout, stale vision and Nav2 failure.

| Metric | Verified result |
| --- | --- |
| Final revision | 5/5 official runs, 3/3 cubes in each |
| Mean mission time | 441.80 s simulation, 442.79 s elapsed |
| Worst final-cohort elapsed time | 454.83 s |
| Peak observed velocities | 0.420 m/s, 1.050 rad/s |
| Saved LiDAR map | 202 × 136 cells at 0.03 m |
| Camera map-position P95 | Red 3.13 cm, green 4.17 cm, blue 4.73 cm |
| Full development record | 13 successes in 19 official attempts across revisions |

[Final independent audit](artifacts/results/m08-final-acceptance.json) · [All timed runs](artifacts/results/m08-benchmark.csv) · [Development status and evidence](docs/STATUS.md)

## Known limitations

Validation covers the assigned fixed arena. Cubes are below the LiDAR plane and require camera estimates. Close-range occlusion is handled with bounded pushing, retreat and fresh observations. The evaluator's displacement-based contact diagnostic has limited sensitivity to very light contacts. The audited Docker image passed startup and integration checks. The clean public-base recipe remains unverified end to end.

## Team

Emirhan Keven · Volkan Yılmaz · Ahmet Recai Öztürk

Instructor Dr. Abdurrahman Bayrak, Istanbul Health and Technology University. [Academic handoff](submission/README.md)
#   A u t o n o m o u s _ R o b o t i c s _ P r o j e c t  
 