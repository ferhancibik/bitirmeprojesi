import sys
from types import SimpleNamespace

import numpy as np

from tests.test_session_runner import _frame, box, make_runner
from uav_perception.detection.detector import DetectorConfig, ObjectDetector
from uav_perception.schema import Detection, MovingStatus, ObjectClass


def _vehicle(x, confidence):
    return Detection(
        cls=ObjectClass.TASIT, box=box(x, 10, x + 40, 50), confidence=confidence, moving_status=MovingStatus.SABIT
    )


def test_vehicle_without_track_stays_in_output_once():
    """ByteTrack dusuk guvenli ya da yeni tasita iz acmayabilir; tespit yine de kaybolmamali."""

    class OnlyConfident:
        def update(self, sira_no, vehicles):
            kept = [d for d in vehicles if d.confidence >= 0.5]
            for i, det in enumerate(kept):
                det.track_id = i
            return kept

    runner = make_runner([[_vehicle(10, 0.9), _vehicle(100, 0.3)]])
    runner.tracker = OnlyConfident()
    prediction = runner.process_frame(_frame(1), np.zeros((240, 320, 3), np.uint8))
    assert sorted(d.confidence for d in prediction.detected_objects) == [0.3, 0.9]


def test_detector_passes_inference_size(monkeypatch, tmp_path):
    seen = {}

    class FakeYolo:
        def __init__(self, path):
            pass

        def predict(self, image, **kwargs):
            seen.update(kwargs)
            return []

    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=FakeYolo))
    weights = tmp_path / "m.pt"
    weights.write_bytes(b"")
    ObjectDetector(DetectorConfig(model_path=str(weights), imgsz=960)).detect(np.zeros((8, 8, 3), np.uint8))
    assert seen["imgsz"] == 960
