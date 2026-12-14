# Reproducibility

The validated Docker base is `local/phase1-v1v2-base:a1f243a`, image ID `sha256:a1f243a45e300895b937ca493ec575c7e79e0076a86bb281dd0bd008452d0109` on linux/amd64. The project image copies its rosdep cache, replaces its entrypoint, and sources the standard Jazzy installation under `/opt/ros/jazzy`. The workspace bind mount is this repository. The ROS graph uses domain 74 with localhost discovery, and Gazebo uses partition `istun_object_pushing_412`.

An alternate machine can prepare a base from the public Jazzy/Noble ROS image using the recipe below. It installs released Jazzy/Harmonic dependencies and initializes the cache needed by the project image. This is a compatibility recipe. Archive updates can select newer Jazzy package revisions. The attempted clean public-base build remains unverified end to end.

```bash
docker build -t istun-pushing-dependencies:jazzy -f docker/Dockerfile.compatible docker
export PUSHING_BACKEND=docker
PUSHING_BASE_IMAGE=istun-pushing-dependencies:jazzy scripts/project setup
scripts/project doctor
scripts/project build
```

The SLAM Toolbox setup checks for the Karto edge-cell fix. The validated released binary lacked it, so setup fetched Jazzy revision `f84dad92a6579aeff4fe0c2590bbc74d3348e5af` from upstream and built it in the isolated `.runtime/slam` overlay with two compilation jobs for new builds. [Upstream SLAM fix](https://github.com/SteveMacenski/slam_toolbox/commit/f84dad92a6579aeff4fe0c2590bbc74d3348e5af)

Linked readiness checks, mapping, saving, navigation and mission commands are in the [README](../README.md). The accepted navigation and competition runs use the checked-in occupancy grid generated from simulated LiDAR. Saving a replacement map is an explicit operation.

## Private GUI recording

The preview test used a project-local Xvfb executable extracted from the Ubuntu package, authenticated display `:74`, system GStreamer, and a VTE terminal running the actual hostname and mission event reader. The host desktop display is outside the capture. Start the private display, launch both viewers there, then start recording before the trial.

```bash
scripts/private-display start
scripts/private-display exec scripts/project start competition gui:=true rviz:=true
# Run this recorder in a second terminal before starting the trial.
scripts/private-display exec scripts/record-mission \
  artifacts/results/gui-recording artifacts/videos/gui-recording.mp4
# Run the trial from the first terminal after the recorder prints its output path.
scripts/project trial gui-recording
scripts/project stop
scripts/private-display stop
```

The recorder arranges Gazebo and RViz side by side, reserves the bottom panel for the hostname terminal and closes the MP4 after the evaluator writes its summary. Use an unused output filename and trial name. Ubuntu's X11 libraries and Python GI bindings for Gtk, Vte and GStreamer are required on the host. The MP4 is a local evidence artifact and can be provided with its checksum independently of Git.

## Standalone archive audit

The local M11 backup `submission/ISTUN_ROS2_Submission.zip` contains the six ROS packages, build and lifecycle scripts, the original map and measured validation evidence. The trial runner reads the exported `SOURCE_REVISION` in a directory without Git metadata. The audited archive was unpacked outside the repository, built with the validated project Docker image and started through the checkout-independent CLI. The evaluator confirmed the official spawn and the process safely handled the small smoke-test time budget. See the [clean archive log](../artifacts/logs/m11-archive-audit.log).

The public Jazzy dependency recipe reached downloads from Ubuntu and ROS archives during its clean-build check. The four-minute tool deadline expired before the image could finish, so the public-base end-to-end run is UNVERIFIED. On a system with a validated project image already present, use it to build the extracted workspace. On a compatible new system, the public dependency recipe above is the documented path. `PUSHING_IMAGE` can name a separate project runtime tag during a rebuild in a fresh extraction. See the [public build evidence](../artifacts/logs/m11-public-base.log).
