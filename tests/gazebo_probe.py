"""Independent Gazebo Transport observations shared by integration tests."""

import time

from gz.msgs10.empty_pb2 import Empty
from gz.msgs10.pose_v_pb2 import Pose_V
from gz.msgs10.scene_pb2 import Scene
from gz.msgs10.world_stats_pb2 import WorldStatistics
from gz.transport13 import Node

WORLD = '/world/competition'


def wait_until(predicate, description, timeout=25):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(.05)
    raise TimeoutError(f'No {description} within {timeout} wall seconds')


class GazeboProbe:
    def __init__(self):
        self.node = Node()
        self.poses = {}
        self.stats = []
        self.node.subscribe(Pose_V, f'{WORLD}/pose/info', self._poses)
        self.node.subscribe(WorldStatistics, f'{WORLD}/stats', self._stats)

    def _poses(self, message):
        self.poses = {pose.name: pose for pose in message.pose}

    def _stats(self, message):
        self.stats.append(message)

    def scene(self):
        def request():
            ok, response = self.node.request(f'{WORLD}/scene/info', Empty(), Empty, Scene, 500)
            return response if ok else None

        return wait_until(request, 'Gazebo scene')

    def pose(self, name):
        return wait_until(lambda: self.poses.get(name), f'Gazebo model pose for {name}')
