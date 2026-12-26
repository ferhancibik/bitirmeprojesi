"""Gercek veride risk-cekinme egrisi: her alfa icin esik calib'den, olcum test'ten.

Belirsizlik araligi test dizilerinin yeniden orneklenmesiyle (bootstrap) bulunur; esik sabit
tutulur, yani calib kumesinin sansini icermez.

Kullanim:
    py scripts/plot_risk_curve.py --dump data/processed/konformal_tespitler.npz \
        --out-json docs/risk_cekinme.json --out-png docs/risk_cekinme.png
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.reliability.conformal import calibrate, evaluate  # noqa: E402

ALPHAS = np.round(np.arange(0.04, 0.301, 0.02), 2)


def unit_risks(data: dict, limit: float) -> np.ndarray:
    accepted_loss = data["losses"] * (data["scores"] > limit)
    return np.array([accepted_loss[data["units"] == u].mean() for u in np.unique(data["units"])])


def resplit(calib: dict, test: dict, alpha: float, rng, repeats: int = 1000) -> dict:
    """Garantinin konusu olan ORTALAMA risk: calib+test dizileri her tekrarda yeniden bolunur.

    Yalniz yontemi dogrular; esik secimi ya da ana sonuc icin kullanilmaz.
    """
    data = {k: np.concatenate([calib[k], test[k]]) for k in calib}
    names, unit = np.unique(data["units"], return_inverse=True)
    n_calib = len(np.unique(calib["units"]))
    risks = []
    for _ in range(repeats):
        in_calib = np.isin(unit, rng.permutation(len(names))[:n_calib])
        threshold = calibrate(data["scores"][in_calib], data["losses"][in_calib], alpha, units=unit[in_calib])
        risks.append(evaluate(
            data["scores"][~in_calib], data["losses"][~in_calib], threshold, units=unit[~in_calib]).risk)
    risks = np.array(risks)
    return {"alpha": alpha, "tekrar": repeats, "ortalama_risk": round(float(risks.mean()), 4),
            "std": round(float(risks.std()), 4), "asma_orani": round(float((risks > alpha).mean()), 4)}


def plot(rows: list[dict], path: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    alpha = [r["alpha"] for r in rows]
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4))
    left.plot(alpha, alpha, "--", color="black", label="hedef (risk = α)")
    left.plot(alpha, [r["risk"] for r in rows], "o-", color="#1b6ca8", label="testte ölçülen risk")
    left.fill_between(
        alpha, [r["risk_alt"] for r in rows], [r["risk_ust"] for r in rows], color="#1b6ca8", alpha=0.18,
        label="%95 aralık (dizi)",
    )
    left.set(xlabel="hedef α", ylabel="risk", title="Gerçekleşen risk")
    left.legend()
    right.plot(alpha, [100 * r["cekinme"] for r in rows], "o-", color="#d95f02")
    right.set(xlabel="hedef α", ylabel="çekinme (%)", title="Çekinme oranı", ylim=(0, 105))
    for ax in (left, right):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dump", required=True)
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-png", required=True)
    args = parser.parse_args()

    with np.load(args.dump) as z:
        calib, test = ({k: z[f"{n}/{k}"] for k in ("scores", "losses", "units")} for n in ("calib", "test_temiz"))
    rng = np.random.default_rng(42)
    rows = []
    for alpha in ALPHAS:
        threshold = calibrate(calib["scores"], calib["losses"], float(alpha), units=calib["units"])
        r = evaluate(test["scores"], test["losses"], threshold, units=test["units"])
        risks = unit_risks(test, threshold.for_group(None))
        means = rng.choice(risks, (5000, len(risks))).mean(axis=1)
        low, high = np.quantile(means, (0.025, 0.975))
        rows.append({
            "alpha": float(alpha), "esik": str(threshold.for_group(None)), "risk": round(r.risk, 4),
            "risk_alt": round(float(low), 4), "risk_ust": round(float(high), 4),
            "cekinme": round(abs(r.abstention_rate), 4),
        })
        print(rows[-1])
    resplits = [resplit(calib, test, a, rng) for a in (0.05, 0.10, 0.20)]
    print(*resplits, sep="\n")
    Path(args.out_json).write_text(json.dumps({"egri": rows, "yeniden_bolme": resplits}, indent=1) + "\n", encoding="utf-8", newline="\n")
    plot(rows, args.out_png)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
