#!/usr/bin/env bash
set -euo pipefail
revision=$(git -C .runtime/slam/src rev-parse HEAD)
marker=.runtime/slam/install/.verified-revision
if [[ -f $marker && $(cat "$marker") == "$revision" ]]; then
    printf 'Using project SLAM Toolbox overlay %s\n' "$revision"
    exit
fi
printf 'Building project SLAM Toolbox overlay %s\n' "$revision"
rosdep check --from-paths .runtime/slam/src --ignore-src --rosdistro jazzy
override=()
help=$(colcon build --help)
if [[ $help == *--allow-overriding* ]]; then
    override=(--allow-overriding slam_toolbox)
fi
MAKEFLAGS=-j2 CMAKE_BUILD_PARALLEL_LEVEL=2 colcon --log-base .runtime/slam/log build \
    --base-paths .runtime/slam/src --merge-install --build-base .runtime/slam/build \
    --install-base .runtime/slam/install --executor sequential "${override[@]}" \
    --cmake-args -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
printf '%s\n' "$revision" > "$marker"
