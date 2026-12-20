"""Iki modeli AYNI dogrulama setinde sinif bazinda olcup karsilastirir.

Ince ayardan sonra sorulmasi gereken iki soru var:
  1) UAP/UAI artik tespit ediliyor mu?
  2) Tasit/Insan basarimi bozuldu mu? (yeni sinif ogrenirken eskiyi
     unutmak - catastrophic forgetting - gercek bir risk)

Bu yuzden karsilastirma TEK bir toplam sayiya degil, sinif bazina bakar.

Kullanim:
    py scripts/compare_models.py --data data/processed/uap_finetune.yaml \
        --models models/yolov10n.pt runs/finetune/uap_uai_ft/weights/best.pt
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ultralytics import YOLO


def evaluate(weights: str, data: str, imgsz: int) -> dict:
    model = YOLO(weights)
    m = model.val(data=data, imgsz=imgsz, device="cpu", verbose=False, plots=False)
    names = model.names
    out = {"genel_mAP50": float(m.box.map50), "genel_mAP50_95": float(m.box.map)}
    per = {}
    for i, c in enumerate(m.box.ap_class_index):
        per[names[int(c)]] = {
            "mAP50": float(m.box.ap50[i]),
            "P": float(m.box.p[i]),
            "R": float(m.box.r[i]),
        }
    out["siniflar"] = per
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--imgsz", type=int, default=512)
    args = ap.parse_args()

    results = {}
    for w in args.models:
        if not Path(w).exists():
            print(f"ATLANDI (dosya yok): {w}")
            continue
        print(f"\n>>> olculuyor: {w}")
        results[w] = evaluate(w, args.data, args.imgsz)

    print("\n" + "=" * 72)
    print(f"{'':<34}", end="")
    for w in results:
        print(f"{Path(w).parent.parent.name or Path(w).stem:>18}", end="")
    print()
    print("=" * 72)

    classes = sorted({c for r in results.values() for c in r["siniflar"]})
    for c in classes:
        for metric in ("mAP50", "P", "R"):
            print(f"{c + ' ' + metric:<34}", end="")
            for w in results:
                v = results[w]["siniflar"].get(c, {}).get(metric)
                print(f"{(f'{v:.3f}' if v is not None else '-'):>18}", end="")
            print()
    print("-" * 72)
    for metric in ("genel_mAP50", "genel_mAP50_95"):
        print(f"{metric:<34}", end="")
        for w in results:
            print(f"{results[w][metric]:>18.3f}", end="")
        print()


if __name__ == "__main__":
    main()
