"""UAP/UAI (inis alani) icin PROJENIN ILK egitim verisini uretir.

ONEMLI - bu veri SENTETIKTIR, gercek degildir:
VisDrone/UAVDT/Mid-Air gibi kaynaklarda UAP/UAI icin hic karsilik yoktur
(bkz. docs/veri_indirme_notlari.md). Resmi 2026 TEKNOFEST Teknik
Sartnamesi (bolum 2.1.2) UAP/UAI'nin yarismada kullanilacak gercek
goruntulerinin "yarismacilarla ORNEK VERI SETI olarak paylasilacagini"
belirtiyor - bu heniz (bu oturumda) elimizde degil / herkese acik
degil. Gereksinim raporu da ayni acigi "Baslangicta 500-1.000 temsili
kare hedeflenecek; gercek ve yapay eklenen ornekler AYRI TUTULACAKTIR"
seklinde ongormustu (bolum 5, "Veri ve ortak altyapi" tablosu).

Bu script o plani uygular: sartnamenin TAM OLARAK tarif ettigi gorsel
ozellikleri kullanarak (4,5 metre capinda daire; UAP = acik mavi RGB
(136,208,241) + beyaz "UAP" yazisi; UAI = kirmizi RGB(231,35,39) +
beyaz "UAI" yazisi - sartname PDF'indeki Sekil 7/8 diyagramlarindan
renk ornegi alindi) sentetik bir daire isareti olusturur ve bunu
GERCEK VisDrone-val arka plan goruntulerine (otopark, yol, cim alani
sahneleri) rastgele konum/olcek/donusle yapistirir.

Uygunluk (landing_status) kurali (sartname 2.1.2 ile birebir ayni):
isaretin kapladigi alanda VisDrone'un GERCEK Tasit/Insan kutularindan
biri varsa -> 0 (uygun degil); yoksa -> 1 (uygun). motion_status UAP/UAI
icin her zaman -1'dir (schema.py, FR geregi).

Cikti: images/{train,val}/*.jpg + labels/{train,val}/*.txt (Ultralytics
YOLO formati: sadece cls+bbox, moving/landing status pipeline'da
downstream hesaplanir - ayni Tasit/Insan egitim verisiyle TUTARLI) +
manifest.jsonl (ek olarak landing_status GT - suitability.py'yi test
etmek icin).

Kullanim:
    python scripts/generate_synthetic_uap_uai.py --n 80 --val-fraction 0.2
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

UAP_COLOR = (136, 208, 241)  # sartname Sekil 7'den (RGB)
UAI_COLOR = (231, 35, 39)  # sartname Sekil 8'den (RGB)
# proje sinif semasi (schema.py / gereksinim raporu Tablo):
UAP_CLS = 2
UAI_CLS = 3

VISDRONE_IMAGES = Path("data/raw/VisDrone2019-DET-val/images")
VISDRONE_ANNOTATIONS = Path("data/raw/VisDrone2019-DET-val/annotations")
# VisDrone kategorileri: 1 pedestrian, 2 people, 4 car, 5 van, 6 truck,
# 9 bus (+ convert_visdrone_labels.py'deki genisletilmis Tasit kumesi)
OBSTACLE_CATEGORIES = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10}


def _font(size: int) -> ImageFont.FreeTypeFont:
    for candidate in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_marker(diameter: int, color: tuple[int, int, int], text: str) -> Image.Image:
    """Sartname Sekil 7/8'deki isareti uretir: renkli daire + beyaz kalin yazi."""
    scale = 4  # anti-aliasing icin buyuk ciz, kucult
    big = diameter * scale
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([0, 0, big - 1, big - 1], fill=(*color, 255))
    font = _font(int(big * 0.32))
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((big - tw) / 2 - bbox[0], (big - th) / 2 - bbox[1]), text, fill=(255, 255, 255, 255), font=font)
    return img.resize((diameter, diameter), Image.LANCZOS)


def load_visdrone_boxes(ann_path: Path) -> list[tuple[int, int, int, int]]:
    boxes = []
    if not ann_path.exists():
        return boxes
    for line in ann_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split(",")
        if len(parts) < 8:
            continue
        x, y, w, h, _score, category = (int(float(p)) for p in parts[:6])
        if int(category) in OBSTACLE_CATEGORIES and w > 0 and h > 0:
            boxes.append((x, y, x + w, y + h))
    return boxes


def boxes_overlap(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> bool:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    return not (ax2 <= bx1 or bx2 <= ax1 or ay2 <= by1 or by2 <= ay1)


def paste_marker(bg: Image.Image, marker: Image.Image, cx: int, cy: int, angle: float) -> Image.Image:
    rotated = marker.rotate(angle, expand=True, resample=Image.BICUBIC)
    w, h = rotated.size
    x = cx - w // 2
    y = cy - h // 2
    bg.paste(rotated, (x, y), rotated)
    return bg


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=80, help="Uretilecek toplam sentetik goruntu sayisi")
    parser.add_argument("--val-fraction", type=float, default=0.2)
    parser.add_argument("--out", default="data/processed/synthetic_uap_uai")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    out_dir = Path(args.out)
    for split in ("train", "val"):
        (out_dir / "images" / split).mkdir(parents=True, exist_ok=True)
        (out_dir / "labels" / split).mkdir(parents=True, exist_ok=True)

    bg_images = sorted(VISDRONE_IMAGES.glob("*.jpg"))
    if not bg_images:
        raise SystemExit(f"Arka plan goruntusu bulunamadi: {VISDRONE_IMAGES}")

    manifest = []
    n_val = int(args.n * args.val_fraction)
    for i in range(args.n):
        split = "val" if i < n_val else "train"
        bg_path = rng.choice(bg_images)
        ann_path = VISDRONE_ANNOTATIONS / (bg_path.stem + ".txt")
        obstacle_boxes = load_visdrone_boxes(ann_path)

        bg = Image.open(bg_path).convert("RGB")
        W, H = bg.size

        is_uap = rng.random() < 0.5
        color, text, cls = (UAP_COLOR, "UAP", UAP_CLS) if is_uap else (UAI_COLOR, "UAI", UAI_CLS)
        # gercek ornek fotograflarda (sartname s.15) isaret, goruntu genisliginin
        # kabaca %8-%18'i kadar capta gorunuyordu
        diameter = int(W * rng.uniform(0.08, 0.18))
        angle = rng.uniform(0, 360)
        margin = diameter
        cx = rng.randint(margin, max(margin + 1, W - margin))
        cy = rng.randint(margin, max(margin + 1, H - margin))

        marker = make_marker(diameter, color, text)
        bg = paste_marker(bg, marker, cx, cy, angle)

        half = diameter // 2
        box = (cx - half, cy - half, cx + half, cy + half)
        box = (max(0, box[0]), max(0, box[1]), min(W, box[2]), min(H, box[3]))

        # ~%35 ihtimalle bilerek bir "engel" kutusunu isaretle cakistir (uygun degil ornegi)
        force_obstacle = rng.random() < 0.35
        landing_status = 1
        for ob in obstacle_boxes:
            if boxes_overlap(box, ob):
                landing_status = 0
                break
        if force_obstacle and landing_status == 1 and obstacle_boxes:
            # mevcut nesnelerden birini isaretin yakinina tasiyarak cakistir
            ob = rng.choice(obstacle_boxes)
            ow, oh = ob[2] - ob[0], ob[3] - ob[1]
            if ow > 0 and oh > 0 and ow < diameter and oh < diameter:
                paste_x = cx - ow // 2
                paste_y = cy - oh // 2
                crop = Image.open(bg_path).convert("RGB").crop(ob)
                bg.paste(crop, (paste_x, paste_y))
                landing_status = 0

        bbox_x_center = (box[0] + box[2]) / 2 / W
        bbox_y_center = (box[1] + box[3]) / 2 / H
        bbox_w = (box[2] - box[0]) / W
        bbox_h = (box[3] - box[1]) / H

        name = f"synth_uap_uai_{i:04d}"
        img_path = out_dir / "images" / split / f"{name}.jpg"
        label_path = out_dir / "labels" / split / f"{name}.txt"
        bg.save(img_path, quality=92)
        label_path.write_text(
            f"{cls} {bbox_x_center:.6f} {bbox_y_center:.6f} {bbox_w:.6f} {bbox_h:.6f}\n", encoding="utf-8"
        )
        manifest.append(
            {
                "name": name,
                "split": split,
                "cls": cls,
                "class_name": "UAP" if is_uap else "UAI",
                "landing_status": landing_status,
                "box": box,
                "source_background": bg_path.name,
                "synthetic": True,
            }
        )

    with (out_dir / "manifest.jsonl").open("w", encoding="utf-8") as fh:
        for rec in manifest:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    dataset_yaml = out_dir / "dataset.yaml"
    dataset_yaml.write_text(
        "path: " + str(out_dir.resolve()).replace("\\", "/") + "\n"
        "train: images/train\n"
        "val: images/val\n"
        "names:\n"
        "  0: Tasit\n"
        "  1: Insan\n"
        "  2: UAP\n"
        "  3: UAI\n",
        encoding="utf-8",
    )

    n_suitable = sum(1 for r in manifest if r["landing_status"] == 1)
    print(f"Uretildi: {len(manifest)} goruntu ({args.n - n_val} train, {n_val} val)")
    print(f"UAP: {sum(1 for r in manifest if r['class_name'] == 'UAP')}, "
          f"UAI: {sum(1 for r in manifest if r['class_name'] == 'UAI')}")
    print(f"Uygun (landing_status=1): {n_suitable}, Uygun degil (0): {len(manifest) - n_suitable}")
    print(f"Cikti: {out_dir}")
    print("UYARI: bu veri SENTETIKTIR (gercek TEKNOFEST UAP/UAI goruntusu degildir),")
    print("bkz. docs/veri_indirme_notlari.md - sadece ilk pipeline/egitim testi icindir.")


if __name__ == "__main__":
    main()
