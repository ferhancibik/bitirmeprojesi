"""Gercek egitim icin: VisDrone'un RESMI train ve val bolumlerini (ayri ayri
indirilip convert_visdrone_labels.py ile cevrilmis) YOLO egitim formatina
birlestirir - prepare_yolo_dataset.py'nin aksine, veriyi KENDI RASTGELE
AYIRMAZ; resmi train/val ayrimini oldugu gibi korur (istatistiksel olarak
gecerli, bkz. docs/veri_indirme_notlari.md).

Kullanim (once her iki bolumu de indirip convert_visdrone_labels.py ile
cevirmis olmaniz gerekir):
    python scripts/prepare_yolo_dataset_real.py \
        --train-labels data/processed/visdrone_train_4class/labels_4class.json \
        --train-images data/raw/VisDrone2019-DET-train/images \
        --val-labels data/processed/visdrone_val_4class/labels_4class.json \
        --val-images data/raw/VisDrone2019-DET-val/images \
        --out data/processed/yolo/visdrone_real
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import cv2

CLASS_NAMES = ["Tasit", "Insan", "UAP", "UAI"]


def to_yolo_line(cls: int, box: dict, img_w: int, img_h: int) -> str:
    x1, y1, x2, y2 = box["top_left_x"], box["top_left_y"], box["bottom_right_x"], box["bottom_right_y"]
    x1, x2 = max(0, min(x1, img_w)), max(0, min(x2, img_w))
    y1, y2 = max(0, min(y1, img_h)), max(0, min(y2, img_h))
    xc = (x1 + x2) / 2 / img_w
    yc = (y1 + y2) / 2 / img_h
    w = (x2 - x1) / img_w
    h = (y2 - y1) / img_h
    return f"{cls} {xc:.6f} {yc:.6f} {w:.6f} {h:.6f}\n"


def process_split(labels_path: Path, images_dir: Path, out_dir: Path, split: str) -> tuple[int, int, int]:
    labels_by_image = json.loads(labels_path.read_text(encoding="utf-8"))
    img_out_dir = out_dir / "images" / split
    lbl_out_dir = out_dir / "labels" / split
    img_out_dir.mkdir(parents=True, exist_ok=True)
    lbl_out_dir.mkdir(parents=True, exist_ok=True)

    n_images = 0
    n_boxes = 0
    n_empty = 0
    n_dejenere = 0  # KUSUR-1: sifir en/boylu kutular
    n_kopya = 0     # KUSUR-1: birebir ayni kutu iki kez
    for img_path in sorted(images_dir.glob("*.jpg")):
        shutil.copy2(img_path, img_out_dir / img_path.name)
        boxes = labels_by_image.get(img_path.stem, [])
        if boxes:
            img = cv2.imread(str(img_path))
            h, w = img.shape[:2]
            # KUSUR-1 (1 Ocak 2027, scripts/etiket_saglik_taramasi.py ile bulundu):
            # VisDrone'un kendi etiketlerinde sifir en/boylu kutular ve birebir
            # kopyalar var (ornek: 9999985_00000_d_0000020 -> "611,158,4,0,...",
            # yukseklik 0). Onceki surum bunlari suzmeden geciriyordu. Dejenere
            # kutu egitimde tanimsiz IoU uretir, kopya kutu ise o nesneye iki kat
            # agirlik verir; ikisi de sessiz bozulmadir.
            lines = []
            gorulen = set()
            for b in boxes:
                if b["w"] <= 0 or b["h"] <= 0:
                    n_dejenere += 1
                    continue
                satir = to_yolo_line(b["cls"], b, w, h)
                if satir in gorulen:
                    n_kopya += 1
                    continue
                gorulen.add(satir)
                lines.append(satir)
        else:
            lines = []
            n_empty += 1
        (lbl_out_dir / f"{img_path.stem}.txt").write_text("".join(lines), encoding="utf-8")
        n_images += 1
        n_boxes += len(lines)
    if n_dejenere or n_kopya:
        print(f"  KUSUR-1 suzuldu: {n_dejenere} dejenere kutu, {n_kopya} kopya kutu")
    return n_images, n_boxes, n_empty


def main() -> None:
    parser = argparse.ArgumentParser()
    # Egitim bolumu istege bagli: yalniz OLCUM icin bir kume kurmak
    # gerektiginde (ornegin test-dev) butun egitim kumesini bosuna
    # kopyalamamak icin. ONEMLI: ultralytics, val kipinde bile yaml'da
    # "train" anahtarini SART kosuyor ("'train' and 'val' are required in all
    # data YAMLs"), o yuzden anahtar yine yaziliyor ve ayni goruntuleri
    # gosteriyor; yaml'in basina bu kumenin yalniz olcum icin oldugu notu
    # dusuluyor. measure_model.py da kendi gecici yaml'larinda ayni yolu
    # izliyor.
    parser.add_argument("--train-labels")
    parser.add_argument("--train-images")
    parser.add_argument("--val-labels", required=True)
    parser.add_argument("--val-images", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    if bool(args.train_labels) != bool(args.train_images):
        parser.error("--train-labels ve --train-images birlikte verilmeli")

    out_dir = Path(args.out)
    bolumler = [("val", args.val_labels, args.val_images)]
    if args.train_labels:
        bolumler.insert(0, ("train", args.train_labels, args.train_images))
    for split, labels_arg, images_arg in bolumler:
        n_images, n_boxes, n_empty = process_split(Path(labels_arg), Path(images_arg), out_dir, split)
        print(f"{split}: {n_images} goruntu, {n_boxes} kutu, {n_empty} bos (arka plan) etiket")

    yaml_text = (
        "# scripts/prepare_yolo_dataset_real.py tarafindan uretildi - elle duzenlemeyin\n"
        f"path: {out_dir.resolve()}\n"
        + ("train: images/train\n" if args.train_labels else (
            "# YALNIZ OLCUM ICIN: train, val ile ayni goruntuleri gosterir\n"
            "train: images/val\n"
        ))
        + "val: images/val\n"
        "names:\n" + "".join(f"  {i}: {name}\n" for i, name in enumerate(CLASS_NAMES))
    )
    (out_dir / "dataset.yaml").write_text(yaml_text, encoding="utf-8")
    print(f"dataset.yaml yazildi: {out_dir / 'dataset.yaml'}")
    print("UYARI: UAP/UAI icin hic ornek yok; bu veriyle egitilen model o siniflari ogrenmeyecek.")


if __name__ == "__main__":
    main()
