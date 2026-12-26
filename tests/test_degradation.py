import cv2
import numpy as np
import pytest

from uav_perception.degradation import KINDS, LEVELS, MAX_LEVEL, degrade


@pytest.fixture(scope="module")
def image():
    rng = np.random.default_rng(0)
    canvas = np.full((160, 200, 3), 110, np.uint8)
    for _ in range(40):
        x, y = int(rng.integers(0, 180)), int(rng.integers(0, 140))
        color = tuple(int(c) for c in rng.integers(20, 200, 3))
        cv2.rectangle(canvas, (x, y), (x + 18, y + 14), color, -1)
    return canvas


def test_every_kind_has_all_levels():
    assert len(KINDS) == 6
    assert all(len(values) == MAX_LEVEL for values in LEVELS.values())


@pytest.mark.parametrize("kind", KINDS)
def test_level_zero_is_identity_and_input_is_untouched(image, kind):
    original = image.copy()
    assert np.array_equal(degrade(image, kind, 0), image)
    out = degrade(image, kind, 3)
    assert out.shape == image.shape and out.dtype == np.uint8
    assert np.array_equal(image, original)


@pytest.mark.parametrize("kind", KINDS)
def test_same_seed_is_deterministic(image, kind):
    assert np.array_equal(degrade(image, kind, 4, seed=7), degrade(image, kind, 4, seed=7))


@pytest.mark.parametrize("kind", KINDS)
def test_damage_grows_with_level(image, kind):
    errors = [np.mean((degrade(image, kind, lv).astype(float) - image) ** 2) for lv in range(MAX_LEVEL + 1)]
    assert all(a < b for a, b in zip(errors, errors[1:])), errors


@pytest.mark.parametrize("kind", KINDS)
def test_grayscale_is_supported(image, kind):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    assert degrade(gray, kind, 2).shape == gray.shape


@pytest.mark.parametrize("kind, level", [("yagmur", 1), ("blur", 6), ("blur", -1), ("blur", 1.5)])
def test_invalid_arguments(image, kind, level):
    with pytest.raises(ValueError):
        degrade(image, kind, level)
