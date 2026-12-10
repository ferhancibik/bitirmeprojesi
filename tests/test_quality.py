import cv2
import numpy as np

from uav_perception.quality import SafeFrameGuard, is_blurry, is_duplicate


def test_sharp_image_is_not_blurry():
    rng = np.random.default_rng(0)
    sharp = rng.integers(0, 255, size=(100, 100, 3), dtype=np.uint8)
    blurry_flag, _score = is_blurry(sharp, threshold=0.01)
    assert blurry_flag is False


def test_flat_image_is_blurry():
    flat = np.full((100, 100, 3), 128, dtype=np.uint8)
    blurry_flag, score = is_blurry(flat, threshold=1.0)
    assert blurry_flag is True
    assert score == 0.0


def test_duplicate_detection():
    img = np.full((50, 50, 3), 100, dtype=np.uint8)
    same = img.copy()
    different = np.full((50, 50, 3), 200, dtype=np.uint8)
    assert is_duplicate(same, img) is True
    assert is_duplicate(different, img) is False
    assert is_duplicate(img, None) is False


def test_safe_frame_guard_catches_exceptions_without_raising():
    guard = SafeFrameGuard()

    def boom():
        raise ValueError("beklenen hata")

    result = guard.run_guarded(5, "test_kind", boom, default="varsayilan")
    assert result == "varsayilan"
    assert len(guard.errors) == 1
    assert guard.errors[0]["sira_no"] == 5
    assert guard.errors[0]["kind"] == "test_kind"
