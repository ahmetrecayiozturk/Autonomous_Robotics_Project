#!/usr/bin/env python3
"""Exercise sensors, real drive, and passive physical pushing."""

import argparse
import json
from math import acos, atan2, hypot, isfinite
from pathlib import Path
from statistics import median

import cv2
from cv_bridge import CvBridge
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import rclpy
from sensor_msgs.msg import CameraInfo, Image, JointState, LaserScan

from gazebo_probe import GazeboProbe
from ros_probe import RosProbe, angle_error, yaw

SCREENSHOTS = Path('artifacts/screenshots')
RESULTS = Path('artifacts/results')


class RobotTest(RosProbe):
    def __init__(self, prefix):
        self.prefix = prefix
        super().__init__('validate_pushing_robot')
        self.truth = GazeboProbe()
        self.output = self.create_publisher(Twist, '/cmd_vel', 10)
        self.odom_samples = []
        self.velocity_samples = []
        self.tilt_samples = []
        self.observe('/odom', Odometry, callback=self.track_odom)
        self.observe('/pushing/drive/cmd_vel', Twist, callback=self.velocity_samples.append)
        for topic, kind in [
            ('/scan', LaserScan), ('/camera/image_raw', Image), ('/camera/camera_info', CameraInfo),
            ('/joint_states', JointState),
        ]:
            self.observe(topic, kind)

    def track_odom(self, message):
        self.odom_samples.append(message)
        pose = self.truth.poses.get('pusher')
        if pose:
            q = pose.orientation
            self.tilt_samples.append(acos(max(-1., 1 - 2 * (q.x * q.x + q.y * q.y))))

    def check_initial(self):
        self.truth.scene()
        robot = self.truth.pose('pusher')
        self.wait(lambda: len(self.messages) == 6 and self.sim_time > 0, 'all bridge messages')
        assert hypot(robot.position.x + 2.4, robot.position.y + 1.4) < .012, robot
        assert abs(yaw(robot.orientation)) < .02, robot
        assert abs(robot.position.z) < .003, robot
        for color, y in (('red', 1.2), ('green', 0.), ('blue', -1.2)):
            p = self.truth.pose(f'cube_{color}').position
            assert hypot(p.x + 1.6, p.y - y) < .004, p
            assert abs(p.z - .09) < .003, p
        print(f'Official robot/cube start confirmed; robot z={robot.position.z:.5f} m', flush=True)
        return robot

    def command(self, x, z):
        twist = Twist()
        twist.linear.x, twist.angular.z = float(x), float(z)
        self.output.publish(twist)

    def drive(self, x, z, duration):
        stop = self.sim_time + duration
        sent_at = -1.

        def step():
            nonlocal sent_at
            now = self.sim_time
            if now >= stop:
                return True
            if now - sent_at >= .035:
                self.command(x, z)
                sent_at = now
            return False

        self.wait(step, f'{duration:.2f} sim seconds of drive', timeout=3 * duration + 12)

    def odom_pose(self):
        return self.messages['/odom'].pose.pose

    def align(self, heading):
        sent_at = -1.

        def step():
            nonlocal sent_at
            error = angle_error(heading, yaw(self.odom_pose().orientation))
            omega = abs(self.messages['/odom'].twist.twist.angular.z)
            if abs(error) < .025 and omega < .12:
                return True
            if self.sim_time - sent_at >= .04:
                self.command(0, max(-.7, min(.7, 2.4 * error)))
                sent_at = self.sim_time
            return False

        self.wait(step, 'contact approach heading', timeout=25)
        self.drive(0, 0, .25)

    def check_sensors(self):
        start = self.sim_time
        self.wait(lambda: self.sim_time - start >= 2.5, 'sensor sampling interval')
        checks = {'/odom': (45, 52), '/scan': (10, 13), '/camera/image_raw': (13, 16),
                  '/camera/camera_info': (13, 16), '/joint_states': (190, 510)}
        rates = {}
        for topic, (minimum, maximum) in checks.items():
            stamps = sorted({stamp for stamp in self.history[topic] if stamp > start})
            rate = 1 / median([b - a for a, b in zip(stamps, stamps[1:])])
            print(f'{topic}: {rate:.2f} Hz, {len(stamps)} distinct samples', flush=True)
            assert minimum <= rate <= maximum, (topic, rate)
            rates[topic] = rate
        scan = self.messages['/scan']
        assert scan.header.frame_id == 'lidar_link', scan.header.frame_id
        assert len(scan.ranges) == 720 and all(isfinite(distance) for distance in scan.ranges)
        center = round(-scan.angle_min / scan.angle_increment)
        assert abs(scan.ranges[center] - 1.975) < .065, scan.ranges[center]
        cube_bearing = round((atan2(.2, .775) - scan.angle_min) / scan.angle_increment)
        assert scan.ranges[cube_bearing] > 1.8, scan.ranges[cube_bearing]
        assert abs(self.transform('base_footprint', 'lidar_link').translation.z - .25) < 1e-8
        self.transform('odom', 'base_footprint')
        self.transform('base_footprint', 'base_link')
        self.transform('base_link', 'camera_optical_frame')
        wheels = self.messages['/joint_states'].name
        assert set(wheels) == {'left_wheel_joint', 'right_wheel_joint', 'caster_swivel_joint',
                               'caster_wheel_joint'}, wheels
        odom = self.messages['/odom']
        assert (odom.header.frame_id, odom.child_frame_id) == ('odom', 'base_footprint')
        camera = self.messages['/camera/image_raw']
        info = self.messages['/camera/camera_info']
        assert camera.header.frame_id == info.header.frame_id == 'camera_optical_frame', (
            camera.header.frame_id, info.header.frame_id)
        assert (camera.width, camera.height, info.width, info.height) == (640, 480, 640, 480)
        assert info.k[0] > 300 and info.k[4] > 300
        pixels = CvBridge().imgmsg_to_cv2(camera, desired_encoding='bgr8')
        hsv = cv2.cvtColor(pixels, cv2.COLOR_BGR2HSV)
        blue = cv2.inRange(hsv, (95, 120, 40), (140, 255, 255))
        contours, _ = cv2.findContours(blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        blue_area = max(map(cv2.contourArea, contours), default=0)
        assert blue_area > 400, blue_area
        assert cv2.imwrite(str(SCREENSHOTS / f'{self.prefix}-camera.png'), pixels)
        print(f'Forward LiDAR range {scan.ranges[center]:.3f} m; blue cube area {blue_area:.0f} px²')
        return rates, blue_area

    def check_motion(self, robot_start):
        self.drive(.30, 0, .75)
        self.drive(0, 0, .4)
        forward = self.truth.pose('pusher')
        dx = forward.position.x - robot_start.position.x
        odom_x = self.odom_pose().position.x
        print(f'Forward displacement {dx:.3f} m, odometry {odom_x:.3f} m', flush=True)
        assert .14 < dx < .31 and abs(dx - odom_x) < .05
        assert abs(forward.position.y - robot_start.position.y) < .035

        self.velocity_samples.clear()
        self.drive(0, 3.0, .58)
        turn_limit = max(abs(sample.angular.z) for sample in self.velocity_samples)
        self.drive(0, 0, .65)
        actual_turn = angle_error(yaw(self.truth.pose('pusher').orientation), yaw(forward.orientation))
        print(f'Turn displacement {actual_turn:.3f} rad, limited output {turn_limit:.3f} rad/s', flush=True)
        assert .45 < actual_turn < 1.15
        assert 1.49 <= turn_limit <= 1.5

        self.velocity_samples.clear()
        self.drive(-2.0, 0, .32)
        linear_limit = max(abs(sample.linear.x) for sample in self.velocity_samples)
        assert .79 <= linear_limit <= .8
        # Stop transmitting and verify the watchdog eventually publishes zero.
        self.velocity_samples.clear()
        start = self.sim_time
        self.wait(lambda: self.sim_time - start >= 1.0, 'velocity watchdog timeout')
        assert self.velocity_samples and self.velocity_samples[-1].linear.x == 0.0
        print(f'Linear command clipped to {linear_limit:.3f} m/s; watchdog returned to zero', flush=True)

        cube_before = self.truth.pose('cube_blue').position
        observed = self.odom_pose().position
        heading = atan2(.2 - observed.y, .8 - observed.x)
        self.align(heading)
        self.drive(.21, 0, 4.65)
        self.drive(0, 0, .5)
        cube_after = self.truth.pose('cube_blue').position
        pushed = hypot(cube_after.x - cube_before.x, cube_after.y - cube_before.y)
        max_tilt = max(self.tilt_samples)
        max_v = max(abs(sample.twist.twist.linear.x) for sample in self.odom_samples)
        max_w = max(abs(sample.twist.twist.angular.z) for sample in self.odom_samples)
        print(f'Blue cube moved {pushed:.3f} m; max tilt {max_tilt:.3f} rad; '
              f'peak odometry {max_v:.3f} m/s, {max_w:.3f} rad/s', flush=True)
        assert cube_after.x - cube_before.x > .12 and abs(cube_after.z - .09) < .02
        assert max_tilt < .14
        assert max_v <= .82 and max_w <= 1.55
        return {'forward_m': dx, 'turn_rad': actual_turn, 'linear_command_limit_m_s': linear_limit,
                'angular_command_limit_rad_s': turn_limit, 'cube_displacement_m': pushed,
                'maximum_tilt_rad': max_tilt, 'peak_odometry_linear_m_s': max_v,
                'peak_odometry_angular_rad_s': max_w}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--initial-only', action='store_true')
    parser.add_argument('--prefix', default='m02')
    args = parser.parse_args()
    rclpy.init()
    test = RobotTest(args.prefix)
    try:
        robot = test.check_initial()
        if not args.initial_only:
            rates, cube_area = test.check_sensors()
            results = test.check_motion(robot)
            results.update(sensor_hz=rates, blue_cube_pixels=cube_area)
            (RESULTS / f'{args.prefix}-robot.json').write_text(json.dumps(results, indent=2) + '\n')
    finally:
        test.command(0, 0)
        test.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
