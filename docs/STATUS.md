# Development status

| Milestone | Status |
| --- | --- |
| M00 | PASS |
| M01 | PASS |
| M02 | PASS |
| M03 | PASS |
| M04 | PASS |

Package 2 progress is recorded below.

## M00 environment

Setup and dependency resolution passed. All six packages built. The isolated ROS and Gazebo graphs were empty before launch and the workspace sourced only its six packages and `/opt/ros/jazzy`. Evidence is in [setup](../artifacts/logs/m00-setup.log), [environment](../artifacts/logs/m00-environment.log), [build](../artifacts/logs/m00-build.log) and [isolation](../artifacts/logs/m00-isolation.log).

## M01 competition arena

Three geometry tests and SDFormat validation passed. The Gazebo scene contained all 16 expected entities, and settled cube centers matched the assignment within 3 mm. The 2 ms physics step advanced with a measured real-time factor of 1.002. See the [runtime log](../artifacts/logs/m01-integration.log) and [Gazebo overview](../artifacts/screenshots/m01-arena.png).

## M02 robot and sensing

Xacro geometry and runtime TF passed, including the 0.250 m nominal scan plane and optical frame. Measured simulation rates were 50 Hz odometry, 12.20 Hz LiDAR, and 15.15 Hz image and CameraInfo. A 0.220 m forward move and 0.867 rad turn agreed with the expected drive response. The command guard clipped overspeed requests to 0.800 m/s and 1.500 rad/s and stopped on command timeout. The fixed pusher displaced the blue cube 0.309 m. A clean headless restart verified the official robot and cube poses. See the [measurements](../artifacts/results/m02-robot.json), [integration log](../artifacts/logs/m02-integration.log), [RGB frame](../artifacts/screenshots/m02-camera.png), [physical contact](../artifacts/screenshots/m02-physical-contact.png) and [reset log](../artifacts/logs/m02-restored.log).

The initial integration check used the wrong wall range and the next contact trial used a shorter drive. Both attempts are retained in the log directory. The accepted check used the correct 1.975 m range and a 4.65 s controlled approach through contact.

## M03 live SLAM mapping

The ROS binary's Karto code clipped the maximum grid indices, and the first survey lost the east wall. The failed export and its metrics were retained under `artifacts/results/m03-first-survey/` and `artifacts/logs/m03-first-*`. The workspace now uses the official Jazzy raster fix via a project-local SLAM Toolbox 2.8.5 overlay at `f84dad92a6579aeff4fe0c2590bbc74d3348e5af`. [Upstream fix](https://github.com/SteveMacenski/slam_toolbox/commit/f84dad92a6579aeff4fe0c2590bbc74d3348e5af)

The accepted survey reached all 18 waypoints. The saved 202 × 136 image at 0.030 m/cell matched all 27,472 cells of the live map. Every sampled wall landmark was within 0.12 m of occupancy, all 8,004 sampled interior points were free and both openings were visible. All three cube footprints were free in the map and Gazebo measured zero cube displacement. The final SLAM position differed from independent Gazebo truth by 0.001 m. See the [validation log](../artifacts/logs/m03-validate.log), [survey path](../artifacts/results/m03-survey.csv), [saved map](../ros2_ws/src/pushing_navigation/maps/competition.pgm) and [final RViz view](../artifacts/screenshots/m03-rviz-final.png).

## M04 AMCL and Nav2

The accepted GUI and headless runs each started at the official robot pose and completed six NavigateToPose goals with zero recoveries. Each crossed both wall openings in both directions, reached the right-hand red target area and returned to the official start. Only the controller and behavior servers published to `/cmd_vel`. All cubes remained at their initial positions to measurement precision.

| Measure | GUI | Headless |
| --- | ---: | ---: |
| Successful goals | 6/6 | 6/6 |
| Sum of goal execution time | 48.566 s | 48.376 s |
| Maximum position error against Gazebo | 0.036 m | 0.044 m |
| Minimum physical wall clearance | 0.250 m | 0.244 m |
| Peak measured linear / angular speed | 0.420 m/s / 1.050 rad/s | 0.420 m/s / 1.050 rad/s |
| Plans / trajectory samples | 51 / 608 | 52 / 605 |

The initial route completed its actions and moved the low green cube 0.152 m on the return. The accepted route inserts a Nav2 staging goal before crossing the cube's aisle. The application used the same official world throughout. The probe also now waits for the active BT lifecycle state and requests transient-local AMCL pose data, which supports verification immediately after launch or after localization has completed.

Evidence: [GUI test](../artifacts/logs/m04-goals.log), [headless test](../artifacts/logs/m04-headless-goals.log), [GUI measurements](../artifacts/results/m04-navigation.json), [headless measurements](../artifacts/results/m04-headless-navigation.json), [planner paths](../artifacts/results/m04-plans.csv), [physical trajectory](../artifacts/results/m04-trajectory.csv), [RViz plan](../artifacts/screenshots/m04-rviz-traverse.png), [Gazebo crossing](../artifacts/screenshots/m04-gazebo-traverse.png), [RViz after return](../artifacts/screenshots/m04-rviz-return.png), and [first-route failure](../artifacts/logs/m04-first-route.log).

There are no open M00–M04 acceptance blockers on the audited Docker runtime. Native execution is UNVERIFIED on this host because the Jazzy underlay is absent. The project container was stopped after the final test.

## Package 2

| Milestone | Status |
| --- | --- |
| M05 | PASS |
| M06 | PASS |
| M07 | PASS |
| M08 | PASS |

### M05 calibrated RGB cube perception

The acceptance sweep captured 58 observations at 11 physical viewpoints. Map-frame position error medians were 0.030 m red, 0.037 m green and 0.045 m blue. The 95th percentiles were 0.031 m, 0.042 m and 0.086 m respectively. Red was sampled down to 0.581 m center distance. Green and blue were observed simultaneously at an oblique viewpoint. All three empty floor targets produced zero cube messages in the staged views. The first sweep's two-cube expectation was outside the camera view at its initial test pose. The accepted sweep moved the viewpoint farther back. See [integration](../artifacts/logs/m05-integration.log), [measured samples](../artifacts/results/m05-observations.csv), and [two-color debug image](../artifacts/screenshots/m05-between_blue_and_green.png).

### M06 independent physical deliveries

The first green trial crossed opening 1 and stopped when the visual bearing diverged from the expected diagonal. The second trial used an initial southward alignment segment and then crossed both openings. Its independent score was 1/1 in 157.058 simulation seconds, with two correction attempts and zero displacement of the other cubes. See [green delivery](../artifacts/results/m06-green-second/summary.json).

The first red trial stopped before the first opening when an oblique keepout observation prevented the next safe approach. Centered survey observations and stable cube estimates corrected its geometry on the second trial. Nav2 then stopped while rotating next to the green keepout, without disturbing any cube. The third trial adds an aligned staging goal when a turn at the final approach could touch an obstacle. Its runtime logs use the prefix `m06-red-third`. A fresh trial can be started with `scripts/project stop`, `scripts/project start competition order:=red`, and `scripts/project trial-detached <new-run-name> red`. The blue single-delivery and full-course acceptance gates remain pending.


The December 12 cold restart exposed a readiness race while Gazebo's simulation clock was still at zero. Nav2 lifecycle polling now uses wall time until the controller reaches READY. Blue trial 5 advanced the cube through opening 1 and safely stopped when the robot's planned footprint reached the opening's lower end. Trial 6 adds a separate lateral correction west of the first wall. Red trial 6 confirmed that NavFn could route sufficiently close to a cube to trigger the local collision check even when arriving parallel to the boundary. The revised red route starts with a southward push in the open left chamber, and the navigation mask has extra global clearance. Failed trials and simulator startup errors are preserved under their original names.

The final heading change stalled both blue trial 6 and red trial 7. Competition pre-push navigation now uses Jazzy's position goal checker. A bounded, clearance-checked alignment turn runs after the Nav2 action ends. Red trial 8 then delivered the cube intact in 228.120 simulation seconds and 229.263 wall seconds, measured after retreat. The minimum robot-to-wall clearance was 0.057 m. The blue and green cubes stayed at their official starts, the robot recovered three times, and peak linear and angular speeds were 0.420 m/s and 1.050 rad/s. See the [independent results](../artifacts/results/m06-red-eighth/summary.json), [pre-push RViz view](../artifacts/screenshots/m06-red-eighth-pre-push.png), [second opening](../artifacts/screenshots/m06-red-eighth-opening-2.png) and [final placement](../artifacts/screenshots/m06-red-eighth-delivered.png). The continuous single-cube GUI recording is `artifacts/videos/m06-red-eighth.mp4`, SHA-256 `8eb46217bdc5327fff38d9c84c861233dfdd97b743080fb465aee935ecf3ffef`.

Blue trial 7 reached the third approach and stopped before a turn close to the first wall. The three retries reached the same position and could not change the available turn clearance. The measured minimum wall clearance before stopping was 0.052 m and the other cubes stayed in place. Blue trial 8 shifts the short lateral correction 0.07 m east, placing the approach farther west with more turning room. See the [trial 7 diagnostic](../artifacts/results/m06-blue-seventh/summary.json) and [trial 8 simulation log](../artifacts/logs/m06-blue-eighth-simulation.log). The video check found that the red recording shows Gazebo, RViz and the hostname, with a syntax error in the terminal event reader. The reader now compiles and still needs a fresh GUI recording to verify its output.

Blue trial 8 completed the approach and crossed both openings. The independent evaluator scored the placement 219.684 simulation seconds and 219.772 wall seconds after the start. The final center was (2.351, −1.203) m, with no movement of the two other cubes, three recoveries and a minimum wall clearance of 0.085 m. The final green retest uses the same position goal checker and unchanged world. See [blue scoring and exact poses](../artifacts/results/m06-blue-eighth/summary.json), [blue trajectory](../artifacts/results/m06-blue-eighth/trajectory.csv), [green motor and action log](../artifacts/logs/m06-green-third-simulation.log) and the [runtime version audit](../artifacts/logs/m06-runtime-versions.log).

The latest green retest also passed. All three accepted single-cube trials used the official spawn, crossed both openings, scored after retreat and kept the two other cubes stationary. The application used Gazebo's bridged camera, odometry and TF. Independent scoring read the world poses.

| Accepted trial | Delivery sim time | Delivery wall time | Recoveries | Minimum robot wall clearance |
| --- | ---: | ---: | ---: | ---: |
| [Green 3](../artifacts/results/m06-green-third/summary.json) | 131.278 s | 131.311 s | 0 | 0.104 m |
| [Red 8](../artifacts/results/m06-red-eighth/summary.json) | 228.120 s | 229.263 s | 3 | 0.057 m |
| [Blue 8](../artifacts/results/m06-blue-eighth/summary.json) | 219.684 s | 219.772 s | 3 | 0.085 m |

The accepted code and complete single-cube evidence are in local checkpoint `9f43381`. The [perception plot](../artifacts/results/m05-perception-accuracy.png) uses the measured M05 observations. A separate [post-retreat comparison](../artifacts/results/m06-close-range-verify.json) matched 97 camera estimates against independent poses at ranges of 0.494–0.592 m. The 95th percentile error was 0.024 m green, 0.039 m red and 0.029 m blue.

### M07 official course validation

The full course delivers green first. This clears the western center lane so red and blue can approach the middle corridor directly. The independent per-color routes remain available for additional development checks. A full build and static geometry and scoring tests passed. See [build](../artifacts/logs/m07-build.log) and [static tests](../artifacts/logs/m07-static.log).

Official headless run 1 delivered green at 128.972 simulation seconds and red at 326.340 seconds. Blue crossed both openings and reached (1.884, −0.281) m, then the mission timed out before its final two pushes. The evaluator reported 2/3, three recoveries, no movement of non-target cubes and compliant peak speeds. The mission used 479.978 simulation seconds and 480.002 wall seconds. Run 2 uses a single diagonal in the east for red and blue. It turns at x = 1.66 m, sufficiently far west of the delivered green cube to clear its footprint. See the [first timed score](../artifacts/results/m07-official-headless-01/summary.json), [first trial trajectory](../artifacts/results/m07-official-headless-01/trajectory.csv), [route uncertainty tests](../artifacts/logs/m07-course-route-static.log) and [second official trial](../artifacts/results/m07-official-headless-02/).

Official headless run 2 delivered green at 134.676 and red at 331.442 simulation seconds. Blue reached (2.038, −0.815) m on the diagonal before timeout. The score was 2/3, with four recoveries, compliant velocities and no non-target displacement. The mission used 479.992 simulation seconds and 480.001 wall seconds. Run 3 adds one centered survey viewpoint for red and green, and permits up to 0.320 m between camera checks on long axis-aligned full-course segments. The diagonal and final approach limit remains 0.245 m. The robot still checks every direct drive command against the predicted footprint and retreat is followed by a fresh camera estimate. See the [second timed score](../artifacts/results/m07-official-headless-02/summary.json) and [third official trial](../artifacts/results/m07-official-headless-03/).

Run 3 scored green at 117.098 simulation seconds and crossed both openings with red. Red yaw changed during the diagonal push and the retries exhausted the visual bearing limit. The controller safely stopped at 289.640 simulation seconds, with compliant velocities and no non-target displacement. Run 4 keeps the shorter survey and bounded cardinal increments, and uses separate cardinal pushes on the east side. The intermediate target-row tolerance allows an eastward final push when the observed cube is already near the correct row. See the [run 3 score](../artifacts/results/m07-official-headless-03/summary.json), [run 3 events](../artifacts/results/m07-official-headless-03/events.jsonl) and [fourth official trial](../artifacts/results/m07-official-headless-04/).

Run 4 passed the independent full-course gate. Green, red and blue scored at 117.168, 289.440 and 448.264 simulation seconds. The mission ended at 448.658 simulation seconds and 448.676 wall seconds. All six cube crossings were inside the correct openings. One recovery occurred. Peak velocities were 0.420 m/s and 1.050 rad/s. The minimum wall clearance was 0.037 m, and no non-target cube displacement was detected. See the [accepted score](../artifacts/results/m07-official-headless-04/summary.json), [mission events](../artifacts/results/m07-official-headless-04/events.jsonl) and [measured trajectories](../artifacts/results/m07-official-headless-04/trajectory.csv).

The accepted operational revision is `7c5b178`.

### M08 reliability and regression validation

The final static pass verified nine geometry, planning and scoring test cases, the checked-in SLAM map and rosdep resolution. The mux test exercised sequential command ownership, overspeed clipping, stale commands and lost heartbeats on an isolated ROS domain inside the project container. See [static tests](../artifacts/logs/m08-final-static.log), [command arbitration](../artifacts/logs/m08-control-arbitration.log) and [first accepted headless run](../artifacts/results/m07-official-headless-04/summary.json).

The GUI scored 3/3 in 421.732 simulation seconds and 423.187 wall seconds, with zero recoveries. The private recording contains Gazebo, RViz and a hostname terminal through `COMPLETE`. OpenCV decoded 4,307 frames at 1536 × 864. The MP4 is `artifacts/videos/m08-official-gui-01.mp4`, SHA-256 `b5a6bd832fdad8c6ebb222c85bfb87bd77defa35d34301f292c58d7b7cd8bb57`. See the [final video frame](../artifacts/screenshots/m08-official-gui-01-recording-end.png), [GUI scoring](../artifacts/results/m08-official-gui-01/summary.json) and [video check](../artifacts/logs/m08-official-gui-01-video-check.log).

Headless reliability trial 1 scored 3/3 in 433.984 simulation seconds and 433.994 wall seconds with zero recoveries. Trial 2 scored 3/3 in 455.310 simulation seconds and 455.328 wall seconds after three recoveries. The third repeat delivered green and safely stopped before the first red push, at 139.904 simulation seconds. The oblique red observation placed the pre-push row at y = 1.693 m. Regulated Pure Pursuit's projected route intercepted the cube keepout, and the three retries approached from the same side. The updated mission takes a centered image from the western chamber when the inferred boundary approach lies beyond the observed reliable row or when the first staged attempt fails. It then recomputes the pose from camera observations. See [headless result 1](../artifacts/results/m08-official-headless-01/summary.json), [headless result 2](../artifacts/results/m08-official-headless-02/summary.json), [headless result 3](../artifacts/results/m08-official-headless-03/summary.json) and [corrected trial](../artifacts/results/m08-official-headless-04/).

The RViz `MarkerArray` display now uses the Jazzy `Topic` property for `/pushing/cube_markers`. The first GUI run measured the ROS stream and displayed pre-push goals. A follow-up GUI run will check the actual camera marker in RViz. [RViz topic display source](https://github.com/ros2/rviz/blob/jazzy/rviz_common/include/rviz_common/ros_topic_display.hpp)

Headless trial 4 exercised the boundary recovery in the official layout. The centered image moved the red approach row to y = 1.666 m. The robot approached from the west and delivered all three cubes. The independent final delivery time was 436.832 simulation seconds. The controller completed at 445.474 simulation seconds and 445.612 wall seconds. The following GUI trial verified that RViz subscribed to and rendered the live blue marker from the official spawn before the timer started. See [headless trial 4](../artifacts/results/m08-official-headless-04/summary.json), [corrected camera marker](../artifacts/screenshots/m08-official-gui-02-blue-estimate.png), and [RViz subscription check](../artifacts/logs/m08-official-gui-02-marker.log).

GUI trial 2 stopped at 17.720 simulation seconds and delivered 0/3. The robot reached the first survey viewpoint, then Nav2's progress checker aborted the final rotation near the west wall. The primary survey now hands off from the position-only Nav2 goal to the same clearance-checked rotation as pre-push alignment. It samples a short yaw sweep when a color is missing and retains the single-color survey viewpoints. GUI trial 3 diagnosed all three colors at its first viewpoint in 13.384 simulation seconds and proceeded to green. See [GUI trial 2](../artifacts/results/m08-official-gui-02/summary.json) and [GUI trial 3](../artifacts/results/m08-official-gui-03/).

GUI trial 3 scored 3/3 under the latest controller. Its duration was 427.026 simulation seconds and 429.271 wall seconds. The last delivery scored at 426.602 simulation seconds. The recording contains 4,406 frames and shows all three target placements, the live RGB-derived blue marker and the hostname terminal through `COMPLETE`. It is stored as `artifacts/videos/m08-official-gui-03.mp4`, SHA-256 `da38072b8fdca133eb73f1bcc3d495bb89624ce49be802957a23bcd801f0475f`. See the [independent score](../artifacts/results/m08-official-gui-03/summary.json), [final recording frame](../artifacts/screenshots/m08-official-gui-03-recording-end.png) and [video decode check](../artifacts/logs/m08-official-gui-03-video-check.log).

The independent scoring test also replayed blue motion from the accepted M06 Gazebo trajectory as a non-target case. It confirmed the displacement was flagged with red active, ignored with blue active and rejected below the small-motion threshold. An audit confirmed the simulator pose subscription lives in the independent test probe. See the [scoring cases](../artifacts/logs/m08-non-target-scoring.log) and [ground-truth isolation audit](../artifacts/logs/m08-truth-isolation.log).

The runtime regression recreated the exact arena, repeated the pusher displacement, surveyed all 18 mapping waypoints, saved and checked an independent SLAM map, and completed six AMCL/Nav2 goals with zero recoveries. Its vision sweep found two issues. The startup sample preceded the first reliable observation and the incidental blue view at approximately 2.51 m increased blue P95 error to 0.115 m. The perception node now publishes position estimates within a 2.0 m operating range. The new sweep waits for fresh blue at startup, measures a middle-distance blue view and verifies that the distant return is suppressed. See the [runtime regression](../artifacts/logs/m08-runtime-regressions.log), [failed camera sweep](../artifacts/logs/m08-regression-vision.log) and [corrected sweep](../artifacts/logs/m08-regression-verified-vision.log).

The deliberate runtime fault trials passed. A 4-second timeout yielded `TIMEOUT` in 4.002 simulation seconds. Pausing vision and replaying the previous stamped observation yielded `SAFE_STOP` with three recoveries. Deactivating the isolated Nav2 controller also yielded `SAFE_STOP` with three recoveries. All three robots were stationary on their final five measured samples. See [timeout](../artifacts/results/m08-fault-timeout/fault_check.json), [stale vision](../artifacts/results/m08-fault-stale-vision/fault_check.json) and [Nav2 failure](../artifacts/results/m08-fault-nav-failure/fault_check.json).

The corrected camera sweep passed with 55 timestamped measurements. Map-frame P95 errors were 0.0313 m red, 0.0417 m green and 0.0473 m blue. The new blue view reached 1.582 m, the distant blue return was suppressed and the three empty matching floor regions yielded zero detections. The final version now runs the repeatability campaign with these perception and survey changes. See the [raw measurements](../artifacts/results/m08-regression-verified-observations.csv), [camera metrics](../artifacts/results/m08-regression-verified-perception.json), [camera plot](../artifacts/results/m08-vision-accuracy.png) and [corrected sweep](../artifacts/logs/m08-regression-verified-vision.log).

GUI trial 4 completed with the final perception configuration in 443.074 simulation seconds and 445.271 wall seconds. Its last delivery scored at 442.724 simulation seconds. Five recoveries occurred and the independent safety measurements passed. The continuous recording is `artifacts/videos/m08-official-gui-04.mp4`, SHA-256 `4e73701b971db13595578c22daeb8117679774fa2fa3cfa0fdc27058f56b8110`. OpenCV verified 4,560 frames at 1536 × 864. See the [GUI score](../artifacts/results/m08-official-gui-04/summary.json), [recording final frame](../artifacts/screenshots/m08-official-gui-04-recording-end.png) and [recording checks](../artifacts/logs/m08-official-gui-04-video-check.log).

Headless trial 5 passed at 445.848 simulation seconds. Trial 6 stopped at 147.354 simulation seconds, after delivering green. The camera rejected the first red alignment. The later approach attempts all used the same eastern staging side and timed out at the Nav2 collision projection. The latest code refreshes the red position face-on before defining the southward route and selects a different feasible boundary staging side following a failed maneuver. A regression test covers both available sides. See [headless trial 5](../artifacts/results/m08-official-headless-05/summary.json), [headless trial 6](../artifacts/results/m08-official-headless-06/summary.json), [staging geometry tests](../artifacts/logs/m08-centered-red-static.log) and [corrected trial](../artifacts/results/m08-official-headless-07/).

Headless trial 7 delivered all three cubes on the latest controller with zero recoveries. The last delivery scored at 437.790 simulation seconds. Mission duration was 438.476 simulation seconds and 438.618 wall seconds. The trace includes the centered red reobservation before the successful north-boundary approach. Additional GUI and headless trials use this same version. See the [independent score](../artifacts/results/m08-official-headless-07/summary.json) and [event trace](../artifacts/results/m08-official-headless-07/events.jsonl).

GUI trial 5 also passed on this version, with zero recoveries and 437.714 simulation seconds or 442.263 wall seconds of mission time. The continuous video is `artifacts/videos/m08-official-gui-05.mp4`, SHA-256 `7d3da4c1be389278f8e1dd559cf566ee9b61e02db8a8826bcadeb53c3c194d3f`. The measured file contains 4,527 frames at 1536 × 864. The video shows Gazebo, RViz with the live blue estimate, and the hostname terminal through `COMPLETE`. See the [independent score](../artifacts/results/m08-official-gui-05/summary.json), [final video frame](../artifacts/screenshots/m08-official-gui-05-recording-end.png) and [video check](../artifacts/logs/m08-official-gui-05-video-check.log).

The final revision passed five independent official-layout runs with 3/3 deliveries, including one GUI and four headless runs. The final headless run ended with 435.870 simulation seconds, approximately 435.90 wall seconds and zero recoveries. Across the final cohort the means were 441.799 simulation seconds and 442.790 wall seconds. The worst wall duration was 454.828 s. All five retained their placements, passed both time limits and stopped. Peak linear and angular speeds were 0.420 m/s and 1.050 rad/s. The minimum robot wall clearance was 0.033 m. The development record contains 13 passes in 19 official attempts across revisions. Earlier failures are retained. See the [independent final-version audit](../artifacts/results/m08-final-acceptance.json), [all-run CSV](../artifacts/results/m08-benchmark.csv), [revision statistics](../artifacts/results/m08-benchmark-summary.json), and [measured performance plot](../artifacts/results/m08-performance.png).

The timed rollout and regression simulations were complete when this audit ran. The original postprocessing command lacked Matplotlib in its transient service environment. Running the existing analysis in the host Python environment produced and verified the report without restarting Gazebo. The prior combined regression run and its corrected vision rerun are both preserved. See the [analysis log](../artifacts/logs/m08-official-analysis-verified.log), [runtime regression logs](../artifacts/logs/m08-runtime-regressions.log), [successful vision rerun](../artifacts/logs/m08-regression-verified-vision.log) and [fault suite](../artifacts/logs/m08-isolated-faults.log).

## Submission materials

| Milestone | Technical deliverable | Outstanding course requirement |
| --- | --- | --- |
| M09 | PASS, nine-page technical report assembled and rendered | BLOCKED pending three confirmed contributor names and contribution descriptions |
| M10 | PASS, twelve-slide PowerPoint, PDF and timed notes | BLOCKED pending confirmed contributor details and the team presentation |
| M11 | PASS, ROS 2 source ZIP and clean extracted archive smoke test | BLOCKED for the final video pending the three on-camera introductions and the Unlisted link |

The technical archive was extracted to a fresh directory without ambient Git history. It compiled all six packages with the audited project image, loaded the genuine saved map, reached READY and verified the official start. It then handled a deliberate half-second smoke timeout. This test exercises the unpacked CLI, including provenance fallback. The independent public-base rebuild reached package downloads but exceeded the bounded build window. Its end-to-end status is UNVERIFIED. See the [extracted archive test](../artifacts/logs/m11-archive-audit.log), [public base attempt](../artifacts/logs/m11-public-base.log) and [submission handoff](../submission/README.md).

The M11 simulation cut is 8:32.70. It contains clearly identified SLAM and Nav2 stills and the continuous accepted GUI mission at original speed. The archive and media validation preserved the SHA-256 of the original capture. See the [media validation](../artifacts/logs/m11-media-verify.log).

## M12 academic submission and source publication

| Gate | Status |
| --- | --- |
| English report and presentation files | PASS. Nine report pages and twelve slides rendered and inspected. The course roster and student numbers are in the academic editions. The editable deck has twelve embedded speaker notes. |
| Individual development contributions | PENDING. The three presentation responsibilities are confirmed. The team has not supplied individually verified development descriptions. |
| Academic archive | PASS. ZIP integrity, required contents, checksums and executable permissions passed. A clean extraction built all six ROS 2 packages with the audited Docker image and reached READY with the accepted 202 × 136 map. The independent evaluator verified the official robot and cube starts. The smoke check ended before START. [Clean archive log](../artifacts/logs/m12-archive-audit.log) |
| Fresh public Docker base | UNVERIFIED. See the earlier clean-build attempt. [Reproducibility](REPRODUCIBILITY.md#standalone-archive-audit) |
| Student video | PENDING. The team reports the recording is complete. The Unlisted upload URL, runtime and playback access await verification. [Video link](../submission/VIDEO_LINK.txt) |

The GitHub delivery branch excludes academic student numbers, nested archives and raw recordings. The original checkpoint history, the prior M11 ZIP and the accepted GUI recording remain local. The five accepted M08 runs and historical failures remain in the evidence. [GitHub link](../submission/GITHUB_LINK.txt)

## M12.1 live competition regression

PASS. The confirmation GUI mission delivered 3/3 cubes after the stale-input recovery fix in 417.914 simulation seconds and 419.042 wall seconds, with zero recoveries and exit 0. The independent minimum wall clearance was 0.041 m. Earlier attempts, including one 3/3 run that failed the existing clearance gate, remain documented. The accepted M08 map and benchmark remain in place. [Investigation](LIVE_COMPETITION_REGRESSION.md) · [Independent confirmation](../artifacts/results/m12-1-confirmation-gui-20261213-162749/summary.json)
