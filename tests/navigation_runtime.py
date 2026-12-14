#!/usr/bin/env python3
"""Exercise official-start Nav2 round-trip navigation and record physical clearance."""

import argparse
import csv
import json
import math
import time
from pathlib import Path

from action_msgs.msg import GoalStatus
import cv2
from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
from lifecycle_msgs.srv import GetState
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import Odometry, Path as RosPath
import numpy as np
import rclpy
from rclpy.action import ActionClient
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.time import Time

from gazebo_probe import GazeboProbe
from ros_probe import RosProbe, angle_error, seconds, yaw

# This independent test uses world coordinates and obtains truth from Gazebo.
# Only NavigateToPose requests are sent to the application.
START_X, START_Y = -2.4, -1.4
ROUTE = (
    ('west staging', -2.35, -.39, 0.),
    ('across both openings', 2.32, -.34, 0.),
    ('red target area', 2.35, 1.18, math.pi / 2),
    ('back across both openings', -1.13, -.43, math.pi),
    ('west staging return', -2.35, -.39, -math.pi / 2),
    ('official start', START_X, START_Y, 0.),
)
FOOTPRINT = np.float32([(-.20, -.166), (.20, -.166), (.27, -.12),
                       (.27, .12), (.20, .166), (-.20, .166)])
WALLS = tuple(np.float32([(x - .05, low), (x + .05, low), (x + .05, high), (x - .05, high)])
              for x, low, high in [(-.35, -2., -.55), (-.35, .55, 2.),
                                   (.90, -2., -1.), (.90, .20, 2.)])
RESULTS = Path('artifacts/results')


def wall_clearance(x, y, heading):
    c, s = math.cos(heading), math.sin(heading)
    polygon = (FOOTPRINT @ np.float32([[c, s], [-s, c]]) + np.float32([x, y])).astype(np.float32)
    boundary = min(3 - max(abs(polygon[:, 0])), 2 - max(abs(polygon[:, 1])))
    clearance = float(boundary)
    for wall in WALLS:
        area, _ = cv2.intersectConvexConvex(polygon, wall)
        if area > 0:
            return -math.sqrt(area)
        for first, second in ((polygon, wall), (wall, polygon)):
            distance = min(abs(cv2.pointPolygonTest(first, (float(a), float(b)), True)) for a, b in second)
            clearance = min(clearance, distance)
    return clearance


class NavigationTest(RosProbe):
    def __init__(self, writers):
        super().__init__('validate_competition_navigation')
        self.truth = GazeboProbe()
        self.goal_client = ActionClient(self, NavigateToPose, '/navigate_to_pose')
        self.ready = self.create_client(GetState, '/bt_navigator/get_state')
        self.trajectory_writer, self.plan_writer, self.feedback_writer = writers
        self.trajectory = []
        self.axes = []
        self.results = []
        self.index = 0
        self.plan_count = 0
        self.last_sample = -1.
        self.recoveries = 0
        self.observe('/amcl_pose', PoseWithCovarianceStamped,
                     QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.observe('/odom', Odometry, callback=self.track_pose)
        self.observe('/plan', RosPath, callback=self.track_plan)
        self.observe('/cmd_vel', Twist, callback=self.track_command)

    def track_pose(self, message):
        if self.index == 0:
            return
        stamp = seconds(message.header.stamp)
        if stamp - self.last_sample < .075:
            return
        world_pose = self.truth.poses.get('pusher')
        if not world_pose or not self.tf.can_transform('map', 'base_footprint', Time()):
            return
        self.last_sample = stamp
        estimate = self.tf.lookup_transform('map', 'base_footprint', Time()).transform
        x, y = world_pose.position.x, world_pose.position.y
        heading = yaw(world_pose.orientation)
        estimate_x, estimate_y = estimate.translation.x + START_X, estimate.translation.y + START_Y
        q = world_pose.orientation
        tilt = math.acos(max(-1., 1 - 2 * (q.x**2 + q.y**2)))
        clearance = wall_clearance(x, y, heading)
        error = math.hypot(x - estimate_x, y - estimate_y)
        linear, angular = message.twist.twist.linear.x, message.twist.twist.angular.z
        self.trajectory.append((stamp, x, y, clearance, error, tilt, linear, angular))
        self.trajectory_writer.writerow([f'{stamp:.3f}', self.index, *(
            f'{value:.5f}' for value in (x, y, heading, estimate_x, estimate_y,
                                         yaw(estimate.rotation), clearance, error, tilt, linear, angular))])

    def track_plan(self, message):
        if self.index == 0 or not message.poses:
            return
        assert message.header.frame_id == 'map', message.header.frame_id
        self.plan_count += 1
        stamp = seconds(message.header.stamp)
        for i, pose in enumerate(message.poses):
            x, y = pose.pose.position.x, pose.pose.position.y
            self.plan_writer.writerow((f'{stamp:.3f}', self.index, self.plan_count, i,
                                       f'{x:.4f}', f'{y:.4f}', f'{x + START_X:.4f}', f'{y + START_Y:.4f}'))

    def track_command(self, message):
        self.axes.append((abs(message.linear.x), abs(message.angular.z)))

    def initialize(self):
        self.wait(self.ready.service_is_ready, 'BT Navigator lifecycle service')
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            query = self.ready.call_async(GetState.Request())
            self.wait(query.done, 'BT Navigator lifecycle state', timeout=4)
            if query.result().current_state.label == 'active':
                break
            rclpy.spin_once(self, timeout_sec=.15)
            time.sleep(.10)
        else:
            raise TimeoutError('BT Navigator did not become active')
        self.wait(self.goal_client.server_is_ready, 'NavigateToPose action server')
        self.wait(lambda: '/amcl_pose' in self.messages and '/odom' in self.messages and self.sim_time > 0,
                  'AMCL pose and odometry')
        self.transform('map', 'odom')
        estimate = self.transform('map', 'base_footprint')
        self.transform('odom', 'base_footprint')
        self.transform('base_footprint', 'base_link')
        active_sources = {info.node_name for info in self.get_publishers_info_by_topic('/cmd_vel')}
        assert 'controller_server' in active_sources
        assert active_sources <= {'controller_server', 'behavior_server'}, active_sources
        pose = self.truth.pose('pusher')
        assert math.hypot(pose.position.x - START_X, pose.position.y - START_Y) < .01
        initial_error = math.hypot(estimate.translation.x + START_X - pose.position.x,
                                   estimate.translation.y + START_Y - pose.position.y)
        assert initial_error < .08, initial_error
        assert abs(yaw(estimate.rotation)) < .12
        print(f'AMCL initialized at the official start. Position error {initial_error:.3f} m. '
              f'/cmd_vel publishers: {", ".join(sorted(active_sources))}', flush=True)
        return initial_error

    def track_feedback(self, message):
        feedback = message.feedback
        self.recoveries = max(self.recoveries, feedback.number_of_recoveries)
        self.feedback_writer.writerow((f'{self.sim_time:.3f}', self.index,
                                       f'{feedback.distance_remaining:.4f}', feedback.number_of_recoveries))

    def navigate(self, index, target):
        name, x, y, heading = target
        self.index = index
        self.recoveries = 0
        initial_plans = self.plan_count
        action = NavigateToPose.Goal()
        action.pose.header.frame_id = 'map'
        action.pose.header.stamp = self.get_clock().now().to_msg()
        action.pose.pose.position.x = x - START_X
        action.pose.pose.position.y = y - START_Y
        action.pose.pose.orientation.z = math.sin(heading / 2)
        action.pose.pose.orientation.w = math.cos(heading / 2)
        start = self.sim_time
        sent = self.goal_client.send_goal_async(action, feedback_callback=self.track_feedback)
        self.wait(sent.done, f'goal response for {name}')
        handle = sent.result()
        assert handle.accepted, f'Goal rejected: {name}'
        print(f'Goal {index:02d} accepted: {name} at ({x:.2f}, {y:.2f}, {heading:.2f})', flush=True)
        result = handle.get_result_async()
        try:
            self.wait(result.done, f'action result for {name}', timeout=55)
        except TimeoutError:
            cancelled = handle.cancel_goal_async()
            self.wait(cancelled.done, f'goal cancellation for {name}', timeout=5)
            raise
        outcome = result.result()
        pose = self.truth.pose('pusher')
        actual_x, actual_y = pose.position.x, pose.position.y
        distance = math.hypot(x - actual_x, y - actual_y)
        angular_error = abs(angle_error(heading, yaw(pose.orientation)))
        print(f'Goal {index:02d}: status {outcome.status}, code {outcome.result.error_code}, '
              f'{self.sim_time - start:.2f} sim s, truth error {distance:.3f} m / {angular_error:.3f} rad, '
              f'recoveries {self.recoveries}', flush=True)
        assert outcome.status == GoalStatus.STATUS_SUCCEEDED, (name, outcome.result)
        assert outcome.result.error_code == NavigateToPose.Result.NONE, outcome.result
        assert distance < .18 and angular_error < .21, (name, distance, angular_error)
        assert self.plan_count > initial_plans, name
        self.results.append({
            'goal': name, 'target_world': [x, y, heading], 'final_world': [actual_x, actual_y, yaw(pose.orientation)],
            'sim_time_s': self.sim_time - start, 'status': 'SUCCEEDED', 'position_error_m': distance,
            'yaw_error_rad': angular_error, 'recoveries': self.recoveries,
        })

    def verify_route(self, initial_error):
        measurements = np.asarray(self.trajectory)
        assert len(measurements) > 100
        clearance = float(measurements[:, 3].min())
        error = float(measurements[:, 4].max())
        tilt = float(measurements[:, 5].max())
        speed = float(abs(measurements[:, 6]).max())
        turn = float(abs(measurements[:, 7]).max())
        print(f'Minimum physical wall clearance {clearance:.3f} m. Maximum TF position error {error:.3f} m. '
              f'Maximum chassis tilt {tilt:.3f} rad.', flush=True)
        assert clearance > .015, clearance
        assert error < .15 and tilt < .14, (error, tilt)
        command_limits = np.asarray(self.axes).max(axis=0)
        assert speed <= .82 and turn <= 1.55 and command_limits[0] <= .8 and command_limits[1] <= 1.5
        crossing_report = {}
        for line, lower, upper in [(-.35, -.55, .55), (.9, -1., .2)]:
            crossings = []
            for first, second in zip(self.trajectory, self.trajectory[1:]):
                _, ax, ay, *_ = first
                _, bx, by, *_ = second
                if ax < line <= bx or bx < line <= ax:
                    y_at_wall = ay + (by - ay) * (line - ax) / (bx - ax)
                    assert lower < y_at_wall < upper, (line, y_at_wall)
                    crossings.append({'direction': '+X' if bx > ax else '-X', 'world_y_m': y_at_wall})
            assert [crossing['direction'] for crossing in crossings] == ['+X', '-X'], (line, crossings)
            print(f'Opening x={line:.2f}: crossed outbound at y={crossings[0]["world_y_m"]:.3f} m, '
                  f'return at y={crossings[1]["world_y_m"]:.3f} m')
            crossing_report[str(line)] = crossings
        cubes = {}
        for color, y in [('red', 1.2), ('green', 0.), ('blue', -1.2)]:
            p = self.truth.pose(f'cube_{color}').position
            displacement = math.hypot(p.x + 1.6, p.y - y)
            assert displacement < .01, (color, displacement)
            cubes[color] = displacement
        print(f'Published {self.plan_count} paths, recorded {len(self.trajectory)} physical samples, '
              f'peak speed {speed:.3f} m/s and yaw rate {turn:.3f} rad/s.', flush=True)
        return {
            'initial_amcl_error_m': initial_error, 'maximum_tf_error_m': error,
            'minimum_wall_clearance_m': clearance, 'maximum_tilt_rad': tilt,
            'peak_odom_linear_m_s': speed, 'peak_odom_angular_rad_s': turn,
            'peak_cmd_vel_linear_m_s': float(command_limits[0]),
            'peak_cmd_vel_angular_rad_s': float(command_limits[1]),
            'goals': self.results, 'passage_crossings': crossing_report, 'cube_displacements_m': cubes,
            'paths': self.plan_count, 'trajectory_samples': len(self.trajectory),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', default='m04')
    args = parser.parse_args()
    rclpy.init()
    with (RESULTS / f'{args.prefix}-trajectory.csv').open('w', newline='', buffering=1) as trajectory, \
         (RESULTS / f'{args.prefix}-plans.csv').open('w', newline='', buffering=1) as plans, \
         (RESULTS / f'{args.prefix}-feedback.csv').open('w', newline='', buffering=1) as feedback:
        writers = [csv.writer(stream, lineterminator='\n') for stream in (trajectory, plans, feedback)]
        writers[0].writerow(('sim_time_s', 'goal', 'world_x_m', 'world_y_m', 'world_yaw_rad',
                             'estimated_world_x_m', 'estimated_world_y_m', 'estimated_yaw_rad',
                             'wall_clearance_m', 'localization_error_m', 'tilt_rad',
                             'odom_v_m_s', 'odom_w_rad_s'))
        writers[1].writerow(('sim_time_s', 'goal', 'plan', 'point', 'map_x_m', 'map_y_m',
                             'world_x_m', 'world_y_m'))
        writers[2].writerow(('sim_time_s', 'goal', 'distance_remaining_m', 'recoveries'))
        test = NavigationTest(writers)
        try:
            initial_error = test.initialize()
            for index, goal in enumerate(ROUTE, start=1):
                test.navigate(index, goal)
            summary = test.verify_route(initial_error)
            (RESULTS / f'{args.prefix}-navigation.json').write_text(json.dumps(summary, indent=2) + '\n')
        finally:
            test.destroy_node()
            rclpy.shutdown()


if __name__ == '__main__':
    main()
