"""FR_005 icin 4 sinifli (Tasit, Insan, UAP, UAI) YOLO egitimi baslatir.

ONKOSUL: data/processed/<dataset>/ altinda Ultralytics YOLO formatinda
(images/ + labels/ klasorleri, her goruntu icin ayni adli .txt) bir veri
kumesi hazir olmalidir. scripts/convert_visdrone_labels.py bu formata
DOGRUDAN yazmaz (henuz JSON araci formatindadir) - YOLO klasor yapisina
donusturme (goruntuleri kopyalama/sembol baglama ve .txt yazma) bir
SONRAKI adimdir ve gercek veri indirildikten sonra tamamlanmalidir.

Bu betik SADECE egitim cagrisini baslatir; veri hazirlama adimi EKSIKTIR.

Kullanim (veri hazirlandiktan SONRA):
    python scripts/train_detector.py --data config/dataset_4class.yaml --model yolov10n.pt --epochs 50
"""

from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATASET_YAML_TEMPLATE = """\
# Otomatik uretildi - gercek yollari kendi veri kumenize gore duzenleyin.
path: {dataset_root}
train: images/train
val: images/val
names:
  0: Tasit
  1: Insan
  2: UAP
  3: UAI
"""


def write_dataset_yaml(dataset_root: Path, out_path: Path) -> None:
    out_path.write_text(DATASET_YAML_TEMPLATE.format(dataset_root=dataset_root), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="Ultralytics data.yaml yolu")
    parser.add_argument("--model", default="yolov10n.pt", help="Baslangic agirligi (onceden indirilmis olmali)")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="0")  # "0" -> ilk GPU, "cpu" -> CPU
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
