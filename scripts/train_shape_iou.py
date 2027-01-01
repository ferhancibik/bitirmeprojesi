"""AB-23: Shape-IoU kutu kaybiyla egitim.

NEDEN BU KOL. Tarama 5 (docs/literatur_kucuk_nesne.md) kayip ekseninde kucuk
nesne icin en dogrudan kaniti olan yontem olarak Shape-IoU'yu gosterdi.
Ayrica AB-20'yi batiran seye karsi yapisal onlemi var: cezalari exp(-omega)
uzerinden doyumlu, kucuk kutuda patlamiyor. Matematik ve gerekce:
src/uav_perception/kayiplar/shape_iou.py

KONTROL. ab3_yolo11n_50 ile ayni tarif: yolo11n.pt, visdrone_4sinif, 50 tur,
batch 8, 640 piksel, tohum 42. Tek fark kutu kaybi.

SESSIZ BASARISIZLIK. Yama ultralytics'in BboxLoss'unu disaridan degistiriyor;
tutmazsa egitim duz CIoU ile kosar ve sahte bir "Shape-IoU sonucu" verirdi.
Sayac ana surecte (kayip modelin icinde hesaplanir) tutuluyor ve egitim
sonunda sifirsa betik hata ile cikiyor.

Kullanim:
    py scripts/train_shape_iou.py --olcek 0.7
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import torch
import ultralytics.utils.loss as ul

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
from uav_perception.kayiplar import shape_iou  # noqa: E402

SAYAC = {"cagri": 0}


def shape_bbox_loss_sinifi(temel, olcek: float):
    class ShapeIoUBboxLoss(temel):
        def forward(self, pred_dist, pred_bboxes, anchor_points, target_bboxes,
                    target_scores, target_scores_sum, fg_mask, imgsz, stride):
            SAYAC["cagri"] += 1
            fg = fg_mask.nonzero(as_tuple=True)
            weight = target_scores[fg].sum(-1, keepdim=True)
            p, t = pred_bboxes[fg], target_bboxes[fg]

            kayip = 1.0 - shape_iou(p, t, olcek)
            loss_iou = (kayip.unsqueeze(-1) * weight).sum() / target_scores_sum

            if self.dfl_loss:
                hedef = ul.bbox2dist(anchor_points, target_bboxes,
                                     self.dfl_loss.reg_max - 1)
                loss_dfl = self.dfl_loss(
                    pred_dist[fg].view(-1, self.dfl_loss.reg_max),
                    hedef[fg]) * weight
                loss_dfl = loss_dfl.sum() / target_scores_sum
            else:
                loss_dfl = torch.tensor(0.0).to(pred_dist.device)
            return loss_iou, loss_dfl

    return ShapeIoUBboxLoss


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--data", default="data/processed/yolo/visdrone_4sinif/dataset.yaml")
    a.add_argument("--model", default="yolo11n.pt")
    a.add_argument("--epochs", type=int, default=50)
    a.add_argument("--imgsz", type=int, default=640)
    a.add_argument("--batch", type=int, default=8)
    a.add_argument("--device", default="0")
    a.add_argument("--seed", type=int, default=42)
    a.add_argument("--workers", type=int, default=2,
                   help="1 Ocak 2027: 8 isciyle kosarken bir isci cokup egitim dustu")
    a.add_argument("--olcek", type=float, default=0.7,
                   help="sekil agirligi ussu; makalenin varsayilani 0,7")
    a.add_argument("--name", default=None)
    a.add_argument("--project", default=str(KOK / "logs" / "train"))
    ns = a.parse_args()

    # v8DetectionLoss __init__ icinde modul-global BboxLoss'u okur; yama
    # model kurulmadan ONCE yerlesmeli.
    ul.BboxLoss = shape_bbox_loss_sinifi(ul.BboxLoss, ns.olcek)
    print(f"[AB-23] Shape-IoU yamasi yerlestirildi: olcek={ns.olcek}")

    from ultralytics import YOLO

    ad = ns.name or f"ab23_shapeiou_o{ns.olcek:g}"
    YOLO(ns.model).train(
        data=ns.data, epochs=ns.epochs, imgsz=ns.imgsz, batch=ns.batch,
        seed=ns.seed, device=ns.device, name=ad, project=ns.project,
        workers=ns.workers)

    if SAYAC["cagri"] == 0:
        print("YAMA TUTMADI -- sonuc Shape-IoU'yu yansitmiyor", file=sys.stderr)
        return 2
    print(f"[AB-23] dogrulama: Shape-IoU kaybi {SAYAC['cagri']} kez cagrildi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
