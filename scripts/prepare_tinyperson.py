"""TinyPerson'i (COCO) bizim YOLO semamiza cevirir.

Neden bu kume: kendi test kumemizde olctugumuz darbogaz kucuk insan
(kucuk kovada recall 0,284). TinyPerson tam bu sorun icin kurulmus bagimsiz
bir kiyas kumesi; bulgularimizin VisDrone'a ozgu olup olmadigini orada
sinayabiliriz.

Sinif haritasi: TinyPerson'un iki sinifi da (sea_person, earth_person) bizim
Insan sinifimiza (indeks 1) duser. Sinif adlari bizim semamizla ayni tutulur
ki ayni model/etiket uzayi kullanilabilsin.

LISANS UYARISI: TinyPerson'in kontrol sartlari ticari kullanimi ve tanınabilir
insan iceren goruntulerin yayilmasini yasakliyor. Cikti data/processed/
altinda, yani .gitignore icinde; HICBIR goruntu depoya veya demo sitesine
konmamalidir.

Kullanim:
    py scripts/prepare_tinyperson.py
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
ANOT = KOK / "data" / "raw" / "tinyperson_indirme" / "tiny_set" / "annotations"
GORUNTU = KOK / "data" / "raw" / "tinyperson_acilmis"
CIKTI = KOK / "data" / "processed" / "yolo" / "tinyperson"

INSAN = 1  # bizim sema: 0 Tasit, 1 Insan, 2 UAP, 3 UAI


def bolum_hazirla(anot_dosya: Path, kaynak_kok: Path, bolum: str) -> dict:
    d = json.loads(anot_dosya.read_text(encoding="utf-8"))
    boyut = {g["id"]: (g["file_name"], g["width"], g["height"]) for g in d["images"]}
    kutular: dict[int, list[str]] = {}
    atlanan_dejenere = 0

    for a in d["annotations"]:
        if a.get("iscrowd"):
            continue
        x, y, w, h = a["bbox"]
        if w <= 0 or h <= 0:          # KUSUR-1 dersi: dejenere kutu sizmasin
            atlanan_dejenere += 1
            continue
        _, G, Y = boyut[a["image_id"]]
        cx, cy = (x + w / 2) / G, (y + h / 2) / Y
        nw, nh = w / G, h / Y
        if not (0 < nw <= 1 and 0 < nh <= 1):
            atlanan_dejenere += 1
            continue
        cx, cy = min(max(cx, 0.0), 1.0), min(max(cy, 0.0), 1.0)
        kutular.setdefault(a["image_id"], []).append(
            f"{INSAN} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}")

    gor_dizin = CIKTI / "images" / bolum
    et_dizin = CIKTI / "labels" / bolum
    gor_dizin.mkdir(parents=True, exist_ok=True)
    et_dizin.mkdir(parents=True, exist_ok=True)

    yazilan = bulunamayan = 0
    for gid, (ad, _, _) in boyut.items():
        kaynak = kaynak_kok / ad
        if not kaynak.exists():
            bulunamayan += 1
            continue
        yeni_ad = ad.replace("/", "__")
        shutil.copy2(kaynak, gor_dizin / yeni_ad)
        (et_dizin / f"{Path(yeni_ad).stem}.txt").write_text(
            "\n".join(kutular.get(gid, [])), encoding="utf-8")
        yazilan += 1

    return {"bolum": bolum, "goruntu": yazilan, "bulunamayan": bulunamayan,
            "kutu": sum(len(v) for v in kutular.values()),
            "atlanan_dejenere": atlanan_dejenere}


def main() -> int:
    ozet = [
        bolum_hazirla(ANOT / "tiny_set_train.json", GORUNTU / "train", "train"),
        bolum_hazirla(ANOT / "tiny_set_test.json", GORUNTU / "test", "val"),
    ]
    for o in ozet:
        print(f"  {o['bolum']:5s} {o['goruntu']:5d} goruntu  {o['kutu']:6d} kutu"
              f"  (bulunamayan {o['bulunamayan']}, dejenere {o['atlanan_dejenere']})")

    yaml = CIKTI / "dataset.yaml"
    yaml.write_text(
        f"# scripts/prepare_tinyperson.py tarafindan uretildi\n"
        f"path: {CIKTI}\ntrain: images/train\nval: images/val\n"
        "names:\n  0: Tasit\n  1: Insan\n  2: UAP\n  3: UAI\n", encoding="utf-8")
    (CIKTI / "ozet.json").write_text(json.dumps(ozet, indent=2), encoding="utf-8")
    print(f"yazildi: {yaml}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
