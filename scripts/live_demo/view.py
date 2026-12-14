"""Read-only camera and mission views for the live demonstration."""

import argparse
import json
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from std_msgs.msg import String


CAMERA_TITLE = 'ISTUN Demo - RGB detections'
TERMINAL_PHASES = {'COMPLETE', 'SAFE_STOP', 'TIMEOUT'}


def show_camera(node):
    import cv2
    import numpy as np
    from cv_bridge import CvBridge, CvBridgeError
    from sensor_msgs.msg import Image

    cv2.setNumThreads(1)
    bridge = CvBridge()
    frame = None
    received_at = None

    def receive(message):
        nonlocal frame, received_at
        try:
            frame = bridge.imgmsg_to_cv2(message, desired_encoding='bgr8')
        except CvBridgeError as error:
            node.get_logger().warning(str(error), throttle_duration_sec=2.)
            return
        received_at = time.monotonic()

    node.create_subscription(Image, '/pushing/camera/debug', receive, qos_profile_sensor_data)
    cv2.namedWindow(CAMERA_TITLE, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO | cv2.WINDOW_GUI_NORMAL)
    placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.putText(placeholder, 'Waiting for live RGB overlays', (30, 240),
                cv2.FONT_HERSHEY_SIMPLEX, .85, (240, 240, 240), 2)
    cv2.resizeWindow(CAMERA_TITLE, 560, 420)
    cv2.imshow(CAMERA_TITLE, placeholder)
    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=.08)
            if cv2.getWindowProperty(CAMERA_TITLE, cv2.WND_PROP_VISIBLE) < 1:
                break
            image = frame if received_at is not None and time.monotonic() - received_at < 2. else placeholder
            cv2.imshow(CAMERA_TITLE, image)
            if cv2.waitKey(1) == 27:
                break
    finally:
        cv2.destroyAllWindows()


def show_status(node, host):
    status = {}
    clock = None

    def receive_status(message):
        nonlocal status
        status = json.loads(message.data)

    def receive_clock(message):
        nonlocal clock
        clock = message.clock.sec + message.clock.nanosec * 1e-9

    node.create_subscription(String, '/pushing/mission_status', receive_status,
                             QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.create_subscription(Clock, '/clock', receive_clock, qos_profile_sensor_data)

    def render():
        phase = status.get('phase', 'WAITING FOR MISSION')
        started_sim = status.get('start_sim_s')
        started_wall = status.get('start_wall_monotonic_s')
        sim_time = wall_time = 0.
        if started_sim is not None and started_wall is not None:
            if phase in TERMINAL_PHASES:
                sim_time = status['sim_time_s'] - started_sim
                wall_time = status['wall_monotonic_s'] - started_wall
            else:
                sim_time = max(0., (clock if clock is not None else status['sim_time_s']) - started_sim)
                wall_time = max(0., time.monotonic() - started_wall)
        completed = status.get('completed', [])
        print(
            f'\033[H\033[2JISTUN CSE412 / BYM412   |   Host: {host}\n'
            f'State: {phase}   |   Cube: {status.get("color") or "-"}   '
            f'|   Segment: {status.get("segment") or "-"}\n'
            f'Elapsed sim: {sim_time:6.1f} s   |   Wall: {wall_time:6.1f} s   |   Limit: 480 s\n'
            f'Delivered (mission): {len(completed)}/3   |   {", ".join(completed) or "-"}   '
            f'|   Recoveries: {status.get("recoveries", 0)}',
            flush=True,
        )

    render()
    node.create_timer(.25, render)
    rclpy.spin(node)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('view', choices=['camera', 'status'])
    parser.add_argument('--host')
    args = parser.parse_args()
    if args.view == 'status' and not args.host:
        parser.error('pass the physical hostname with --host')
    rclpy.init()
    node = Node(f'pushing_demo_{args.view}')
    try:
        if args.view == 'camera':
            show_camera(node)
        else:
            show_status(node, args.host)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
