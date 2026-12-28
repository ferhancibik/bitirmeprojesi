"""AB-3: dogruluk-sure dengesi. Test mAP50 (docs/model_matrisi.json) ve CPU suresi (docs/model_sureleri.json).

Kullanim:
    py scripts/plot_pareto.py --out-png docs/ablasyon_pareto.png
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, MUTED = "#191919", "#666666"
MODELS = {"yolo11n_visdrone_v2.pt": ("YOLO11n", "#257de0", "o"), "yolo11s_visdrone.pt": ("YOLO11s", "#f47230", "s")}

parser = argparse.ArgumentParser()
parser.add_argument("--out-png", required=True)
args = parser.parse_args()
accuracy = {(r["model"], r["ayar"]): r["mAP50"] for r in json.loads(Path("docs/model_matrisi.json").read_text("utf-8"))
            if "visdrone_test" in r["veri"]}
speed = {(r["model"], r["ayar"]): r["ms_medyan"] for r in json.loads(Path("docs/model_sureleri.json").read_text("utf-8"))
         if r["aygit"].startswith("CPU")}
fig, ax = plt.subplots(figsize=(7.5, 4.5))
for model, (name, color, marker) in MODELS.items():
    line = [(speed[model, c], accuracy[model, c]) for c in ("640", "960", "1600")]
    ax.plot(*zip(*line), color=color, marker=marker, markersize=8, linewidth=2, label=name)
    tiled = (speed[model, "640:2x2"], accuracy[model, "640:2x2"])
    ax.plot(*tiled, color=color, marker=marker, markersize=8, linestyle="", markerfacecolor="white", markeredgewidth=2)
    for config, (x, y) in zip(("640", "960", "1600", "640, parçalı"), [*line, tiled]):
        ax.annotate(config, (x, y), textcoords="offset points", xytext=(8, -13), fontsize=9, color=INK)
ax.set(xlabel="kare süresi, işlemci (ms)", ylabel="test mAP50", xlim=(0, 760), ylim=(0.44, 0.65))
ax.xaxis.label.set_color(MUTED)
ax.yaxis.label.set_color(MUTED)
ax.tick_params(colors=MUTED)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(alpha=0.25)
ax.legend(frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig(args.out_png, dpi=150)
