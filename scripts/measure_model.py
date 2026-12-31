"""Modeli birden cok veri kumesinde sinif bazinda olcer ve sonucu JSON'a yazar.

Test kumesi ayrica en buyuk cekim dizisi ve kalan diziler olarak ikiye ayrilir: goruntulerin
yarisi tek diziden geldigi icin toplam sayi tek basina yaniltici olabilir.

Kullanim:
    python scripts/measure_model.py --model models/yolo11n_visdrone_v3.pt --device 0 --imgsz 1600 \
        --out-json docs/model_olcum_v3.json
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
NAMES = {0: "Tasit", 1: "Insan", 2: "UAP", 3: "UAI"}


def measure(model, data: str, imgsz: int, device: str) -> dict:
    # workers=0: Windows'ta olcum icin ek surec acilmaz
    m = model.val(data=data, imgsz=imgsz, device=device, verbose=False, plots=False, workers=0, batch=2,
                  max_det=1000)
    counts = m.nt_per_class
    return {
        "mAP50": round(float(m.box.map50), 4),
        "mAP50_95": round(float(m.box.map), 4),
        "siniflar": {
            NAMES[int(c)]: {
                "mAP50": round(float(m.box.ap50[i]), 4),
                "mAP50_95": round(float(m.box.ap[i]), 4),
                "P": round(float(m.box.p[i]), 4),
                "R": round(float(m.box.r[i]), 4),
                "kutu": int(counts[int(c)]),
            }
            for i, c in enumerate(m.box.ap_class_index)
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--manifest", default="data/splits/visdrone.json")
    # --val ve --synth istege bagli: her kume her kopyada bulunmuyor (ornegin
    # synth3_test yeniden uretilmemisse). Verilmeyen kume olculmez; --test
    # zorunludur cunku dizi kirilimi ondan cikariliyor.
    parser.add_argument("--val", default=None)
    parser.add_argument("--test", default="data/processed/yolo/visdrone_test/dataset.yaml")
    parser.add_argument("--synth", default=None)
    parser.add_argument("--extra", nargs="*", default=[], help="ek kumeler: ad=dataset.yaml")
    parser.add_argument("--out-json", required=True)
    args = parser.parse_args()

    from ultralytics import YOLO

    model = YOLO(args.model)
    items = json.loads(Path(args.manifest).read_text(encoding="utf-8"))["splits"]["test"]
    largest, count = Counter(i["sequence"] for i in items).most_common(1)[0]
    image_dir = Path(yaml.safe_load(Path(args.test).read_text(encoding="utf-8"))["path"]) / "images" / "test"
    result = {"model": args.model, "imgsz": args.imgsz, "en_buyuk_dizi": [largest, count, len(items)]}
    with tempfile.TemporaryDirectory() as tmp:
        datasets = {"test": args.test}
        if args.val:
            datasets["val"] = args.val
        if args.synth:
            datasets["sentetik_test"] = args.synth
        datasets.update(item.split("=", 1) for item in args.extra)
        for name, keep in (("test_en_buyuk_dizi", True), ("test_kalan_diziler", False)):
            files = [str(image_dir / i["file"]) for i in items if (i["sequence"] == largest) is keep]
            listing = Path(tmp) / f"{name}.txt"
            listing.write_text("\n".join(files), encoding="utf-8")
            datasets[name] = str(Path(tmp) / f"{name}.yaml")
            Path(datasets[name]).write_text(
                yaml.safe_dump({"path": tmp, "train": str(listing), "val": str(listing), "names": NAMES}),
                encoding="utf-8",
            )
        for name, data in datasets.items():
            result[name] = measure(model, data, args.imgsz, args.device)
            print(name, json.dumps(result[name]), file=sys.stderr)
    Path(args.out_json).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
