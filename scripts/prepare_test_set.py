"""Bolme bildirimindeki test kumesini YOLO klasorune kopyalar (yalniz son olcum icin).

Kullanim:
    py scripts/prepare_test_set.py --out data/processed/yolo/visdrone_test
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import cv2

from prepare_yolo_dataset_real import CLASS_NAMES, to_yolo_line


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="data/splits/visdrone.json")
    parser.add_argument("--images", default="data/raw/VisDrone2019-DET-test-dev/images")
    parser.add_argument("--labels", default="data/processed/visdrone_testdev_4class/labels_4class.json")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    items = json.loads(Path(args.manifest).read_text(encoding="utf-8"))["splits"]["test"]
    labels = json.loads(Path(args.labels).read_text(encoding="utf-8"))
    out = Path(args.out)
    for sub in ("images/test", "labels/test"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    boxes = 0
    for item in items:
        source = Path(args.images) / item["file"]
        height, width = cv2.imread(str(source)).shape[:2]
        shutil.copy2(source, out / "images/test" / source.name)
        lines = [to_yolo_line(b["cls"], b, width, height) for b in labels.get(source.stem, [])]
        (out / "labels/test" / f"{source.stem}.txt").write_text("".join(lines), encoding="utf-8")
        boxes += len(lines)
    names = "".join(f"  {i}: {name}\n" for i, name in enumerate(CLASS_NAMES))
    (out / "dataset.yaml").write_text(
        f"path: {out.resolve().as_posix()}\ntrain: images/test\nval: images/test\nnames:\n{names}", encoding="utf-8"
    )
    print(f"{len(items)} goruntu, {boxes} kutu -> {out / 'dataset.yaml'}")


if __name__ == "__main__":
    main()
