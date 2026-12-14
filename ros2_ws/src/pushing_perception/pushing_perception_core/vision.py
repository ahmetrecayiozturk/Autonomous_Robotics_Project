"""Estimate a cube from its visible silhouette and calibrated ground geometry."""

from dataclasses import dataclass
from itertools import product

import cv2
import numpy as np
from scipy.optimize import least_squares

SIDE = .18
MAX_OBSERVATION_RANGE = 2.0
CORNERS = np.array(list(product((-.09, .09), (-.09, .09), (0., SIDE))))
COLORS = {'red': (45, 55, 245), 'green': (50, 240, 40), 'blue': (245, 115, 45)}
HUE_BANDS = {'red': ((0, 12), (167, 179)), 'green': ((36, 86),), 'blue': ((96, 139),)}
AXES = np.array([[1, 0], [-1, 0], [0, 1], [0, -1],
                 [.707, .707], [-.707, .707], [.707, -.707], [-.707, -.707]])
KERNEL = np.ones((3, 3), np.uint8)


@dataclass
class Detection:
    color: str
    base: np.ndarray
    heading: float
    confidence: float
    contour: np.ndarray
    residual: float


class Projector:
    def __init__(self, intrinsics, camera_in_base, rotation_in_base):
        self.k = intrinsics
        self.cam = camera_in_base
        self.rotation = rotation_in_base

    def plane(self, image, height):
        dx = np.array([(image[0] - self.k[0, 2]) / self.k[0, 0],
                       (image[1] - self.k[1, 2]) / self.k[1, 1], 1.])
        ray = self.rotation @ dx
        scale = (height - self.cam[2]) / ray[2] if abs(ray[2]) > 1e-6 else -1
        return (self.cam + scale * ray)[:2] if scale > 0 else None

    def project(self, pose):
        x, y, yaw = pose
        c, s = np.cos(yaw), np.sin(yaw)
        points = CORNERS @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.]]) + [x, y, 0.]
        optical = (points - self.cam) @ self.rotation
        pixels = optical @ self.k.T
        return pixels[:, :2] / np.maximum(pixels[:, 2:], .038)

    def fit(self, contour, width, height):
        points = cv2.convexHull(contour).reshape(-1, 2).astype(float)
        low, high = points.min(axis=0), points.max(axis=0)
        width_px, height_px = high - low
        if height_px < 13 or width_px < 10 or width_px > 3.8 * height_px:
            return None
        clipped = np.array([high[0] >= width - 3, low[0] <= 2, high[1] >= height - 3, low[1] <= 2])
        if clipped[3] or (clipped[0] and clipped[1]):
            return None
        axes = AXES if not np.any(clipped) else AXES[:4]
        measured = np.max(points @ axes.T, axis=0)
        anchor_y = low[1] + min(2., height_px * .045)
        top_edge = points[points[:, 1] <= anchor_y]
        top = self.plane((float(np.mean(top_edge[:, 0])), low[1]), SIDE)
        if top is None or np.linalg.norm(top - self.cam[:2]) > 4.:
            return None
        center_u = (low[0] + high[0]) / 2
        # The far top corner is behind the object's center. Estimate its depth,
        # then center the seed laterally using the center of the silhouette.
        optical_z = ((top - self.cam[:2]) @ self.rotation[:2, 2]) - .075
        seed = self.cam + self.rotation @ np.array([
            (center_u - self.k[0, 2]) * optical_z / self.k[0, 0], 0., optical_z,
        ])
        seed = np.clip(seed[:2], [.33, -2.0], [3.4, 2.0])

        def residual(pose):
            predicted = np.max(self.project(pose) @ axes.T, axis=0) - measured
            if len(axes) == 4:
                predicted[clipped] = np.minimum(0., predicted[clipped])
            return predicted

        def solve(angle):
            return least_squares(residual, [*seed, angle], bounds=([.30, -2.1, -2.], [3.6, 2.1, 2.]),
                                 diff_step=1e-3, max_nfev=20)

        result = solve(0.)
        if result.cost > len(axes) * 1.3:
            result = min((result, solve(.48), solve(-.48)), key=lambda item: item.cost)
        error = float(np.sqrt(np.mean(result.fun ** 2)))
        if error > max(3.6, .061 * height_px):
            return None
        if not np.any(clipped):
            predicted = cv2.convexHull(self.project(result.x).astype(np.float32))
            observed = points.astype(np.float32)
            overlap = cv2.intersectConvexConvex(predicted, observed)[0]
            union = cv2.contourArea(predicted) + cv2.contourArea(observed) - overlap
            if union <= 0 or overlap / union < .74:
                return None
        return result.x, error


def find_cubes(frame, projector):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    height, width = frame.shape[:2]
    detections = []
    for color, bands in HUE_BANDS.items():
        mask = np.zeros((height, width), np.uint8)
        for a, b in bands:
            mask |= cv2.inRange(hsv, (a, 126, 42), (b, 255, 255))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, KERNEL)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, KERNEL)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        candidates = []
        for contour in sorted(contours, key=cv2.contourArea, reverse=True)[:3]:
            area = cv2.contourArea(contour)
            if area < 125:
                continue
            if area / max(1, cv2.contourArea(cv2.convexHull(contour))) < .76:
                continue
            fit = projector.fit(contour, width, height)
            if fit is None:
                continue
            pose, error = fit
            if np.linalg.norm(pose[:2]) > MAX_OBSERVATION_RANGE:
                continue
            confidence = float(np.clip(.99 - error / 22 - 8. / np.sqrt(area), .35, .99))
            candidates.append(Detection(color, np.array([pose[0], pose[1], .09]),
                                        float(pose[2]), confidence, contour, error))
        candidates.sort(key=lambda item: item.confidence, reverse=True)
        if candidates and (len(candidates) == 1 or candidates[0].confidence - candidates[1].confidence > .12):
            detections.append(candidates[0])
    return detections
