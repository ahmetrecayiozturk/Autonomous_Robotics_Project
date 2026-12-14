#!/usr/bin/env bash
set -euo pipefail
revision=f84dad92a6579aeff4fe0c2590bbc74d3348e5af
directory=.runtime/slam/src
if [[ -d $directory/.git && $(git -C "$directory" rev-parse HEAD) == "$revision" ]]; then
    printf 'Using cached SLAM Toolbox source %s\n' "$revision"
    exit
fi
mkdir -p .runtime/slam
staging=$(mktemp -d "$PWD/.runtime/slam/fetch.XXXXXX")
trap 'rm -rf -- "$staging"' EXIT
git -C "$staging" init --quiet
git -C "$staging" remote add origin https://github.com/SteveMacenski/slam_toolbox.git
git -C "$staging" fetch --quiet --depth=1 --filter=blob:none origin "$revision"
git -C "$staging" sparse-checkout set --no-cone '/*' '!/images/' '!/doc/' '!/docs/' '!/test/'
git -C "$staging" checkout --quiet --detach FETCH_HEAD
test "$(git -C "$staging" rev-parse HEAD)" = "$revision"
if [[ -e $directory ]]; then
    printf 'SLAM source destination already exists: %s\n' "$directory" >&2
    exit 1
fi
mv -- "$staging" "$directory"
printf 'Fetched SLAM Toolbox source %s\n' "$revision"
