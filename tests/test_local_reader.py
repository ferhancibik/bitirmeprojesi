import json

import cv2
import numpy as np
import pytest

from uav_perception.io.local_reader import LocalFrameSource, SequenceOrderError


def _write_image(path, color=(0, 0, 0)):
    img = np.full((60, 80, 3), color, dtype=np.uint8)
    cv2.imwrite(str(path), img)


def test_reads_frames_in_order(tmp_path):
    for i in [1, 2, 3]:
        _write_image(tmp_path / f"{i:06d}.jpg")

    source = LocalFrameSource(tmp_path)
    frames = list(source.iter_frames("sess1"))
    assert [f.sira_no for f in frames] == [1, 2, 3]
    assert all(f.session_id == "sess1" for f in frames)
    assert frames[0].image_width == 80 and frames[0].image_height == 60


def test_duplicate_sira_no_raises(tmp_path):
    _write_image(tmp_path / "000001.jpg")
    _write_image(tmp_path / "000001_dup.jpg")
    # ikisi de sira_no=1 cikarir (dosya adindaki rakamlar)
    with pytest.raises(SequenceOrderError):
        LocalFrameSource(tmp_path)


def test_meta_jsonl_is_applied(tmp_path):
    _write_image(tmp_path / "000001.jpg")
    _write_image(tmp_path / "000002.jpg")
    meta_path = tmp_path / "meta.jsonl"
    with meta_path.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps({"sira_no": 1, "health_status": 1, "gt_translation": [1.0, 2.0, 3.0]}) + "\n")
        fh.write(json.dumps({"sira_no": 2, "health_status": 0, "gt_translation": None}) + "\n")

    source = LocalFrameSource(tmp_path)
    frames = list(source.iter_frames("sess1"))
    assert frames[0].health_status is not None and int(frames[0].health_status) == 1
    assert frames[0].gt_translation == (1.0, 2.0, 3.0)
    assert int(frames[1].health_status) == 0
    assert frames[1].gt_translation is None


def test_corrupt_image_is_flagged(tmp_path):
    (tmp_path / "000001.jpg").write_bytes(b"not a real image")
    source = LocalFrameSource(tmp_path)
    frames = list(source.iter_frames("sess1"))
    assert frames[0].is_corrupt is True


def test_missing_dir_raises():
    with pytest.raises(FileNotFoundError):
        LocalFrameSource("C:/this/path/does/not/exist_xyz")
