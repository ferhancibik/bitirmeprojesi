"""FR_005 icin 4 sinifli (Tasit, Insan, UAP, UAI) YOLO egitimi baslatir.

ONKOSUL: scripts/prepare_yolo_dataset.py veya prepare_yolo_dataset_real.py
ile uretilmis bir dataset.yaml (images/+labels/ klasorleri dahil).

Not: Bu makinede torch'un CPU surumu kurulu (GPU yok); gercek/tam egitim
Google Colab'da (ucretsiz T4 GPU) yapiliyor - bkz. README.md "Veri ve
model egitimi". Bu script, yerelde kucuk/kisa bir egitimin kod yolunu
(ornegin birkac epoch, dogrulama amacli) calistirmak icin kullanilabilir.

Kullanim:
    python scripts/train_detector.py --data data/processed/yolo/visdrone_val_smoketest/dataset.yaml --epochs 3 --device cpu
"""

from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="prepare_yolo_dataset*.py ciktisi dataset.yaml yolu")
    parser.add_argument("--model", default="yolo11n.pt", help="Baslangic agirligi (yoksa otomatik indirilir)")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="cpu", help="'cpu' veya '0' (ilk GPU)")
    parser.add_argument("--project", default=str(ROOT / "logs" / "train"))
    args = parser.parse_args()

    from ultralytics import YOLO  # torch kurulu olmali

    model = YOLO(args.model)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        device=args.device,
        project=args.project,
        name="detector_4class",
    )


if __name__ == "__main__":
    main()
