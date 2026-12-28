"""Cikarim ayarlarini (cozunurluk, parcalama) AYNI olcutle karsilastirir.

Her ayar "imgsz" ya da "imgsz:SUTUNxSATIR" bicimindedir. Parcali ayarda tam goruntu de islenir.
Ayar secimi yalniz dogrulama kumesinde yapilir (--data varsayilani).

Kullanim:
    python scripts/evaluate_inference.py --model models/yolo11n_visdrone_v2.pt --device 0 \
        --configs 640 960 640:2x2 --out-json docs/insan_deneyleri.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import torch
import yaml
from torchvision.ops import batched_nms

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.detection.tiling import cut_by_tile, tile_windows  # noqa: E402

NAMES = ("Tasit", "Insan", "UAP", "UAI")
MIN_CONF = 0.001  # AP icin butun egri gerekir


def parse_config(text: str) -> tuple[int, int, int]:
    size, _, grid = text.partition(":")
    cols, rows = (int(v) for v in grid.split("x")) if grid else (1, 1)
    return int(size), cols, rows


def predict(model, image, config, device, nms_iou, max_det) -> torch.Tensor:
    """n x 6: x1 y1 x2 y2 guven sinif."""
    imgsz, cols, rows = config
    height, width = image.shape[:2]
    windows = [(0, 0, width, height)]
    if cols * rows > 1:
        windows += tile_windows(width, height, cols, rows)
    parts = []
    for window in windows:
        x1, y1, x2, y2 = window
        found = model.predict(
            image[y1:y2, x1:x2], imgsz=imgsz, conf=MIN_CONF, iou=0.7, max_det=max_det, device=device, verbose=False
        )[0].boxes.data.cpu().clone()
        found[:, [0, 2]] += x1
        found[:, [1, 3]] += y1
        parts.append(found[~torch.from_numpy(cut_by_tile(found[:, :4].numpy(), window, width, height))])
    boxes = torch.cat(parts)
    if len(windows) > 1:
        boxes = boxes[batched_nms(boxes[:, :4], boxes[:, 4], boxes[:, 5], nms_iou)]
    return boxes[boxes[:, 4].argsort(descending=True)][:max_det]


def read_truth(label: Path, width: int, height: int) -> torch.Tensor:
    text = label.read_text(encoding="utf-8").split() if label.exists() else []
    rows = torch.tensor([float(v) for v in text]).reshape(-1, 5).unique(dim=0)
    centre, size = rows[:, 1:3], rows[:, 3:5]
    scale = torch.tensor([width, height, width, height])
    return torch.cat([rows[:, :1], torch.cat([centre - size / 2, centre + size / 2], 1) * scale], 1)


def match(found: torch.Tensor, truth: torch.Tensor) -> tuple[np.ndarray, ...]:
    """Bir goruntunun AP istatistigi. found: predict ciktisi, truth: sinif x1 y1 x2 y2."""
    from ultralytics.engine.validator import BaseValidator
    from ultralytics.utils.metrics import box_iou

    correct = torch.zeros(len(found), 10, dtype=torch.bool)
    if len(found) and len(truth):
        matcher = SimpleNamespace(iouv=torch.linspace(0.5, 0.95, 10))
        correct = BaseValidator.match_predictions(
            matcher, found[:, 5], truth[:, 0], box_iou(truth[:, 1:], found[:, :4])
        )
    return correct.numpy(), found[:, 4].numpy(), found[:, 5].numpy(), truth[:, 0].numpy()


def average_precision(stats: list[tuple[np.ndarray, ...]]) -> dict:
    from ultralytics.utils.metrics import ap_per_class

    _, _, p, r, _, ap, classes, *_ = ap_per_class(*(np.concatenate(s) for s in zip(*stats)))
    return {
        "mAP50": round(float(ap[:, 0].mean()), 4),
        "mAP50_95": round(float(ap.mean()), 4),
        "siniflar": {
            NAMES[int(c)]: {"mAP50": round(float(ap[i, 0]), 4), "mAP50_95": round(float(ap[i].mean()), 4),
                            "P": round(float(p[i]), 4), "R": round(float(r[i]), 4)}
            for i, c in enumerate(classes)
        },
    }


def evaluate(model, images, config, args) -> dict:
    stats, elapsed = [], 0.0
    for path in images:
        image = cv2.imread(str(path))
        truth = read_truth(Path(str(path).replace("images", "labels")).with_suffix(".txt"), image.shape[1], image.shape[0])
        start = time.perf_counter()
        found = predict(model, image, config, args.device, args.nms_iou, args.max_det)
        elapsed += time.perf_counter() - start
        stats.append(match(found, truth))
    return {**average_precision(stats), "ms_goruntu": round(1000 * elapsed / len(images), 1)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--configs", nargs="+", required=True)
    parser.add_argument("--data", default="data/processed/yolo/visdrone_real/dataset.yaml")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--nms-iou", type=float, default=0.5, help="parcalari birlestirme esigi")
    parser.add_argument("--max-det", type=int, default=300)
    parser.add_argument("--out-json", required=True, help="varsa sonuc eklenir")
    args = parser.parse_args()

    from ultralytics import YOLO

    data = yaml.safe_load(Path(args.data).read_text(encoding="utf-8"))
    images = sorted(p for p in (Path(data["path"]) / data["val"]).iterdir() if p.suffix.lower() in (".jpg", ".png"))
    model = YOLO(args.model)
    out = Path(args.out_json)
    results = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []
    for text in args.configs:
        row = {"model": Path(args.model).name, "veri": args.data, "goruntu": len(images), "ayar": text,
               "nms_iou": args.nms_iou, "max_det": args.max_det, **evaluate(model, images, parse_config(text), args)}
        print(json.dumps(row), flush=True)
        results.append(row)
        out.write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
