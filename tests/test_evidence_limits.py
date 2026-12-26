import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from uav_perception.degradation import KINDS, degrade
from uav_perception.quality import jpeg_blockiness, noise_sigma
from uav_perception.reliability.evidence import DEFAULT_LIMITS, FrameContext, collect, load_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fit_evidence_limits import fit_limits  # noqa: E402


def _scene(seed=0):
    """Duz zeminli, keskin kenarli sahne."""
    rng = np.random.default_rng(seed)
    canvas = np.full((240, 320), 120, np.uint8)
    for _ in range(150):
        x, y = int(rng.integers(0, 300)), int(rng.integers(0, 220))
        cv2.rectangle(canvas, (x, y), (x + 17, y + 13), int(rng.integers(10, 235)), -1)
    return canvas


def _image_score(gray):
    return collect(FrameContext(gray=gray, detections=[])).to_dimensions()[0]


def test_noise_sigma_recovers_known_noise():
    noisy = np.random.default_rng(0).normal(120, 10, (480, 640)).clip(0, 255).astype(np.uint8)
    assert noise_sigma(noisy) == pytest.approx(10, rel=0.2)
    assert noise_sigma(np.zeros((64, 64), np.uint8)) == 0.0


def test_blockiness_reacts_to_jpeg_only():
    scene = _scene()
    assert jpeg_blockiness(degrade(scene, "jpeg", 5)) > 1.0
    assert jpeg_blockiness(degrade(scene, "noise", 5)) < 0.3
    assert jpeg_blockiness(np.zeros((8, 8), np.uint8)) == 0.0


@pytest.mark.parametrize("kind", KINDS)
def test_image_group_sees_every_degradation(kind):
    """Gurultu ve JPEG eskiden en agir siddette bile tam puan aliyordu."""
    scene = _scene()
    assert _image_score(scene) > 0.9
    assert _image_score(degrade(scene, kind, 5)) < 1 / 3


def test_fit_uses_clean_and_severe_images(tmp_path):
    fitted = fit_limits([_scene(i) for i in range(6)])
    path = tmp_path / "limits.json"
    path.write_text(json.dumps(fitted), encoding="utf-8")
    limits = load_limits(path)
    assert limits["netlik"].good == fitted["netlik"]["good"]
    assert limits["iz_yasi"] == DEFAULT_LIMITS["iz_yasi"]


@pytest.mark.parametrize("content", [
    {"yok": {"bad": 0, "good": 1}},
    {"netlik": {"bad": 1, "good": 0}},
    {"netlik": {"bad": 1, "good": 1}},
])
def test_wrong_limits_are_rejected(tmp_path, content):
    path = tmp_path / "limits.json"
    path.write_text(json.dumps(content), encoding="utf-8")
    with pytest.raises(ValueError):
        load_limits(path)
