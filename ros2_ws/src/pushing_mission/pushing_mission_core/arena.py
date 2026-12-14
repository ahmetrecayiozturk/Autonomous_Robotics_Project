"""Fixed arena geometry and clearance checks for camera-guided pushing."""

from math import atan2, cos, pi, sin

import cv2
import numpy as np

MAP_OFFSET = np.array([2.4, 1.4])
TARGETS = {'green': (2.35, 0.), 'red': (2.35, 1.2), 'blue': (2.35, -1.2)}
ROUTES = {
    'green': ((-1.59, -.28), (2.33, -.29), TARGETS['green']),
    'red': ((-1.59, .39), (-.76, .39), (-.76, -.295), (2.34, -.28), TARGETS['red']),
    'blue': ((-1.59, -.36), (-.69, -.37), (-.62, -.235), (2.33, -.29), TARGETS['blue']),
}
WALLS = tuple(np.float32([(x - .05, low), (x + .05, low), (x + .05, high), (x - .05, high)])
              for x, low, high in [(-.35, -2., -.55), (-.35, .55, 2.),
                                   (.90, -2., -1.), (.90, .20, 2.)])
FOOTPRINT = np.float32([(-.218, -.184), (.21, -.184), (.291, -.135),
                       (.291, .135), (.21, .184), (-.218, .184)])


def course_route(color, start, completed):
    if color == 'green' or 'green' not in completed:
        return ROUTES[color]
    # Stay west of the delivered green cube during the north/south push.
    # Align to the target row before pushing east again.
    lane_y, turning_x = -.28, 1.88
    target = TARGETS[color]
    return ((float(start[0]), lane_y), (turning_x, lane_y), (turning_x, target[1]), target)


def wrap(angle):
    return atan2(sin(angle), cos(angle))


def unit(angle):
    return np.array([cos(angle), sin(angle)])


def bearing(vector):
    return atan2(vector[1], vector[0])


def robot_clear(position, yaw, cubes):
    c, s = cos(yaw), sin(yaw)
    polygon = FOOTPRINT @ np.float32([[c, s], [-s, c]]) + np.float32(position)
    if max(abs(polygon[:, 0])) > 3. or max(abs(polygon[:, 1])) > 2.:
        return False
    if any(cv2.intersectConvexConvex(polygon, wall)[0] > 1e-6 for wall in WALLS):
        return False
    return all(cv2.pointPolygonTest(polygon, tuple(map(float, cube)), True) <= -.142 for cube in cubes)


def line_clear(start, end, yaw, obstacles):
    steps = max(2, int(np.linalg.norm(end - start) / .04) + 1)
    return all(robot_clear(sample, yaw, obstacles) for sample in np.linspace(start, end, steps))


def cube_line_clear(start, end, obstacles):
    steps = max(2, int(np.linalg.norm(end - start) / .04) + 1)
    for x, y in np.linspace(start, end, steps):
        if abs(x) > 2.86 or abs(y) > 1.86:
            return False
        if any(cv2.pointPolygonTest(wall, (float(x), float(y)), True) > -.135 for wall in WALLS):
            return False
        if any(np.linalg.norm(np.array([x, y]) - other) < .27 for other in obstacles):
            return False
    return True


def can_turn(position, cubes):
    return all(robot_clear(position, angle, cubes) for angle in np.arange(0., 2 * pi, pi / 8))


def pre_push(cube, target, obstacles, current):
    heading = bearing(target - cube)
    direction = unit(heading)
    if not cube_line_clear(cube, target, obstacles):
        return None
    candidates = []
    distances = (.55, .51, .59, .48, .46, .44)
    if abs(cube[1] - direction[1] * .55) > 1.63:
        distances = (.465, .475, .485, .455, .445, .51, .55)
    for distance in distances:
        approach = cube - direction * distance
        final = target - direction * .37
        if line_clear(approach, final, heading, obstacles):
            if (can_turn(approach, [*obstacles, cube]) or
                    approach_staging(approach, heading, cube, obstacles, current) is not None):
                return approach, heading
            candidates.append(approach)
    if not candidates:
        return None
    def rotation_room(position):
        return sum(robot_clear(position, angle, [*obstacles, cube])
                   for angle in np.arange(0., 2 * pi, pi / 12))
    return max(candidates, key=rotation_room), heading


def approach_staging(approach, heading, cube, obstacles, current, rejected_heading=None):
    # NavFn plans positions only. Reserve a final leg with enough space
    # for the orientation change at goals next to walls or other cubes.
    cubes = [*obstacles, cube]
    if abs(approach[1]) > 1.56:
        options = []
        for dx in (-.60, .60, -.46, .46):
            stage = approach + np.array([dx, 0.])
            travel_heading = 0. if dx < 0 else pi
            rotation = wrap(heading - travel_heading)
            enough_room = all(robot_clear(approach, travel_heading + t * rotation, cubes)
                              for t in np.linspace(0., 1., 15))
            if (enough_room and robot_clear(stage, travel_heading, cubes)
                    and line_clear(stage, approach, travel_heading, cubes)):
                options.append((stage, travel_heading))
        if options:
            return min(options, key=lambda item: (item[1] == rejected_heading,
                                                   np.linalg.norm(current - item[0])))
    if can_turn(approach, cubes):
        return None
    for setback in (.62, .47, .76):
        stage = approach - unit(heading) * setback
        if can_turn(stage, cubes) and line_clear(stage, approach, heading, cubes):
            return stage, heading
    return None
