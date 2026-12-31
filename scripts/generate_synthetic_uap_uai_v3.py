"""UAP/UAI sentetik veri seti - surum 3 (cesitlilik). SENTETIKTIR, gercek saha goruntusu degildir.

v2'ye gore farklar:
  boyut        isaret 4,5 m; karedeki otomobillerin ortanca uzun kenarina gore olceklenir
  perspektif   egik bakis: basiklik + uzak kenarin daralmasi (homografi)
  zemin        isaret, altindaki zeminin aydinlik dokusunu tasir; mevcut nesnelerin ustune konmaz
  golge        rastgele yonlu yumusak golge seridi
  ortulme      nesne kirpintisi ya da zemin/bitki parcasi isaretin bir kismini kapatir
  hava         degradation.degrade() ile hafif bozulma

landing_status: ustunde nesne/ortulme varsa 0. Golge ve hava durumu degistirmez.
Her kume yalniz kendi arka planlarindan uretilir (sizinti uyarisi: v2).

Kullanim:
    py scripts/generate_synthetic_uap_uai_v3.py --source data/raw/VisDrone2019-DET-train \
        --split train --n 2000 --out data/processed/synth3_train
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from generate_synthetic_uap_uai import UAI_CLS, UAI_COLOR, UAP_CLS, UAP_COLOR  # noqa: E402
from generate_synthetic_uap_uai_v2 import (  # noqa: E402
    clip,
    load_boxes_with_class,
    make_marker_v2,
    overlap_area,
    yolo_line,
)

from uav_perception.degradation import KINDS, degrade  # noqa: E402

CAR = 4  # VisDrone kategorisi
MIN_DIAMETER = 20


def car_length(annotation: Path) -> float | None:
    rows = [line.split(",") for line in annotation.read_text(encoding="utf-8").splitlines() if line.strip()]
    sizes = [max(int(r[2]), int(r[3])) for r in rows if int(r[5]) == CAR]
    return float(np.median(sizes)) if len(sizes) >= 3 else None


def render_marker(rng: random.Random, diameter: int, color, text: str, squash: float, taper: float):
    """(BGR float, alfa 0-1), perspektif uygulanmis ve sikica kirpilmis."""
    flat = make_marker_v2(diameter * 2, color, text, rng.uniform(0.28, 0.52), 1.0)
    rgba = np.array(flat.rotate(rng.uniform(0, 360)))
    size, height = rgba.shape[0], max(4, round(diameter * squash))
    inset = diameter * taper / 2
    source = np.float32([[0, 0], [size, 0], [size, size], [0, size]])
    target = np.float32([[inset, 0], [diameter - inset, 0], [diameter, height], [0, height]])
    warped = cv2.warpPerspective(
        rgba, cv2.getPerspectiveTransform(source, target), (diameter, height), flags=cv2.INTER_AREA
    )
    ys, xs = np.nonzero(warped[..., 3] > 127)
    warped = warped[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    alpha = cv2.GaussianBlur(warped[..., 3].astype(np.float32) / 255.0, (3, 3), 0)
    # Kenarda saydam siyah karismasin: renk duz zeminle doldurulur.
    solid = np.where(warped[..., 3:] > 127, warped[..., 2::-1], np.array(color[::-1], np.uint8))
    return solid.astype(np.float32), alpha


def shadow_band(rng: random.Random, height: int, width: int) -> np.ndarray:
    """0-1 golge carpani; rastgele yonlu yumusak kenarli serit."""
    angle = rng.uniform(0, np.pi)
    ys, xs = np.mgrid[0:height, 0:width]
    distance = (xs - width * rng.uniform(0.2, 0.8)) * np.cos(angle) + (ys - height * rng.uniform(0.2, 0.8)) * np.sin(angle)
    half = max(width, height) * rng.uniform(0.1, 0.35)
    soft = np.clip((half - np.abs(distance)) / max(1.5, half * 0.15), 0, 1)
    return (1.0 - rng.uniform(0.3, 0.6) * soft).astype(np.float32)


def place(rng: random.Random, width: int, height: int, w: int, h: int, obstacles) -> tuple[int, int] | None:
    for _ in range(40):
        x, y = rng.randint(0, width - w), rng.randint(0, height - h)
        if all(overlap_area((x, y, x + w, y + h), box) == 0 for box, _ in obstacles):
            return x, y
    return None


def compose(rng: random.Random, image: np.ndarray, obstacles, car: float | None, seed: int):
    """(goruntu, isaret sinifi, kutu, eklenen nesneler, oznitelikler) ya da None (yer bulunamadi)."""
    height, width = image.shape[:2]
    diameter = car * rng.uniform(0.9, 1.4) if car else width * rng.uniform(0.02, 0.15)
    diameter = int(np.clip(diameter, MIN_DIAMETER, width * 0.2))
    cls, color, text = rng.choice(((UAP_CLS, UAP_COLOR, "UAP"), (UAI_CLS, UAI_COLOR, "UAI")))
    squash, taper = rng.uniform(0.4, 1.0), rng.uniform(0.0, 0.25)
    marker, alpha = render_marker(rng, diameter, color, text, squash, taper)
    h, w = alpha.shape
    position = place(rng, width, height, w, h, obstacles)
    if position is None:
        return None
    x, y = position
    out = image.copy()
    region = out[y : y + h, x : x + w].astype(np.float32)

    # Zemin dokusu ve sahne aydinligi isarete tasinir.
    light = cv2.cvtColor(region.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) + 8.0
    texture = np.clip(light / light.mean(), 0.5, 1.6) ** rng.uniform(0.2, 0.7)
    exposure = np.clip(light.mean() / 120.0, 0.35, 1.15) ** 0.6
    marker = marker * (texture * exposure)[..., None]
    shadow = rng.random() < 0.4
    if shadow:
        marker = marker * shadow_band(rng, h, w)[..., None]
    out[y : y + h, x : x + w] = np.clip(marker * alpha[..., None] + region * (1 - alpha[..., None]), 0, 255)
    box = (x, y, x + w, y + h)

    added, occlusion = [], "yok"
    draw = rng.random()
    if draw < 0.3:  # isaretin ustune ayni kareden bir nesne tasi
        fits = [(b, c) for b, c in obstacles if 4 <= b[2] - b[0] < 0.7 * w and 4 <= b[3] - b[1] < 0.7 * h]
        if fits:
            source, object_cls = rng.choice(fits)
            ow, oh = source[2] - source[0], source[3] - source[1]
            px, py = rng.randint(x, x + w - ow), rng.randint(y, y + h - oh)
            out[py : py + oh, px : px + ow] = image[source[1] : source[3], source[0] : source[2]]
            added, occlusion = [((px, py, px + ow, py + oh), object_cls)], "nesne"
    elif draw < 0.5:  # duzensiz kenarli zemin/bitki parcasi, isaretin kenarindan
        blob = np.zeros((h, w), np.uint8)
        centre = np.array([rng.choice((0.0, 1.0)) * w, rng.uniform(0, 1) * h])
        radius = rng.uniform(0.2, 0.45)
        points = [
            centre + rng.uniform(0.6, 1.0) * radius * np.array([w * np.cos(a), h * np.sin(a)])
            for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)
        ]
        cv2.fillPoly(blob, [np.round(points).astype(np.int32)], 255)
        patch_at = place(rng, width, height, w, h, [*obstacles, (box, 0)])
        if patch_at is not None:
            sx, sy = patch_at
            mask = (cv2.GaussianBlur(blob, (3, 3), 0) / 255.0)[..., None]
            target = out[y : y + h, x : x + w]
            out[y : y + h, x : x + w] = (image[sy : sy + h, sx : sx + w] * mask + target * (1 - mask)).astype(np.uint8)
            occlusion = "zemin"
    weather = (rng.choice(KINDS), rng.choice((1, 2))) if rng.random() < 0.4 else None
    if weather:
        out = degrade(out, *weather, seed=seed)
    traits = {
        "diameter": diameter, "squash": round(squash, 3), "taper": round(taper, 3), "shadow": shadow,
        "occlusion": occlusion, "weather": None if weather is None else f"{weather[0]}{weather[1]}",
        "size_from_cars": car is not None, "ground_bgr": [round(float(v)) for v in region.mean(axis=(0, 1))],
    }
    return out, cls, box, added, traits


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--source", type=Path, required=True, help="images/ ve annotations/ iceren VisDrone klasoru")
    ap.add_argument("--split", choices=("train", "val"), required=True)
    ap.add_argument("--manifest", type=Path, help="data/splits/*.json; --subset ile yalniz o kumenin goruntuleri")
    ap.add_argument("--subset", choices=("calib", "test"))
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    if (args.manifest is None) != (args.subset is None):
        ap.error("--manifest ve --subset birlikte verilmelidir")
    if (args.out / "manifest.jsonl").exists():
        ap.error(f"cikti klasoru dolu: {args.out}")

    backgrounds = sorted((args.source / "images").glob("*.jpg"))
    if args.manifest is not None:
        members = json.loads(args.manifest.read_text(encoding="utf-8"))["splits"][args.subset]
        allowed = {item["file"] for item in members}
        backgrounds = [p for p in backgrounds if p.name in allowed]
    if not backgrounds:
        raise SystemExit(f"Arka plan bulunamadi: {args.source / 'images'}")

    for part in ("images", "labels"):
        (args.out / part / args.split).mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    records, counts, attempts = [], Counter(), 0
    while len(records) < args.n:
        attempts += 1
        if attempts > 20 * args.n:
            raise SystemExit("isaret icin yeterli bos zemin bulunamadi")
        background = rng.choice(backgrounds)
        annotation = args.source / "annotations" / f"{background.stem}.txt"
        image = cv2.imread(str(background))
        height, width = image.shape[:2]
        obstacles = [(clip(b, width, height), c) for b, c in load_boxes_with_class(annotation)]
        made = compose(rng, image, obstacles, car_length(annotation), args.seed + len(records))
        if made is None:
            continue
        out, cls, box, added, traits = made
        labels = [(cls, box), *((c, b) for b, c in added), *((c, b) for b, c in obstacles)]
        name = f"synth3_{len(records):05d}"
        cv2.imwrite(str(args.out / "images" / args.split / f"{name}.jpg"), out, [cv2.IMWRITE_JPEG_QUALITY, 92])
        (args.out / "labels" / args.split / f"{name}.txt").write_text(
            "\n".join(yolo_line(c, b, width, height) for c, b in labels) + "\n", encoding="utf-8")
        counts.update(c for c, _ in labels)
        records.append({
            "name": name, "split": args.split, "cls": cls, "class_name": "UAP" if cls == UAP_CLS else "UAI",
            "landing_status": int(traits["occlusion"] == "yok"), "box": list(box), **traits,
            "source_background": background.name, "synthetic": True,
        })
    with (args.out / "manifest.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    print(f"uretilen goruntu: {len(records)} ({args.split}), arka plan: {len({r['source_background'] for r in records})}")
    print(f"etiket sayilari: {dict(sorted(counts.items()))}")
    for key in ("class_name", "landing_status", "occlusion", "shadow", "weather", "size_from_cars"):
        print(key, dict(Counter(str(r[key]) for r in records)))
    print("cap [px] %5/50/95:", np.percentile([r["diameter"] for r in records], (5, 50, 95)).round())


if __name__ == "__main__":
    main()
