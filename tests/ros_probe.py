"""ROS integration-test helpers for bounded waits and pose measurements."""

from math import atan2, cos, sin
import time

import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener


def seconds(stamp):
    return stamp.sec + stamp.nanosec / 1e9


def yaw(quaternion):
    q = quaternion
    return atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def angle_error(target, current):
    difference = target - current
    return atan2(sin(difference), cos(difference))


class RosProbe(Node):
    def __init__(self, name):
        super().__init__(name, parameter_overrides=[Parameter('use_sim_time', value=True)])
        self.tf = Buffer()
        self.listener = TransformListener(self.tf, self)
        self.messages = {}
        self.history = {}

    def observe(self, topic, kind, qos=qos_profile_sensor_data, callback=None):
        self.history[topic] = []

        def receive(message):
            self.messages[topic] = message
            if hasattr(message, 'header'):
                self.history[topic].append(seconds(message.header.stamp))
            if callback:
                callback(message)

        return self.create_subscription(kind, topic, receive, qos)

    def wait(self, predicate, description, timeout=25):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            value = predicate()
            if value:
                return value
            rclpy.spin_once(self, timeout_sec=.02)
        raise TimeoutError(f'No {description} within {timeout} wall seconds')

    @property
    def sim_time(self):
        return self.get_clock().now().nanoseconds / 1e9

    def transform(self, parent, child):
        self.wait(lambda: self.tf.can_transform(parent, child, Time()), f'TF {parent} -> {child}')
        return self.tf.lookup_transform(parent, child, Time()).transform
