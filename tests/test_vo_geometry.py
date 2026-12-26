"""Odometri geometrisinin bilinen kamera hareketiyle dogrulanmasi.

Goruntu yerine tam izdusum noktalari kullanilir (_track taklit edilir); boylece
olculen hata ozellik takibinden degil yalniz poz biriktirme ve hizalamadan gelir.
"""

import numpy as np
import pytest

from uav_perception.odometry.visual_odometry import (
    BaselineVisualOdometry,
    CameraIntrinsics,
    VisualOdometryConfig,
)
from uav_perception.schema import HealthStatus

INTRINSICS = CameraIntrinsics(fx=700.0, fy=700.0, cx=600.0, cy=200.0)


def _yaw(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _uav_path(n=100, start=(0.0, 0.0, 0.0), yaw_rate_deg=0.5):
    """Donen, tirmanan/alcalan ve yanal kayan IHA: birim uzunlukta adimlar."""
    poses, position = [], np.array(start, dtype=float)
    for i in range(n):
        rotation = _yaw(np.deg2rad(yaw_rate_deg) * i)
        poses.append((rotation, position.copy()))
        step = rotation @ np.array([0.5 * np.cos(i / 9), 0.0, 1.0]) + np.array([0, -0.4 * np.sin(i / 12), 0])
        position = position + step / np.linalg.norm(step)
    return poses


class _ExactTrackVO(BaselineVisualOdometry):
    def __init__(self, poses):
        super().__init__(INTRINSICS, VisualOdometryConfig())
        self._poses, self._frame, self._rng = poses, 0, np.random.default_rng(0)

    def _detect_features(self, gray):
        return np.zeros((200, 1, 2), dtype=np.float32)

    def _track(self, prev_gray, curr_gray, prev_points):
        (ra, ca), (rb, cb) = self._poses[self._frame], self._poses[self._frame + 1]
        self._frame += 1
        rng, n = self._rng, 200
        local = np.c_[rng.uniform(-8, 8, n), rng.uniform(-3, 3, n), rng.uniform(8, 40, n)]
        world = local @ ra.T + ca
        out = []
        for r, c in ((ra, ca), (rb, cb)):
            p = (INTRINSICS.as_matrix() @ ((world - c) @ r).T).T
            out.append((p[:, :2] / p[:, 2:]).reshape(-1, 1, 2))
        return out[0], out[1]


def _run(poses, healthy):
    vo = _ExactTrackVO(poses)
    gray = np.zeros((10, 10), dtype=np.uint8)
    errors = []
    for i, (_r, c) in enumerate(poses):
        ok = healthy(i)
        est = vo.process_frame(
            gray, HealthStatus.SAGLIKLI if ok else HealthStatus.SAGLIKSIZ, tuple(c) if ok else None
        )
        errors.append(np.linalg.norm(np.array([est.x, est.y, est.z]) - c))
    return np.array(errors)


@pytest.mark.parametrize("yaw_rate", [0.0, 0.5, 1.5])
def test_pose_accumulation_follows_3d_uav_motion(yaw_rate):
    errors = _run(_uav_path(yaw_rate_deg=yaw_rate), healthy=lambda i: i < 60)
    assert errors[60:].mean() < 1.0


def test_alignment_does_not_assume_origin_start():
    errors = _run(_uav_path(start=(500.0, -120.0, 80.0)), healthy=lambda i: i < 60)
    assert errors[60:].mean() < 1.0


def test_outage_frames_are_excluded_from_realignment():
    """FR_014: kesinti kareleri, GPS geri geldiginde hizalamayi bozmamali."""
    errors = _run(_uav_path(), healthy=lambda i: i < 30 or i >= 70)
    assert errors[75:].mean() < 1.0
