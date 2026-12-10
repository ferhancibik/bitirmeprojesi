"""VisDrone etiketlerini proje sinif semasina (Tasit=0, Insan=1) donusturur.

Gereksinim raporu onsel eslestirme kurali (bolum "Veri ve ortak altyapi"):
    pedestrian/people          -> Insan (1)
    car/van/truck/bus          -> Tasit (0)
    bicycle/motor ve benzeri   -> KOSULA BAGLI; OTOMATIK donusturulmez
                                   ("Otomatik toplu dönüşüm yapılmayacak;
                                   sürücü ve yarışma tanımı incelenecektir")
    tricycle/awning-tricycle   -> KOSULA BAGLI (ayni nedenle)

VisDrone etiket formati (her satir):
    <bbox_left>,<bbox_top>,<bbox_width>,<bbox_height>,<score>,<object_category>,<truncation>,<occlusion>

object_category (VisDrone resmi):
    0 ignored-regions, 1 pedestrian, 2 people, 3 bicycle, 4 car, 5 van,
    6 truck, 7 tricycle, 8 awning-tricycle, 9 bus, 10 motor, 11 others

Kullanim:
    python scripts/convert_visdrone_labels.py --annotations data/raw/visdrone/annotations \
        --images data/raw/visdrone/images --out data/processed/visdrone_4class

UAP/UAI icin VisDrone'da KARSILIK YOKTUR; bu siniflar resmi yarisma
UAP-UAI ornekleri veya kontrollu ek goruntulerle AYRICA etiketlenmelidir
(bkz. docs/veri_indirme_notlari.md).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

DIRECT_MAP = {
    1: 1,  # pedestrian -> Insan
    2: 1,  # people -> Insan
    4: 0,  # car -> Tasit
    5: 0,  # van -> Tasit
    6: 0,  # truck -> Tasit
    9: 0,  # bus -> Tasit
}
CONDITIONAL_CATEGORIES = {
    3: "bicycle",
    7: "tricycle",
    8: "awning-tricycle",
    10: "motor",
}
IGNORED_CATEGORIES = {0, 11}


def convert_annotation_file(ann_path: Path) -> tuple[list[dict], list[dict]]:
    """Doner: (dogrudan_donusturulen, elle_incelenmesi_gereken) etiket listeleri."""
    direct: list[dict] = []
    needs_review: list[dict] = []

    for line in ann_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(",")
        if len(parts) < 8:
            continue
        x, y, w, h, score, category, truncation, occlusion = (int(float(p)) for p in parts[:8])
        if category in IGNORED_CATEGORIES:
            continue

        record = {
            "top_left_x": x,
            "top_left_y": y,
            "bottom_right_x": x + w,
            "bottom_right_y": y + h,
            "truncation": truncation,
            "occlusion": occlusion,
            "source_category": category,
        }

        if category in DIRECT_MAP:
            record["cls"] = DIRECT_MAP[category]
            direct.append(record)
        elif category in CONDITIONAL_CATEGORIES:
            record["source_category_name"] = CONDITIONAL_CATEGORIES[category]
            record["reason"] = "surucu_ve_yarisma_tanimi_incelenecek"
            needs_review.append(record)

    return direct, needs_review


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--annotations", required=True, help="VisDrone *.txt etiket klasoru")
    parser.add_argument("--images", required=True, help="VisDrone goruntu klasoru (bilgi amacli, kopyalanmaz)")
    parser.add_argument("--out", required=True, help="Cikti klasoru")
    args = parser.parse_args()

    ann_dir = Path(args.annotations)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    all_direct = {}
    all_review = {}
    for ann_file in sorted(ann_dir.glob("*.txt")):
        direct, review = convert_annotation_file(ann_file)
        if direct:
            all_direct[ann_file.stem] = direct
        if review:
            all_review[ann_file.stem] = review

    with (out_dir / "labels_4class.json").open("w", encoding="utf-8") as fh:
        json.dump(all_direct, fh, ensure_ascii=False, indent=2)
    with (out_dir / "review_needed.jsonl").open("w", encoding="utf-8") as fh:
        for frame_id, records in all_review.items():
            for rec in records:
                fh.write(json.dumps({"frame": frame_id, **rec}, ensure_ascii=False) + "\n")

    total_direct = sum(len(v) for v in all_direct.values())
    total_review = sum(len(v) for v in all_review.values())
    print(f"Dogrudan donusturulen etiket: {total_direct}")
    print(f"Elle inceleme gereken (bicycle/motor/tricycle) etiket: {total_review} -> {out_dir / 'review_needed.jsonl'}")
    print(f"UAP/UAI icin VisDrone'da karsilik yok; ayri hazirlanmalidir (docs/veri_indirme_notlari.md).")


if __name__ == "__main__":
    main()
