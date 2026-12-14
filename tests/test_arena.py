"""Verify the assignment's world dimensions and physical objects."""

from math import isclose
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

WORLD = Path(__file__).resolve().parents[1] / 'ros2_ws/src/pushing_simulation/worlds/competition.sdf'


def numbers(node, element):
    return tuple(map(float, node.findtext(element).split()))


class ArenaTest(unittest.TestCase):
    def setUp(self):
        self.models = {model.get('name'): model for model in ET.parse(WORLD).findall('world/model')}

    def test_boundary_faces_and_ground_height(self):
        walls = {
            'west': ((-3.05, 0, .25), (.1, 4.2, .5)),
            'east': ((3.05, 0, .25), (.1, 4.2, .5)),
            'south': ((0, -2.05, .25), (6, .1, .5)),
            'north': ((0, 2.05, .25), (6, .1, .5)),
        }
        for name, (center, size) in walls.items():
            self.check_box(f'wall_{name}', center, size)
        self.check_box('floor', (0, 0, -.05), (6.2, 4.2, .1))

    def check_box(self, name, center, size):
        model = self.models[name]
        self.assertEqual(numbers(model, 'pose'), (*center, 0, 0, 0))
        for component in ('collision', 'visual'):
            self.assertEqual(numbers(model, f'link/{component}/geometry/box/size'), size)

    def test_inner_wall_endpoints(self):
        for name, x, low, high in [
            ('a_south', -.35, -2, -.55), ('a_north', -.35, .55, 2),
            ('b_south', .90, -2, -1), ('b_north', .90, .20, 2),
        ]:
            wall = self.models[f'wall_{name}']
            wall_x, center_y, height, *_ = numbers(wall, 'pose')
            width, length, thickness = numbers(wall, 'link/collision/geometry/box/size')
            self.assertEqual((wall_x, height, width, thickness), (x, .25, .10, .50))
            self.assertAlmostEqual(center_y - length / 2, low)
            self.assertAlmostEqual(center_y + length / 2, high)
            self.assertEqual(wall.findtext('static'), 'true')

    def test_cubes_targets_and_start(self):
        for channel, (color, y) in enumerate([('red', 1.2), ('green', 0), ('blue', -1.2)]):
            cube = self.models[f'cube_{color}']
            target = self.models[f'target_{color}']
            self.check_box(f'cube_{color}', (-1.6, y, .09), (.18, .18, .18))
            self.assertEqual(cube.findtext('static'), 'false')
            mass = float(cube.findtext('link/inertial/mass'))
            self.assertGreater(mass, 0)
            for axis in ('ixx', 'iyy', 'izz'):
                self.assertTrue(isclose(float(cube.findtext(f'link/inertial/inertia/{axis}')),
                                        mass * .18**2 / 6))
            self.assertGreater(float(cube.findtext('link/collision/surface/friction/ode/mu')), 0)
            self.assertEqual(numbers(target, 'pose')[:2], (2.35, y))
            self.assertEqual(numbers(target, 'link/visual/geometry/box/size')[:2], (.6, .6))
            self.assertIsNone(target.find('link/collision'))
            for model in (cube, target):
                rgb = numbers(model, 'link/visual/material/diffuse')[:3]
                self.assertEqual(rgb.index(max(rgb)), channel)
        self.assertEqual(numbers(self.models['start_mark'], 'pose')[:2], (-2.4, -1.4))


if __name__ == '__main__':
    unittest.main(verbosity=2)
