"""Inis alani kimligi kareler arasinda korunmali (FR_012 zamansal dogrulama)."""

import numpy as np

from tests.test_session_runner import _frame, box, make_runner
from uav_perception.landing.suitability import LandingAreaSuitabilityEvaluator, LandingSuitabilityConfig
from uav_perception.schema import Detection, LandingStatus, ObjectClass


def _area(shift, cls=ObjectClass.UAP):
    return Detection(
        cls=cls, box=box(50 + shift, 50, 130 + shift, 130), confidence=0.9, landing_status=LandingStatus.INILEMEZ
    )


def _statuses(detections_per_frame):
    runner = make_runner(detections_per_frame)
    runner.landing_evaluator = LandingAreaSuitabilityEvaluator(
        LandingSuitabilityConfig(temporal_confirmation_frames=3)
    )
    image = np.random.default_rng(0).integers(0, 255, size=(240, 320, 3), dtype=np.uint8)
    out = []
    for i in range(len(detections_per_frame)):
        objects = runner.process_frame(_frame(i + 1), image).detected_objects
        out.append(objects[0].landing_status if objects else None)
    return out


def test_jittering_box_still_confirms():
    statuses = _statuses([[_area(0.7 * i)] for i in range(5)])
    assert statuses[:2] == [LandingStatus.INILEMEZ] * 2
    assert statuses[2:] == [LandingStatus.INILEBILIR] * 3


def test_missing_frame_restarts_confirmation():
    statuses = _statuses([[_area(0)], [_area(1)], [], [_area(2)], [_area(3)]])
    assert LandingStatus.INILEBILIR not in statuses


def test_far_away_area_does_not_inherit_history():
    statuses = _statuses([[_area(0)], [_area(1)], [_area(150)]])
    assert statuses[-1] == LandingStatus.INILEMEZ
