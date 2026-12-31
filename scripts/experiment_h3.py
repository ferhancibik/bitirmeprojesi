"""H3 (kismi, KITTI): GPS kesintisi uzadikca konum hatasi nasil artar?

Kesinti farkli karelerde baslatilir, kesintinin d. saniyesindeki konum hatasi olculur. Tek arac
dizisidir ve parcalar ortusur; IHA ucusu yerine gecmez.

Kullanim:
    py scripts/experiment_h3.py --config config/experiments/h3_kitti.yaml --out runs/experiments/h3_kitti/sonuc.json \
        --plot docs/hipotez_h3.png
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import yaml
from eval_vo_kitti_sample import (
    BaselineVisualOdometry,
    CameraIntrinsics,
    HealthStatus,
    VisualOdometryConfig,
    load_poses,
)
from plot_hypotheses import spearman

FPS = 10


def outage_errors(images, truth, start: int, frames: int, height: float | None) -> list[float]:
    vo = BaselineVisualOdometry(
        CameraIntrinsics(fx=718.856, fy=718.856, cx=607.1928, cy=185.2157),
        VisualOdometryConfig(camera_height_m=height, ground_normal=(0.0, 1.0, 0.0), ground_roi=(0.25, 0.6, 0.75, 1.0)))
    errors = []
    for i in range(start + frames):
        healthy = i < start
        est = vo.process_frame(images[i], health_status=HealthStatus.SAGLIKLI if healthy else HealthStatus.SAGLIKSIZ,
                               gt_translation=tuple(truth[i]) if healthy else None)
        if not healthy:
            errors.append(float(np.linalg.norm(np.array([est.x, est.y, est.z]) - truth[i])))
    return errors


def plot(result: dict, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    durations = result["ayar"]["sureler_sn"]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for arm, label, color in (("taban", "Taban", "#eb6834"), ("yukseklikten_olcek", "Yükseklikten ölçek", "#2a78d6")):
        data = result["kollar"][arm]
        for row in data["hata_m"].values():
            ax.plot(durations, row, color=color, alpha=0.25, linewidth=1)
        ax.plot(durations, data["ortanca_m"], color=color, linewidth=2, marker="o", label=f"{label} (ortanca)")
        ax.annotate(f"{data['ortanca_m'][-1]:.1f} m".replace(".", ","), (durations[-1], data["ortanca_m"][-1]),
                    xytext=(8, 0), textcoords="offset points", va="center")
    ax.set(xlabel="GPS kesintisinin süresi (sn)", ylabel="Konum hatası (m)", ylim=(0, None),
           title="H3: kesinti uzadıkça konum hatası (KITTI, tek araç dizisi)")
    ax.set_xlim(durations[0] - 0.2, durations[-1] + 0.7)
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    folder = Path(config["veri"])
    truth = load_poses(folder / "poses.txt")
    images = [cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) for p in sorted(folder.glob("images/*.png"))]
    durations, starts = config["sureler_sn"], config["baslangic_kareleri"]
    result = {"ayar": config, "kollar": {}}
    for arm, height in (("taban", None), ("yukseklikten_olcek", config["kamera_yuksekligi_m"])):
        table = []
        for start in starts:
            errors = outage_errors(images, truth, start, max(durations) * FPS, height)
            table.append([errors[d * FPS - 1] for d in durations])
        median = np.median(table, axis=0)
        result["kollar"][arm] = {
            "hata_m": {str(s): [round(e, 2) for e in row] for s, row in zip(starts, table)},
            "ortanca_m": [round(float(m), 2) for m in median], "spearman": round(spearman(durations, median), 3)}
        print(arm, result["kollar"][arm], flush=True)
    result["karar"] = "dogrulandi" if result["kollar"]["taban"]["spearman"] >= config["spearman_en_az"] else "dogrulanmadi"
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(result["karar"])
    if args.plot:
        plot(result, args.plot)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
