"""AB-15: kanit vektoru, model guveninin otesinde bilgi tasiyor mu?

Tek tek fotografta 13 gostergeden yalniz goruntu grubu olculur (netlik ve duzeltmeleri, isik,
ortalama guven); geometri ve takip icin etiketli video gerekir. Deney bu yuzden KISMIDIR.

Her goruntuye tohumla bir kosul atanir: temiz ya da 6 turden biri, seviye 1-3. Ayni lojistik
regresyon calib'de egitilir, test'te olculur; tek degisken girdidir.
Hedefler: (tespit) tespit yanlis mi, (kare) karenin F1'i calib medyaninin altinda mi.
Kollar: A guven, B guven + goruntu gostergeleri, C guven + tek boyuta indirgenmis goruntu puani.

OLCUT (kosudan once yazildi): AUC farki B - A'nin dizi bootstrap %95 araligi 0'in ustundeyse
gostergeler ek bilgi tasir. Fark 0,01'den kucukse "istatistiksel ama onemsiz" yazilir.

Kullanim:
    .venv/Scripts/python scripts/ablation_evidence.py --device 0 --out runs/ablation/ab15_kanit/sonuc.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml
from scipy.optimize import minimize
from scipy.stats import rankdata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.degradation import KINDS, degrade  # noqa: E402
from uav_perception.quality import jpeg_blockiness, laplacian_variance, noise_sigma  # noqa: E402
from uav_perception.reliability.detection_risk import false_positive_losses, read_ignored_regions  # noqa: E402
from uav_perception.reliability.evidence import FrameContext, collect, light_contrast_deviation, load_limits  # noqa: E402

SEED = 42
BOX = ("top_left_x", "top_left_y", "bottom_right_x", "bottom_right_y")
# Sutunlar: 0 guven, 1 ortalama guven, 2 log netlik, 3 gurultu, 4 blok izi, 5 isik, 6 indirgenmis puan
ARMS = {"tespit": {"A": [0], "B": [0, 1, 2, 3, 4, 5], "C": [0, 6]},
        "kare": {"A": [1], "B": [1, 2, 3, 4, 5], "C": [1, 6]}}


def auc(score: np.ndarray, target: np.ndarray) -> float:
    ranks, positive = rankdata(score), target.sum()
    return float((ranks[target == 1].sum() - positive * (positive + 1) / 2) / (positive * (len(target) - positive)))


def fit_predict(train_x, train_y, train_units, test_x) -> np.ndarray:
    """Kareli terimli, dizi basina esit agirlikli lojistik regresyon; dogrusal puan dondurur."""
    mean, std = train_x.mean(0), train_x.std(0) + 1e-9

    def expand(x):
        z = np.clip((x - mean) / std, -4, 4)
        return np.column_stack([np.ones(len(z)), z, z**2])

    x, sign = expand(train_x), 2 * train_y - 1
    _, unit, count = np.unique(train_units, return_inverse=True, return_counts=True)
    weight = 1 / count[unit] / len(count)

    def loss(w):
        margin = sign * (x @ w)
        slope = -sign * weight / (1 + np.exp(np.clip(margin, -50, 50)))
        ridge = np.r_[0, w[1:]]
        return weight @ np.logaddexp(0, -margin) + 1e-3 * ridge @ ridge, x.T @ slope + 2e-3 * ridge

    return expand(test_x) @ minimize(loss, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B").x


def extract(model, items, raw: Path, labels: dict, detection: dict, device, limits, predict) -> dict:
    rng = np.random.default_rng(SEED)
    rows, frames = [], []
    for index, item in enumerate(items):
        kind = [None, *KINDS][rng.integers(0, len(KINDS) + 1)]
        level = int(rng.integers(1, 4))
        image = cv2.imread(str(raw / "images" / item["file"]))
        if kind:
            image = degrade(image, kind, level, seed=SEED + index)
        found = predict(model, image, (detection["imgsz"], 1, 1), device,
                        detection["iou_merge_threshold"], detection["max_det"])
        kept = found[found[:, 4] > detection["conf_threshold"]].numpy()
        stem = Path(item["file"]).stem
        truth = labels.get(stem, [])
        losses = false_positive_losses(
            kept[:, :4], kept[:, 5], kept[:, 4],
            np.array([[t[k] for k in BOX] for t in truth], float).reshape(-1, 4),
            np.array([t["cls"] for t in truth], float), read_ignored_regions(raw / "annotations" / f"{stem}.txt"))
        valid = ~np.isnan(losses)
        if not truth:
            continue
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        mean_conf = float(kept[valid, 4].mean()) if valid.any() else 0.0
        shared = [mean_conf, np.log(laplacian_variance(gray) + 1e-7), noise_sigma(gray), jpeg_blockiness(gray),
                  light_contrast_deviation(gray), collect(FrameContext(gray=gray, detections=[]), limits).to_dimensions()[0]]
        f1 = 2 * float((losses[valid] == 0).sum()) / (valid.sum() + len(truth))
        frames.append((0.0, *shared, f1, item["sequence"]))
        rows += [(s, *shared, v, item["sequence"]) for s, v in zip(kept[valid, 4], losses[valid])]
        if index % 200 == 0:
            print(index, len(items), flush=True)
    return {name: (np.array([r[:7] for r in data], float), np.array([r[7] for r in data], float),
                   np.array([r[8] for r in data])) for name, data in (("tespit", rows), ("kare", frames))}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--max-images", type=int, help="yalniz kod denemesi icin")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    from ultralytics import YOLO

    from evaluate_inference import predict

    detection = yaml.safe_load((ROOT / "config/default.yaml").read_text(encoding="utf-8"))["detection"]
    splits = json.loads((ROOT / "data/splits/visdrone.json").read_text(encoding="utf-8"))["splits"]
    labels = json.loads((ROOT / "data/processed/visdrone_testdev_4class/labels_4class.json").read_text(encoding="utf-8"))
    model = YOLO(str(ROOT / detection["model_path"]))
    calib, test = (extract(model, splits[n][: args.max_images], ROOT / "data/raw/VisDrone2019-DET-test-dev", labels,
                           detection, args.device, load_limits(ROOT / "config/evidence_limits.json"), predict)
                   for n in ("calib", "test"))
    result = {"tohum": SEED, "model": detection["model_path"], "imgsz": detection["imgsz"]}
    for target, arms in ARMS.items():
        (cx, cy, cu), (tx, ty, tu) = calib[target], test[target]
        if target == "kare":
            median = np.median(cy)
            cy, ty = (cy < median).astype(float), (ty < median).astype(float)
        scores = {arm: fit_predict(cx[:, c], cy, cu, tx[:, c]) for arm, c in arms.items()}
        positions = [np.flatnonzero(tu == u) for u in np.unique(tu)]
        rng = np.random.default_rng(SEED)
        draws = [np.concatenate([positions[i] for i in rng.integers(0, len(positions), len(positions))]) for _ in range(500)]
        boot = {arm: np.array([auc(s[d], ty[d]) for d in draws]) for arm, s in scores.items()}
        entry = {"ornek": len(ty), "dizi": len(positions), "hata_orani": round(float(ty.mean()), 4), "kollar": {}}
        for arm, s in scores.items():
            entry["kollar"][arm] = {"AUC": round(auc(s, ty), 4)}
            if arm != "A":
                low, high = np.quantile(boot[arm] - boot["A"], (0.025, 0.975))
                entry["kollar"][arm] |= {"fark": round(auc(s, ty) - auc(scores["A"], ty), 4),
                                         "aralik": [round(float(low), 4), round(float(high), 4)]}
        result[target] = entry
    print(json.dumps(result, indent=1))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
