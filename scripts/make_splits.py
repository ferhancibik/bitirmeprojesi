"""VisDrone train / val / test-dev klasorlerinden sizintisiz bolme bildirimi uretir.

Kullanim:
    py scripts/make_splits.py \
        --train data/raw/VisDrone2019-DET-train/images \
        --val data/raw/VisDrone2019-DET-val/images \
        --testdev data/raw/VisDrone2019-DET-test-dev/images \
        --out data/splits/visdrone.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.data_splits import build_splits, summarize_splits  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", required=True)
    parser.add_argument("--val", required=True)
    parser.add_argument("--testdev", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--calib-fraction", type=float, default=0.5)
    args = parser.parse_args()

    manifest = build_splits(args.train, args.val, args.testdev, args.seed, args.calib_fraction)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=1), encoding="utf-8")

    print(f"{'kume':<8}{'goruntu':>9}{'dizi':>7}{'en buyuk dizi':>16}")
    for name, s in summarize_splits(manifest).items():
        print(f"{name:<8}{s['goruntu']:>9}{s['dizi']:>7}{s['en_buyuk_dizi_payi']:>15.1%}")
    print(f"Egitimde goruldugu icin dislanan test-dev dizisi: {len(manifest['excluded_testdev_sequences'])}")
    shared = manifest["train_val_shared_sequences"]
    if shared:
        print(f"UYARI: resmi train ve val {len(shared)} dizi paylasiyor; val sonucu iyimser olabilir.")
    print(f"Yazildi: {out}")


if __name__ == "__main__":
    main()
