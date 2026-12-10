"""Gercek veri olmadan pipeline'i uctan uca denemek icin sentetik bir yerel
oturum uretir (data/local_sessions/demo). Hareketli bir kamera + sabit bir
"tasit benzeri" dikdortgen iceren basit sentetik kareler cizer; gercek bir
tespit modeli OLMADIGI icin nesneler elle (FakeDetector benzeri) degil,
GERCEK goruntu pikselleri olarak cizilir (boylece SIFT/ORB tabanli
moduller - kamera telafisi, referans eslestirme - gercekci calisabilir).

Kullanim:
    python scripts/make_demo_session.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "local_sessions" / "demo"
WIDTH, HEIGHT = 640, 480
N_FRAMES = 30


def _textured_background(rng: np.random.Generator) -> np.ndarray:
    """Buyuk, tekrar eden dokulu bir arka plan (kamera hareketinde kaydirilacak)."""
    bg = rng.integers(40, 180, size=(HEIGHT * 2, WIDTH * 2, 3), dtype=np.uint8)
    bg = cv2.GaussianBlur(bg, (0, 0), 1.2)
    # Kose/ozellik yogunlugunu artirmak icin rastgele kucuk dikdortgenler
    for _ in range(400):
        x, y = rng.integers(0, WIDTH * 2 - 10), rng.integers(0, HEIGHT * 2 - 10)
        w, h = rng.integers(3, 10), rng.integers(3, 10)
        color = tuple(int(c) for c in rng.integers(0, 255, size=3))
        cv2.rectangle(bg, (x, y), (x + w, y + h), color, -1)
    return bg


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7)
    background = _textured_background(rng)

    meta_lines = []
    vehicle_x = 300.0  # sahnede yavas hareket eden "tasit"

    for sira_no in range(1, N_FRAMES + 1):
        # Kamera sabit hizla kayiyor (telafi edilmesi beklenen arka plan hareketi)
        offset_x = 3 * sira_no
        offset_y = 1 * sira_no
        frame = background[offset_y : offset_y + HEIGHT, offset_x : offset_x + WIDTH].copy()

        # Dunyaya gore YAVAS hareket eden bir "tasit" (kamera hareketinden
        # bagimsiz, kucuk bir ek kayma) - H1 testleri icin anlamli bir senaryo.
        vehicle_x += 0.8
        cv2.rectangle(
            frame,
            (int(vehicle_x), 220),
            (int(vehicle_x) + 60, 260),
            (30, 30, 200),
            -1,
        )

        out_path = OUT_DIR / f"{sira_no:06d}.jpg"
        cv2.imwrite(str(out_path), frame)

        # Ilk 15 kare "saglikli" konum (sentetik duz hat), sonraki 15 kare
        # konum kesintisi (health_status=0) - FR_013-015 testi icin.
        if sira_no <= 15:
            health_status = 1
            gt = [sira_no * 0.5, 0.0, 0.0]
        else:
            health_status = 0
            gt = None

        meta_lines.append({"sira_no": sira_no, "health_status": health_status, "gt_translation": gt})

    with (OUT_DIR / "meta.jsonl").open("w", encoding="utf-8") as fh:
        for rec in meta_lines:
            fh.write(json.dumps(rec) + "\n")

    print(f"{N_FRAMES} karelik sentetik demo oturumu yazildi: {OUT_DIR}")


if __name__ == "__main__":
    main()
