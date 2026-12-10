import numpy as np

from uav_perception.schema import MovingStatus
from uav_perception.tracking.motion_compensation import MotionCompensationResult
from uav_perception.tracking.motion_status import (
    MotionStatusClassifier,
    MotionStatusConfig,
    baseline_raw_center_motion,
)


def identity_motion_result(reliable=True):
    return MotionCompensationResult(
        homography=np.eye(3),
        match_count=50,
        inlier_count=40,
        support_ratio=0.8,
        mean_reprojection_error=0.5,
        reliable=reliable,
    )


def test_static_object_classified_as_sabit():
    clf = MotionStatusClassifier(MotionStatusConfig(displacement_px_threshold=4.0, history_window=3))
    decision = clf.update(track_id=1, prev_center=(10.0, 10.0), curr_center=(10.5, 10.2), motion_result=identity_motion_result())
    assert decision.status == MovingStatus.SABIT
    assert decision.is_uncertain is False


def test_moving_object_classified_as_hareketli():
    clf = MotionStatusClassifier(MotionStatusConfig(displacement_px_threshold=4.0, history_window=3))
    decision = clf.update(track_id=1, prev_center=(10.0, 10.0), curr_center=(30.0, 10.0), motion_result=identity_motion_result())
    assert decision.status == MovingStatus.HAREKETLI


def test_unreliable_motion_marks_uncertain():
    clf = MotionStatusClassifier(MotionStatusConfig())
    decision = clf.update(
        track_id=1, prev_center=(0.0, 0.0), curr_center=(1.0, 1.0), motion_result=identity_motion_result(reliable=False)
    )
    assert decision.is_uncertain is True


def test_first_observation_is_uncertain():
    clf = MotionStatusClassifier(MotionStatusConfig())
    decision = clf.update(track_id=1, prev_center=None, curr_center=(1.0, 1.0), motion_result=identity_motion_result())
    assert decision.is_uncertain is True
    assert decision.status == MovingStatus.SABIT


def test_baseline_raw_center_motion_matches_simple_threshold():
    moving = baseline_raw_center_motion((0.0, 0.0), (10.0, 0.0), threshold_px=4.0)
    assert moving.status == MovingStatus.HAREKETLI
    static = baseline_raw_center_motion((0.0, 0.0), (1.0, 0.0), threshold_px=4.0)
    assert static.status == MovingStatus.SABIT
