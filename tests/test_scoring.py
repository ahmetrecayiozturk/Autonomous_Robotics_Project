"""Boundary and orientation cases for independent delivery scoring."""

import csv
import math
from pathlib import Path
import unittest
from types import SimpleNamespace

import numpy as np

from competition_runtime import fully_inside, unintended_displacement


def point(x, y):
    return SimpleNamespace(x=x, y=y, z=.09)


def rotation(yaw):
    return SimpleNamespace(x=0., y=0., z=math.sin(yaw / 2), w=math.cos(yaw / 2))


class ScoringTest(unittest.TestCase):
    def test_orientation_changes_edge_outcome(self):
        target = (2.35, 0.)
        cube = point(2.54, 0.)
        self.assertTrue(fully_inside(cube, rotation(0), target))
        self.assertFalse(fully_inside(cube, rotation(math.pi / 4), target))

    def test_matching_target_and_entire_cube(self):
        self.assertTrue(fully_inside(point(2.35, 0.), rotation(math.pi / 4), (2.35, 0.)))
        self.assertFalse(fully_inside(point(2.35, 0.), rotation(0), (2.35, -1.2)))
        self.assertFalse(fully_inside(point(2.35, .22), rotation(0), (2.35, 0.)))

    def test_replay_measured_movement_as_non_target(self):
        evidence = Path(__file__).resolve().parents[1] / 'artifacts/results/m06-blue-eighth/trajectory.csv'
        with evidence.open(newline='') as stream:
            centers = [np.array([float(row['blue_x_m']), float(row['blue_y_m'])])
                       for row in csv.DictReader(stream)]
        start = centers[0]
        end = next(center for center in centers if np.linalg.norm(center - start) > .05)
        movement = np.linalg.norm(end - start)
        self.assertAlmostEqual(unintended_displacement('blue', 'red', end, start), movement)
        self.assertIsNone(unintended_displacement('blue', 'blue', end, start))
        self.assertIsNone(unintended_displacement('blue', 'red', start + [.010, 0.], start))


if __name__ == '__main__':
    unittest.main(verbosity=2)
