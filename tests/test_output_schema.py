import pytest

from uav_perception.pipeline.output_schema import OutputSchemaError, validate_payload


def valid_payload():
    return {
        "frame": "frame/1",
        "detected_objects": [
            {
                "cls": "http://server/classes/1/",
                "landing_status": "-1",
                "moving_status": "1",
                "top_left_x": "1.0",
                "top_left_y": "2.0",
                "bottom_right_x": "3.0",
                "bottom_right_y": "4.0",
            }
        ],
        "detected_translations": [{"x": "1.0", "y": "2.0", "z": "3.0"}],
        "reference_predictions": [
            {
                "reference": "ref/1",
                "frame": "frame/1",
                "top_left_x": "1.0",
                "top_left_y": "2.0",
                "bottom_right_x": "3.0",
                "bottom_right_y": "4.0",
            }
        ],
    }


def test_valid_payload_passes():
    validate_payload(valid_payload())


def test_missing_frame_field_rejected():
    payload = valid_payload()
    del payload["frame"]
    with pytest.raises(OutputSchemaError):
        validate_payload(payload)


def test_unknown_extra_field_rejected():
    payload = valid_payload()
    payload["detected_objects"][0]["is_uncertain"] = True
    with pytest.raises(OutputSchemaError):
        validate_payload(payload)


def test_invalid_moving_status_rejected():
    payload = valid_payload()
    payload["detected_objects"][0]["moving_status"] = "2"
    with pytest.raises(OutputSchemaError):
        validate_payload(payload)


def test_non_numeric_coordinate_rejected():
    payload = valid_payload()
    payload["detected_objects"][0]["top_left_x"] = "not_a_number"
    with pytest.raises(OutputSchemaError):
        validate_payload(payload)


def test_degenerate_box_rejected():
    payload = valid_payload()
    payload["detected_objects"][0]["bottom_right_x"] = "0.5"
    with pytest.raises(OutputSchemaError):
        validate_payload(payload)
