import pytest
from pydantic import ValidationError

from uav_perception.schema import (
    BoundingBox,
    Detection,
    FramePrediction,
    LandingStatus,
    MovingStatus,
    ObjectClass,
    ReferenceMatch,
    TranslationEstimate,
)


def make_box(x1=0, y1=0, x2=10, y2=10):
    return BoundingBox(top_left_x=x1, top_left_y=y1, bottom_right_x=x2, bottom_right_y=y2)


def test_bbox_rejects_degenerate_box():
    with pytest.raises(ValidationError):
        make_box(10, 10, 5, 20)


def test_bbox_iou_full_overlap_is_one():
    a = make_box(0, 0, 10, 10)
    assert a.iou(a) == pytest.approx(1.0)


def test_bbox_iou_no_overlap_is_zero():
    a = make_box(0, 0, 10, 10)
    b = make_box(20, 20, 30, 30)
    assert a.iou(b) == 0.0


def test_bbox_clipped_stays_within_image():
    a = make_box(-5, -5, 2000, 2000)
    clipped = a.clipped(640, 480)
    assert clipped.top_left_x >= 0 and clipped.top_left_y >= 0
    assert clipped.bottom_right_x <= 640 and clipped.bottom_right_y <= 480


def test_detection_tasit_requires_moving_status():
    with pytest.raises(ValidationError):
        Detection(cls=ObjectClass.TASIT, box=make_box(), confidence=0.9)  # default moving_status=-1 gecersiz


def test_detection_tasit_valid():
    det = Detection(
        cls=ObjectClass.TASIT,
        box=make_box(),
        confidence=0.9,
        moving_status=MovingStatus.HAREKETLI,
        landing_status=LandingStatus.INIS_ALANI_DEGIL,
    )
    assert det.moving_status == MovingStatus.HAREKETLI


def test_detection_insan_requires_both_minus_one():
    with pytest.raises(ValidationError):
        Detection(
            cls=ObjectClass.INSAN,
            box=make_box(),
            confidence=0.9,
            moving_status=MovingStatus.HAREKETLI,
        )


def test_detection_landing_class_requires_landing_status():
    with pytest.raises(ValidationError):
        Detection(cls=ObjectClass.UAP, box=make_box(), confidence=0.9)  # landing_status default -1 gecersiz

    det = Detection(
        cls=ObjectClass.UAP,
        box=make_box(),
        confidence=0.9,
        landing_status=LandingStatus.INILEBILIR,
    )
    assert det.landing_status == LandingStatus.INILEBILIR


def test_reference_match_requires_reason_when_not_found():
    with pytest.raises(ValidationError):
        ReferenceMatch(reference_url="ref/1", found=False)

    ok = ReferenceMatch(reference_url="ref/1", found=False, rejection_reason="yetersiz_destek")
    assert ok.rejection_reason == "yetersiz_destek"


def test_detection_to_protocol_dict_fields():
    det = Detection(
        cls=ObjectClass.TASIT,
        box=make_box(1, 2, 3, 4),
        confidence=0.9,
        moving_status=MovingStatus.SABIT,
    )
    payload = det.to_protocol_dict("http://server/")
    assert payload["cls"] == "http://server/classes/1/"
    assert payload["moving_status"] == "0"
    assert payload["landing_status"] == "-1"
    assert payload["top_left_x"] == "1.0"


def test_frame_prediction_protocol_payload_only_includes_found_references():
    found = ReferenceMatch(reference_url="ref/1", found=True, box=make_box())
    not_found = ReferenceMatch(reference_url="ref/2", found=False, rejection_reason="x")
    pred = FramePrediction(
        frame="frame/1",
        detected_objects=[],
        detected_translations=[TranslationEstimate(x=1, y=2, z=3)],
        reference_predictions=[found, not_found],
    )
    payload = pred.to_protocol_payload("http://server/")
    assert len(payload["reference_predictions"]) == 1
    assert payload["reference_predictions"][0]["reference"] == "ref/1"
    assert payload["detected_translations"][0]["x"] == "1.0"
