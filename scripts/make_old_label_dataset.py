"""A1: duzeltme ONCESI etiket kuralini yeniden kurar (bisiklet, uc tekerlekli ve motosiklet disarida).

Eski agirlik (yolov10n.pt) elde olmadigi icin etiket duzeltmesinin etkisi, ayni egitim iki etiketle
yinelenerek olculur. Goruntuler kopyalanmaz, sabit baglanir (hard link); yalniz etiketler farklidir.

Kullanim:
    py scripts/make_old_label_dataset.py --out data/processed/yolo/visdrone_eski_etiket
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import cv2
import yaml

from prepare_yolo_dataset_real import CLASS_NAMES, to_yolo_line

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {3, 7, 8, 10}  # bicycle, tricycle, awning-tricycle, motor


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    out = Path(parser.parse_args().out)
    source = ROOT / "data" / "processed" / "yolo" / "visdrone_real" / "images"
    for split in ("train", "val"):
        labels = json.loads((ROOT / "data" / "processed" / f"visdrone_{split}_4class" / "labels_4class.json").read_text(encoding="utf-8"))
        images_out, labels_out = out / "images" / split, out / "labels" / split
        images_out.mkdir(parents=True, exist_ok=True)
        labels_out.mkdir(parents=True, exist_ok=True)
        kept = total = 0
        for path in sorted((source / split).glob("*.jpg")):
            if not (images_out / path.name).exists():
                os.link(path, images_out / path.name)
            boxes = labels.get(path.stem, [])
            old = [b for b in boxes if b["source_category"] not in EXCLUDED]
            total, kept = total + len(boxes), kept + len(old)
            lines = []
            if old:
                height, width = cv2.imread(str(path)).shape[:2]
                lines = [to_yolo_line(b["cls"], b, width, height) for b in old]
            (labels_out / f"{path.stem}.txt").write_text("".join(lines), encoding="utf-8")
        print(f"{split}: {total} kutudan {kept} kaldi")
    (out / "dataset.yaml").write_text(yaml.safe_dump({
        "path": str(out.resolve()), "train": "images/train", "val": "images/val",
        "names": dict(enumerate(CLASS_NAMES))}), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
