"""Exercise the zero-command path for transient and persistent input loss."""

from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import numpy as np

SOURCE = Path(__file__).resolve().parents[1] / 'ros2_ws/src/pushing_mission/scripts/cube_mission'
mission = runpy.run_path(str(SOURCE))
safe_command = mission['CubeMission'].safe_command


def direct_motion(*, fresh=True):
    return SimpleNamespace(
        pose=Mock(return_value=(np.array([0., 0.]), 0.)),
        sensors_ready=Mock(return_value=fresh),
        command=Mock(),
        opponents=Mock(return_value=[]),
        wait=Mock(),
        get_logger=Mock(),
        now=10.,
        last_camera=9.9,
        last_lidar=9.9,
        last_odom=9.9,
    )


class DirectMotionWatchdogTest(unittest.TestCase):
    def test_fresh_data_keeps_normal_clearance_path(self):
        node = direct_motion()
        safe_command(node, .185, 0.)
        node.command.assert_called_once_with(.185, 0.)
        node.wait.assert_not_called()

    def test_transient_loss_stops_and_recomputes_on_next_iteration(self):
        node = direct_motion(fresh=False)

        def restore(predicate, timeout, _label):
            node.command.assert_called_once_with()
            self.assertEqual(timeout, 1.)
            self.assertFalse(predicate())
            node.sensors_ready.return_value = True
            self.assertTrue(predicate())

        node.wait.side_effect = restore
        safe_command(node, .185, .1)
        node.command.assert_called_once_with()
        safe_command(node, .185, -.1)
        self.assertEqual(node.command.call_count, 2)
        node.command.assert_called_with(.185, -.1)

    def test_persistent_loss_terminates_without_another_velocity_command(self):
        node = direct_motion(fresh=False)
        node.wait.side_effect = mission['ManeuverFailure']('wait timed out')
        with self.assertRaises(mission['DirectMotionUnavailable']):
            safe_command(node, .185, 0.)
        node.command.assert_called_once_with()

    def test_mission_deadline_still_takes_precedence(self):
        node = direct_motion(fresh=False)
        node.wait.side_effect = mission['MissionTimeout']('deadline')
        with self.assertRaises(mission['MissionTimeout']):
            safe_command(node, .185, 0.)
        node.command.assert_called_once_with()


if __name__ == '__main__':
    unittest.main()
