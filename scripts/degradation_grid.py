"""Bozulma katalogunun goruntu izgarasini uretir ve kanit notunun tepkisini yazar.

Kullanim (once scripts/make_demo_session.py ya da kendi goruntunuz):
    py scripts/degradation_grid.py --image ornek.jpg --out docs/bozulma_katalogu.jpg
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.degradation import KINDS, MAX_LEVEL, degrade  # noqa: E402
from uav_perception.reliability.evidence import FrameContext, collect  # noqa: E402

CELL_WIDTH = 240


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    image = cv2.imread(args.image)
    if image is None:
        print(f"Goruntu okunamadi: {args.image}")
        return 1

    rows = []
    print("goruntu grubu puani (0 kotu, 1 iyi)")
    print(f"{'tur':<10}" + "".join(f"{lv:>8}" for lv in range(MAX_LEVEL + 1)))
    for kind in KINDS:
        cells, scores = [], []
        for level in range(MAX_LEVEL + 1):
            out = degrade(image, kind, level)
            gray = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY)
            scores.append(collect(FrameContext(gray=gray, detections=[])).to_dimensions()[0])
            height = round(out.shape[0] * CELL_WIDTH / out.shape[1])
            cell = cv2.resize(out, (CELL_WIDTH, height), interpolation=cv2.INTER_AREA)
            cv2.rectangle(cell, (0, 0), (95, 18), (0, 0, 0), -1)
            cv2.putText(cell, f"{kind} {level}", (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
            cells.append(cell)
        rows.append(np.hstack(cells))
        print(f"{kind:<10}" + "".join(f"{s:>8.2f}" for s in scores))
    if not cv2.imwrite(args.out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85]):
        print(f"Yazilamadi: {args.out}")
        return 1
    print(f"Yazildi: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
