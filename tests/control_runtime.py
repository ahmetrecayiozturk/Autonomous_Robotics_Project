#!/usr/bin/env python3
"""Exercise drive arbitration and limits in an isolated ROS graph without Gazebo."""

from collections import deque
import math
import os
import signal
import subprocess
import time

from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


def wait(node, check, timeout, description):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=.02)
        if check():
            return
    raise AssertionError(description)


def twist(x, w):
    value = Twist()
    value.linear.x, value.angular.z = x, w
    value.linear.y = .9
    return value


def main():
    rclpy.init()
    node = Node('command_ownership_test')
    measured = deque(maxlen=100)
    output = node.create_subscription(Twist, '/pushing/drive/cmd_vel', lambda msg: measured.append(msg), 10)
    mode = node.create_publisher(String, '/pushing/drive_owner', 10)
    nav = node.create_publisher(Twist, '/pushing/nav_cmd', 10)
    push = node.create_publisher(Twist, '/pushing/push_cmd', 10)

    def window(owner, nav_cmd, push_cmd, seconds):
        measured.clear()
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if owner:
                mode.publish(String(data=owner))
            if nav_cmd is not None:
                nav.publish(nav_cmd)
            if push_cmd is not None:
                push.publish(push_cmd)
            rclpy.spin_once(node, timeout_sec=.045)
            time.sleep(.015)
        assert measured

    children = [subprocess.Popen(['ros2', 'run', package, binary], start_new_session=True)
                for package, binary in (('pushing_mission', 'command_mux'),
                                        ('pushing_simulation', 'velocity_guard'))]
    try:
        wait(node, lambda: bool(mode.get_subscription_count() and measured), 12., 'Mux/guard graph missing')
        window('nav', twist(1.30, -2.8), twist(-.25, .7), .55)
        assert measured[-1].linear.x == .8 and measured[-1].angular.z == -1.5
        assert all(msg.linear.x >= 0 and msg.linear.y == 0 for msg in measured)
        print('Nav ownership ignored simultaneous push commands and clamped both axes.')
        window('push', twist(.6, .4), twist(-.25, .7), .53)
        assert measured[-1].linear.x == -.25 and measured[-1].angular.z == .7
        assert all(abs(msg.linear.x - .6) > .01 for msg in measured)
        print('Push ownership ignored simultaneous Nav2 commands.')
        window('push', twist(.6, .4), None, .55)
        assert measured[-1].linear.x == 0. and measured[-1].angular.z == 0.
        print('Stale push data stopped the outgoing drive while Nav2 data was arriving.')
        window('push', None, twist(math.nan, math.inf), .35)
        assert measured[-1].linear.x == 0. and measured[-1].angular.z == 0.
        window('nav', twist(.4, .0), None, .40)
        assert measured[-1].linear.x == .4
        window(None, twist(.4, .0), None, .62)
        assert measured[-1].linear.x == 0.
        print('Invalid command values and a lost ownership heartbeat produced zero drive.')
    finally:
        node.destroy_subscription(output)
        node.destroy_node()
        rclpy.shutdown()
        for process in children:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGINT)
                process.wait(timeout=5)


if __name__ == '__main__':
    main()
