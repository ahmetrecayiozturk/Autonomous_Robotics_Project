# Acceptance gates

| Milestone | Required acceptance evidence |
| --- | --- |
| M00 | Authoritative brief checked, exact stack and dependency audit, isolated runtime, clean workspace build |
| M01 | Programmatic arena geometry and material checks, Gazebo scene and running clock, genuine complete-arena capture or recorded graphical blocker |
| M02 | Physical motion, turn, sensor and TF checks, drive limits, stable chassis, physical cube movement and fresh official state |
| M03 | SLAM Toolbox from real scans, saved image/YAML, measured wall/gap accuracy, coverage and cube exclusion |
| M04 | Fresh AMCL initialization, multiple NavigateToPose successes across both gaps and back, TF and clearances, logs, trajectories and screenshots |

PASS requires actual execution. FAIL records an executed check that missed its threshold. BLOCKED records an external condition preventing execution. UNVERIFIED records a check that has yet to run.

| Package 2 milestone | Required acceptance evidence |
| --- | --- |
| M05 | Three color tracks, empty target rejection, camera/base/map transforms and measured pose error using independent Gazebo truth |
| M06 | Independent physical deliveries for red, green and blue from the official layout, including redirection and both openings |
| M07 | Autonomous 3/3 delivery from the official start before 480 seconds, independently scored after retreat |
| M08 | Five successful independent runs, GUI and headless coverage, fault and baseline regression tests, genuine evidence |
