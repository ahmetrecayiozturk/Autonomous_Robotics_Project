#!/usr/bin/env python3
"""Inject declared test faults in an isolated development launch only."""

import argparse
import json
import os
from pathlib import Path
import signal
import time

from lifecycle_msgs.srv import ChangeState
from lifecycle_msgs.msg import Transition
from pushing_perception.msg import CubeObservation
import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String

from ros_probe import RosProbe


def own_vision_pid():
    pids = []
    for edge in Path('/proc').glob('[0-9]*/cmdline'):
        try:
            args = edge.read_bytes().split(b'\0')
        except (OSError, PermissionError):
            continue
        if any(b'/pushing_perception/lib/pushing_perception/cube_vision' in arg for arg in args[:2]):
            pids.append(int(edge.parent.name))
    if len(pids) != 1:
        raise RuntimeError(f'Expected one project vision process, found {pids}')
    return pids[0]


class FaultTest(RosProbe):
    def __init__(self, mode):
        super().__init__('isolated_fault_test')
        self.mode = mode
        self.states = []
        self.latest_observation = None
        self.observe('/pushing/mission_status', String,
                     QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL),
                     callback=lambda message: self.states.append(json.loads(message.data)))
        self.create_subscription(CubeObservation, '/pushing/cube_observation', self.save_observation, 10)

    def save_observation(self, obs):
        if obs.color == 'green':
            self.latest_observation = obs

    def phase(self):
        return self.states[-1]['phase'] if self.states else ''

    def run(self):
        if self.mode == 'stale-vision':
            self.wait(lambda: self.phase() == 'PUSH' and self.latest_observation is not None,
                      'first green push', timeout=90)
            position = self.latest_observation
            pid = own_vision_pid()
            publisher = self.create_publisher(CubeObservation, '/pushing/cube_observation', 10)
            os.kill(pid, signal.SIGSTOP)
            print(f'Paused the isolated vision process {pid}; republishing original stamped observation.', flush=True)
            try:
                expires = time.monotonic() + 100
                while time.monotonic() < expires and self.phase() not in ('SAFE_STOP', 'TIMEOUT', 'COMPLETE'):
                    publisher.publish(position)
                    rclpy.spin_once(self, timeout_sec=.04)
                    time.sleep(.08)
            finally:
                os.kill(pid, signal.SIGCONT)
        else:
            self.wait(lambda: self.phase() == 'NAVIGATE_TO_PRE_PUSH', 'first approach', timeout=80)
            change = self.create_client(ChangeState, '/controller_server/change_state')
            self.wait(change.service_is_ready, 'controller lifecycle state service')
            future = change.call_async(ChangeState.Request(transition=Transition(
                id=Transition.TRANSITION_DEACTIVATE)))
            self.wait(future.done, 'controller deactivation response')
            assert future.result().success, future.result()
            print('Deactivated only the isolated trial controller server.', flush=True)
            self.wait(lambda: self.phase() in ('SAFE_STOP', 'TIMEOUT', 'COMPLETE'),
                      'bounded terminal state', timeout=165)
        latest = self.states[-1]
        print(json.dumps(latest), flush=True)
        assert latest['phase'] in ('SAFE_STOP', 'TIMEOUT'), latest
        assert latest['recoveries'] <= 3, latest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['stale-vision', 'nav-failure'])
    args = parser.parse_args()
    rclpy.init()
    test = FaultTest(args.mode)
    try:
        test.run()
    finally:
        test.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
