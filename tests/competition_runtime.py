#!/usr/bin/env python3
"""Independent Gazebo evaluator. This process publishes no ROS control data."""

import argparse
import csv
import json
from itertools import product
import math
from pathlib import Path
import time

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import numpy as np
import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from scipy.spatial.transform import Rotation
from std_msgs.msg import String

from gazebo_probe import GazeboProbe
from navigation_runtime import wall_clearance
from ros_probe import RosProbe, yaw

COLORS = {'green': 0., 'red': 1.2, 'blue': -1.2}
CORNERS = np.array(list(product((-.09, .09), repeat=3)))
TERMINAL = {'TIMEOUT', 'SAFE_STOP', 'COMPLETE'}


def fully_inside(position, quaternion, target):
    rotation = Rotation.from_quat([quaternion.x, quaternion.y, quaternion.z, quaternion.w])
    corners = rotation.apply(CORNERS)
    corners[:, 0] += position.x - target[0]
    corners[:, 1] += position.y - target[1]
    return bool(np.max(np.abs(corners[:, :2])) <= .3000001)


def center2(position):
    return np.array([position.x, position.y])


def unintended_displacement(color, active_color, center, anchor):
    if color == active_color:
        return None
    displacement = float(np.linalg.norm(center - anchor))
    return displacement if displacement > .016 else None


class CompetitionEvaluation(RosProbe):
    def __init__(self, output, expected):
        super().__init__('competition_evaluator')
        self.truth = GazeboProbe()
        self.output = output
        self.expected = set(expected)
        self.peak_v = 0.
        self.peak_w = 0.
        self.peak_guard_v = 0.
        self.peak_guard_w = 0.
        self.minimum_clearance = float('inf')
        self.observe('/pushing/drive/cmd_vel', Twist, callback=self.guard_sample)
        self.observe('/odom', Odometry, callback=self.odometry)
        self.observe('/pushing/mission_status', String,
                     QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL),
                     callback=self.status_update)
        self.latest = {}
        self.start = None
        self.end = None
        self.delivered = {}
        self.in_zone_since = {}
        self.contacts = []
        self.contact_anchors = {}
        self.peak_tilt = 0.
        self.active_change = None
        self.active_anchors = {}
        self.crossings = []
        self.previous_cube = {}
        self.events = (output / 'events.jsonl').open('w', buffering=1)
        self.observe('/pushing/mission_events', String, callback=self.record_event)

    def odometry(self, msg):
        if self.start is not None and self.end is None:
            self.peak_v = max(self.peak_v, abs(msg.twist.twist.linear.x))
            self.peak_w = max(self.peak_w, abs(msg.twist.twist.angular.z))

    def guard_sample(self, msg):
        if self.start is not None and self.end is None:
            self.peak_guard_v = max(self.peak_guard_v, abs(msg.linear.x))
            self.peak_guard_w = max(self.peak_guard_w, abs(msg.angular.z))

    def status_update(self, msg):
        try:
            self.latest = json.loads(msg.data)
        except json.JSONDecodeError:
            return
        if self.latest.get('start_sim_s') is not None and self.start is None:
            self.start = self.latest
        if self.latest['phase'] in TERMINAL and self.end is None:
            self.end = self.latest

    def record_event(self, msg):
        self.events.write(msg.data + '\n')
        if not self.latest or json.loads(msg.data)['phase'] in ('START', 'READY', *TERMINAL):
            self.status_update(msg)

    def check_start(self):
        self.truth.scene()
        robot = self.truth.pose('pusher')
        assert np.linalg.norm(center2(robot.position) - [-2.4, -1.4]) <= .005
        assert abs(yaw(robot.orientation)) < .005
        for color, y in COLORS.items():
            pose = self.truth.pose(f'cube_{color}')
            assert np.linalg.norm(center2(pose.position) - [-1.6, y]) <= .005
            assert abs(pose.position.z - .09) < .003 and abs(yaw(pose.orientation)) < .005
            self.contact_anchors[color] = center2(pose.position)
        print('Official spawn and all cube positions verified before start.', flush=True)

    def sample(self, writer):
        robot = self.truth.pose('pusher')
        q = robot.orientation
        tilt = math.acos(float(np.clip(1 - 2 * (q.x**2 + q.y**2), -1., 1.)))
        self.peak_tilt = max(self.peak_tilt, tilt)
        clearance = wall_clearance(robot.position.x, robot.position.y, yaw(robot.orientation))
        self.minimum_clearance = min(clearance, self.minimum_clearance)
        sim = self.sim_time - self.start['start_sim_s']
        wall = time.monotonic() - self.start['start_wall_monotonic_s']
        current_active = self.latest.get('color', '')
        poses = {color: self.truth.pose(f'cube_{color}') for color in COLORS}
        if self.active_change != current_active:
            self.active_anchors = {color: center2(pose.position) for color, pose in poses.items()}
            self.active_change = current_active
        for color, initial_y in COLORS.items():
            pose = poses[color]
            x, y = pose.position.x, pose.position.y
            before = self.previous_cube.get(color)
            if before is not None:
                for line, low, high in [(-.35, -.55, .55), (.90, -1., .2)]:
                    if before[0] < line <= x:
                        self.crossings.append({'color': color, 'wall_x_m': line, 'cube_y_m': float(y),
                                               'inside_opening': low < y < high, 'sim_time_s': sim})
            self.previous_cube[color] = (float(x), float(y))
            point = center2(pose.position)
            anchor = self.active_anchors[color] if color in self.expected else self.contact_anchors[color]
            displacement = unintended_displacement(color, current_active, point, anchor)
            if displacement is not None:
                if not any(c['color'] == color and c['active_color'] == current_active for c in self.contacts):
                    self.contacts.append({'color': color, 'active_color': current_active,
                                          'displacement_m': displacement, 'sim_time_s': sim})
            contained = fully_inside(pose.position, pose.orientation, (2.35, initial_y))
            separated = np.linalg.norm(point - center2(robot.position)) >= .445
            if contained and separated:
                start = self.in_zone_since.setdefault(color, (sim, wall))
                if sim - start[0] >= .75 and color not in self.delivered:
                    self.delivered[color] = {'sim_time_s': start[0], 'wall_time_s': start[1]}
                    print(f'Independent delivery {color}: {start[0]:.2f} sim s', flush=True)
            else:
                self.in_zone_since.pop(color, None)
                self.delivered.pop(color, None)
        row = [round(sim, 4), round(wall, 4), self.latest.get('phase'), current_active,
               robot.position.x, robot.position.y, yaw(robot.orientation), tilt, clearance]
        for color, pose in poses.items():
            row.extend((pose.position.x, pose.position.y, pose.position.z, yaw(pose.orientation)))
        writer.writerow(row)

    def run(self):
        self.wait(lambda: self.latest.get('phase') in {'READY', *TERMINAL},
                  'mission readiness or startup failure', timeout=85)
        if self.latest.get('phase') != 'READY':
            error = {'status': 'FAIL', 'terminal': self.latest['phase'],
                     'failure': self.latest.get('cause'), 'official_run_started': False}
            (self.output / 'summary.json').write_text(json.dumps(error, indent=2) + '\n')
            print(json.dumps(error), flush=True)
            return False
        self.check_start()
        (self.output / 'ready').touch()
        self.wait(lambda: self.start is not None, 'mission start event', timeout=30)
        with (self.output / 'trajectory.csv').open('w', newline='', buffering=1) as stream:
            writer = csv.writer(stream, lineterminator='\n')
            header = ['sim_time_s', 'wall_time_s', 'phase', 'active_color', 'robot_x_m', 'robot_y_m',
                      'robot_yaw_rad', 'robot_tilt_rad', 'wall_clearance_m']
            for color in COLORS:
                header.extend(f'{color}_{name}' for name in ('x_m', 'y_m', 'z_m', 'yaw_rad'))
            writer.writerow(header)
            next_sample = self.sim_time
            expires = time.monotonic() + 495
            while time.monotonic() < expires:
                rclpy.spin_once(self, timeout_sec=.02)
                if self.sim_time >= next_sample:
                    self.sample(writer)
                    next_sample = self.sim_time + .10
                if self.end and self.sim_time - self.end['sim_time_s'] >= 1.40:
                    break
        finals = {}
        for color, y in COLORS.items():
            pose = self.truth.pose(f'cube_{color}')
            orientation = pose.orientation
            finals[color] = {'center_m': [pose.position.x, pose.position.y, pose.position.z],
                             'orientation_xyzw': [orientation.x, orientation.y, orientation.z, orientation.w],
                             'fully_inside': fully_inside(pose.position, orientation, (2.35, y))}
        terminal = self.end or {'phase': 'NO_TERMINAL_EVENT', 'sim_time_s': self.sim_time, 'recoveries': None}
        duration = terminal['sim_time_s'] - self.start['start_sim_s']
        end_wall = terminal.get('wall_monotonic_s', time.monotonic())
        wall_duration = end_wall - self.start['start_wall_monotonic_s']
        velocity_ok = (self.peak_v <= .801 and self.peak_w <= 1.501
                       and self.peak_guard_v <= .800001 and self.peak_guard_w <= 1.500001)
        passed = (terminal['phase'] == 'COMPLETE' and set(self.delivered) == self.expected
                  and not self.contacts and velocity_ok and self.peak_tilt < .14 and self.minimum_clearance > .004
                  and duration <= 480 and wall_duration <= 480)
        result = {
            'status': 'PASS' if passed else 'FAIL', 'terminal': terminal['phase'],
            'failure': terminal.get('cause'), 'expected': sorted(self.expected), 'delivered': self.delivered,
            'final_poses': finals, 'recoveries': terminal['recoveries'],
            'last_delivery_sim_s': max((value['sim_time_s'] for value in self.delivered.values()), default=None),
            'last_delivery_wall_s': max((value['wall_time_s'] for value in self.delivered.values()), default=None),
            'mission_duration_sim_s': duration, 'mission_duration_wall_s': wall_duration,
            'peak_linear_m_s': self.peak_v, 'peak_angular_rad_s': self.peak_w,
            'velocity_compliance': velocity_ok, 'max_tilt_rad': self.peak_tilt,
            'peak_guard_linear_m_s': self.peak_guard_v, 'peak_guard_angular_rad_s': self.peak_guard_w,
            'minimum_robot_wall_clearance_m': self.minimum_clearance,
            'unintentional_contacts': self.contacts, 'cube_wall_crossings': self.crossings,
        }
        (self.output / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result, indent=2), flush=True)
        return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--expect', default='green,red,blue')
    args = parser.parse_args()
    rclpy.init()
    node = CompetitionEvaluation(args.output, args.expect.split(','))
    try:
        return 0 if node.run() else 1
    finally:
        node.events.close()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    raise SystemExit(main())
