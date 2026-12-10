from uav_perception.landing.suitability import (
    LandingAreaSuitabilityEvaluator,
    LandingSuitabilityConfig,
    baseline_detection_only_suitability,
    is_fully_visible,
)
from uav_perception.schema import BoundingBox, LandingStatus, ObjectClass


def box(x1, y1, x2, y2):
    return BoundingBox(top_left_x=x1, top_left_y=y1, bottom_right_x=x2, bottom_right_y=y2)


def test_partial_area_never_suitable():
    area = box(-5, 0, 50, 50)  # sol kenar goruntu disinda
    assert is_fully_visible(area, image_width=640, image_height=480) is False

    cfg = LandingSuitabilityConfig(temporal_confirmation_frames=1)
    evaluator = LandingAreaSuitabilityEvaluator(cfg)
    decision = evaluator.evaluate(1, area, 640, 480, [], unknown_obstacle_score=0.0)
    assert decision.status == LandingStatus.INILEMEZ
    assert "alan_kismi_gorunur" in decision.reasons


def test_known_obstacle_blocks_suitability():
    area = box(0, 0, 100, 100)
    obstacle = box(10, 10, 20, 20)
    cfg = LandingSuitabilityConfig(temporal_confirmation_frames=1)
    evaluator = LandingAreaSuitabilityEvaluator(cfg)
    decision = evaluator.evaluate(
        1, area, 640, 480, [(obstacle, ObjectClass.INSAN)], unknown_obstacle_score=0.0
    )
    assert decision.status == LandingStatus.INILEMEZ


def test_temporal_confirmation_requires_consecutive_clear_frames():
    area = box(0, 0, 100, 100)
    cfg = LandingSuitabilityConfig(temporal_confirmation_frames=3)
    evaluator = LandingAreaSuitabilityEvaluator(cfg)

    d1 = evaluator.evaluate(1, area, 640, 480, [], unknown_obstacle_score=0.0)
    d2 = evaluator.evaluate(1, area, 640, 480, [], unknown_obstacle_score=0.0)
    d3 = evaluator.evaluate(1, area, 640, 480, [], unknown_obstacle_score=0.0)
    assert d1.status == LandingStatus.INILEMEZ
    assert d2.status == LandingStatus.INILEMEZ
    assert d3.status == LandingStatus.INILEBILIR


def test_new_obstacle_immediately_overrides_history():
    area = box(0, 0, 100, 100)
    obstacle = box(10, 10, 20, 20)
    cfg = LandingSuitabilityConfig(temporal_confirmation_frames=2)
    evaluator = LandingAreaSuitabilityEvaluator(cfg)

    evaluator.evaluate(1, area, 640, 480, [], unknown_obstacle_score=0.0)
    confirmed = evaluator.evaluate(1, area, 640, 480, [], unknown_obstacle_score=0.0)
    assert confirmed.status == LandingStatus.INILEBILIR

    blocked_now = evaluator.evaluate(1, area, 640, 480, [(obstacle, ObjectClass.TASIT)], unknown_obstacle_score=0.0)
    assert blocked_now.status == LandingStatus.INILEMEZ


def test_baseline_detection_only_suitability_ignores_unknown_obstacles():
    area = box(0, 0, 100, 100)
    # Bilinmeyen engel (insan/tasit disi) bu tabanda hic degerlendirilmez.
    status = baseline_detection_only_suitability([], area)
    assert status == LandingStatus.INILEBILIR
