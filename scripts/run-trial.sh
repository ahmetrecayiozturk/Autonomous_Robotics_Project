#!/usr/bin/env bash
set -euo pipefail
name=${1:?provide a new run name}
expect=${2:-green,red,blue}
if [[ ! $name =~ ^[a-zA-Z0-9_-]+$ ]]; then
    echo 'Use letters, numbers, underscores or hyphens for the run name.' >&2
    exit 2
fi
output="artifacts/results/$name"
mkdir "$output"
{
    date -u --iso-8601=seconds
    if source_revision=$(git rev-parse HEAD 2>/dev/null); then
        printf '%s\n' "$source_revision"
    elif [[ -r SOURCE_REVISION ]]; then
        cat SOURCE_REVISION
    else
        printf 'Unversioned source export\n'
    fi
    printf 'Expected colors %s\n' "$expect"
    sha256sum ros2_ws/src/pushing_mission/scripts/cube_mission \
        ros2_ws/src/pushing_mission/scripts/command_mux \
        ros2_ws/src/pushing_mission/pushing_mission_core/arena.py \
        ros2_ws/src/pushing_bringup/launch/competition.launch.py \
        ros2_ws/src/pushing_perception/scripts/cube_vision \
        ros2_ws/src/pushing_perception/pushing_perception_core/vision.py \
        ros2_ws/src/pushing_simulation/scripts/velocity_guard \
        ros2_ws/src/pushing_simulation/worlds/competition.sdf \
        ros2_ws/src/pushing_navigation/config/{nav2.yaml,push_approach.xml,push_navigate.xml} \
        ros2_ws/src/pushing_navigation/maps/competition.{pgm,yaml}
} >"$output/provenance.log"
python3 -u tests/competition_runtime.py "$output" --expect "$expect" >"$output/evaluation.log" 2>&1 &
evaluator=$!
trap 'if kill -0 "$evaluator" 2>/dev/null; then kill -TERM "$evaluator"; fi' EXIT
deadline=$((SECONDS + 88))
until [[ -f $output/ready ]]; do
    if ! kill -0 "$evaluator" 2>/dev/null || [[ $SECONDS -gt $deadline ]]; then
        cat "$output/evaluation.log"
        exit 1
    fi
    sleep .15
done
timeout 12 ros2 service call /pushing/start std_srvs/srv/Trigger '{}' | tee "$output/start.log"
grep -q 'success=True' "$output/start.log"
set +e
wait "$evaluator"
result=$?
set -e
cat "$output/evaluation.log"
exit "$result"
