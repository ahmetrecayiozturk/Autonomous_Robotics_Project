# Assignment traceability

Source: [ISTUN competition brief](../ISTUN_CSE412_BYM412_Simulation_Competition_EN.pdf), seven pages. Figure 1 and its coordinate table were inspected. The start marker is a floor marking. Its direction comes from the explicit yaw specification. The arena boundary coordinates define the inner wall faces.

| ID | Source | Requirement | Milestone and verification |
| --- | --- | --- | --- |
| ENV-01 | p. 4 | One approved software stack and exact versions | M00 environment and build logs |
| TEAM-01 | pp. 2, 6–7 | Exactly three students, individual contributions, shared understanding | M09–M11 report, presentation and video |
| WORLD-01 | p. 3 | Fixed 6 × 4 m centered arena, four inner segments, 0.10 × 0.50 m wall cross-section | M01 SDF geometry, runtime inspection, screenshot |
| WORLD-02 | p. 3 | Official pose, three dynamic 0.18 m RGB cubes and three matching 0.60 m floor targets | M01–M02 SDF, spawn and physics tests |
| ROBOT-01 | pp. 3–4 | Original differential drive, specified chassis and wheels, passive caster and fixed pusher | M02 Xacro, movement and contact |
| ROBOT-02 | pp. 3–4 | 0.25 m LiDAR, forward RGB, odometry, linear/angular limits | M02 TF, streams and drive limits |
| MAP-01 | pp. 2, 4–5 | SLAM Toolbox exploration and saved LiDAR occupancy map, before timer | M03 saved PGM/YAML and geometry/coverage test |
| NAV-01 | pp. 2, 4–5 | Saved map, AMCL, autonomous Nav2 goal navigation and localization before timer | M04 action results, paths and TF |
| VISION-01 | pp. 2, 4–5 | Camera color/position, corresponding targets, Nav2 pre-push poses | M05–M07 perception and scenario runs |
| PUSH-01 | pp. 4–5 | Controlled low-speed physical pushing, entire cube inside matching zone | M06–M08 independent pose evaluator and video |
| RULE-01 | p. 5 | 480 s; no post-start manual control, pose changes, world or software changes; unsafe runs stop | M07–M08 timed scenario and audit |
| RULE-02 | p. 5 | Fixed arena and start for each run, one count per cube, tie-break by final delivery time | M07–M08 score and event timestamps |
| TEST-01 | Package 2 | Separate Gazebo truth from operational perception and mission control | M05 camera probe, M06–M08 isolated evaluator, architecture inspection |
| TEST-02 | Package 2 | Protect the LiDAR blind spot, arbitrate velocity ownership, stop safely and bound retries | M06–M08 clearance, command arbitration and fault runs |
| TEST-03 | Package 2 | Repeat the official test, preserve failures, report performance, validate GUI and headless execution | M08 independent run summaries, traces and real capture artifacts |
| REP-01 | p. 6 | PDF with problem, roles, requirements, architecture/TF/interfaces, world/robot, mapping, Nav2, perception/mission, results, reproduction, limits and citations | M09 content and reproduction review |
| REP-02 | p. 6 | Number and explain figures/tables, caption actual evidence, include short excerpts only | M09 editorial review |
| SUB-01 | p. 7 | Runnable source, map, configurations, README, report and PPTX/PDF slides | M11 submission audit |
| PRES-01 | p. 7 | 20 minutes including approximately 15 minutes talk and 5 minutes Q&A; architecture, results and individual contributions | M10 timing and speaker notes |
| VIDEO-01 | p. 7 | 5–10 min unlisted YouTube link; each student appears, introduces themselves and states contribution | M11 human recording and upload |
| VIDEO-02 | p. 7 | Show identifiable team-member terminal or hostname during simulation, keep secrets out, show Gazebo/RViz, SLAM, Nav2 and autonomous mission | M11 footage and privacy review |

The PDF lists 6 December 2026 at 23:59 Türkiye time as the deadline and 7–8 December 2026 for presentations. Package, report, presentation and video are worth 40, 25, 20 and 15 points respectively. The package splits into robot/world 10, SLAM 10, Nav2 8, perception 3 and mission 9 (3 per cube). The project contributes 30% of the course grade. The team roster and presentation assignments are confirmed. Individual development contributions and the final Unlisted URL still require team verification.
