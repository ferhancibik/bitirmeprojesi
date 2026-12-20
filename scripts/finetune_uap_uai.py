"""Mevcut modeli UAP/UAI siniflarini da gorecek sekilde ince ayarlar.

Neden gerekli: models/yolov10n.pt dort sinif ADI tasiyor (Tasit, Insan,
UAP, UAI) ama yalnizca gercek VisDrone verisiyle egitildi; egitim setinde
TEK BIR UAP/UAI ornegi yoktu. Bu yuzden model bu iki sinifi hicbir zaman
tahmin etmiyor (0.03 gibi cok dusuk guven esiginde, isaret goruntunun
tamamini kaplarken bile).

Yaklasim:
  * Veri: data/processed/uap_finetune.yaml - sentetik UAP/UAI (v2, tam
    etiketli) + gercek VisDrone kareleri. Ikincisi "tekrar" verisidir;
    olmazsa model yeni sinifi ogrenirken Tasit/Insan'i unutur.
  * freeze: omurga dondurulur, yalniz tespit basi egitilir. Hem CPU'da
    cok daha hizli, hem de onceki bilgiyi korur.
  * Dusuk lr0: mevcut agirliklari bozmadan yeni siniflari eklemek icin.

Kullanim:
    py scripts/finetune_uap_uai.py --epochs 25
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", default=str(ROOT / "models" / "yolov10n.pt"))
    ap.add_argument("--data", default=str(ROOT / "data" / "processed" / "uap_finetune.yaml"))
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--imgsz", type=int, default=512)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--freeze", type=int, default=10, help="dondurulacak omurga katmani sayisi")
    ap.add_argument("--lr0", type=float, default=0.003)
    ap.add_argument("--name", default="uap_uai_ft")
    args = ap.parse_args()

    t0 = time.time()
    model = YOLO(args.weights)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        freeze=args.freeze,
        lr0=args.lr0,
        cos_lr=True,
        device="cpu",
        workers=4,
        patience=args.epochs,      # erken durdurma sürpriz yapmasin
        project=str(ROOT / "runs" / "finetune"),
        name=args.name,
        exist_ok=True,
        plots=True,
        verbose=True,
    )
    print(f"\nTOPLAM SURE: {(time.time() - t0) / 60:.1f} dakika")


if __name__ == "__main__":
    main()
