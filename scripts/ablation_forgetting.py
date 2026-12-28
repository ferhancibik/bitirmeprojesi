"""AB-6: yeni siniflar (UAP/UAI) ogrenilirken eski siniflar unutuluyor mu? freeze x replay, dort kol.

Taban yalniz VisDrone ile egitilmis modeldir. Her kol AYNI SAYIDA gorsel gorur; replay kolunda
gorsellerin yarisi gercek VisDrone egitim karesidir. Tek degisenler freeze ve replay'dir.

DIKKAT: sentetik veri TAM etiketlidir (arka plandaki tasit ve insanlar da yazili). Yani replay'siz
kol da eski siniflari gorur; beklenen "felaket unutma" bu yuzden hafif cikabilir.

Kullanim:
    .venv/Scripts/python scripts/ablation_forgetting.py --base logs/train/ab_visdrone_n50/weights/best.pt \
        --device 0 --out runs/ablation/ab6_unutma
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import cv2
import yaml

from evaluate_inference import average_precision, match, predict, read_truth

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
NAMES = {0: "Tasit", 1: "Insan", 2: "UAP", 3: "UAI"}
ARMS = {"A": (0, False), "B": (10, False), "C": (0, True), "D": (10, True)}


def image_list(folder: Path) -> list[str]:
    return sorted(str(p) for p in folder.iterdir() if p.suffix.lower() in (".jpg", ".png"))


def write_data(out: Path, replay: bool, images: int) -> Path:
    processed = ROOT / "data" / "processed"
    synthetic = image_list(processed / "synth3_train" / "images" / "train")
    real = image_list(processed / "yolo" / "visdrone_real" / "images" / "train")
    rng = random.Random(SEED)
    chosen = rng.sample(synthetic, images // 2) + rng.sample(real, images // 2) if replay else rng.sample(synthetic, images)
    name = "replay" if replay else "sentetik"
    listing = (out / f"{name}.txt").resolve()
    listing.write_text("\n".join(chosen), encoding="utf-8")
    data = out / f"{name}.yaml"
    validation = str(processed / "synth3_val" / "images" / "val")
    data.write_text(yaml.safe_dump({"path": str(out.resolve()), "train": str(listing), "val": validation, "names": NAMES}),
                    encoding="utf-8")
    return data


def measure(model, data: str, device: str) -> dict:
    config = yaml.safe_load((ROOT / data).read_text(encoding="utf-8"))
    stats = []
    for path in image_list(Path(config["path"]) / config["val"]):
        image = cv2.imread(path)
        label = Path(path.replace("images", "labels")).with_suffix(".txt")
        stats.append(match(predict(model, image, (640, 1, 1), device, 0.5, 1000), read_truth(label, image.shape[1], image.shape[0])))
    return average_precision(stats)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--images", type=int, default=2000)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    from ultralytics import YOLO

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    result = []

    def record(arm: str, weights: str, **info) -> None:
        model = YOLO(weights)
        result.append({"kol": arm, **info,
                       "visdrone_test": measure(model, "data/processed/yolo/visdrone_test/dataset.yaml", args.device),
                       "sentetik_test": measure(model, "data/processed/yolo/synth3_test.yaml", args.device)})
        (out / "sonuc.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps(result[-1]), flush=True)

    record("taban", args.base)
    for arm, (freeze, replay) in ARMS.items():
        project = ROOT / "logs" / "train"
        YOLO(args.base).train(
            data=str(write_data(out, replay, args.images)), epochs=args.epochs, imgsz=640, batch=8, device=args.device,
            optimizer="SGD", lr0=0.003, cos_lr=True, freeze=freeze, seed=SEED, workers=1, patience=args.epochs,
            project=str(project), name=f"ab6_{arm}", exist_ok=True, plots=False,
        )
        # son tur: en iyi tur sentetik dogrulamaya gore secilir ve unutmayi gizleyebilir
        record(arm, str(project / f"ab6_{arm}" / "weights" / "last.pt"), freeze=freeze, replay=replay,
               gorsel=args.images, tur=args.epochs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
