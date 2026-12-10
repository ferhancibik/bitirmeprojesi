"""SessionRunner'i, agir ML bagimliliklari (torch/ultralytics/supervision)
gerektirmeyen SAHTE (stub) detektor/takipci/odometri ile uctan uca test eder.
Boylece NFR_002 (modulerlik) ve FR_019 (cikti dogrulama) bu bagimliliklar
kurulu olmadan da dogrulanabilir."""

import numpy as np
import pytest

from uav_perception.landing.suitability import LandingAreaSuitabilityEvaluator, LandingSuitabilityConfig
from uav_perception.pipeline.session_runner import SessionRunner, SessionRunnerConfig
from uav_perception.reference_matching.sift_matcher import ReferenceMatcherConfig, SiftReferenceMatcher
from uav_perception.schema import (
    BoundingBox,
    Detection,
    FrameRecord,
    LandingStatus,
    MovingStatus,
    ObjectClass,
    TranslationEstimate,
)
from uav_perception.tracking.motion_compensation import CameraMotionEstimator, MotionCompensationConfig
from uav_perception.tracking.motion_status import MotionStatusClassifier, MotionStatusConfig


class FakeTracker:
    """VehicleTracker'in supervision/ByteTrack bagimliligi olmadan ayni arayuzu
    sunan sahte surumu: her tespite sira numarasina gore sabit track_id atar."""

    def update(self, sira_no, vehicle_detections):
        for i, det in enumerate(vehicle_detections):
            det.track_id = i
        return vehicle_detections


class FakeOdometry:
    def process_frame(self, gray_image, health_status, gt_translation):
        return TranslationEstimate(x=1.0, y=2.0, z=3.0)


class FakeDetector:
    def __init__(self, detections_per_call):
        self._calls = iter(detections_per_call)

    def detect(self, image_bgr):
        return next(self._calls, [])


def box(x1, y1, x2, y2):
    return BoundingBox(top_left_x=x1, top_left_y=y1, bottom_right_x=x2, bottom_right_y=y2)


def make_runner(detections_per_call):
    return SessionRunner(
        detector=FakeDetector(detections_per_call),
        tracker=FakeTracker(),
        motion_estimator=CameraMotionEstimator(MotionCompensationConfig(min_background_matches=4)),
        motion_classifier=MotionStatusClassifier(MotionStatusConfig()),
        landing_evaluator=LandingAreaSuitabilityEvaluator(LandingSuitabilityConfig(temporal_confirmation_frames=1)),
        odometry=FakeOdometry(),
        reference_matcher=SiftReferenceMatcher(ReferenceMatcherConfig()),
        config=SessionRunnerConfig(class_url_base="http://server/"),
    )


def _frame(sira_no, width=320, height=240):
    return FrameRecord(
        session_id="s1",
        sira_no=sira_no,
        frame_url=f"local://{sira_no}",
        image_path="n/a",
        image_width=width,
        image_height=height,
    )


def test_process_frame_produces_schema_valid_prediction():
    vehicle = Detection(
        cls=ObjectClass.TASIT,
        box=box(10, 10, 30, 30),
        confidence=0.8,
        moving_status=MovingStatus.SABIT,
        landing_status=LandingStatus.INIS_ALANI_DEGIL,
    )
    runner = make_runner([[vehicle]])
    rng = np.random.default_rng(0)
    image = rng.integers(0, 255, size=(240, 320, 3), dtype=np.uint8)

    prediction = runner.process_frame(_frame(1), image)

    assert prediction.frame == "local://1"
    assert len(prediction.detected_objects) == 1
    assert prediction.detected_objects[0].track_id == 0
    assert len(prediction.detected_translations) == 1


def test_landing_area_resolves_to_a_status_without_crashing():
    area = Detection(
        cls=ObjectClass.UAP,
        box=box(10, 10, 100, 100),
        confidence=0.9,
        landing_status=LandingStatus.INILEMEZ,
    )
    runner = make_runner([[area]])
    rng = np.random.default_rng(1)
    image = rng.integers(0, 255, size=(240, 320, 3), dtype=np.uint8)

    prediction = runner.process_frame(_frame(1), image)
    assert prediction.detected_objects[0].landing_status in (LandingStatus.INILEBILIR, LandingStatus.INILEMEZ)


def test_detector_failure_does_not_crash_pipeline():
    class ExplodingDetector:
        def detect(self, image_bgr):
            raise RuntimeError("model cokmesi simulasyonu")

    runner = make_runner([[]])
    runner.detector = ExplodingDetector()
    rng = np.random.default_rng(2)
    image = rng.integers(0, 255, size=(240, 320, 3), dtype=np.uint8)

    prediction = runner.process_frame(_frame(1), image)
    assert prediction.detected_objects == []
    assert len(runner.guard.errors) >= 1
