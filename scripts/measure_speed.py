"""A4: model/ayar basina kare suresi, dosya boyutu ve parametre sayisi.

Ayarlar sirayla degil DONUSUMLU olculur: bilgisayar isinip yavaslarsa hepsi esit etkilenir.
Bilgisayar baska agir is yapmazken calistirilmalidir.

Kullanim:
    .venv/Scripts/python scripts/measure_speed.py --models models/yolo11n_visdrone_v2.pt models/yolo11s_visdrone.pt \
        --configs 640 960 640:2x2 1600 --device cpu --out-json docs/model_sureleri.json
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import cv2
import numpy as np
import torch
import yaml

from evaluate_inference import parse_config, predict


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--configs", nargs="+", required=True)
    parser.add_argument("--data", default="data/processed/yolo/visdrone_real/dataset.yaml")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--images", type=int, default=12)
    parser.add_argument("--out-json", required=True, help="varsa sonuc eklenir")
    args = parser.parse_args()

    from ultralytics import YOLO

    data = yaml.safe_load(Path(args.data).read_text(encoding="utf-8"))
    paths = sorted((Path(data["path"]) / data["val"]).glob("*.jpg"))
    images = [cv2.imread(str(paths[i])) for i in np.linspace(0, len(paths) - 1, args.images).astype(int)]
    # Her (model, ayar) kendi YOLO nesnesini kullanir: boyut degisince on hazirlik yinelenmesin
    runs = {(m, c): (YOLO(m), []) for m in args.models for c in args.configs}
    for (_, config), (model, _) in runs.items():
        predict(model, images[0], parse_config(config), args.device, 0.5, 1000)  # isinma
    for image in images:
        for (_, config), (model, elapsed) in runs.items():
            start = time.perf_counter()
            predict(model, image, parse_config(config), args.device, 0.5, 1000)
            elapsed.append(1000 * (time.perf_counter() - start))
    out = Path(args.out_json)
    rows = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []
    name = torch.cuda.get_device_name(0) if args.device != "cpu" else f"CPU, {torch.get_num_threads()} is parcacigi"
    for (path, config), (_, elapsed) in runs.items():
        rows.append({
            "model": Path(path).name, "ayar": config, "aygit": name, "goruntu": len(images),
            "ms_medyan": round(float(np.median(elapsed)), 1), "ms_p90": round(float(np.quantile(elapsed, 0.9)), 1),
            "MB": round(Path(path).stat().st_size / 1e6, 1),
            "parametre": sum(p.numel() for p in YOLO(path).model.parameters()),
        })
        print(rows[-1])
    out.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
