"""AB-7: sentetik verinin CESITLILIGI ise yariyor mu? Ayni sayida v2 ve v3 goruntusu, uc tohum.

Tek degisen uretectir (v2: buyuk, duz isaretler; v3: gercekci boyut, perspektif, golge, ortulme).
Taban model, tur, girdi boyutu ve goruntu sayisi aynidir; taban UAP/UAI hic gormemistir. v1 kolu
yoktur: v1 uretecinin arka planlari val kumesinden gelir.

Kullanim:
    .venv/Scripts/python scripts/ablation_diversity.py --base logs/train/ab_visdrone_n50/weights/best.pt \
        --device 0 --out runs/ablation/ab7_cesitlilik
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import yaml
from ablation_forgetting import NAMES, ROOT, image_list, measure

ARMS = {"v2": "synth_train", "v3": "synth3_train"}


def write_data(out: Path, arm: str, images: int, seed: int) -> Path:
    processed = ROOT / "data" / "processed"
    chosen = random.Random(seed).sample(image_list(processed / ARMS[arm] / "images" / "train"), images)
    listing = (out / f"{arm}_{seed}.txt").resolve()
    listing.write_text("\n".join(chosen), encoding="utf-8")
    data = out / f"{arm}_{seed}.yaml"
    data.write_text(yaml.safe_dump({"path": str(out.resolve()), "train": str(listing), "names": NAMES,
                                    "val": str(processed / "synth3_val" / "images" / "val")}), encoding="utf-8")
    return data


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--images", type=int, default=800)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--seeds", type=int, nargs="+", default=[42, 43, 44])
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    from ultralytics import YOLO

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    # SURDURULEBILIR. Onceki surum sonuc.json'u her kosuda sifirdan yaziyordu;
    # eksik tohumlari tamamlamak icin kosturmak, biten tohumlarin sonucunu
    # SILIYORDU. Artik mevcut dosya okunuyor ve biten (kol, tohum) ciftleri
    # atlaniyor.
    sonuc_dosya = out / "sonuc.json"
    result = json.loads(sonuc_dosya.read_text(encoding="utf-8")) if sonuc_dosya.exists() else []
    bitenler = {(r["kol"], r["tohum"]) for r in result}
    for seed in args.seeds:
        for arm in ARMS:
            if (arm, seed) in bitenler:
                print(f"atlandi (zaten var): kol={arm} tohum={seed}", flush=True)
                continue
            project, name = ROOT / "logs" / "train", f"ab7_{arm}_{seed}"
            YOLO(args.base).train(
                data=str(write_data(out, arm, args.images, seed)), epochs=args.epochs, imgsz=640, batch=8,
                device=args.device, optimizer="SGD", lr0=0.003, cos_lr=True, seed=seed, workers=1,
                patience=args.epochs, project=str(project), name=name, exist_ok=True, plots=False,
            )
            model = YOLO(str(project / name / "weights" / "last.pt"))
            result.append({"kol": arm, "tohum": seed, "gorsel": args.images, "tur": args.epochs,
                           "v2_test": measure(model, "data/processed/yolo/synth_test.yaml", args.device),
                           "v3_test": measure(model, "data/processed/yolo/synth3_test.yaml", args.device)})
            sonuc_dosya.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
            print(json.dumps(result[-1]), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
