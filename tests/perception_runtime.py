#!/usr/bin/env python3
"""Compare real camera-only cube observations with independent Gazebo poses."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median

from action_msgs.msg import GoalStatus
import cv2
from cv_bridge import CvBridge
from nav2_msgs.action import NavigateToPose
import numpy as np
import rclpy
from rclpy.action import ActionClient
from sensor_msgs.msg import Image

from gazebo_probe import GazeboProbe
from pushing_perception.msg import CubeObservation
from ros_probe import RosProbe, seconds, yaw

VIEWS = (
    ('official_start', None, {'blue'}),
    ('between_blue_and_green', (-2.70, -.58, .045), {'blue', 'green'}),
    ('blue_mid_range', (-2.46, .18, -1.01), {'blue'}),
    ('green_front', (-2.50, .06, .06), {'green'}),
    ('red_oblique', (-2.57, .85, .18), {'red'}),
    ('red_front', (-2.38, 1.20, 0.), {'red'}),
    ('red_near', (-2.09, 1.20, 0.), {'red'}),
    ('retreat_north', (-2.50, 1.17, -math.pi / 2), set()),
    ('west_staging', (-2.42, -.39, 0.), {'green'}),
    ('green_floor_mark', (1.56, -.22, .17), set()),
    ('red_floor_mark', (1.60, 1.20, 0.), set()),
    ('blue_floor_mark', (1.64, -1.20, 0.), set()),
)
RESULTS = Path('artifacts/results')
IMAGES = Path('artifacts/screenshots')


class PerceptionTest(RosProbe):
    def __init__(self, prefix):
        self.prefix = prefix
        super().__init__('validate_cube_vision')
        self.gz = GazeboProbe()
        self.actions = ActionClient(self, NavigateToPose, '/navigate_to_pose')
        self.bridge = CvBridge()
        self.rows = []
        self.view = ''
        self.stamp = float('inf')
        self.observe('/pushing/cube_observation', CubeObservation, callback=self.record)
        self.observe('/pushing/camera/debug', Image)

    def record(self, obs):
        now = seconds(obs.header.stamp)
        if now < self.stamp:
            return
        cube = self.gz.pose(f'cube_{obs.color}')
        robot = self.gz.pose('pusher')
        x, y = cube.position.x, cube.position.y
        px, py = obs.position.x - 2.4, obs.position.y - 1.4
        dx, dy = x - robot.position.x, y - robot.position.y
        heading = yaw(robot.orientation)
        bx = math.cos(heading) * dx + math.sin(heading) * dy
        by = -math.sin(heading) * dx + math.cos(heading) * dy
        self.rows.append({'view': self.view, 'color': obs.color, 'time_s': now,
                          'truth_x_m': x, 'truth_y_m': y, 'estimate_x_m': px, 'estimate_y_m': py,
                          'range_m': math.hypot(dx, dy), 'bearing_rad': math.atan2(by, bx),
                          'position_error_m': math.hypot(px - x, py - y),
                          'base_error_m': math.hypot(obs.base_position.x - bx, obs.base_position.y - by),
                          'confidence': obs.confidence})

    def go(self, target):
        goal = NavigateToPose.Goal()
        x, y, heading = target
        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.get_clock().now().to_msg()
        goal.pose.pose.position.x, goal.pose.pose.position.y = x + 2.4, y + 1.4
        goal.pose.pose.orientation.z, goal.pose.pose.orientation.w = math.sin(heading / 2), math.cos(heading / 2)
        sending = self.actions.send_goal_async(goal)
        self.wait(sending.done, 'acceptance')
        handle = sending.result()
        assert handle.accepted, target
        result = handle.get_result_async()
        self.wait(result.done, f'view goal {target}', timeout=40)
        assert result.result().status == GoalStatus.STATUS_SUCCEEDED, (target, result.result())

    def sample(self):
        self.wait(self.actions.server_is_ready, 'navigation action', timeout=42)
        self.transform('map', 'base_footprint')
        self.wait(lambda: '/pushing/camera/debug' in self.messages, 'camera debug stream', timeout=20)
        self.wait(self.initial_blue_ready, 'fresh blue observation at the official start', timeout=12)
        errors = []
        for view, target, expected in VIEWS:
            if target:
                self.go(target)
            self.view = view
            self.stamp = self.sim_time + .32
            self.wait(lambda: self.sim_time >= self.stamp + 1.35, f'sample interval at {view}')
            self.stamp = float('inf')
            rows = [row for row in self.rows if row['view'] == view]
            observed = {row['color'] for row in rows}
            print(f'{view}: expected {sorted(expected)}, observed {sorted(observed)}, samples {len(rows)}',
                  flush=True)
            missing = expected - observed
            if missing:
                errors.append((view, sorted(missing)))
            if view.endswith('floor_mark') and observed:
                errors.append((view, f'false positives: {sorted(observed)}'))
            if view == 'retreat_north' and 'blue' in observed:
                errors.append((view, 'accepted blue outside the operating range'))
            if view != 'retreat_north':
                frame = self.messages['/pushing/camera/debug']
                image = self.bridge.imgmsg_to_cv2(frame, 'bgr8')
                assert cv2.imwrite(str(IMAGES / f'{self.prefix}-{view}.png'), image)
        if self.rows:
            with (RESULTS / f'{self.prefix}-observations.csv').open('w', newline='') as output:
                writer = csv.DictWriter(output, fieldnames=list(self.rows[0]), lineterminator='\n')
                writer.writeheader()
                writer.writerows(self.rows)
        totals = {}
        for color in ('red', 'green', 'blue'):
            group = [row for row in self.rows if row['color'] == color]
            if not group:
                errors.append((color, 'no observations'))
                continue
            distances = [row['position_error_m'] for row in group]
            totals[color] = {'count': len(group), 'median_map_error_m': median(distances),
                             'p95_map_error_m': float(np.percentile(distances, 95)),
                             'max_map_error_m': max(distances),
                             'median_base_error_m': median(row['base_error_m'] for row in group),
                             'range_m': [min(row['range_m'] for row in group), max(row['range_m'] for row in group)]}
            print(f'{color}: {totals[color]}')
            if totals[color]['p95_map_error_m'] >= .10:
                errors.append((color, 'p95 error exceeds 0.10 m'))
        (RESULTS / f'{self.prefix}-perception.json').write_text(json.dumps(totals, indent=2) + '\n')
        for color, y in (('red', 1.2), ('green', 0.), ('blue', -1.2)):
            cube = self.gz.pose(f'cube_{color}').position
            assert math.hypot(cube.x + 1.6, cube.y - y) < .01, f'{color} cube moved'
        assert not errors, errors

    def initial_blue_ready(self):
        observation = self.messages.get('/pushing/cube_observation')
        return (observation is not None and observation.color == 'blue'
                and 0 <= self.sim_time - seconds(observation.header.stamp) < .80)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', default='m05')
    args = parser.parse_args()
    rclpy.init()
    node = PerceptionTest(args.prefix)
    try:
        node.sample()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
