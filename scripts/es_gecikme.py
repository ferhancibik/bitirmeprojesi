"""Es-gecikme model secimi: "hangi model" degil, "butcede hangi (model, cozunurluk)".

Neden bu olcum. Rapordaki hiz tablosu modelleri SABIT cozunurlukte kiyasliyor
(n@1600 33 ms / 0,594; s@1600 50 ms / 0,625) ve s butceyi astigi icin eleniyor.
Ama dagitimda sabit olan sey cozunurluk degil, 33 ms'lik GECIKME BUTCESI.
Daha buyuk bir model daha dusuk cozunurlukte ayni butceye sigabilir ve daha
iyi olabilir. Bu soru hic sorulmamisti.

Yeniden egitim gerekmez: cikarim cozunurlugu egitimden bagimsiz degistirilir.
Egitim/cikarim olcek uyumsuzlugunun bedeli de olcunun icinde cikar -- nitekim
SAHI dilimlerini 640'tan 1600'e buyutmek recall'u DUSURMUSTU, yani bedel
gercek.

Olculen: her kol icin GPU gecikmesi (isinma turu ATILIR) ve test mAP50.
Isinma neden onemli: ilk olculen kol model yukleme bedelini odeyip haksiz
yavas gorunuyor. Bu tuzaga bu projede bir kez dusuldu.

Kullanim:
    py scripts/es_gecikme.py --butce-ms 33
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch
from ultralytics import YOLO

KOK = Path(__file__).resolve().parents[1]
TEST = KOK / "data/processed/yolo/visdrone_test/dataset.yaml"

KOLLAR = [
    ("yolo11n", "ab3_yolo11n_50"),
    ("yolo11n+P2", "m5_yolo11n_p2_50"),
    ("yolo11s", "ab2_yolo11s_50"),
    ("yolo11m", "ab3_yolo11m_50"),
]

# Ultralytics "project" yolunu kendi runs_dir'ine gore cozuyor, bu yuzden
# agirliklar logs/train/ yerine runs/detect/logs/train/ altinda cikabiliyor.
# Yolu varsaymak yerine adaylari sirayla deneriz.
ADAY_KOK = ["logs/train", "runs/detect/logs/train", "runs/detect/runs/detect/logs/train"]


def agirlik_bul(kosu: str) -> Path | None:
    for k in ADAY_KOK:
        p = KOK / k / kosu / "weights" / "best.pt"
        if p.exists():
            return p
    return None
COZUNURLUK = [640, 960, 1280]


def gecikme_olc(model: YOLO, imgsz: int, n: int = 30) -> float:
    """Ortalama cikarim suresi [ms]. Isinma turlari sayilmaz."""
    x = torch.zeros((1, 3, imgsz, imgsz), device=model.device)
    with torch.inference_mode():
        for _ in range(8):                     # ISINMA -- olcume girmez
            model.model(x)
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        for _ in range(n):
            model.model(x)
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        return (time.perf_counter() - t0) / n * 1000.0


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--butce-ms", type=float, default=33.0)
    a.add_argument("--device", default="0")
    a.add_argument("--cikti", type=Path,
                   default=KOK / "runs/degerlendirme/es_gecikme.json")
    ns = a.parse_args()

    sonuc = []
    for ad, kosu in KOLLAR:
        p = agirlik_bul(kosu)
        if p is None:
            print(f"ATLANDI {ad}: {kosu} agirligi bulunamadi")
            continue
        for imgsz in COZUNURLUK:
            model = YOLO(str(p))
            model.to(f"cuda:{ns.device}" if torch.cuda.is_available() else "cpu")
            ms = gecikme_olc(model, imgsz)
            m = model.val(data=str(TEST), imgsz=imgsz, device=ns.device,
                          verbose=False, plots=False)
            kayit = {
                "model": ad, "imgsz": imgsz, "ms": round(ms, 2),
                "map50": round(float(m.box.map50), 4),
                "map50_95": round(float(m.box.map), 4),
                "butceye_siger": ms <= ns.butce_ms,
            }
            # sinif bazinda (0 Tasit, 1 Insan)
            try:
                kayit["map50_insan"] = round(float(m.box.ap50[1]), 4)
            except Exception:
                pass
            sonuc.append(kayit)
            print(f"{ad:12s} @{imgsz:5d}  {ms:6.1f} ms  mAP50 {kayit['map50']:.4f}"
                  f"  {'SIGAR' if kayit['butceye_siger'] else 'asiyor'}")

    ns.cikti.parent.mkdir(parents=True, exist_ok=True)
    ns.cikti.write_text(json.dumps(
        {"butce_ms": ns.butce_ms, "kollar": sonuc}, indent=2, ensure_ascii=False),
        encoding="utf-8")

    sigan = [k for k in sonuc if k["butceye_siger"]]
    print()
    if sigan:
        en = max(sigan, key=lambda k: k["map50"])
        print(f"{ns.butce_ms:g} ms butcesinde en iyi: "
              f"{en['model']} @{en['imgsz']} -> mAP50 {en['map50']:.4f} ({en['ms']:.1f} ms)")
    else:
        print("hicbir kol butceye sigmadi")
    print(f"yazildi: {ns.cikti}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
