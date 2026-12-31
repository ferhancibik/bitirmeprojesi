"""FR_006 parcali cikarimin bedeli ve kazanci; birlestirme esigi karsilastirmasi.

Neden: sistemde parcali cikarim ZATEN var (DetectorConfig.tile_grid) ama
`config/default.yaml` icinde kapali, ve ayni dosyanin 28. satirinda su not
duruyor: "iou_merge_threshold 0.40/0.50/0.60 karsilastirilacak". Bu
karsilastirma yapilmamisti. Burada yapiliyor.

Ayrica SAHI olcumunun (scripts/sahi_olcumu.py) bir ic karsiligi: orada hazir
bir kutuphaneyle +0,056 recall / 3,3 kat sure olculmustu. Burada ayni soru
KENDI kodumuzla soruluyor.

Kullanim:
    py scripts/parcali_cikarim_olcumu.py --n 40
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK / "scripts"))

from sahi_olcumu import gercek_oku, yakalanan  # noqa: E402  kendi kodumuz

from uav_perception.detection.detector import (  # noqa: E402
    DetectorConfig,
    ObjectDetector,
)

KUME = KOK / "data" / "processed" / "yolo" / "visdrone_test"
MODEL = KOK / "models" / "yolo11n_visdrone_v3.pt"
CIKTI = KOK / "runs" / "degerlendirme" / "parcali_cikarim.json"
GUVEN = 0.35


def kol_olc(ad: str, tile_grid, birlestirme: float, goruntuler: list,
            imgsz: int) -> dict:
    d = ObjectDetector(DetectorConfig(
        model_path=str(MODEL), conf_threshold=GUVEN, device="cpu",
        imgsz=imgsz, max_det=1000, tile_grid=tile_grid,
        iou_merge_threshold=birlestirme))
    # Isinma: ilk cikarim model yukleme/tahsis bedelini odiyor. Isinma
    # olmadan ilk kol haksiz yere yavas gorunuyordu (3 goruntuluk denemede
    # kapali kol acik koldan yavas cikti, ki bu imkansiz).
    with Image.open(goruntuler[0]) as im:
        d.detect(np.array(im.convert("RGB"))[:, :, ::-1].copy())

    sureler, tutan, toplam = [], 0, 0
    for g in goruntuler:
        with Image.open(g) as im:
            G, Y = im.size
            bgr = np.array(im.convert("RGB"))[:, :, ::-1].copy()
        gercekler = gercek_oku(KUME / "labels" / "test" / f"{g.stem}.txt", G, Y)
        toplam += len(gercekler)
        t0 = time.perf_counter()
        tespitler = d.detect(bgr)
        sureler.append(time.perf_counter() - t0)
        # ObjectClass bir IntEnum (TASIT=0 ... UAI=3), yani int(t.cls) dogrudan
        # YOLO etiket indeksiyle ayni. Kutu alanlari: box.top_left_x vb.
        donusmus = [(int(t.cls),
                     (t.box.top_left_x, t.box.top_left_y,
                      t.box.bottom_right_x, t.box.bottom_right_y),
                     t.confidence) for t in tespitler]
        tutan += yakalanan(donusmus, gercekler)
    ms = sum(sureler) / len(sureler) * 1000
    r = tutan / toplam if toplam else 0.0
    print(f"  {ad:34s} {ms:7.1f} ms   recall {r:.3f}")
    return {"ad": ad, "tile_grid": tile_grid, "birlestirme": birlestirme,
            "ortalama_ms": ms, "yakalanan": tutan, "gercek": toplam, "recall": r}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--n", type=int, default=40)
    a.add_argument("--imgsz", type=int, default=1600)
    ns = a.parse_args()
    goruntuler = sorted((KUME / "images" / "test").glob("*.jpg"))[:ns.n]
    print(f"{len(goruntuler)} goruntu, CPU, guven {GUVEN}, imgsz {ns.imgsz}\n")

    kollar = [kol_olc("parcali KAPALI (sistem varsayilani)", None, 0.50,
                      goruntuler, ns.imgsz)]
    for esik in (0.40, 0.50, 0.60):
        kollar.append(kol_olc(f"parcali ACIK 2x2, birlestirme {esik:.2f}",
                              (2, 2), esik, goruntuler, ns.imgsz))

    taban = kollar[0]
    for k in kollar[1:]:
        k["sure_carpani"] = k["ortalama_ms"] / taban["ortalama_ms"]
        k["recall_farki"] = k["recall"] - taban["recall"]

    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    CIKTI.write_text(json.dumps(
        {"goruntu": len(goruntuler), "imgsz": ns.imgsz, "guven": GUVEN,
         "kollar": kollar}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nyazildi: {CIKTI.relative_to(KOK)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
