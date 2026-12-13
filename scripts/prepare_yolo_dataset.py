"""convert_visdrone_labels.py'nin uretttigi labels_4class.json'u (proje ic
semasi: top_left_x/y, bottom_right_x/y, cls) Ultralytics YOLO egitim
formatina (images/{split}/*.jpg + labels/{split}/*.txt, satir basina
"cls x_center y_center w h" normalize edilmis) cevirir ve bir dataset.yaml
yazar.

NOT (onemli): review_needed.jsonl (bicycle/motor/tricycle) KASITLI olarak
disarida birakilir - gereksinim raporu bu kategorilerin otomatik
donusturulmemesini istiyor, kullanici/danisman karari HENUZ verilmedi.
Karar verilince bu script'e --include-review ile bir esleme dosyasi
eklenebilir (su an desteklenmiyor).

NOT (train/val ayrimi hakkinda): VisDrone'un resmi 'train' ve 'val'
bolumleri AYRI indirmelerdir. Bu script'e SADECE 'val' bolumunu verirsen,
--val-fraction ile kendi ic train/val ayrimini yapar - bu YALNIZCA
boru hattinin uctan uca calistigini dogrulamak icindir (ayni veriden
egitim+dogrulama istatistiksel olarak gecersizdir). Gercek bir egitim
icin VisDrone'un resmi 'trainset' bolumunu de indirip ayri bir --images/
--labels ciftiyle bu script'i tekrar calistirin (bkz. docs/veri_indirme_notlari.md).

UAP/UAI siniflari icin hic veri yok; dataset.yaml yine de 4 sinifi
(Tasit, Insan, UAP, UAI) tanimlar ki sema tum veri kaynaklariyla tutarli
kalsin, ama UAP/UAI hic ornek gormedigi icin bu veriyle egitilen model
o siniflari asla tahmin etmeyi ogrenmeyecektir.

Kullanim:
    python scripts/prepare_yolo_dataset.py \
        --labels data/processed/visdrone_val_4class/labels_4class.json \
        --images data/raw/VisDrone2019-DET-val/images \
        --out data/processed/yolo/visdrone_val_smoketest \
        --val-fraction 0.2 --seed 42
"""

from __future__ import annotations

import argparse
import json
import random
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", required=True, help="convert_visdrone_labels.py ciktisi labels_4class.json")
    parser.add_argument("--images", required=True, help="Kaynak goruntu klasoru (*.jpg)")
    parser.add_argument("--out", required=True, help="YOLO veri seti cikti klasoru")
    parser.add_argument("--val-fraction", type=float, default=0.2, help="Ic smoke-test ayriminda val payi")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    images_dir = Path(args.images)
    out_dir = Path(args.out)
    labels_by_image = json.loads(Path(args.labels).read_text(encoding="utf-8"))

    all_images = sorted(images_dir.glob("*.jpg"))
    if not all_images:
        raise SystemExit(f"Goruntu bulunamadi: {images_dir}")

    rng = random.Random(args.seed)
    shuffled = all_images[:]
    rng.shuffle(shuffled)
    n_val = max(1, int(len(shuffled) * args.val_fraction))
    val_set = set(shuffled[:n_val])

    counts = {"train": {"images": 0, "boxes": 0, "empty": 0}, "val": {"images": 0, "boxes": 0, "empty": 0}}

    for img_path in all_images:
        split = "val" if img_path in val_set else "train"
        img_out_dir = out_dir / "images" / split
        lbl_out_dir = out_dir / "labels" / split
        img_out_dir.mkdir(parents=True, exist_ok=True)
        lbl_out_dir.mkdir(parents=True, exist_ok=True)

        shutil.copy2(img_path, img_out_dir / img_path.name)

        boxes = labels_by_image.get(img_path.stem, [])
        if boxes:
            img = cv2.imread(str(img_path))
            h, w = img.shape[:2]
            lines = [to_yolo_line(b["cls"], b, w, h) for b in boxes]
        else:
            lines = []
            counts[split]["empty"] += 1

        (lbl_out_dir / f"{img_path.stem}.txt").write_text("".join(lines), encoding="utf-8")
        counts[split]["images"] += 1
        counts[split]["boxes"] += len(lines)

    yaml_text = (
        f"# scripts/prepare_yolo_dataset.py tarafindan uretildi - elle duzenlemeyin\n"
        f"path: {out_dir.resolve()}\n"
        f"train: images/train\n"
        f"val: images/val\n"
        f"names:\n" + "".join(f"  {i}: {name}\n" for i, name in enumerate(CLASS_NAMES))
    )
    (out_dir / "dataset.yaml").write_text(yaml_text, encoding="utf-8")

    for split in ("train", "val"):
        c = counts[split]
        print(f"{split}: {c['images']} goruntu, {c['boxes']} kutu, {c['empty']} bos (arka plan) etiket")
    print(f"dataset.yaml yazildi: {out_dir / 'dataset.yaml'}")
    print("UYARI: UAP/UAI icin hic ornek yok; bu veriyle egitilen model o siniflari ogrenmeyecek.")
    print("UYARI: train/val ayrimi bu script tarafindan rastgele yapildi (ayni VisDrone-val alt kumesinden) -")
    print("        bu SADECE boru hattini dogrulamak icindir, gercek egitim icin VisDrone trainset'ini kullanin.")


if __name__ == "__main__":
    main()
