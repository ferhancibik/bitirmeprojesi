import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from prepare_heridal import similar_to_test, tile_boxes  # noqa: E402


def test_kutu_parca_koordinatina_cevrilir():
    assert tile_boxes([(110, 220, 130, 260)], 100, 200, 100, 100) == ["1 0.200000 0.400000 0.200000 0.400000\n"]


def test_sinirda_cogu_disarida_kalan_kutu_atilir():
    box = [(90, 0, 110, 10)]
    assert tile_boxes([(70, 0, 110, 10)], 100, 0, 100, 100) == []
    assert tile_boxes(box, 100, 0, 100, 100) == ["1 0.050000 0.050000 0.100000 0.100000\n"]


def test_disaridaki_ve_bos_kutu_atilir():
    assert tile_boxes([(0, 0, 10, 10), (150, 5, 150, 20)], 100, 0, 100, 100) == []


def test_testin_kopyasi_egitimden_atilir():
    vectors = np.random.default_rng(0).normal(size=(3, 500))
    vectors = (vectors - vectors.mean(1, keepdims=True)) / vectors.std(1, keepdims=True)
    drop, leaked = similar_to_test(vectors[:2], vectors[1:], 0.9)
    assert drop.tolist() == [False, True] and leaked.tolist() == [True, False]
