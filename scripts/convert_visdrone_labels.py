"""VisDrone etiketlerini proje sinif semasina (Tasit=0, Insan=1) donusturur.

Gereksinim raporu onsel eslestirme kurali (bolum "Veri ve ortak altyapi"):
    pedestrian/people          -> Insan (1)
    car/van/truck/bus          -> Tasit (0)
    bicycle/motor/tricycle/
    awning-tricycle            -> ONCEDEN KOSULA BAGLIYDI ("sürücü ve
                                   yarışma tanımı incelenecektir"); 2026-12-15'te
                                   RESMI 2026 TEKNOFEST Havacilikta Yapay Zeka
                                   Yarismasi Teknik Sartnamesi (bolum 2.1.1,
                                   "Taşıt ve İnsan Tespiti") okunarak COZULDU:

    "Bisiklet ve motosiklet sürücüleri 'insan' olarak etiketlenmemelidir.
     Taşıt ve sürücüsü bir bütün olarak sadece 'taşıt' etiketi ile
     etiketlenmelidir." (sartname, s. 11-12)

    Bu nedenle: bicycle -> Tasit, motor -> Tasit (sartnamede acikca
    "Motosikletler" de "motorlu karayolu taşıtları" listesinde). Sartname
    tricycle/awning-tricycle'i ayri adlandirmaz, ama 4 sinif semasi
    (Tasit/Insan/UAP/UAI) tam kapsayici oldugundan ve bir tricycle acikca
    Insan/UAP/UAI olamayacagindan, AYNI ilke (surucu+arac=tek "taşıt")
    geregi tricycle/awning-tricycle de -> Tasit kabul edilir. Kaynak PDF:
    https://cdn.teknofest.org/media/upload/userFormUpload/2026_HAVACILIKTA_YAPAY_ZEKA_TEKNIK_SARTNAME_TR_v1_2026_04_20_QotGO.pdf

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
    3: 0,  # bicycle -> Tasit (sartname 2.1.1: surucu "insan" degil, "tasit" etiketlenir)
    4: 0,  # car -> Tasit
    5: 0,  # van -> Tasit
    6: 0,  # truck -> Tasit
    7: 0,  # tricycle -> Tasit (ayni ilke, bkz. modul docstring'i)
    8: 0,  # awning-tricycle -> Tasit (ayni ilke)
    9: 0,  # bus -> Tasit
    10: 0,  # motor -> Tasit (sartname 2.1.1: "Motosikletler" acikca "motorlu karayolu tasitlari" listesinde)
}
IGNORED_CATEGORIES = {0, 11}


def convert_annotation_file(ann_path: Path) -> list[dict]:
    """Doner: dogrudan donusturulen etiket listesi."""
    direct: list[dict] = []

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

    return direct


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
    for ann_file in sorted(ann_dir.glob("*.txt")):
        direct = convert_annotation_file(ann_file)
        if direct:
            all_direct[ann_file.stem] = direct

    with (out_dir / "labels_4class.json").open("w", encoding="utf-8") as fh:
        json.dump(all_direct, fh, ensure_ascii=False, indent=2)

    total_direct = sum(len(v) for v in all_direct.values())
    print(f"Donusturulen etiket: {total_direct} (bicycle/motor/tricycle/awning-tricycle artik dogrudan Tasit'e dahil - sartname 2.1.1)")
    print(f"UAP/UAI icin VisDrone'da karsilik yok; ayri hazirlanmalidir (docs/veri_indirme_notlari.md).")


if __name__ == "__main__":
    main()
