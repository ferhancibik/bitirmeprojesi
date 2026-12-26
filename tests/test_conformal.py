import math

import numpy as np
import pytest

from uav_perception.reliability.conformal import Threshold, calibrate, decide, evaluate


def _draw(rng, n):
    scores = rng.uniform(size=n)
    losses = (rng.uniform(size=n) < 1 - scores).astype(float)
    return scores, losses


def test_threshold_matches_direct_search():
    """Hizli cozum, tanimin dogrudan taranmasiyla ayni esigi vermeli."""
    rng = np.random.default_rng(1)
    for n in (9, 20, 57):
        for alpha in (0.1, 0.25):
            s, loss = _draw(rng, n)
            s = np.round(s, 1)  # esit puanlar da sinansin
            ok = [
                t for t in [-math.inf, *sorted(set(s))]
                if (np.sum(loss * (s > t)) + 1) / (n + 1) <= alpha + 1e-12
            ]
            assert calibrate(s, loss, alpha).for_group(None) == min(ok)


def test_expected_risk_is_controlled():
    rng = np.random.default_rng(42)
    risks = []
    for _ in range(1000):
        threshold = calibrate(*_draw(rng, 50), alpha=0.1)
        risks.append(evaluate(*_draw(rng, 1000), threshold).risk)
    standard_error = np.std(risks) / math.sqrt(len(risks))
    assert np.mean(risks) <= 0.1 + 2 * standard_error
    assert np.mean(risks) > 0.07  # asiri temkinli olup garantiyi bosuna saglamiyor


def test_too_few_samples_always_abstains():
    """alpha=0.1 icin en az 9 birim gerekir: 1/(n+1) <= alpha."""
    assert calibrate([0.9] * 8, [0.0] * 8, alpha=0.1).for_group(None) == math.inf
    assert calibrate([0.9] * 9, [0.0] * 9, alpha=0.1).for_group(None) == -math.inf


def test_units_count_flights_not_frames():
    scores, losses = np.full(500, 0.9), np.zeros(500)
    by_frame = calibrate(scores, losses, alpha=0.1)
    by_flight = calibrate(scores, losses, alpha=0.1, units=np.repeat(np.arange(5), 100))
    assert decide(0.95, by_frame) == "karar"
    assert decide(0.95, by_flight) == "cekin"
    assert by_flight.groups["_hepsi"].n_units == 5


def test_groups_are_calibrated_separately_and_unknown_group_abstains():
    rng = np.random.default_rng(3)
    s = rng.uniform(size=400)
    groups = np.repeat(["IYI", "ZAYIF"], 200)
    losses = np.where(groups == "IYI", 0.0, (rng.uniform(size=400) < 0.5).astype(float))
    threshold = calibrate(s, losses, alpha=0.1, groups=groups)
    assert threshold.for_group("IYI") < threshold.for_group("ZAYIF")
    assert decide(1.0, threshold, "ORTA") == "cekin"


def test_risk_and_selective_risk_are_distinguished():
    threshold = calibrate([0.1] * 20, [1.0] * 20, alpha=0.1)
    report = evaluate([0.9, 0.9, 0.0, 0.0], [1.0, 0.0, 1.0, 1.0], threshold)
    assert report.risk == pytest.approx(0.25)
    assert report.selective_risk == pytest.approx(0.5)
    assert report.abstention_rate == pytest.approx(0.5)


def test_save_load_keeps_infinite_thresholds(tmp_path):
    threshold = calibrate([0.5] * 40, [0.0] * 40, alpha=0.1, groups=["IYI"] * 35 + ["ZAYIF"] * 5)
    threshold.save(tmp_path / "esik.json")
    assert Threshold.load(tmp_path / "esik.json") == threshold


@pytest.mark.parametrize(
    "scores, losses, alpha",
    [([], [], 0.1), ([0.5], [0.0, 1.0], 0.1), ([0.5], [2.0], 0.1), ([0.5], [0.0], 0.0), ([math.nan], [0.0], 0.1)],
)
def test_invalid_input_is_rejected(scores, losses, alpha):
    with pytest.raises(ValueError):
        calibrate(scores, losses, alpha)
