import numpy as np
import pytest

from tests.test_landing_association import _area
from tests.test_session_runner import _frame, box, make_runner
from uav_perception.landing.suitability import LandingAreaSuitabilityEvaluator, LandingSuitabilityConfig
from uav_perception.reliability.conformal import GroupThreshold, Threshold
from uav_perception.reliability.evidence import (
    INDICATORS,
    EvidenceVector,
    FrameContext,
    TrackStabilityMonitor,
    alignment_error,
    collect,
    light_contrast_deviation,
)
from uav_perception.schema import Detection, LandingStatus, MovingStatus, ObjectClass, ReferenceMatch


def _vector(**changes):
    return EvidenceVector({**{k: ind.good for k, ind in INDICATORS.items()}, **changes})


def _vehicle(track_id, x=10):
    return Detection(
        cls=ObjectClass.TASIT, box=box(x, 10, x + 40, 50), confidence=0.8,
        moving_status=MovingStatus.SABIT, track_id=track_id,
    )


def _gray(seed=0):
    return np.random.default_rng(seed).integers(0, 255, size=(120, 160), dtype=np.uint8)


def test_thirteen_indicators_in_presentation_groups():
    groups = [ind.group for ind in INDICATORS.values()]
    assert (groups.count("goruntu"), groups.count("geometri"), groups.count("takip")) == (3, 6, 4)


def test_one_collapsed_indicator_makes_frame_weak():
    assert _vector().grade() == "IYI"
    for name, ind in INDICATORS.items():
        assert _vector(**{name: ind.bad}).grade() == "ZAYIF", name


def test_first_frame_marks_unavailable_indicators_as_missing():
    evidence = collect(FrameContext(gray=_gray(), detections=[]))
    assert evidence.missing == set(INDICATORS) - {"netlik", "isik_kontrast_sapmasi"}
    assert evidence.to_dimensions()[1:] == (0.5, 0.5)
    assert evidence.grade() != "IYI"


def test_failed_motion_estimate_is_weak_not_missing():
    evidence = collect(FrameContext(gray=_gray(), prev_gray=_gray(1), motion=None, detections=[]))
    assert "eslesme_orani" not in evidence.missing
    assert evidence.to_dimensions()[1] == 0.0


def test_absent_reference_target_does_not_lower_quality():
    match = ReferenceMatch(reference_url="r", found=False, rejection_reason="yetersiz_eslesme(2)")
    evidence = collect(FrameContext(gray=_gray(), detections=[], reference_matches=[match]))
    assert "hedef_destegi" in evidence.missing


def test_track_monitor_counts_age_and_identity_switch():
    monitor = TrackStabilityMonitor()
    assert monitor.update([]) is None
    assert monitor.update([_vehicle(1)]) == (1.0, 0.0)
    assert monitor.update([_vehicle(1)]) == (2.0, 0.0)
    assert monitor.update([_vehicle(7)]) == (1.0, 1.0)  # ayni yerde yeni kimlik
    assert monitor.update([_vehicle(7), _vehicle(8, x=100)])[1] == 0.0  # yeni nesne degisim degil


def test_light_contrast_deviation():
    assert light_contrast_deviation(np.zeros((10, 10), np.uint8)) == 1.0
    assert light_contrast_deviation(np.full((10, 10), 128, np.uint8)) == 1.0  # duz goruntu
    assert light_contrast_deviation(_gray()) < 0.1


def test_alignment_error_is_zero_only_for_correct_motion():
    gray = _gray()
    shifted = np.roll(gray, 20, axis=1)
    correct = np.array([[1, 0, 20], [0, 1, 0], [0, 0, 1.0]])
    assert alignment_error(gray, shifted, correct) < 0.02
    assert alignment_error(gray, shifted, np.eye(3)) > 0.2


def test_vector_rejects_incomplete_or_nan_values():
    with pytest.raises(ValueError):
        EvidenceVector({"netlik": 1.0})
    with pytest.raises(ValueError):
        _vector(netlik=float("nan"))


@pytest.mark.parametrize("limit, expected, abstentions", [
    (0.5, LandingStatus.INILEBILIR, 0),
    (0.95, LandingStatus.INILEMEZ, 1),
])
def test_landing_decision_abstains_below_threshold(limit, expected, abstentions):
    runner = make_runner([[_area(0)]])
    runner.landing_evaluator = LandingAreaSuitabilityEvaluator(
        LandingSuitabilityConfig(temporal_confirmation_frames=1)
    )
    runner.landing_threshold = Threshold(0.1, {g: GroupThreshold(limit, 100) for g in ("IYI", "ORTA", "ZAYIF")})
    image = np.random.default_rng(0).integers(0, 255, size=(240, 320, 3), dtype=np.uint8)
    prediction = runner.process_frame(_frame(1), image)
    assert prediction.detected_objects[0].landing_status == expected
    assert runner.last_abstentions == abstentions
