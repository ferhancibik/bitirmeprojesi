"""UAP/UAI sentetik veri seti - surum 2 (TAM ETIKETLI).

Neden v2: ilk surum (generate_synthetic_uap_uai.py) her goruntuye YALNIZCA
isaret kutusunu etiket olarak yaziyordu. Arka planlar gercek VisDrone
kareleri oldugu icin goruntulerde onlarca arac ve insan vardi ve bunlar
ETIKETSIZ kaliyordu. YOLO egitiminde etiketsiz nesne "arka plan" (negatif
ornek) sayilir; o setle ince ayar yapmak modele "bu araclar arka plandir"
diye ogretir ve Tasit/Insan basarimini bozardi. v2 bu yuzden isaretin
yani sira arka plandaki Tasit/Insan kutularini da yazar.

Ikinci fark - egik bakis: ilk surum isareti daire olarak yapistiriyordu.
Gercekte bir IHA alani egik acidan gorur ve daire ELIPSE doner. v2 dikey
bir basiklik (squash) uygular, ayrica yazi oranini ve isaret capini
cesitlendirir. Amac, modelin isareti yalnizca tam tepeden gorunen kusursuz
daire olarak ogrenmemesi.

Isaretin gorsel ozellikleri degismedi; renk ve tasarim yine 2026 TEKNOFEST
Teknik Sartnamesi Sekil 7-8'den (UAP acik mavi RGB 136,208,241; UAI kirmizi
RGB 231,35,39; beyaz kalin yazi). Veri SENTETIKTIR; resmi yarisma
goruntuleriyle degistirilmeli/birlestirilmelidir.

SIZINTI UYARISI: egitim ornekleri val/test fotograflarinin ustune uretilirse model o
fotograflari egitimde gorur. Her kume kendi arka planlarindan ve ayri klasore uretilmelidir.

Kullanim:
    py scripts/generate_synthetic_uap_uai_v2.py --source data/raw/VisDrone2019-DET-train \
        --split train --n 800 --out data/processed/synth_train
    py scripts/generate_synthetic_uap_uai_v2.py --source data/raw/VisDrone2019-DET-val \
        --split val --n 100 --seed 8 --out data/processed/synth_val
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

from generate_synthetic_uap_uai import UAP_COLOR, UAI_COLOR, _font, UAP_CLS, UAI_CLS

# convert_visdrone_labels.py ile AYNI eslestirme (sartname 2.1.1):
# surucu + arac = tek "tasit" etiketi.
DIRECT_MAP = {1: 1, 2: 1, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0, 10: 0}

# isaretin uzerini ne kadar ortuyorsa o engeli etiketlemeyiz (gorunmuyor)
HIDDEN_FRACTION = 0.60


def load_boxes_with_class(ann_path: Path) -> list[tuple[tuple[int, int, int, int], int]]:
    out: list[tuple[tuple[int, int, int, int], int]] = []
    if not ann_path.exists():
        return out
    for line in ann_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split(",")
        if len(parts) < 6:
            continue
        try:
            x, y, w, h, _score, cat = (int(float(p)) for p in parts[:6])
        except ValueError:
            continue
        if w <= 0 or h <= 0:
            continue
        cls = DIRECT_MAP.get(int(cat))
        if cls is None:          # ignored-regions (0) ve others (11) atlanir
            continue
        out.append(((x, y, x + w, y + h), cls))
    return out


def make_marker_v2(diameter: int, color, text: str, text_scale: float, squash: float) -> Image.Image:
    """Sartname Sekil 7-8 isareti; egik bakisi taklit etmek icin dikeyde basik."""
    scale = 4
    big = diameter * scale
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([0, 0, big - 1, big - 1], fill=(*color, 255))
    font = _font(max(8, int(big * text_scale)))
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((big - tw) / 2 - bbox[0], (big - th) / 2 - bbox[1]), text,
              fill=(255, 255, 255, 255), font=font)
    return img.resize((diameter, max(4, int(diameter * squash))), Image.LANCZOS)


def overlap_area(a, b) -> int:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    w = min(ax2, bx2) - max(ax1, bx1)
    h = min(ay2, by2) - max(ay1, by1)
    return w * h if w > 0 and h > 0 else 0


def clip(box, W, H):
    return (max(0, box[0]), max(0, box[1]), min(W, box[2]), min(H, box[3]))


def yolo_line(cls: int, box, W: int, H: int) -> str:
    x1, y1, x2, y2 = box
    return (f"{cls} {((x1 + x2) / 2) / W:.6f} {((y1 + y2) / 2) / H:.6f} "
            f"{(x2 - x1) / W:.6f} {(y2 - y1) / H:.6f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--out", type=Path, default=Path("data/processed/synthetic_uap_uai_v2"))
    ap.add_argument("--source", type=Path, required=True, help="images/ ve annotations/ iceren VisDrone klasoru")
    ap.add_argument("--split", choices=("train", "val"), required=True)
    ap.add_argument("--manifest", type=Path, help="data/splits/*.json; --subset ile yalniz o kumenin goruntuleri")
    ap.add_argument("--subset", choices=("calib", "test"))
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    if (args.manifest is None) != (args.subset is None):
        raise SystemExit("--manifest ve --subset birlikte verilmelidir")
    backgrounds = sorted((args.source / "images").glob("*.jpg"))
    if args.manifest is not None:
        members = json.loads(args.manifest.read_text(encoding="utf-8"))["splits"][args.subset]
        allowed = {item["file"] for item in members}
        backgrounds = [p for p in backgrounds if p.name in allowed]
    if not backgrounds:
        raise SystemExit(f"Arka plan bulunamadi: {args.source / 'images'}")

    split = args.split
    (args.out / "images" / split).mkdir(parents=True, exist_ok=True)
    (args.out / "labels" / split).mkdir(parents=True, exist_ok=True)

    manifest = []
    counts = {0: 0, 1: 0, 2: 0, 3: 0}

    for i in range(args.n):
        bg_path = rng.choice(backgrounds)
        obstacles = load_boxes_with_class(args.source / "annotations" / (bg_path.stem + ".txt"))

        bg = Image.open(bg_path).convert("RGB")
        W, H = bg.size

        is_uap = rng.random() < 0.5
        color, text, cls = (UAP_COLOR, "UAP", UAP_CLS) if is_uap else (UAI_COLOR, "UAI", UAI_CLS)

        diameter = int(W * rng.uniform(0.06, 0.20))
        squash = rng.uniform(0.45, 1.0)       # egik bakis
        text_scale = rng.uniform(0.28, 0.52)
        angle = rng.uniform(0, 360)

        marker = make_marker_v2(diameter, color, text, text_scale, squash)
        # isik farkini taklit et: isareti hafifce karart/aydinlat
        marker = ImageEnhance.Brightness(marker).enhance(rng.uniform(0.82, 1.12))

        rotated = marker.rotate(angle, expand=True, resample=Image.BICUBIC)
        rw, rh = rotated.size
        margin = max(rw, rh) // 2 + 1
        if W - margin <= margin or H - margin <= margin:
            continue
        cx = rng.randint(margin, W - margin)
        cy = rng.randint(margin, H - margin)
        bg.paste(rotated, (cx - rw // 2, cy - rh // 2), rotated)

        # etiket kutusu: donmus isaretin gercek alfa sinirlarindan
        ab = rotated.getbbox() or (0, 0, rw, rh)
        marker_box = clip((cx - rw // 2 + ab[0], cy - rh // 2 + ab[1],
                           cx - rw // 2 + ab[2], cy - rh // 2 + ab[3]), W, H)

        lines = [yolo_line(cls, marker_box, W, H)]
        counts[cls] += 1

        # %35 ihtimalle isaretin uzerine bir engel tasi (INILEMEZ ornegi)
        moved = None
        if rng.random() < 0.35 and obstacles:
            ob, ocls = rng.choice(obstacles)
            ow, oh = ob[2] - ob[0], ob[3] - ob[1]
            if 0 < ow < (marker_box[2] - marker_box[0]) and 0 < oh < (marker_box[3] - marker_box[1]):
                px = (marker_box[0] + marker_box[2]) // 2 - ow // 2
                py = (marker_box[1] + marker_box[3]) // 2 - oh // 2
                crop = Image.open(bg_path).convert("RGB").crop(ob)
                bg.paste(crop, (px, py))
                moved = (clip((px, py, px + ow, py + oh), W, H), ocls)

        landing_status = 1
        if moved is not None:
            lines.append(yolo_line(moved[1], moved[0], W, H))
            counts[moved[1]] += 1
            landing_status = 0

        # arka plandaki gercek engeller: isaretin altinda kalanlari yazma
        for ob, ocls in obstacles:
            ob = clip(ob, W, H)
            area = (ob[2] - ob[0]) * (ob[3] - ob[1])
            if area <= 0:
                continue
            if overlap_area(ob, marker_box) / area > HIDDEN_FRACTION:
                continue                      # isaretin altinda, gorunmuyor
            if overlap_area(ob, marker_box) > 0:
                landing_status = 0            # alanin uzerinde engel var
            lines.append(yolo_line(ocls, ob, W, H))
            counts[ocls] += 1

        name = f"synth2_{i:04d}"
        bg.save(args.out / "images" / split / f"{name}.jpg", quality=92)
        (args.out / "labels" / split / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        manifest.append({
            "name": name, "split": split, "cls": cls,
            "class_name": "UAP" if is_uap else "UAI",
            "landing_status": landing_status, "box": list(marker_box),
            "squash": round(squash, 3), "text_scale": round(text_scale, 3),
            "source_background": bg_path.name, "synthetic": True,
        })

    with (args.out / "manifest.jsonl").open("w", encoding="utf-8") as fh:
        for rec in manifest:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(f"uretilen goruntu: {len(manifest)}  ({split})")
    print(f"etiket sayilari -> Tasit:{counts[0]} Insan:{counts[1]} UAP:{counts[2]} UAI:{counts[3]}")


if __name__ == "__main__":
    main()
