#!/usr/bin/env python3
"""Score a live-SLAM-exported map against arena landmarks and free-space samples."""

import argparse
import json
from math import floor
from pathlib import Path

import cv2
import numpy as np
import yaml

DEFAULT = Path('ros2_ws/src/pushing_navigation/maps/competition.yaml')
RESULTS = Path('artifacts/results/m03-map.json')
BOUNDARIES = {
    'west': [(-3, float(y)) for y in np.arange(-1.87, 1.89, .05)],
    'east': [(3, float(y)) for y in np.arange(-1.87, 1.89, .05)],
    'south': [(float(x), -2) for x in np.arange(-2.87, 2.89, .05)],
    'north': [(float(x), 2) for x in np.arange(-2.87, 2.89, .05)],
}
INNER_WALLS = {
    'a_south': (-.35, -2., -.55), 'a_north': (-.35, .55, 2.),
    'b_south': (.90, -2., -1.), 'b_north': (.90, .20, 2.),
}


class ArenaGrid:
    def __init__(self, filename):
        self.info = yaml.safe_load(filename.read_text())
        self.pixels = cv2.imread(str(filename.parent / self.info['image']), cv2.IMREAD_GRAYSCALE)
        assert self.pixels is not None, filename
        self.height, self.width = self.pixels.shape
        self.resolution = self.info['resolution']
        self.origin_x, self.origin_y, yaw = self.info['origin']
        assert abs(yaw) < .001 and abs(self.resolution - .03) < 1e-6
        self.unknown = 205

    def cell(self, world_x, world_y):
        x = floor((world_x + 2.4 - self.origin_x) / self.resolution)
        y = self.height - 1 - floor((world_y + 1.4 - self.origin_y) / self.resolution)
        return y, x

    def pixel(self, x, y):
        row, col = self.cell(x, y)
        if 0 <= row < self.height and 0 <= col < self.width:
            return self.pixels[row, col]
        return self.unknown

    def occupied_near(self, x, y, tolerance):
        for dx in np.arange(-tolerance, tolerance + 1e-6, self.resolution / 2):
            for dy in np.arange(-tolerance, tolerance + 1e-6, self.resolution / 2):
                if dx**2 + dy**2 <= tolerance**2 and self.pixel(x + dx, y + dy) < 50:
                    return True
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('map', type=Path, nargs='?', default=DEFAULT)
    parser.add_argument('--result', type=Path, default=RESULTS)
    args = parser.parse_args()
    grid = ArenaGrid(args.map)
    coverage = {}
    landmarks = dict(BOUNDARIES)
    for name, (x, low, high) in INNER_WALLS.items():
        landmarks[name] = [(x, float(y)) for y in np.arange(low + .12, high - .11, .05)]
    for name, positions in landmarks.items():
        fraction = sum(grid.occupied_near(x, y, .12) for x, y in positions) / len(positions)
        print(f'{name}: occupied return near {100 * fraction:.1f}% of known wall samples', flush=True)
        coverage[name] = fraction
    free_space = [
        (x, y) for x in np.arange(-2.89, 2.90, .05) for y in np.arange(-1.89, 1.90, .05)
        if all(abs(x - wall_x) > .16 or not low - .12 <= y <= high + .12
               for wall_x, low, high in INNER_WALLS.values())
    ]
    free_fraction = float(np.mean([grid.pixel(x, y) > 230 for x, y in free_space]))
    print(f'Free interior coverage {100 * free_fraction:.2f}% of {len(free_space)} samples')
    open_fractions = []
    for number, (x, center) in enumerate([(-.35, 0.), (.90, -.40)], start=1):
        fraction = float(np.mean([grid.pixel(a, b) > 230 for a in np.arange(x - .28, x + .29, .03)
                                  for b in np.arange(center - .20, center + .21, .03)]))
        open_fractions.append(fraction)
        print(f'Opening {number}: {100 * fraction:.1f}% free in center lane')
    cube_fractions = {}
    for color, y in [('red', 1.2), ('green', 0.), ('blue', -1.2)]:
        patches = [grid.pixel(a, b) > 230 for a in np.arange(-1.73, -1.46, .03)
                   for b in np.arange(y - .13, y + .14, .03)]
        cube_fractions[color] = float(np.mean(patches))
    print(f'Free fractions over all initial cube locations: {cube_fractions}')
    assert min(coverage.values()) >= .91, coverage
    assert free_fraction >= .97, free_fraction
    assert min(open_fractions) >= .97, open_fractions
    assert min(cube_fractions.values()) == 1., cube_fractions
    args.result.write_text(json.dumps({
        'width_cells': grid.width, 'height_cells': grid.height, 'meters_per_cell': grid.resolution,
        'map_origin': grid.info['origin'], 'wall_coverage': coverage, 'wall_tolerance_m': .12,
        'free_interior_fraction': free_fraction, 'free_interior_samples': len(free_space),
        'gap_free_fractions': open_fractions, 'cube_area_free_fractions': cube_fractions,
    }, indent=2) + '\n')


if __name__ == '__main__':
    main()
