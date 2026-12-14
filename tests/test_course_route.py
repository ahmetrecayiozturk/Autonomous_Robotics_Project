"""Verify the competition turn clears green and the second inner wall."""

from itertools import product
import unittest

import numpy as np

from pushing_mission_core.arena import ROUTES, TARGETS, approach_staging, course_route, pre_push


class CourseRouteTest(unittest.TestCase):
    def test_individual_route_keeps_middle_cube_clear(self):
        for color in TARGETS:
            self.assertEqual(course_route(color, (-1.6, 0.), []), ROUTES[color])

    def test_boundary_recovery_selects_the_other_feasible_side(self):
        cube = np.array([-1.60, 1.20])
        target = np.array([-1.60, -.28])
        current = np.array([-.70, 1.50])
        approach, heading = pre_push(cube, target, [], current)
        first_stage, first_yaw = approach_staging(approach, heading, cube, [], current)
        second_stage, second_yaw = approach_staging(approach, heading, cube, [], current, first_yaw)
        self.assertGreater(first_stage[0], cube[0])
        self.assertLess(second_stage[0], cube[0])
        self.assertNotEqual(first_yaw, second_yaw)

    def test_eastern_maneuvers_allow_uncertainty_in_cube_positions(self):
        for color in ('red', 'blue'):
            initial = (-1.6, TARGETS[color][1])
            route = course_route(color, initial, ['green'])
            for start, target in zip(route[1:], route[2:]):
                east_x, y = start
                for dx, dy, gx, gy in product((-.045, 0., .045), (-.06, 0., .06),
                                              (2.30, 2.35, 2.40), (-.104, 0., .104)):
                    with self.subTest(color=color, start=start, dx=dx, dy=dy, gx=gx, gy=gy):
                        measured = np.array([east_x + dx, y + dy])
                        plan = pre_push(measured, np.array(target), [np.array([gx, gy])],
                                        measured - [.47, 0.])
                        self.assertIsNotNone(plan)


if __name__ == '__main__':
    unittest.main(verbosity=2)
