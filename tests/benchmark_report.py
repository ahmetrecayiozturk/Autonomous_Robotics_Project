#!/usr/bin/env python3
"""Generate a benchmark table and figures from independent official-run artifacts."""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

COLOR = {'green': '#258e59', 'red': '#b93239', 'blue': '#315abd'}
TARGET_Y = {'green': 0., 'red': 1.2, 'blue': -1.2}


def load_runs(paths):
    return [(path, json.loads((path / 'summary.json').read_text())) for path in paths]


def controller_revision(path):
    sources = {'scripts/cube_mission': None, 'pushing_mission_core/arena.py': None,
               'pushing_perception_core/vision.py': None}
    for line in (path / 'provenance.log').read_text().splitlines():
        fields = line.split()
        if len(fields) == 2 and len(fields[0]) == 64:
            for source in sources:
                if fields[1].endswith(source):
                    sources[source] = fields[0]
    return tuple(sources.values())


def statistics(runs):
    passed = [run for run in runs if run['status'] == 'PASS']
    return {'runs': len(runs), 'passed': len(passed), 'success_fraction': len(passed) / len(runs),
            'average_sim_s_success': mean(run['mission_duration_sim_s'] for run in passed) if passed else None,
            'average_wall_s_success': mean(run['mission_duration_wall_s'] for run in passed) if passed else None,
            'worst_wall_s_success': max((run['mission_duration_wall_s'] for run in passed), default=None)}


def write_table(runs, output):
    rows = []
    versions = {}
    for path, run in runs:
        revision = controller_revision(path)
        versions.setdefault(revision, []).append(run)
        rows.append([path.name, run['status'], len(run['delivered']),
                     *[run['delivered'].get(color, {}).get('sim_time_s') for color in COLOR],
                     run['last_delivery_sim_s'], run['last_delivery_wall_s'], run['mission_duration_sim_s'],
                     run['mission_duration_wall_s'], run['recoveries'],
                     len(run['unintentional_contacts']), run['velocity_compliance'], *revision])
    headers = ['run', 'status', 'delivered', 'green_delivery_sim_s', 'red_delivery_sim_s',
               'blue_delivery_sim_s', 'last_delivery_sim_s', 'last_delivery_wall_s', 'mission_sim_s',
               'mission_wall_s', 'recoveries', 'unintentional_contacts', 'velocity_compliance',
               'mission_sha256', 'arena_planner_sha256', 'vision_sha256']
    with (output / 'm08-benchmark.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(headers)
        writer.writerows(rows)
    metrics = statistics([run for _, run in runs])
    metrics['controller_revisions'] = [
        {'mission_sha256': mission, 'arena_planner_sha256': planner, 'vision_sha256': vision,
         **statistics(group)}
        for (mission, planner, vision), group in versions.items()
    ]
    (output / 'm08-benchmark-summary.json').write_text(json.dumps(metrics, indent=2) + '\n')


def plot_runs(runs, output):
    figure, axes = plt.subplots(1, 2, figsize=(13, 5), layout='constrained')
    timing, trace = axes
    times = [run['mission_duration_sim_s'] for _, run in runs]
    ys = list(range(len(runs)))
    timing.barh(ys, times, color=['#bcc9d6' if run['status'] == 'PASS' else '#d4a18b' for _, run in runs])
    for color, ink in COLOR.items():
        positions = [(run['delivered'][color]['sim_time_s'], j)
                     for j, (_, run) in enumerate(runs) if color in run['delivered']]
        if positions:
            x, y = zip(*positions)
            timing.scatter(x, y, c=ink, label=f'{color.capitalize()} delivery', zorder=3)
    timing.axvline(480, color='#82393c', linestyle='--', linewidth=1, label='480 s limit')
    timing.set_yticks(ys, [path.name for path, _ in runs])
    timing.invert_yaxis()
    timing.set_xlabel('Simulation time (s)')
    timing.set_title('Official mission timing')
    timing.legend(fontsize=8, loc='lower right')
    example, _ = next(((path, run) for path, run in reversed(runs) if run['status'] == 'PASS'), runs[-1])
    with (example / 'trajectory.csv').open() as stream:
        data = list(csv.DictReader(stream))

    def positions(x, y):
        return zip(*((float(row[x]), float(row[y])) for row in data))

    x, y = positions('robot_x_m', 'robot_y_m')
    trace.plot(x, y, color='#58616b', alpha=.55, linewidth=.9, label='Robot')
    for color, ink in COLOR.items():
        x, y = positions(f'{color}_x_m', f'{color}_y_m')
        trace.plot(x, y, color=ink, linewidth=1.6, label=color.capitalize())
        trace.scatter([x[0], x[-1]], [y[0], y[-1]], c=ink, s=18)
        trace.add_patch(plt.Rectangle((2.05, TARGET_Y[color] - .30), .60, .60, linewidth=1,
                                      fill=False, color=ink, linestyle='--'))
    for x, low, high in [(-.35, -2., -.55), (-.35, .55, 2.), (.90, -2., -1.), (.90, .2, 2.)]:
        trace.plot([x, x], [low, high], color='#222b35', linewidth=2.5)
    trace.set(xlim=(-3, 3), ylim=(-2, 2), aspect='equal', xlabel='Arena x (m)', ylabel='Arena y (m)',
              title=f'Measured trajectories · {example.name}')
    trace.legend(fontsize=8, loc='upper center', ncol=4)
    figure.savefig(output / 'm08-performance.png', dpi=170)
    plt.close(figure)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('runs', type=Path, nargs='+')
parser.add_argument('--output', type=Path, default=Path('artifacts/results'))
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
runs = load_runs(args.runs)
write_table(runs, args.output)
plot_runs(runs, args.output)
