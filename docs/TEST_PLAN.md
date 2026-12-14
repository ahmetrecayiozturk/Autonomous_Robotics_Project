# Test plan

1. Record exact dependency versions and validate packages with rosdep and colcon.
2. Check SDF poses, materials and dimensions, then spawn the official world and inspect running simulation.
3. Probe ROS messages and TF with fresh simulation time. Apply controlled motions and independently evaluate model poses. Restart to verify restored cube positions.
4. Explore under odometry feedback. Save the live SLAM Toolbox occupancy grid via Nav2 Map Saver. Verify its occupied and free cells against assignment landmarks.
5. Restart with the saved map and AMCL. Send NavigateToPose actions and log planner paths, localization, truth poses, clearances and drive output. Record actual Gazebo and RViz windows.
6. Store logs with timestamps, commands and exit codes. Commit only when the milestone gate passes.

## Mapping scoring

The saved PGM must match the live occupancy-grid payload after the survey. At least 91% of the samples on each wall must lie within 0.12 m of an occupied return. At least 97% of sampled interior points and center lanes through both openings must be free. All samples over the three original cube positions must be free. The Gazebo probe independently checks the final localization error and verifies that each cube remained within 0.01 m of its initial center.

## Navigation scoring

A fresh launch must initialize AMCL within 0.08 m of the official start. Every action must report SUCCEEDED with Nav2 error code zero, produce a global path, and finish within 0.18 m and 0.21 rad of its physical goal. The independent Gazebo probe calculates oriented footprint clearance against both boundary and inner walls on each trajectory sample. The run must exceed 0.015 m clearance, keep localization error under 0.15 m, respect drive limits, and cross each opening once in each direction. Each cube must remain within 0.01 m of its initial center through the navigation acceptance scenario.

## Package 2 tests

| Gate | Scenario | Measurements |
| --- | --- | --- |
| M05 | Observe all three cubes at calibrated viewpoints in Gazebo and visit each empty floor target | Color, confidence, time stamps, error in the robot and map frames, empty-target false positives, camera overlays |
| M06 | Start one trial per color from a fresh official layout, with the other two cubes in place | Camera reacquisition, push and retreat events, both opening crossings, independent target score, unintended displacement, wall clearance and drive limits |
| M07 | Start the full competition from READY after the independent spawn check | Three matching placements inside the target bounds, mission time on the simulation and wall clocks, action and recovery events, terminal safe stop |
| M08 | Run independent GUI and headless competitions, replay the original mapping and navigation procedures, and inject declared faults in separate development launches | Results of every attempt, run-level benchmark and trajectories, failure handling, command ownership, velocity safety, screenshots and available video |

The evaluator applies the cube's full Gazebo orientation to all eight corners before checking the target's XY bounds. A score requires at least 0.75 simulation seconds inside the matching target while the robot center is at least 0.445 m from the cube center. It restarts the dwell if containment or separation lapses, so a subsequent approach can produce a later verified delivery time. Wall clearance and tilt come from the robot pose. The contact diagnostic flags more than 0.016 m of unexpected translation of another cube. It therefore measures displacement caused by a contact and has limited sensitivity to very light touches. The application receives camera observations, odometry and TF. The Gazebo pose probe belongs to the independent evaluator and publishes no control feedback.

Use `scripts/project trial NAME COLOR` for one cube or omit `COLOR` for a full run. Each evaluation writes `events.jsonl`, `trajectory.csv`, and `summary.json` under `artifacts/results/NAME/`. Record failed exits and preserve their run directories. Use `scripts/regressions` in a separate session when the competition is idle. Fault injections and shortened timeout tests require separate development launches.
