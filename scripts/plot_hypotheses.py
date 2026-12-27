"""B5: sonuc.jsonl'yi onceden yazilmis olcutlerle degerlendirir ve hipotez grafiklerini cizer.

Kullanim:
    py scripts/plot_hypotheses.py --results runs/experiments/h1_h2_h4/sonuc.jsonl --out-dir docs
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

NAMES = {"blur": "Odak bulanıklığı", "motion": "Hareket bulanıklığı", "noise": "Gürültü",
         "lowlight": "Düşük ışık", "jpeg": "JPEG", "fog": "Sis"}
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, MUTED = "#191919", "#666666"


def spearman(x, y) -> float:
    """Esitliklerde ortalama sira kullanan Spearman katsayisi."""
    def rank(values):
        _, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
        return (np.cumsum(counts) - (counts - 1) / 2)[inverse]
    return float(np.corrcoef(rank(x), rank(y))[0, 1])


def evaluate_criteria(rows: list[dict], alpha: float = 0.10) -> dict:
    """Olcutler config/experiments/h1_h2_h4.yaml'da, kosudan once yazildi."""
    kinds = {}
    for kind in dict.fromkeys(r["tur"] for r in rows if r["deney"] == "H1_H2"):
        part = sorted((r for r in rows if r.get("tur") == kind), key=lambda r: r["seviye"])
        level, ap = [r["seviye"] for r in part], np.array([r["mAP50"] for r in part])
        rho_ap = spearman(level, ap)
        rho_abstain = spearman(level, [r["mondrian"]["cekinme"] for r in part])
        kinds[kind] = {
            "rho_mAP50": round(rho_ap, 3), "rho_cekinme": round(rho_abstain, 3),
            "ortalama_kayip": round(float(np.mean(1 - ap[1:] / ap[0])), 4),
            "gecti": bool(rho_ap <= -0.9 and rho_abstain >= 0.9),
        }
    passed = sum(k["gecti"] for k in kinds.values())
    losses = [k["ortalama_kayip"] for k in kinds.values()]
    h4 = {r["yontem"]: r["risk"] for r in rows if r["deney"] == "H4" and r["alpha"] == alpha}
    return {
        "H1": {"karar": "dogrulandi" if passed == len(kinds) else "kismen" if passed else "reddedildi", "turler": kinds},
        "H2": {"karar": "dogrulandi" if max(losses) >= 2 * min(losses) else "reddedildi",
               "oran": round(max(losses) / min(losses), 2)},
        "H4": {"karar": "dogrulandi" if h4["konformal"] <= alpha < h4["kalibrasyonsuz"] else "reddedildi", "risk": h4},
    }


def draw(rows: list[dict], verdict: dict, out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED,
                         "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})
    fig, axes = plt.subplots(2, 3, figsize=(10, 6), sharex=True, sharey=True)
    for ax, kind in zip(axes.flat, NAMES):
        part = sorted((r for r in rows if r.get("tur") == kind), key=lambda r: r["seviye"])
        level = [r["seviye"] for r in part]
        for label, color, marker, values in (
            ("mAP50", BLUE, "o", [r["mAP50"] for r in part]),
            ("çekinme, Mondrian", ORANGE, "s", [r["mondrian"]["cekinme"] for r in part]),
            ("çekinme, tek eşik", AQUA, "^", [r["tek_esik"]["cekinme"] for r in part]),
        ):
            ax.plot(level, values, color=color, marker=marker, markersize=6, linewidth=2, label=label)
        ax.set_title(NAMES[kind], fontsize=11)
        ax.set_ylim(-0.02, 1.05)
        ax.grid(axis="y", alpha=0.25)
    for ax in axes[1]:
        ax.set_xlabel("bozulma seviyesi")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper center", ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out / "hipotez_h1.png", dpi=150)

    kinds = sorted(verdict["H1"]["turler"].items(), key=lambda k: k[1]["ortalama_kayip"])
    fig, ax = plt.subplots(figsize=(7, 3.2))
    values = [100 * v["ortalama_kayip"] for _, v in kinds]
    ax.barh([NAMES[k] for k, _ in kinds], values, height=0.55, color=BLUE)
    for i, value in enumerate(values):
        ax.text(value + 0.8, i, f"%{value:.0f}", va="center")
    ax.set(xlabel="mAP50 kaybı, seviye 1–5 ortalaması (%)", xlim=(0, max(values) * 1.12))
    fig.tight_layout()
    fig.savefig(out / "hipotez_h2.png", dpi=150)

    fig, ax = plt.subplots(figsize=(7, 4.2))
    h4 = [r for r in rows if r["deney"] == "H4"]
    alphas = sorted({r["alpha"] for r in h4})
    ax.plot(alphas, alphas, "--", color=INK, linewidth=1.5, label="hedef (risk = α)")
    for method, label, color, marker in (
        ("kalibrasyonsuz", "kalibrasyonsuz (0,25)", ORANGE, "s"), ("val_ayarli", "val'de ayarlı", YELLOW, "D"),
        ("sabit_0.5", "sabit 0,5", AQUA, "^"), ("konformal", "konformal", BLUE, "o"),
    ):
        risk = [next(r["risk"] for r in h4 if r["alpha"] == a and r["yontem"] == method) for a in alphas]
        ax.plot(alphas, risk, color=color, marker=marker, markersize=7, linewidth=2, label=label)
        ax.text(alphas[-1] + 0.004, risk[-1], label, va="center", fontsize=9)
    ax.set(xlabel="hedef risk α", ylabel="testte ölçülen risk", xticks=alphas, xlim=(0.04, 0.25), ylim=(0, 0.34))
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0, 0.88))
    fig.tight_layout()
    fig.savefig(out / "hipotez_h4.png", dpi=150)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    rows = [json.loads(line) for line in Path(args.results).read_text(encoding="utf-8").splitlines()]
    verdict = evaluate_criteria(rows)
    out = Path(args.out_dir)
    text = json.dumps(verdict, indent=1, ensure_ascii=False)
    (out / "hipotez_kararlari.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)
    draw(rows, verdict, out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
