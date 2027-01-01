"""AB-24: Soft-NMS'i dagitilan modelde olcer (EGITIM YOK).

Ayni agirlik, ayni veri, tek fark NMS. Once sert NMS (kontrol), sonra
Soft-NMS. Gerekce ve uygulama notu:
src/uav_perception/detection/soft_nms.py

SESSIZ BASARISIZLIK. Yama ultralytics'in nms_boxes'ini degistiriyor;
tutmazsa iki olcum de sert NMS ile kosar ve aralarinda fark cikmaz --
"Soft-NMS fark etmedi" diye yanlis rapor ederdik. Bu yuzden yama cagri
sayaci tutuyor ve sifirsa betik hata ile cikiyor.

Kullanim:
    py scripts/eval_soft_nms.py --sigma 0.5
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))

SAYAC = {"cagri": 0}


def olc(model_yolu: str, data: str, imgsz: int, max_det: int,
        device: str, ad: str) -> dict:
    from ultralytics import YOLO

    r = YOLO(model_yolu).val(
        data=data, imgsz=imgsz, max_det=max_det, conf=0.001, device=device,
        verbose=False, plots=False, project=str(KOK / "runs/degerlendirme"),
        name=ad, exist_ok=True)
    d = {"mAP50": float(r.box.map50), "mAP50_95": float(r.box.map)}
    for i, ap in enumerate(r.box.ap50.tolist()):
        d[f"sinif{i}_mAP50"] = float(ap)
    return d


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--model", default=str(KOK / "models/yolo11n_visdrone_v3.pt"))
    a.add_argument("--data", default=str(KOK / "data/processed/yolo/visdrone_test/dataset.yaml"))
    a.add_argument("--imgsz", type=int, default=1600)
    a.add_argument("--max-det", type=int, default=1500)
    a.add_argument("--device", default="0")
    a.add_argument("--sigma", type=float, default=0.5)
    a.add_argument("--skor-esigi", type=float, default=0.001)
    ns = a.parse_args()

    print("[AB-24] kontrol olcumu (sert NMS)...", flush=True)
    kontrol = olc(ns.model, ns.data, ns.imgsz, ns.max_det, ns.device, "snms_kontrol")
    print(f"  sert NMS : mAP50={kontrol['mAP50']:.4f}", flush=True)

    # Yamayi simdi yerlestir -- kontrol olcumu bozulmasin diye sonradan.
    import ultralytics.utils.nms as un

    from uav_perception.detection.soft_nms import soft_nms

    def yamali(boxes, scores, iou, rotated=False):
        SAYAC["cagri"] += 1
        return soft_nms(boxes, scores, sigma=ns.sigma, skor_esigi=ns.skor_esigi)

    un.nms_boxes = yamali
    print(f"[AB-24] Soft-NMS yamasi yerlestirildi: sigma={ns.sigma}", flush=True)

    yumusak = olc(ns.model, ns.data, ns.imgsz, ns.max_det, ns.device, "snms_soft")
    print(f"  Soft-NMS : mAP50={yumusak['mAP50']:.4f}", flush=True)

    if SAYAC["cagri"] == 0:
        print("YAMA TUTMADI -- iki olcum de sert NMS ile kostu", file=sys.stderr)
        return 2

    sonuc = {
        "sert_nms": kontrol,
        "soft_nms": yumusak,
        "fark_mAP50": yumusak["mAP50"] - kontrol["mAP50"],
        "sigma": ns.sigma,
        "nms_cagri": SAYAC["cagri"],
        "imgsz": ns.imgsz,
        "max_det": ns.max_det,
    }
    (KOK / "runs/degerlendirme").mkdir(parents=True, exist_ok=True)
    (KOK / "runs/degerlendirme/soft_nms.json").write_text(
        json.dumps(sonuc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(sonuc, indent=2, ensure_ascii=False))
    print(f"[AB-24] dogrulama: NMS yamasi {SAYAC['cagri']} kez cagrildi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
