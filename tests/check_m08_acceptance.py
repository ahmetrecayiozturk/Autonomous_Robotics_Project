import csv
import hashlib
import json
from pathlib import Path
from statistics import mean

work = Path('.')
root = work / 'artifacts/results'
names = ['m08-official-headless-07', 'm08-official-gui-05', 'm08-official-headless-08',
         'm08-official-headless-09', 'm08-official-headless-10']
sources = [
    'ros2_ws/src/pushing_mission/scripts/cube_mission',
    'ros2_ws/src/pushing_mission/scripts/command_mux',
    'ros2_ws/src/pushing_mission/pushing_mission_core/arena.py',
    'ros2_ws/src/pushing_perception/pushing_perception_core/vision.py',
    'ros2_ws/src/pushing_bringup/launch/competition.launch.py',
    'ros2_ws/src/pushing_navigation/config/nav2.yaml',
    'ros2_ws/src/pushing_navigation/maps/competition.pgm',
    'ros2_ws/src/pushing_simulation/worlds/competition.sdf',
]
colors = {'green': 0., 'red': 1.2, 'blue': -1.2}
checks = {}
for name in names:
    path = root / name
    data = json.loads((path / 'summary.json').read_text())
    assert data['status'] == 'PASS' and data['terminal'] == 'COMPLETE', name
    assert set(data['delivered']) == set(colors), name
    assert all(v['fully_inside'] for v in data['final_poses'].values()), name
    assert 0. < data['mission_duration_sim_s'] <= 480 and 0. < data['mission_duration_wall_s'] <= 480, name
    assert data['velocity_compliance'] and not data['unintentional_contacts'], name
    assert data['minimum_robot_wall_clearance_m'] > .004, name
    assert {(c['color'],c['wall_x_m']) for c in data['cube_wall_crossings'] if c['inside_opening']} == {
        (color, x) for color in colors for x in (-.35,.90)}, name
    provenance = (path/'provenance.log').read_text()
    for filename in sources:
        assert f"{hashlib.sha256((work/filename).read_bytes()).hexdigest()}  {filename}" in provenance, (name, filename)
    with (path/'trajectory.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    first = rows[0]
    for key, expected in [('robot_x_m', -2.4), ('robot_y_m', -1.4), ('robot_yaw_rad', 0.)]:
        assert abs(float(first[key]) - expected) < .005, (name, key)
    for color, y in colors.items():
        assert abs(float(first[f'{color}_x_m']) + 1.6) < .005 and (
            abs(float(first[f'{color}_y_m']) - y) < .005), (name,color)
    for axis in ('x','y'):
        last = [float(row[f'robot_{axis}_m']) for row in rows[-5:]]
        assert max(last) - min(last) < .005, (name, axis)
    checks[name] = {field: data[field] for field in (
        'delivered', 'mission_duration_sim_s', 'mission_duration_wall_s', 'last_delivery_sim_s',
        'last_delivery_wall_s', 'recoveries', 'minimum_robot_wall_clearance_m',
        'peak_linear_m_s', 'peak_angular_rad_s', 'max_tilt_rad', 'unintentional_contacts', 'velocity_compliance')}
    checks[name]['final_rest_verified'] = True

report = {
    'accepted': len(checks),
    'latest_mission_sha256': hashlib.sha256((work/sources[0]).read_bytes()).hexdigest(),
    'latest_vision_sha256': hashlib.sha256((work/sources[3]).read_bytes()).hexdigest(),
    'mean_sim_s': mean(row['mission_duration_sim_s'] for row in checks.values()),
    'mean_wall_s': mean(row['mission_duration_wall_s'] for row in checks.values()),
    'minimum_wall_clearance_m': min(row['minimum_robot_wall_clearance_m'] for row in checks.values()),
    'max_tilt_rad': max(row['max_tilt_rad'] for row in checks.values()),
    'peak_linear_m_s': max(row['peak_linear_m_s'] for row in checks.values()),
    'peak_angular_rad_s': max(row['peak_angular_rad_s'] for row in checks.values()),
    'runs': checks,
}
(root/'m08-final-acceptance.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
