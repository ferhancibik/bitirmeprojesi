"""Bir YOLO veri kumesinden gozle bakilacak kontrol sayfasi uretir.

Neden: uretilen ya da etiketlenen bir kumeye insan gozuyle bakmadan guvenmek
yanlistir. Bu script rastgele kareleri kutularla birlikte tek bir buyuk JPEG'e
dizer; bir bakista "isaretler gercekci mi, kutular dogru yerde mi" gorulur.

Kullanim:
    py scripts/kontrol_sayfasi.py --kume data/processed/synthetic_uap_uai_v3 \
        --split train --n 24 --cikti docs/baski/kontrol_v3.jpg
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

import cv2
import numpy as np

# Sinif -> (ad, BGR). Sira veri kumesinin dataset.yaml'indaki sirayla aynidir.
SINIFLAR = {0: ("Tasit", (0, 200, 255)), 1: ("Insan", (0, 255, 0)),
            2: ("UAP", (241, 208, 136)), 3: ("UAI", (39, 35, 231))}


def kutulari_ciz(gor: np.ndarray, etiket_yolu: Path) -> int:
    """Etiket dosyasindaki kutulari goruntunun uzerine cizer, isaret sayisini doner."""
    if not etiket_yolu.exists():
        return 0
    y, x = gor.shape[:2]
    isaret = 0
    for satir in etiket_yolu.read_text(encoding="utf-8").splitlines():
        parca = satir.split()
        if len(parca) < 5:
            continue
        sinif = int(parca[0])
        mx, my, mg, myuk = (float(v) for v in parca[1:5])
        x1, y1 = int((mx - mg / 2) * x), int((my - myuk / 2) * y)
        x2, y2 = int((mx + mg / 2) * x), int((my + myuk / 2) * y)
        ad, renk = SINIFLAR.get(sinif, (str(sinif), (200, 200, 200)))
        # Isaretler kalin, arka plan nesneleri ince: goz once isarete gitsin.
        kalinlik = 3 if sinif in (2, 3) else 1
        cv2.rectangle(gor, (x1, y1), (x2, y2), renk, kalinlik)
        if sinif in (2, 3):
            isaret += 1
            cv2.putText(gor, ad, (x1, max(14, y1 - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, renk, 2)
    return isaret


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kume", required=True, type=Path)
    ap.add_argument("--split", default="train")
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--sutun", type=int, default=4)
    ap.add_argument("--hucre", type=int, default=420, help="her hucrenin kenari (piksel)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--cikti", required=True, type=Path)
    a = ap.parse_args()

    gor_dizin = a.kume / "images" / a.split
    etiket_dizin = a.kume / "labels" / a.split
    dosyalar = sorted(gor_dizin.glob("*.jpg"))
    if not dosyalar:
        raise SystemExit(f"goruntu yok: {gor_dizin}")
    random.Random(a.seed).shuffle(dosyalar)
    secilen = dosyalar[: a.n]

    hucreler, toplam_isaret = [], 0
    for yol in secilen:
        gor = cv2.imread(str(yol))
        if gor is None:
            continue
        toplam_isaret += kutulari_ciz(gor, etiket_dizin / f"{yol.stem}.txt")
        # Kareyi bozmadan hucreye sigdir, kalani siyahla doldur.
        o = min(a.hucre / gor.shape[1], a.hucre / gor.shape[0])
        kucuk = cv2.resize(gor, (int(gor.shape[1] * o), int(gor.shape[0] * o)))
        tuval = np.zeros((a.hucre, a.hucre, 3), np.uint8)
        ty, tx = (a.hucre - kucuk.shape[0]) // 2, (a.hucre - kucuk.shape[1]) // 2
        tuval[ty:ty + kucuk.shape[0], tx:tx + kucuk.shape[1]] = kucuk
        cv2.putText(tuval, yol.stem[:22], (6, a.hucre - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 180, 180), 1)
        hucreler.append(tuval)

    satir_sayisi = (len(hucreler) + a.sutun - 1) // a.sutun
    while len(hucreler) < satir_sayisi * a.sutun:
        hucreler.append(np.zeros((a.hucre, a.hucre, 3), np.uint8))
    sayfa = np.vstack([np.hstack(hucreler[i * a.sutun:(i + 1) * a.sutun])
                       for i in range(satir_sayisi)])

    a.cikti.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(a.cikti), sayfa, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(f"{len(secilen)} kare -> {a.cikti}")
    print(f"bu karelerde toplam {toplam_isaret} UAP/UAI kutusu cizildi")


if __name__ == "__main__":
    main()
