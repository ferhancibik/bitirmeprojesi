import cv2
import numpy as np
import pytest

from uav_perception.io.session_simulator import DuplicateSubmissionError, LocalServerSimulator


def _write_image(path, color=(0, 0, 0)):
    img = np.full((40, 40, 3), color, dtype=np.uint8)
    cv2.imwrite(str(path), img)


def test_does_not_advance_without_acknowledgement(tmp_path):
    for i in [1, 2]:
        _write_image(tmp_path / f"{i:06d}.jpg")
    sim = LocalServerSimulator(str(tmp_path), session_id="s1")

    first = sim.current_frame()
    again = sim.current_frame()
    assert first.sira_no == again.sira_no == 1  # gonderim yapilmadan ilerlemez


def test_advances_after_acknowledgement(tmp_path):
    for i in [1, 2]:
        _write_image(tmp_path / f"{i:06d}.jpg")
    sim = LocalServerSimulator(str(tmp_path), session_id="s1")

    first = sim.current_frame()
    sim.acknowledge_submission(first)
    second = sim.current_frame()
    assert second.sira_no == 2


def test_duplicate_submission_raises(tmp_path):
    _write_image(tmp_path / "000001.jpg")
    sim = LocalServerSimulator(str(tmp_path), session_id="s1")
    frame = sim.current_frame()
    sim.acknowledge_submission(frame)
    with pytest.raises(DuplicateSubmissionError):
        sim.acknowledge_submission(frame)


def test_completed_when_all_frames_submitted(tmp_path):
    _write_image(tmp_path / "000001.jpg")
    sim = LocalServerSimulator(str(tmp_path), session_id="s1")
    frame = sim.current_frame()
    sim.acknowledge_submission(frame)
    assert sim.current_frame() is None
    assert sim.progress()["completed"] is True
