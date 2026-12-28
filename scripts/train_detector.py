"""FR_005 icin 4 sinifli (Tasit, Insan, UAP, UAI) YOLO egitimi baslatir.

ONKOSUL: scripts/prepare_yolo_dataset.py veya prepare_yolo_dataset_real.py
ile uretilmis bir dataset.yaml (images/+labels/ klasorleri dahil).

Yerel GPU egitimi icin CUDA'li torch gerekir (bkz. requirements.txt). Yarida kalan egitim
--resume ile son tamamlanan epoch'tan devam eder.

Kullanim:
    python scripts/train_detector.py --data data/processed/yolo/combined.yaml --epochs 100 --device 0
    python scripts/train_detector.py --resume logs/train/detector_4class/weights/last.pt
    python scripts/train_detector.py --data data/processed/yolo/visdrone_val_smoketest/dataset.yaml --epochs 3 --device cpu
"""

from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", help="yarida kalan egitimin last.pt dosyasi; --workers disindakiler yok sayilir")
    parser.add_argument("--data", help="prepare_yolo_dataset*.py ciktisi dataset.yaml yolu")
    parser.add_argument("--model", default="yolo11n.pt", help="Baslangic agirligi (yoksa otomatik indirilir)")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="cpu", help="'cpu' veya '0' (ilk GPU)")
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--workers", type=int, default=2, help="her surec ~1,2 GB bellek ayirir; olcumde iki kati acilir")
    parser.add_argument("--patience", type=int, default=20, help="bu kadar epoch gelisme yoksa dur")
    parser.add_argument("--seed", type=int, default=0, help="ablasyonlarda 42")
    parser.add_argument("--name", default="detector_4class")
    parser.add_argument("--project", default=str(ROOT / "logs" / "train"))
    args = parser.parse_args()

    from ultralytics import YOLO  # torch kurulu olmali

    if args.resume:
        YOLO(args.resume).train(resume=True, workers=args.workers)
        return
    if not args.data:
        parser.error("--data gerekli")
    model = YOLO(args.model)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        device=args.device,
        project=args.project,
        name=args.name,
        batch=args.batch,
        workers=args.workers,
        patience=args.patience,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()
