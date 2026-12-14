# Competition video production

The brief requires a 5–10 minute Unlisted YouTube video that begins with all three students on camera. Each student gives their actual name and contribution. The project footage and cut below cover the technical portion. The team has recorded the student video separately. Use the [academic handoff](../README.md#video-and-course-upload) for the actual upload and link verification.

## Edit timeline

| Final timeline | Material | What the audience sees |
| --- | --- | --- |
| 00:00–00:12 | Student 1 on camera | Full name, personal contribution and project objective |
| 00:12–00:24 | Student 2 on camera | Full name and personal contribution |
| 00:24–00:36 | Student 3 on camera | Full name and personal contribution |
| 00:36–00:45 | Team on camera or last speaker | Introduce the saved map, autonomous mission and independent evaluator |
| 00:45–01:17 | Start of the supplied simulation cut | Two authentic mapping stills with identification |
| 01:17–01:45 | Simulation cut | Authentic RViz and Gazebo navigation verification stills |
| 01:45–09:18 approximately | Continuous GUI mission | Both windows, real hostname, uncut autonomous three-cube run and COMPLETE |

Use the actual students' own words. A fill-in pattern for each speaker is “I am [full name]. I worked on [verified subsystem or test]. My specific contribution was [one action and its result].” Keep the school, course and 480-second limit in the first introduction.

## Available assets

- The local silent simulation cut `submission/video/ISTUN_Simulation_Cut.mp4` includes mapping and navigation evidence followed by the complete mission at original speed.
- The local continuous GUI original `artifacts/videos/m08-official-gui-05.mp4` is the preserved source, 452.69 seconds at 1536 × 864.
- [Shot list](ISTUN_Shot_List.csv) identifies the exact source for each part.
- [Captions](ISTUN_Simulation_Captions.srt) are timed relative to the simulation cut. Shift them by the actual duration of the added introduction.
- [Final shot](../../artifacts/screenshots/m08-official-gui-05-recording-end.png) shows all placements and the live blue estimate.
- [Independent result](../../artifacts/results/m08-official-gui-05/summary.json) records the score and timing.

## Suggested narration

During the first two cards, explain that the robot explored using a 2D LiDAR above the cubes. SLAM Toolbox generated the actual 202 × 136 grid. Point out both openings and the saved-map handoff. During the two navigation cards, explain AMCL localization, an actual NavigateToPose goal and the return route. Identify the frames as screenshots from real integration checks.

When the continuous view starts, identify Gazebo, RViz and the hostname terminal. Explain why the team uses RGB for cube positions. At the green placement, explain how green vacates the shared west lane. At red, explain the centered reacquisition and bounded motion. At blue, explain the final retreat and the independent full-footprint rule. The run ended with 3/3 deliveries in 437.71 simulated seconds and 442.26 wall seconds. The recorded terminal uses the simulation clock since launch. The evaluator measures elapsed mission time from the start trigger.

## Export and publication

Use a 16:9 timeline at 1536 × 864 or 1920 × 1080. Preserve the hostname and terminal during the mission, keep the clip continuous and check the opening faces and audio. Verify that the final combined duration is 5–10 minutes. Set the upload visibility to **Unlisted** and open the link while signed out to verify access. Add the actual link to the submission handoff. [YouTube visibility instructions](https://support.google.com/youtube/answer/157177)

The included mapping and navigation evidence uses honest on-screen stills from the original tests. If moving footage is desired, the project README gives the mapping and navigation commands and the reproducibility notes explain how to use a private display. The instructor-required intro and publication depend on the real team.
