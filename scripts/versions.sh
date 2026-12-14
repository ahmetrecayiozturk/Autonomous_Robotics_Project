#!/usr/bin/env bash
set -euo pipefail
date -u --iso-8601=seconds
sed -n 's/^PRETTY_NAME=/Runtime OS /p' /etc/os-release
printf 'ROS_DISTRO=%s ROS_DOMAIN_ID=%s GZ_PARTITION=%s RMW_IMPLEMENTATION=%s\n' \
    "$ROS_DISTRO" "$ROS_DOMAIN_ID" "$GZ_PARTITION" "$RMW_IMPLEMENTATION"
printf 'Discovery %s, underlay %s, display %s\n' "$ROS_AUTOMATIC_DISCOVERY_RANGE" "$AMENT_PREFIX_PATH" "${DISPLAY:-unavailable}"
gz sim --versions
dpkg-query -W ros-jazzy-ros-base ros-jazzy-gz-sim-vendor ros-jazzy-slam-toolbox \
    ros-jazzy-nav2-bringup ros-jazzy-nav2-amcl ros-jazzy-rviz2 ros-jazzy-ros-gz-bridge \
    ros-jazzy-ros-gz-sim ros-jazzy-cv-bridge python3-opencv python3-colcon-core python3-rosdep ros-jazzy-xacro
python3 --version
python3 -c 'import cv2, cv_bridge; print(f"OpenCV Python {cv2.__version__}")'
rosdep --version
