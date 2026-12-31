"""AB-12: ayni alpha hedefi icin esik secme yontemleri. Cikarim yapmaz, B5 tespitlerini kullanir.

Ana sonuc sabit calib/test bolmesindedir. Ek olarak calib+test dizileri yeniden bolunur: garanti
ortalama icindir, tek bolme bunu gostermez. val ile ayarli kol yeniden bolunmez, val sabittir.

Kullanim:
    .venv/Scripts/python scripts/ablation_conformal.py \
        --detections runs/experiments/h1_h2_h4/tespitler.npz --out runs/ablation/ab12_konformal/sonuc.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.reliability.conformal import (  # noqa: E402
    MARGINAL,
    GroupThreshold,
    Threshold,
    calibrate,
    evaluate,
)

FIELDS = ("scores", "losses", "units")


def risk_at(data: dict, limit: float) -> tuple[float, float]:
    rule = Threshold(0.1, {MARGINAL: GroupThreshold(float(limit), 0)})
    r = evaluate(data["scores"], data["losses"], rule, units=data["units"])
    return r.risk, abs(r.abstention_rate)


def conformal_limit(data: dict, alpha: float) -> float:
    return calibrate(data["scores"], data["losses"], alpha, units=data["units"]).for_group(None)


def smallest_limit(data: dict, alpha: float) -> float:
    """Duzeltmesiz ayar: riski alpha'yi asmayan en kucuk esik. Risk esikle azalir, ikili arama yeter."""
    grid = np.r_[-np.inf, np.unique(data["scores"])]
    low, high = 0, len(grid) - 1
    while low < high:
        middle = (low + high) // 2
        if risk_at(data, grid[middle])[0] <= alpha:
            high = middle
        else:
            low = middle + 1
    return float(grid[low])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--detections", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--repeats", type=int, default=200)
    args = parser.parse_args()
    with np.load(args.detections) as z:
        val, calib, test = ({k: z[f"{n}/{k}"] for k in FIELDS} for n in ("val", "calib", "blur0"))
    pool = {k: np.concatenate([calib[k], test[k]]) for k in FIELDS}
    names, unit = np.unique(pool["units"], return_inverse=True)
    n_calib = len(np.unique(calib["units"]))
    rng = np.random.default_rng(42)
    result = []
    for alpha in (0.05, 0.10, 0.20):
        limits = {"sabit_0.5": 0.5, "val_ayarli": smallest_limit(val, alpha),
                  "calib_duzeltmesiz": smallest_limit(calib, alpha), "konformal": conformal_limit(calib, alpha)}
        repeated = {"sabit_0.5": [], "calib_duzeltmesiz": [], "konformal": []}
        for _ in range(args.repeats):
            mask = np.isin(unit, rng.permutation(len(names))[:n_calib])
            a, b = ({k: v[m] for k, v in pool.items()} for m in (mask, ~mask))
            repeated["sabit_0.5"].append(risk_at(b, 0.5)[0])
            repeated["calib_duzeltmesiz"].append(risk_at(b, smallest_limit(a, alpha))[0])
            repeated["konformal"].append(risk_at(b, conformal_limit(a, alpha))[0])
        for name, limit in limits.items():
            risk, abstain = risk_at(test, limit)
            row = {"alpha": alpha, "yontem": name, "esik": round(float(limit), 4),
                   "risk": round(risk, 4), "cekinme": round(abstain, 4)}
            if name in repeated:
                values = np.array(repeated[name])
                row |= {"bolme": args.repeats, "ortalama_risk": round(float(values.mean()), 4),
                        "asma_orani": round(float((values > alpha).mean()), 4)}
            result.append(row)
            print(row, flush=True)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
