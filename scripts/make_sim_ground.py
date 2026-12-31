"""Simulasyon icin zemin dokusu uretir.

Neden gercek VisDrone kareleri: gorsel odometri kose noktalarini takip eder.
Duz renkli bir Gazebo zemininde izlenecek hicbir sey yoktur, VO sifir oteleme
bulur ve deney anlamsiz cikar. Gercek havadan goruntulerden kurulan mozaik
hem gercekci doku yogunlugu hem de tekrarlanabilir bir zemin saglar.

Sinir: VisDrone kareleri egik cekimdir, tam dik (nadir) degildir. Doku olarak
kullanilmasi gorunum gercekciligi saglar, geometrik gercekcilik iddiasi tasimaz.
Bu sinir rapora yazilacaktir.

Karolar bindirmeli yerlestirilip harmanlaniyor: bitisik yerlestirilseydi karo
sinirlarinda dogada bulunmayan dumduz cizgiler olusuyordu. Gorsel odometri o
cizgileri de kose sayip takip ederdi, yani olcum yapay bir ipucundan beslenirdi.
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
    ap.add_argument("--bindirme", type=int, default=96,
                    help="komsu karolarin harmanlandigi bant (piksel); 0 = harmanlama yok")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    src = Path(args.images)
    files = sorted(p for p in src.iterdir() if p.suffix.lower() in {".jpg", ".png"})
    if not files:
        raise SystemExit(f"goruntu bulunamadi: {src}")

    rng = random.Random(args.seed)
    secilen = rng.sample(files, min(args.grid * args.grid, len(files)))

    n, t, ov = args.grid, args.tile, args.bindirme
    kenar = t + 2 * ov

    # Agirlikli birikim: her karo kendi agirlik maskesiyle ekleniyor, sonda
    # toplam agirliga bolunuyor. Boylece bindirme bandinda iki karo yumusak
    # gecisle karisiyor, sert cizgi kalmiyor.
    tuval = np.zeros((n * t + 2 * ov, n * t + 2 * ov, 3), np.float32)
    agirlik = np.zeros(tuval.shape[:2], np.float32)

    def _rampa(uzunluk: int, bant: int) -> np.ndarray:
        """Kenarlarda 0'dan 1'e kosinus rampasi."""
        w = np.ones(uzunluk, np.float32)
        if bant > 0:
            r = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, bant, dtype=np.float32))
            w[:bant] = r
            w[-bant:] = r[::-1]
        return w

    maske = np.outer(_rampa(kenar, ov), _rampa(kenar, ov))[:, :, None]

    for i, f in enumerate(secilen):
        img = cv2.imread(str(f))
        if img is None:
            continue
        # merkezden kare kirp, sonra olceklendir: en-boy orani bozulmasin
        h, w = img.shape[:2]
        k = min(h, w)
        y0, x0 = (h - k) // 2, (w - k) // 2
        kare = cv2.resize(img[y0 : y0 + k, x0 : x0 + k], (kenar, kenar),
                          interpolation=cv2.INTER_AREA).astype(np.float32)
        r, c = divmod(i, n)
        y, x = r * t, c * t
        tuval[y : y + kenar, x : x + kenar] += kare * maske
        agirlik[y : y + kenar, x : x + kenar] += maske[:, :, 0]

    # Kenar seridinde komsu olmadigi icin agirlik dusuk kalir; bolme bunu
    # duzeltiyor, agirligin sifir oldugu disa tasan serit kirpiliyor.
    agirlik[agirlik < 1e-6] = 1.0
    mosaic = (tuval / agirlik[:, :, None]).clip(0, 255).astype(np.uint8)
    mosaic = mosaic[ov : ov + n * t, ov : ov + n * t]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), mosaic)

    gri = cv2.cvtColor(mosaic, cv2.COLOR_BGR2GRAY)
    kose = cv2.goodFeaturesToTrack(gri, maxCorners=5000, qualityLevel=0.01, minDistance=10)
    print(f"{len(secilen)} kare -> {out}  ({mosaic.shape[1]}x{mosaic.shape[0]} piksel)")
    print(f"izlenebilir kose sayisi: {0 if kose is None else len(kose)} (VO icin gereken: >500)")


if __name__ == "__main__":
    main()
