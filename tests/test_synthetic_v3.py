import random
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("PIL")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from generate_synthetic_uap_uai_v3 import compose  # noqa: E402

OBSTACLES = [((10, 10, 60, 40), 0), ((300, 200, 312, 214), 1)]


def _compose(seed):
    image = np.full((400, 600, 3), 110, np.uint8)
    return compose(random.Random(seed), image, OBSTACLES, 50.0, seed)


def test_same_seed_same_image():
    first, second = _compose(3), _compose(3)
    assert np.array_equal(first[0], second[0]) and first[1:] == second[1:]


@pytest.mark.parametrize("seed", range(20))
def test_marker_is_inside_visible_and_not_on_existing_objects(seed):
    out, cls, (x1, y1, x2, y2), added, traits = _compose(seed)
    assert cls in (2, 3)
    assert 0 <= x1 < x2 <= 600 and 0 <= y1 < y2 <= 400
    for (ox1, oy1, ox2, oy2), _ in OBSTACLES:
        assert x2 <= ox1 or ox2 <= x1 or y2 <= oy1 or oy2 <= y1
    assert np.abs(out[y1:y2, x1:x2].astype(int) - 110).max() > 20
    assert (traits["occlusion"] == "nesne") == bool(added)
    for (ax1, ay1, ax2, ay2), _ in added:
        assert x1 <= ax1 < ax2 <= x2 and y1 <= ay1 < ay2 <= y2


def test_no_free_ground_returns_none():
    image = np.zeros((100, 100, 3), np.uint8)
    assert compose(random.Random(0), image, [((0, 0, 100, 100), 0)], 50.0, 0) is None
