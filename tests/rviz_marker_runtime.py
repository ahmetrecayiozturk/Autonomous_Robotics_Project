"""Verify that RViz subscribes to the live blue position marker at the official start."""

import time

import rclpy
from visualization_msgs.msg import MarkerArray

rclpy.init()
node = rclpy.create_node('validate_rviz_camera_marker')
observed = []

def observe(message):
    for marker in message.markers:
        if marker.ns == 'cube estimate' and marker.id == 2:
            observed.append(marker)

node.create_subscription(MarkerArray, '/pushing/cube_markers', observe, 10)
deadline = time.monotonic() + 27
try:
    while time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=.04)
        subscriptions = node.get_subscriptions_info_by_topic('/pushing/cube_markers')
        if observed and any(info.node_name == 'pushing_navigation_view' for info in subscriptions):
            marker = observed[-1]
            print(f'RViz subscribed, blue marker frame {marker.header.frame_id}, '
                  f'XY ({marker.pose.position.x:.3f}, {marker.pose.position.y:.3f})')
            break
    else:
        raise SystemExit('RViz subscription or live blue camera marker unavailable')
finally:
    node.destroy_node()
    rclpy.shutdown()
