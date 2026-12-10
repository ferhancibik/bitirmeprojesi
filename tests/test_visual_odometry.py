import numpy as np

from uav_perception.odometry.visual_odometry import (
    BaselineVisualOdometry,
    CameraIntrinsics,
    VisualOdometryConfig,
)
from uav_perception.schema import HealthStatus


def _intrinsics():
    return CameraIntrinsics(fx=500.0, fy=500.0, cx=320.0, cy=240.0)


def test_first_frame_initializes_without_motion():
    vo = BaselineVisualOdometry(_intrinsics(), VisualOdometryConfig())
    rng = np.random.default_rng(0)
    frame = rng.integers(0, 255, size=(480, 640), dtype=np.uint8)
    estimate = vo.process_frame(frame, health_status=None, gt_translation=None)
    assert estimate.track_lost is False
    assert estimate.x == 0.0 and estimate.y == 0.0 and estimate.z == 0.0


def test_textureless_sequence_eventually_loses_track():
    vo = BaselineVisualOdometry(_intrinsics(), VisualOdometryConfig())
    flat = np.full((480, 640), 128, dtype=np.uint8)
    vo.process_frame(flat, health_status=None, gt_translation=None)
    estimate = vo.process_frame(flat, health_status=None, gt_translation=None)
    assert estimate.track_lost is True
    assert estimate.is_last_valid_fallback is True


def test_reset_clears_state():
    vo = BaselineVisualOdometry(_intrinsics(), VisualOdometryConfig())
    rng = np.random.default_rng(0)
    frame = rng.integers(0, 255, size=(480, 640), dtype=np.uint8)
    vo.process_frame(frame, health_status=HealthStatus.SAGLIKLI, gt_translation=(1.0, 2.0, 3.0))
    vo.reset()
    estimate = vo.process_frame(frame, health_status=None, gt_translation=None)
    assert estimate.x == 0.0 and estimate.y == 0.0 and estimate.z == 0.0
