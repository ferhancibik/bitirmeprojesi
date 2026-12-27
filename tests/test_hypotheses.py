"""B5 karar olcutleri: sonuc satirlarindan hipotez karari."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from plot_hypotheses import evaluate_criteria, spearman  # noqa: E402


def _rows(strong_abstain, conformal=0.08):
    rows = []
    for kind, drop, abstain in (("blur", 0.15, strong_abstain), ("fog", 0.02, [0, 1, 2, 3, 4, 5])):
        rows += [{"deney": "H1_H2", "tur": kind, "seviye": s, "mAP50": 0.8 - drop * s,
                  "mondrian": {"cekinme": abstain[s] / 10}} for s in range(6)]
    for method, risk in (("kalibrasyonsuz", 0.3), ("konformal", conformal)):
        rows.append({"deney": "H4", "alpha": 0.1, "yontem": method, "risk": risk})
    return rows


def test_spearman_averages_ties():
    # scipy.stats.spearmanr ile ayni deger
    assert spearman(range(6), [0.4481, 0.8908, 1, 1, 1, 1]) == pytest.approx(0.8452, abs=1e-4)


def test_all_criteria_met():
    v = evaluate_criteria(_rows([0, 1, 2, 3, 4, 5]))
    assert [v[h]["karar"] for h in ("H1", "H2", "H4")] == ["dogrulandi"] * 3


def test_one_failing_kind_is_partial_and_high_risk_rejects():
    v = evaluate_criteria(_rows([5, 1, 2, 3, 4, 0], conformal=0.12))
    assert v["H1"]["karar"] == "kismen"
    assert v["H4"]["karar"] == "reddedildi"
