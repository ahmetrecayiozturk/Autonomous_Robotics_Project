#!/usr/bin/env bash
# Run from a clean shell via scripts/project.
set -eo pipefail
for variable in AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_PACKAGE_PATH; do
    unset "$variable"
done
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export ROS_DOMAIN_ID=74
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export GZ_PARTITION=istun_object_pushing_412
export ROS_HOME="$HOME/.ros"
export ROS_LOG_DIR="$HOME/ros_logs"
# Bound DDS and rendering pools on machines with many logical CPUs.
export LP_NUM_THREADS=4
mkdir -p "$ROS_HOME" "$ROS_LOG_DIR"
if [[ -d /opt/pushing-rosdep && ! -e "$ROS_HOME/rosdep" ]]; then
    cp -r /opt/pushing-rosdep "$ROS_HOME/rosdep"
fi
source /opt/ros/jazzy/setup.bash
if [[ ${1:-} == --base ]]; then
    shift
else
    if [[ -f .runtime/slam/install/local_setup.bash ]]; then
        source .runtime/slam/install/local_setup.bash
    fi
    if [[ ${1:-} == --underlay ]]; then
        shift
    elif [[ -f ros2_ws/install/local_setup.bash ]]; then
        source ros2_ws/install/local_setup.bash
    fi
fi
exec "$@"
