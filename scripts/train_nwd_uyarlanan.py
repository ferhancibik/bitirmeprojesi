"""AB-20: boyuta gore UYARLANAN NWD agirligi -- projenin ozgun katkisi.

AB-18 NWD'yi atayiciya koyuyor ama agirligi her boyutta sabit (0,5) tutuyor.
Oysa sorun boyuta bagli: 128 piksellik bir tasitta CIoU gayet saglam calisiyor,
orada NWD'yi zorla karistirmak sekil ve en-boy bilgisini sulandirmaktan baska
ise yaramaz. Agirlik boyutla degismeli.

Literaturde benzer fikirler var ama tureme bicimleri farkli:
  - DroneScan-YOLO (SAL-NWD): agirlik nesne ALANIYLA ters orantili
  - CoSWA-YOLOv12: GT boyutuna gore CIoU/NWD harmanlama
  - GS-YOLO: agirlik veri kumesindeki kucuk hedef ORANINDAN
Ucu de agirligi disaridan, sezgisel bir formulle koyuyor.

BIZIM FARKIMIZ: agirligi sezgiyle degil, atayicinin KENDI olcutunun o boyutta
ne kadar sinyal kaybettiginden turetiyoruz.

    w(s) = 1 - IoU(s, d_ref)^beta

s = GT kutusunun kenari sqrt(wh), beta = 6,0 (atayicinin kendi ussu),
d_ref = 1,0 piksel. Okunusu: "bir piksellik -- yani en iyi durumdaki --
yerellestirme hatasinda bu boyutta CIoU olcutunun kaybettigi sinyal orani."
CIoU hala is goruyorsa w kucuk kalir ve NWD kendiliginden cekilir; CIoU
cokmusse w 1'e gider ve yerini NWD alir. Serbest parametre tek: d_ref,
ve o da keyfi degil, olculebilir bir alt sinir.

d_ref = 1,0 neden: en iyi durumu temsil eder, dolayisiyla olcu gurultuyu
degil boyuttan gelen kirilganligi olcer. Kendi veri kumemizde en genis
dinamik araligi da o veriyor (8 px'te 0,94 -> 128 px'te 0,17; Insan
ortalamasi 0,87, Tasit 0,72).

Kullanim:
    py scripts/train_nwd_uyarlanan.py --d-ref 1.0 --C 18.83
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import torch
import ultralytics.utils.loss as ul
from ultralytics import YOLO
from ultralytics.utils.metrics import bbox_iou
from ultralytics.utils.tal import TaskAlignedAssigner

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "scripts"))
from train_nwd import nwd  # noqa: E402

SAYAC = {"cagri": 0, "agirlik_top": 0.0, "n": 0}


def uyarlanan_agirlik(gt: torch.Tensor, d_ref: float, beta: float) -> torch.Tensor:
    """CIoU olcutunun bu boyutta kaybettigi sinyal orani, [0,1]."""
    w = (gt[..., 2] - gt[..., 0]).clamp(min=0)
    h = (gt[..., 3] - gt[..., 1]).clamp(min=0)
    s = torch.sqrt((w * h).clamp(min=1e-9))
    ortak = (s - d_ref).clamp(min=0) ** 2
    iou_ref = ortak / (2 * s**2 - ortak).clamp(min=1e-9)
    return (1.0 - iou_ref**beta).clamp(0.0, 1.0)


def uyarlanan_atayici_sinifi(temel, C: float, d_ref: float, beta: float):
    class UyarlananNWDAssigner(temel):
        def iou_calculation(self, gt_bboxes, pd_bboxes):
            ciou = bbox_iou(gt_bboxes, pd_bboxes, xywh=False, CIoU=True).squeeze(-1).clamp_(0)
            n = nwd(gt_bboxes, pd_bboxes, C)
            a = uyarlanan_agirlik(gt_bboxes, d_ref, beta)
            SAYAC["cagri"] += 1
            SAYAC["agirlik_top"] += float(a.mean())
            SAYAC["n"] += 1
            return ((1.0 - a) * ciou + a * n).clamp_(0)

    UyarlananNWDAssigner.__name__ = "UyarlananNWDAssigner"
    return UyarlananNWDAssigner


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--data", default=str(KOK / "data/processed/yolo/visdrone_4sinif/dataset.yaml"))
    a.add_argument("--model", default="yolo11n.pt")
    a.add_argument("--epochs", type=int, default=50)
    a.add_argument("--imgsz", type=int, default=640)
    a.add_argument("--batch", type=int, default=8)
    a.add_argument("--seed", type=int, default=42)
    a.add_argument("--device", default="0")
    a.add_argument("--C", type=float, default=18.83)
    a.add_argument("--d-ref", type=float, default=1.0)
    a.add_argument("--beta", type=float, default=6.0, help="atayicinin kendi ussu")
    a.add_argument("--name", default=None)
    ns = a.parse_args()

    ul.TaskAlignedAssigner = uyarlanan_atayici_sinifi(
        TaskAlignedAssigner, ns.C, ns.d_ref, ns.beta)
    print(f"uyarlanan atayici: C={ns.C} d_ref={ns.d_ref} beta={ns.beta}")

    model = YOLO(ns.model)
    kriter = model.model.init_criterion() if hasattr(model.model, "init_criterion") else None
    if kriter is not None:
        tip = type(kriter.assigner).__name__
        print(f"atayici sinifi: {tip}")
        if tip != "UyarlananNWDAssigner":
            print("YAMA TUTMADI -- sahte sonuc uretmemek icin duruluyor", file=sys.stderr)
            return 2
        print("YAMA TUTTU")

    ad = ns.name or f"ab20_uyarlanan_d{ns.d_ref:g}_C{ns.C:g}"
    model.train(data=ns.data, epochs=ns.epochs, imgsz=ns.imgsz, batch=ns.batch,
                seed=ns.seed, device=ns.device, name=ad,
                project=str(KOK / "logs" / "train"))

    if SAYAC["cagri"] == 0:
        print("UYARI: iou_calculation hic cagrilmadi", file=sys.stderr)
        return 2
    print(f"iou_calculation {SAYAC['cagri']} kez cagrildi; "
          f"ortalama NWD agirligi {SAYAC['agirlik_top']/max(SAYAC['n'],1):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
