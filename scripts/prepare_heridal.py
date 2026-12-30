"""AB-5: HERIDAL arsivinden (keras-retinanet VOC surumu) Insan sinifi icin YOLO verisi uretir.

Arsiv diske acilmaz; goruntuler zip icinden okunur. 4000x3000 goruntuler 3x3 parcaya bolunur, cunku
640 piksele kucultulen tam goruntude ~60 piksellik insan ~10 piksele iner.

Bu surumde test goruntulerinin cogu egitimde de vardir. Test kumesi oldugu gibi kalir; test
goruntusune benzeyen (kucuk gri kopyalarin korelasyonu > --similarity) egitim goruntuleri ATILIR.

Kullanim:
    python scripts/prepare_heridal.py --zip data/raw/heridal_zip/heridal.zip --out data/processed/yolo/heridal
"""

from __future__ import annotations

import argparse
import json
import random
import threading
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "heridal_keras_retinanet_voc/"
NAMES = {0: "Tasit", 1: "Insan", 2: "UAP", 3: "UAI"}
GRID = 3
_local = threading.local()


def tile_boxes(boxes, x0: int, y0: int, width: int, height: int, min_visible: float = 0.5) -> list[str]:
    """Parcaya dusen kutularin YOLO satirlari; alaninin min_visible'dan azi gorunen kutu atilir."""
    lines = []
    for x1, y1, x2, y2 in boxes:
        cx1, cy1 = max(x1, x0), max(y1, y0)
        cx2, cy2 = min(x2, x0 + width), min(y2, y0 + height)
        area = (x2 - x1) * (y2 - y1)
        if cx2 <= cx1 or cy2 <= cy1 or area <= 0 or (cx2 - cx1) * (cy2 - cy1) < min_visible * area:
            continue
        lines.append(f"1 {((cx1 + cx2) / 2 - x0) / width:.6f} {((cy1 + cy2) / 2 - y0) / height:.6f} "
                     f"{(cx2 - cx1) / width:.6f} {(cy2 - cy1) / height:.6f}\n")
    return lines


def similar_to_test(train: np.ndarray, test: np.ndarray, threshold: float) -> tuple[np.ndarray, np.ndarray]:
    """Normallestirilmis satir vektorleri icin (egitim maskesi, test maskesi): karsi kumede benzeri var mi."""
    corr = train @ test.T / train.shape[1]
    return corr.max(1) > threshold, corr.max(0) > threshold


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--similarity", type=float, default=0.9)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    out = Path(args.out)
    archive = zipfile.ZipFile(args.zip)
    files = set(archive.namelist())
    cv2.setNumThreads(1)

    def read(name: str) -> bytes:
        if not hasattr(_local, "zip"):
            _local.zip = zipfile.ZipFile(args.zip)
        return _local.zip.read(PREFIX + name)

    def thumbnail(stem: str) -> np.ndarray:
        gray = cv2.imdecode(np.frombuffer(read(f"JPEGImages/{stem}.jpg"), np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_8)
        vector = cv2.resize(gray, (64, 48), interpolation=cv2.INTER_AREA).astype(np.float32).ravel()
        return (vector - vector.mean()) / (vector.std() + 1e-6)

    def write_tiles(job: tuple[str, str]) -> tuple[int, int]:
        split, stem = job
        root = ET.fromstring(read(f"Annotations/{stem}.xml"))
        boxes = [tuple(float(o.find("bndbox").findtext(k)) for k in ("xmin", "ymin", "xmax", "ymax"))
                 for o in root.findall("object")]
        # EXIF donusu uygulanmaz: etiketler ham piksel duzenindedir
        image = cv2.imdecode(np.frombuffer(read(f"JPEGImages/{stem}.jpg"), np.uint8),
                             cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
        rows, cols = np.linspace(0, image.shape[0], GRID + 1, dtype=int), np.linspace(0, image.shape[1], GRID + 1, dtype=int)
        tiles = []
        for r in range(GRID):
            for c in range(GRID):
                x0, y0, w, h = int(cols[c]), int(rows[r]), int(cols[c + 1] - cols[c]), int(rows[r + 1] - rows[r])
                tiles.append((f"{stem}_{r}{c}", image[y0:y0 + h, x0:x0 + w], tile_boxes(boxes, x0, y0, w, h)))
        if split == "train":  # insanli parcalarin hepsi + bir bos parca; testte parcalarin tamami kalir
            empty = [t for t in tiles if not t[2]]
            tiles = [t for t in tiles if t[2]] + random.Random(f"{args.seed}{stem}").sample(empty, min(1, len(empty)))
        for name, pixels, lines in tiles:
            cv2.imwrite(str(out / "images" / split / f"{name}.jpg"), pixels, [cv2.IMWRITE_JPEG_QUALITY, 92])
            (out / "labels" / split / f"{name}.txt").write_text("".join(lines), encoding="utf-8")
        return len(tiles), sum(len(t[2]) for t in tiles)

    lists = {s: [k for k in read(f"ImageSets/Main/{s}.txt").decode().split() if f"{PREFIX}Annotations/{k}.xml" in files]
             for s in ("trainval", "test")}
    report = {"kaynak": {s: len(v) for s, v in lists.items()}, "esik": args.similarity}
    for split in ("train", "test"):
        for kind in ("images", "labels"):
            (out / kind / split).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        vectors = {s: np.array(list(pool.map(thumbnail, v))) for s, v in lists.items()}
        drop, leaked = similar_to_test(vectors["trainval"], vectors["test"], args.similarity)
        report["egitimde_benzeri_olan_test"] = int(leaked.sum())
        report["atilan_egitim"] = int(drop.sum())
        report["benzeri_olmayan_test"] = [k for k, m in zip(lists["test"], leaked) if not m]
        jobs = {"train": [k for k, m in zip(lists["trainval"], drop) if not m], "test": lists["test"]}
        for split, stems in jobs.items():
            counts = list(pool.map(write_tiles, [(split, k) for k in stems]))
            report[split] = {"goruntu": len(stems), "parca": sum(a for a, _ in counts), "insan": sum(b for _, b in counts)}
    visdrone = ROOT / "data" / "processed" / "yolo" / "visdrone_real" / "images"
    base = {"names": NAMES}
    (out / "visdrone_heridal.yaml").write_text(yaml.safe_dump(
        {"train": [str(visdrone / "train"), str((out / "images" / "train").resolve())], "val": str(visdrone / "val"), **base}), encoding="utf-8")
    (out / "test.yaml").write_text(yaml.safe_dump(
        {"path": str(out.resolve()), "train": "images/test", "val": "images/test", **base}), encoding="utf-8")
    (out / "ozet.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "benzeri_olmayan_test"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
