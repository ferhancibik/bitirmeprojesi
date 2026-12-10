import cv2
import numpy as np

from uav_perception.tracking.motion_compensation import CameraMotionEstimator, MotionCompensationConfig


def _textured_image(size=200):
    rng = np.random.default_rng(42)
    return rng.integers(0, 255, size=(size, size), dtype=np.uint8)


def test_no_texture_is_unreliable():
    flat = np.full((100, 100), 128, dtype=np.uint8)
    estimator = CameraMotionEstimator(MotionCompensationConfig())
    result = estimator.estimate(flat, flat, foreground_boxes=[])
    assert result.reliable is False
    assert result.homography is None


def test_pure_translation_is_recovered_approximately():
    base = _textured_image()
    shift_x, shift_y = 8, 3
    translation_matrix = np.float32([[1, 0, shift_x], [0, 1, shift_y]])
    shifted = cv2.warpAffine(base, translation_matrix, (base.shape[1], base.shape[0]))

    estimator = CameraMotionEstimator(MotionCompensationConfig(min_background_matches=8))
    result = estimator.estimate(base, shifted, foreground_boxes=[])

    assert result.reliable is True
    assert result.homography is not None

    point = (100.0, 100.0)
    compensated = CameraMotionEstimator.compensate_point(point, result.homography)
    assert abs(compensated[0] - (point[0] + shift_x)) < 2.0
    assert abs(compensated[1] - (point[1] + shift_y)) < 2.0
