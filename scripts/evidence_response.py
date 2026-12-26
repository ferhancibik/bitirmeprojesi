"""Goruntu grubu puaninin bozulmaya tepkisini cok goruntude olcer: varsayilan ve ayarli sinirlar.

`fit_evidence_limits.py` ayni --max-images ve --seed ile hangi goruntuleri kullandiysa onlar
DISLANIR; olcum ayarda gorulmemis val goruntulerindedir.

Kullanim:
    py scripts/evidence_response.py --images data/raw/VisDrone2019-DET-val/images \
        --limits config/evidence_limits.json
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.data_splits import list_images  # noqa: E402
from uav_perception.degradation import KINDS, MAX_LEVEL, degrade  # noqa: E402
from uav_perception.quality import laplacian_variance  # noqa: E402
from uav_perception.reliability.evidence import (  # noqa: E402
    DEFAULT_LIMITS,
    FrameContext,
    collect,
    load_limits,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--images", required=True)
    parser.add_argument("--limits", required=True)
    parser.add_argument("--max-images", type=int, default=200, help="ayarda kullanilan sayi")
    parser.add_argument("--eval-images", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    paths = list_images(args.images)
    fitted_on = set(random.Random(args.seed).sample(paths, min(args.max_images, len(paths))))
    held_out = [p for p in paths if p not in fitted_on]
    if not held_out:
        print("Ayarda kullanilmayan goruntu kalmadi")
        return 1
    held_out = random.Random(args.seed + 1).sample(held_out, min(args.eval_images, len(held_out)))
    grays = [g for g in (cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) for p in held_out) if g is not None]
    configs = {"varsayilan": DEFAULT_LIMITS, "ayarli": load_limits(args.limits)}
    scores: dict[tuple[str, str, int], list[float]] = {}
    for i, gray in enumerate(grays):
        for kind in KINDS:
            for level in range(MAX_LEVEL + 1):
                ctx = FrameContext(gray=degrade(gray, kind, level, seed=i), detections=[])
                for name, limits in configs.items():
                    scores.setdefault((name, kind, level), []).append(collect(ctx, limits).to_dimensions()[0])

    print(f"{len(grays)} goruntu (ayarda kullanilmadi)")
    print("Hucre: ortanca puan / IYI olmayan (puan < 2/3) kare orani")
    for name in configs:
        print(f"\n{name}\n{'tur':<10}" + "".join(f"{lv:>12}" for lv in range(MAX_LEVEL + 1)))
        for kind in KINDS:
            cells = (np.array(scores[name, kind, lv]) for lv in range(MAX_LEVEL + 1))
            print(f"{kind:<10}" + "".join(f"{np.median(c):>7.2f}/%{(c < 2 / 3).mean() * 100:<3.0f}" for c in cells))
    sharp = [laplacian_variance(g) for g in grays]
    print("\ntemiz netlik yuzdelikleri (1/5/10/50):", np.percentile(sharp, [1, 5, 10, 50]).round(4))
    print(f"temiz karede netlik < 0.01: %{(np.array(sharp) < 0.01).mean() * 100:.0f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
