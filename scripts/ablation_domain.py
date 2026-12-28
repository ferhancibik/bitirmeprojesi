"""AB-1: COCO on-egitimli YOLO11n ile VisDrone ince ayarlisi, ayni IHA test kumesinde.

COCO siniflari bizim siniflara eslenir: person -> Insan; bicycle, car, motorcycle, bus, truck -> Tasit.
Esleme COCO kolunun lehinedir: diger siniflardaki tespitler hata sayilmaz, atilir.

Kullanim:
    .venv/Scripts/python scripts/ablation_domain.py --device 0 --out runs/ablation/ab1_alan/sonuc.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import yaml

from evaluate_inference import average_precision, match, predict, read_truth

COCO_TO_OURS = {0: 1, 1: 0, 2: 0, 3: 0, 5: 0, 7: 0}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--data", default="data/processed/yolo/visdrone_test/dataset.yaml")
    parser.add_argument("--imgsz", type=int, nargs="+", default=[640, 1600])
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    from ultralytics import YOLO

    data = yaml.safe_load(Path(args.data).read_text(encoding="utf-8"))
    paths = sorted((Path(data["path"]) / data["val"]).glob("*.jpg"))
    arms = {"A_coco": (YOLO("models/yolo11n.pt"), COCO_TO_OURS), "B_visdrone": (YOLO("models/yolo11n_visdrone_v2.pt"), None)}
    stats = {(arm, size): [] for arm in arms for size in args.imgsz}
    for path in paths:
        image = cv2.imread(str(path))
        truth = read_truth(Path(str(path).replace("images", "labels")).with_suffix(".txt"), image.shape[1], image.shape[0])
        for (arm, size), rows in stats.items():
            model, mapping = arms[arm]
            found = predict(model, image, (size, 1, 1), args.device, 0.5, 1000)
            if mapping is not None:
                found = found[[int(c) in mapping for c in found[:, 5]]]
                found[:, 5] = found.new_tensor([mapping[int(c)] for c in found[:, 5]])
            rows.append(match(found, truth))
    result = [{"kol": arm, "imgsz": size, "goruntu": len(paths), **average_precision(rows)} for (arm, size), rows in stats.items()]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(*result, sep="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
