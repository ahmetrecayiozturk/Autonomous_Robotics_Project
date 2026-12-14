# M12.1 live competition regression

## Recorded failures

- `comp01` reached READY. Its launch log records SAFE_STOP 180.034 wall seconds later with a null mission start. The independent result says the official run did not start. [Launch log](../artifacts/logs/m12-1-comp01-simulation.log) · [Score](../artifacts/results/comp01/summary.json)
- In `comp02` and `comp03`, the evaluator verified the official spawn and the mission started. Both passes through green segment 2 encountered the direct-motion freshness check. Recovery immediately requested another pre-push pose. NavFn then aborted twice from nearly the same position. The mission exhausted its allotted attempts and stopped at 0/3. [comp02 events](../artifacts/results/comp02/events.jsonl) · [comp03 events](../artifacts/results/comp03/events.jsonl)

| Run | Planner start in map frame | First failing goal in map frame | Robot-to-green distance from final independent trace | Duration, simulation / wall |
| --- | --- | --- | --- | --- |
| comp02 | (1.70, 1.18) m | (1.45, 1.18) m | 0.360 m | 72.012 / 78.573 s |
| comp03 | (1.27, 1.18) m | (0.97, 1.15) m | 0.362 m | 57.460 / 62.934 s |

The active cube still participates in the global Nav2 keepout mask. Its disk has radius 0.402 m, compared with a 0.132 m local mask. The final starts were inside the global keepout using both independent physical distances and the last recorded camera estimates. The planner starts were approximately 0.299 m and 0.251 m from those camera estimates. The pre-push goals were outside the disk. An offline reconstruction using the saved grid metadata and the last stamped camera centers found both planner start and goal cells free on the static map (PGM value 254). The reconstructed filter marked the start and all eight of its neighbors while leaving the goal free in both trials. The incident launch logs show the configured 0.09 m goal tolerance while trying to leave the blocked start. Neither incident captured the full costmap grid at the instant of abort. The stale-input event, independent positions, mask configuration and repeated planner result establish the failure chain. The original logs do not identify the first stale stream because the old message combined camera, LiDAR, odometry and TF in one check. [comp02 launch](../artifacts/logs/m12-1-comp02-simulation.log) · [comp03 launch](../artifacts/logs/m12-1-comp03-simulation.log)

## Runtime and display comparison

The incident trial provenance matches the accepted GUI run for the mission, perception, mux, guard, navigation configuration, behavior trees, map and world. Before M12.1, comparison with M08 checkpoint `8833a74` found no source diff in the six ROS packages, Dockerfile, environment script, tests or session manager. The only runtime CLI change was an optional image-tag override. The incident container used the validated image `sha256:34544efb3aaa17a78625bb35fed65c212d16c1855c55f04f2a0824445b09d755` and the project workspace bind mount. The installed launch and mission files resolve into this workspace. The M12 archive build used a separate temporary extraction, a different path-derived project container and the same immutable image. [M12 archive audit](../artifacts/logs/m12-archive-audit.log)

Both launch workflows start the same headless-rendered Gazebo server with seed 412, the same mission order and the same 480 s limit. The accepted M08 GUI launch enabled Gazebo and RViz within the launch and used private X11 display `:74` for its capture. The incidents ran `gui:=false rviz:=false` with separate Gazebo, RViz and live debug-camera processes on the desktop display. Both workflows used ROS domain 74, localhost Fast DDS discovery and Gazebo partition `istun_object_pushing_412` through the same environment script. The identified display setting changed from :74 to :1. The failed runs achieved simulation-to-wall ratios of 0.917 and 0.913. The accepted GUI run achieved 0.990. Timing and camera subscription load differed. Their contribution to an individual sensor delay remains unmeasured. [Accepted launch](../artifacts/logs/m08-official-gui-05-simulation.log) · [Accepted result](../artifacts/results/m08-official-gui-05/summary.json)

The comp03 process list had a single RGB viewer. On the desktop, X11 exposed a real client and a Mutter decoration with the same title, which the old tiler interpreted as two windows. The old manual camera command could also start a second real viewer. The tiler now ignores Mutter frames. Both routes for opening the camera share a single container-local lock. GUI helper commands use the exact running project container and cannot create a new one after shutdown. The comp03 shutdown removed all 21 observed container PIDs.

Both recorded incident names were accepted by the original argument validator. A name containing whitespace and a directory name reused from a prior run reproduce distinct failures. The wrapper now reports invalid characters and a used session directory separately. The original intermittent command text was not available, so the explanation for that particular invocation remains unverified.

## Correction

During direct motion the controller sends zero immediately on stale inputs. It waits up to one wall second for fresh data without relaxing the original freshness checks. The next control iteration recomputes its command. If the wait fails, the mission stops safely without passing control to Nav2. The diagnostic records the camera, LiDAR and odometry ages and TF availability. Nav2 and costmap settings, the accepted map, robot and arena geometry, routes, velocity limits and independent scoring rules are unchanged.

## Verification

Use a fresh run name from the [live recording guide](LIVE_DEMO_GUIDE_TR.md). The evaluator remains the only component that uses simulator truth for scoring.

The tested private-display procedure used `scripts/private-display start`, followed by `scripts/private-display exec scripts/demo start competition RUN`, `scripts/private-display exec scripts/demo status-window`, and `scripts/private-display exec scripts/demo layout RUN`. The four windows were present before the official trigger on the confirmation run. The byte checksums of the application and operational scripts matched before and after that run.

| GUI run | Independent score | Simulation / wall time | Minimum clearance | Recoveries |
| --- | --- | --- | --- | --- |
| [m12-1-official-gui-20261213-161100](../artifacts/results/m12-1-official-gui-20261213-161100/summary.json) | PASS · 3/3 | 431.546 / 433.663 s | 34.604 mm | 1 |
| [m12-1-final-gui-20261213-161937](../artifacts/results/m12-1-final-gui-20261213-161937/summary.json) | FAIL · 3/3 | 443.164 / 444.397 s | 2.627 mm | 1 |
| [m12-1-confirmation-gui-20261213-162749](../artifacts/results/m12-1-confirmation-gui-20261213-162749/summary.json) | PASS · 3/3 | 417.914 / 419.042 s | 41.462 mm | 0 |

The first run's independent evaluator passed. Its host wrapper returned exit 2 after the score was recorded because the lifecycle wrapper was edited in place while Bash was still executing it. The second run delivered all three cubes in time but failed the existing clearance gate of more than 4 mm. Its closest approach was during blue repositioning after a camera-alignment recovery. No threshold was adjusted. The confirmation run completed on frozen sources with command exit 0, no recovery and all three cubes fully contained after retreat. Peak speeds were 0.420 m/s and 1.050 rad/s. The independent evaluator recorded no unintended cube contact. [Confirmation transcript](../artifacts/logs/m12-1-confirmation-gui-20261213-162749.log) · [Confirmation scene and status](../artifacts/screenshots/m12-1-confirmation-gui-20261213-162749-complete.png)

All 15 unit tests passed, including four tests for the input watchdog. The six-package build and separate command-ownership and velocity-guard regression passed. The historical five-run M08 audit was also replayed offline from its original source revision. The original M08 video and previous submission archives retain their checksums. [Unit tests](../artifacts/logs/m12-1-unit-regression.log) · [Build](../artifacts/logs/m12-1-build.log) · [Control regression](../artifacts/logs/m12-1-control-regression.log) · [Shutdown audit](../artifacts/logs/m12-1-cleanup-check.log)
