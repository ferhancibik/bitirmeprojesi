"""Goruntu grubu kanit sinirlarini VAL goruntulerinden ayarlar.

Kural (her olcu icin):
  good = temiz goruntulerin %90'inin gectigi deger (temiz kare cezalandirilmasin)
  bad  = ilgili bozulmanin 4. siddetindeki ortanca deger (agir bozulma 0 puan alsin)
Iki dagilim ayrismiyorsa olcu yazilmaz, varsayilan sinir kalir.

calib/test goruntuleri KULLANILMAMALIDIR (bkz. docs/veri_bolunmesi.md). Tespit, geometri ve
takip gostergeleri tek tek fotograftan ayarlanamaz; onlar icin model ve video gerekir.

Kullanim:
    py scripts/fit_evidence_limits.py --images data/raw/VisDrone2019-DET-val/images \
        --out config/evidence_limits.json
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.data_splits import list_images  # noqa: E402
from uav_perception.degradation import degrade  # noqa: E402
from uav_perception.quality import jpeg_blockiness, laplacian_variance, noise_sigma  # noqa: E402
from uav_perception.reliability.evidence import DEFAULT_LIMITS, light_contrast_deviation  # noqa: E402

SEVERE_LEVEL = 4
MIN_IMAGES = 30
MEASURES = {
    "netlik": (laplacian_variance, ("blur", "motion")),
    "isik_kontrast_sapmasi": (light_contrast_deviation, ("lowlight", "fog")),
    "gurultu_sigma": (noise_sigma, ("noise",)),
    "jpeg_blok_izi": (jpeg_blockiness, ("jpeg",)),
}


def fit_limits(images: list[np.ndarray]) -> dict[str, dict[str, float]]:
    """Gri goruntulerden ayrisan olculer icin {"bad", "good"} sinirlari."""
    fitted = {}
    for name, (measure, kinds) in MEASURES.items():
        higher_is_better = DEFAULT_LIMITS[name].good > DEFAULT_LIMITS[name].bad
        clean = [measure(g) for g in images]
        severe = [measure(degrade(g, kind, SEVERE_LEVEL, seed=i)) for i, g in enumerate(images) for kind in kinds]
        good = float(np.percentile(clean, 10 if higher_is_better else 90))
        bad = float(np.median(severe))
        if (good > bad) == higher_is_better and good != bad:
            fitted[name] = {"bad": bad, "good": good}
    return fitted


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--images", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-images", type=int, default=200)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    paths = list_images(args.images)
    if len(paths) > args.max_images:
        paths = random.Random(args.seed).sample(paths, args.max_images)
    images = [g for g in (cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) for p in paths) if g is not None]
    if len(images) < MIN_IMAGES:
        print(f"En az {MIN_IMAGES} okunabilir goruntu gerekir, bulunan: {len(images)}")
        return 1
    fitted = fit_limits(images)
    for name in MEASURES:
        print(f"{name:<24}", fitted.get(name, "AYRISMADI, varsayilan sinir kaliyor"))
    Path(args.out).write_text(json.dumps(fitted, indent=2), encoding="utf-8")
    print(f"{len(images)} goruntu -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
