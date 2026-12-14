#!/usr/bin/env python3
"""Verify live SLAM state and a survey that leaves the cubes undisturbed."""

import argparse
from pathlib import Path

import cv2
import numpy as np
import rclpy
import yaml
from lifecycle_msgs.srv import GetState
from nav_msgs.msg import OccupancyGrid
from rclpy.qos import DurabilityPolicy, QoSProfile

from gazebo_probe import GazeboProbe
from ros_probe import RosProbe


MAP_PATH = Path('ros2_ws/src/pushing_navigation/maps/competition.yaml')


def verify_saved_grid(grid, map_path):
    metadata = yaml.safe_load(map_path.read_text())
    pixels = cv2.imread(str(map_path.parent / metadata['image']), cv2.IMREAD_GRAYSCALE)
    assert pixels is not None, map_path
    assert pixels.shape == (grid.info.height, grid.info.width)
    origin = grid.info.origin.position
    assert abs(metadata['origin'][0] - origin.x) < .001
    assert abs(metadata['origin'][1] - origin.y) < .001
    assert abs(metadata['resolution'] - grid.info.resolution) < 1e-6
    cells = np.asarray(grid.data).reshape((grid.info.height, grid.info.width))
    expected = np.flipud(np.where(cells < 0, 205, np.where(cells >= 65, 0, 254)))
    assert np.array_equal(pixels, expected), 'Saved PGM differs from the live SLAM occupancy grid'
    print(f'Saved PGM matches all {pixels.size} pixels exported from the live grid')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--map', type=Path, default=MAP_PATH)
    args = parser.parse_args()
    rclpy.init()
    node = RosProbe('validate_arena_map')
    try:
        gz = GazeboProbe()
        node.observe('/map', OccupancyGrid, QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        service = node.create_client(GetState, '/slam_toolbox/get_state')
        node.wait(service.service_is_ready, 'SLAM Toolbox lifecycle service')
        query = service.call_async(GetState.Request())
        state = node.wait(query.done, 'SLAM lifecycle response')
        assert state and query.result().current_state.label == 'active'
        node.wait(lambda: '/map' in node.messages, 'live occupancy grid')
        node.transform('map', 'odom')
        estimate = node.transform('map', 'base_footprint').translation
        actual = gz.pose('pusher').position
        error = ((estimate.x - 2.4 - actual.x)**2 + (estimate.y - 1.4 - actual.y)**2)**.5
        assert error < .11, error
        print(f'Final SLAM estimate against independent Gazebo pose: {error:.3f} m')
        for color, y in (('red', 1.2), ('green', 0.), ('blue', -1.2)):
            p = gz.pose(f'cube_{color}').position
            displacement = ((p.x + 1.6)**2 + (p.y - y)**2)**.5
            assert displacement < .01, (color, displacement)
            print(f'{color} cube displacement during mapping: {displacement:.4f} m')
        grid = node.messages['/map']
        assert grid.header.frame_id == 'map' and grid.header.stamp.sec > 0
        print(f'Active SLAM Toolbox published {grid.info.width} x {grid.info.height} cells '
              f'at {grid.info.resolution:.3f} m resolution, simulated timestamp {grid.header.stamp.sec} s')
        verify_saved_grid(grid, args.map)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
