"""Bilinen yukseklikten olcek: asagi bakan kamera, duz zemin, DEGISKEN hiz (AB-16 kol B)."""

import numpy as np

from uav_perception.odometry.ground_scale import ground_distance
from uav_perception.odometry.visual_odometry import BaselineVisualOdometry, CameraIntrinsics, VisualOdometryConfig
from uav_perception.schema import HealthStatus

INTRINSICS = CameraIntrinsics(fx=700.0, fy=700.0, cx=640.0, cy=360.0)
HEIGHT = 40.0


def flight(n=100):
    """Saglikli bolumde ~2 m, kesintide ~5 m adim: birim adim varsayimi burada bozulur."""
    position, out = np.zeros(3), []
    for i in range(n):
        angle = np.deg2rad(0.5) * i
        c, s = np.cos(angle), np.sin(angle)
        out.append((np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]), position.copy()))
        speed = 2.0 + 0.5 * np.sin(i / 5) if i < 60 else 5.0
        position = position + speed * np.array([np.cos(i / 25), np.sin(i / 25), 0])
    return out


class ExactTrackVO(BaselineVisualOdometry):
    """Ozellik takibi yerine bilinen izdusum + piksel gurultusu."""

    def __init__(self, poses, height, noise=0.1, buildings=0.2):
        super().__init__(INTRINSICS, VisualOdometryConfig(camera_height_m=height))
        self._poses, self._frame, self._noise, self._buildings = poses, 0, noise, buildings
        self._rng = np.random.default_rng(0)

    def _detect_features(self, gray):
        return np.zeros((300, 1, 2), dtype=np.float32)

    def _track(self, prev_gray, curr_gray, prev_points):
        (ra, ca), (rb, cb) = self._poses[self._frame], self._poses[self._frame + 1]
        self._frame += 1
        rng, n = self._rng, 300
        height = np.where(rng.random(n) < self._buildings, rng.uniform(3, 15, n), 0)
        world = np.c_[ca[:2] + rng.uniform(-18, 18, (n, 2)), HEIGHT - height]
        out = []
        for r, c in ((ra, ca), (rb, cb)):
            p = (INTRINSICS.as_matrix() @ ((world - c) @ r).T).T
            out.append((p[:, :2] / p[:, 2:] + rng.normal(0, self._noise, (n, 2))).reshape(-1, 1, 2))
        return out[0], out[1]


def outage_error(height):
    poses = flight()
    vo, errors = ExactTrackVO(poses, height), []
    for i, (_, c) in enumerate(poses):
        healthy = i < 60
        est = vo.process_frame(np.zeros((10, 10), np.uint8), HealthStatus.SAGLIKLI if healthy else HealthStatus.SAGLIKSIZ,
                               tuple(c) if healthy else None)
        errors.append(np.linalg.norm(np.array([est.x, est.y, est.z]) - c))
    return float(np.mean(errors[60:])), vo


def test_plane_distance_ignores_buildings():
    rng = np.random.default_rng(1)
    points = np.c_[rng.uniform(-5, 5, (200, 2)), np.r_[np.full(150, 20.0), rng.uniform(10, 18, 50)]]
    assert abs(ground_distance(points, (0, 0, 1)) - 20.0) < 1e-6


def test_no_plane_returns_none():
    wall = np.c_[np.full(100, 5.0), np.random.default_rng(1).uniform(1, 20, (100, 2))]
    assert ground_distance(wall, (0, 0, 1)) is None
    assert ground_distance(wall[:5], (1, 0, 0)) is None


def test_known_height_recovers_changing_speed():
    baseline, _ = outage_error(None)
    scaled, vo = outage_error(HEIGHT)
    print(f"kesinti hatasi: taban {baseline:.2f} m, yukseklikten olcek {scaled:.2f} m, basarisiz {vo.ground_scale_failures}")
    assert scaled < baseline / 3


def test_height_error_is_absorbed_by_alignment():
    """Sabit oranli yukseklik hatasi saglikli bolumdeki hizalamayla giderilir."""
    assert abs(outage_error(HEIGHT * 1.2)[0] - outage_error(HEIGHT)[0]) < 0.5


def test_ground_roi_tracks_only_inside_region():
    import cv2

    rng = np.random.default_rng(3)
    image = cv2.GaussianBlur(rng.integers(0, 255, (200, 300), dtype=np.uint8), (0, 0), 1.5)
    moved = np.roll(image, 3, axis=1)
    vo = BaselineVisualOdometry(INTRINSICS, VisualOdometryConfig(camera_height_m=1.0, ground_roi=(0.25, 0.6, 0.75, 1.0)))
    before, after = (p.reshape(-1, 2) for p in vo._ground_points(image, moved))
    assert len(before) > 20
    assert before[:, 1].min() >= 119 and 74 <= before[:, 0].min() and before[:, 0].max() <= 226
    assert np.allclose(np.median(after - before, axis=0), [3, 0], atol=0.1)
    blank = np.zeros((200, 300), np.uint8)
    assert len(vo._ground_points(blank, blank)[0]) == 0
