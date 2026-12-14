"""Verify the expanded Xacro and its Gazebo joint and sensor configuration."""

from pathlib import Path
import subprocess
import unittest
from xml.etree import ElementTree as ET

XACRO = Path(__file__).resolve().parents[1] / 'ros2_ws/src/pushing_description/urdf/pusher.urdf.xacro'


class RobotModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.robot = ET.fromstring(subprocess.check_output(['xacro', str(XACRO)], text=True))

    def test_dimensions_and_pusher(self):
        self.assertEqual(self.robot.find('link[@name="base_link"]/collision/geometry/box').get('size'),
                         '0.40 0.30 0.20')
        centers = []
        for wheel in ('left_wheel', 'right_wheel'):
            self.assertEqual(float(self.robot.find(
                f'link[@name="{wheel}_link"]/collision/geometry/cylinder').get('radius')), .05)
            centers.append(float(self.robot.find(f'joint[@name="{wheel}_joint"]/origin').get('xyz').split()[1]))
        self.assertAlmostEqual(centers[0] - centers[1], .30)
        self.assertEqual(self.robot.find('joint[@name="pusher_joint"]').get('type'), 'fixed')
        self.assertIsNotNone(self.robot.find('link[@name="pusher_link"]/collision'))

    def test_drive_and_scan_plane(self):
        drive = self.robot.find('gazebo/plugin[@name="gz::sim::systems::DiffDrive"]')
        self.assertEqual(drive.findtext('left_joint'), 'left_wheel_joint')
        self.assertEqual(drive.findtext('right_joint'), 'right_wheel_joint')
        self.assertEqual(float(drive.findtext('max_linear_velocity')), .8)
        self.assertEqual(float(drive.findtext('max_angular_velocity')), 1.5)
        height = sum(float(self.robot.find(f'joint[@name="{name}"]/origin').get('xyz').split()[2])
                     for name in ('base_joint', 'lidar_joint'))
        self.assertAlmostEqual(height, .25)
        self.assertEqual(self.robot.find('joint[@name="caster_wheel_joint"]').get('type'), 'continuous')
        self.assertEqual(self.robot.find('gazebo/sensor[@name="camera"]/gz_frame_id').text,
                         'camera_optical_frame')


if __name__ == '__main__':
    unittest.main(verbosity=2)
