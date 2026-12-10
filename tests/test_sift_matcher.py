import cv2
import numpy as np

from uav_perception.reference_matching.sift_matcher import ReferenceMatcherConfig, SiftReferenceMatcher


def _textured_patch(size=120, seed=1):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 255, size=(size, size), dtype=np.uint8)


def test_reference_found_when_pasted_into_scene():
    reference = _textured_patch(size=100, seed=1)
    scene = np.full((400, 400), 50, dtype=np.uint8)
    scene[150:250, 150:250] = reference  # referans sahne icine aynen yapistirildi

    matcher = SiftReferenceMatcher(ReferenceMatcherConfig(min_inliers=4, homography_min_support=4))
    matcher.prepare_reference("ref/1", reference)
    result = matcher.match("ref/1", scene)

    assert result.found is True
    assert result.box is not None
    # kutu merkezi, yapistirilan bolgenin merkezine yakin olmali
    cx, cy = result.box.center()
    assert 150 <= cx <= 250
    assert 150 <= cy <= 250


def test_reference_not_found_in_unrelated_scene():
    reference = _textured_patch(size=100, seed=1)
    unrelated_scene = _textured_patch(size=400, seed=99)

    matcher = SiftReferenceMatcher(ReferenceMatcherConfig(min_inliers=8, homography_min_support=8))
    matcher.prepare_reference("ref/1", reference)
    result = matcher.match("ref/1", unrelated_scene)

    assert result.found is False
    assert result.rejection_reason is not None


def test_unprepared_reference_is_rejected_with_reason():
    matcher = SiftReferenceMatcher(ReferenceMatcherConfig())
    scene = _textured_patch(size=100, seed=2)
    result = matcher.match("ref/unknown", scene)
    assert result.found is False
    assert result.rejection_reason == "referans_hazirlanmadi"
