"""Simulasyon icin zemin dokusu uretir.

Neden gercek VisDrone kareleri: gorsel odometri kose noktalarini takip eder.
Duz renkli bir Gazebo zemininde izlenecek hicbir sey yoktur, VO sifir oteleme
bulur ve deney anlamsiz cikar. Gercek havadan goruntulerden kurulan mozaik
hem gercekci doku yogunlugu hem de tekrarlanabilir bir zemin saglar.

Sinir: VisDrone kareleri egik cekimdir, tam dik (nadir) degildir. Doku olarak
kullanilmasi gorunum gercekciligi saglar, geometrik gercekcilik iddiasi tasimaz.
Bu sinir rapora yazilacaktir.
"""
from __future__ import annotations

import argparse
import random
from pathlib import Path

import cv2
import numpy as np


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", default="data/raw/VisDrone2019-DET-val/images")
    ap.add_argument("--out", default="sim/materials/zemin.png")
    ap.add_argument("--grid", type=int, default=4, help="grid x grid kare mozaik")
    ap.add_argument("--tile", type=int, default=1024, help="her karenin piksel kenari")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    src = Path(args.images)
    files = sorted(p for p in src.iterdir() if p.suffix.lower() in {".jpg", ".png"})
    if not files:
        raise SystemExit(f"goruntu bulunamadi: {src}")

    rng = random.Random(args.seed)
    secilen = rng.sample(files, min(args.grid * args.grid, len(files)))

    n, t = args.grid, args.tile
    mosaic = np.zeros((n * t, n * t, 3), dtype=np.uint8)
    for i, f in enumerate(secilen):
        img = cv2.imread(str(f))
        if img is None:
            continue
        # merkezden kare kirp, sonra olceklendir: en-boy orani bozulmasin
        h, w = img.shape[:2]
        k = min(h, w)
        y0, x0 = (h - k) // 2, (w - k) // 2
        kare = cv2.resize(img[y0 : y0 + k, x0 : x0 + k], (t, t), interpolation=cv2.INTER_AREA)
        r, c = divmod(i, n)
        mosaic[r * t : (r + 1) * t, c * t : (c + 1) * t] = kare

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), mosaic)

    gri = cv2.cvtColor(mosaic, cv2.COLOR_BGR2GRAY)
    kose = cv2.goodFeaturesToTrack(gri, maxCorners=5000, qualityLevel=0.01, minDistance=10)
    print(f"{len(secilen)} kare -> {out}  ({mosaic.shape[1]}x{mosaic.shape[0]} piksel)")
    print(f"izlenebilir kose sayisi: {0 if kose is None else len(kose)} (VO icin gereken: >500)")


if __name__ == "__main__":
    main()
