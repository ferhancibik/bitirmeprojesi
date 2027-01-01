"""AB-8: NWD (Normalized Gaussian Wasserstein Distance) kaybiyla egitim.

Neden: olctugumuz boyut kirilimi (Insan kucuk 0,284 / orta 0,697 / buyuk 0,878)
darbogazin olcek oldugunu gosterdi. Literaturde kucuk nesne icin en uygun
eslesme NWD: IoU kucuk kutularda birkac piksellik kaymada cokuyor, NWD
kutulari Gauss dagilimi gibi ele alip bu kirilganligi asiyor. En onemlisi
CIKARIM MALIYETI SIFIR -- yalniz egitim degisiyor, model ve sure ayni kaliyor.
Bizim darbogazimiz CPU suresi oldugu icin SAHI'den uygun.

Kaynak: https://arxiv.org/pdf/2110.13389
Uygulamada IoU'nun YERINE degil YANINA konur (RFWNet'teki gibi agirlikli
toplam); saf NWD buyuk nesnede IoU'dan kotu.

ONEMLI -- sessiz basarisizliga karsi: ultralytics'in kaybini disaridan
yamaliyoruz. Yama tutmazsa egitim sessizce duz CIoU ile koscak ve sahte bir
"NWD sonucu" uretecektik. Bu yuzden yama sayac tutuyor ve egitim sonunda
cagrilmadiysa betik HATA ile cikiyor.

Kullanim:
    py scripts/train_nwd.py --data <dataset.yaml> --name ab8_nwd
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import torch
import ultralytics.utils.loss as ul
from ultralytics.utils.metrics import bbox_iou

KOK = Path(__file__).resolve().parents[1]

# Yamanin kac kez calistigi; sifir kalirsa sonuc gecersizdir.
SAYAC = {"cagri": 0}


def nwd(a: torch.Tensor, b: torch.Tensor, C: float) -> torch.Tensor:
    """Normalized Gaussian Wasserstein Distance benzerligi, xyxy kutular icin.

    Kutu N(mu, Sigma) gibi ele alinir: mu = merkez, Sigma = diag(w^2/4, h^2/4).
    W2^2 = |cx_a-cx_b|^2 + |cy_a-cy_b|^2 + ((w_a-w_b)/2)^2 + ((h_a-h_b)/2)^2
    NWD  = exp(-sqrt(W2^2) / C)
    C veri kumesine gore ayarlanir (makale de boyle soyluyor).
    """
    acx, acy = (a[..., 0] + a[..., 2]) / 2, (a[..., 1] + a[..., 3]) / 2
    bcx, bcy = (b[..., 0] + b[..., 2]) / 2, (b[..., 1] + b[..., 3]) / 2
    aw, ah = (a[..., 2] - a[..., 0]).clamp(min=0), (a[..., 3] - a[..., 1]).clamp(min=0)
    bw, bh = (b[..., 2] - b[..., 0]).clamp(min=0), (b[..., 3] - b[..., 1]).clamp(min=0)
    w2 = ((acx - bcx) ** 2 + (acy - bcy) ** 2
          + ((aw - bw) / 2) ** 2 + ((ah - bh) / 2) ** 2)
    return torch.exp(-torch.sqrt(w2.clamp(min=1e-9)) / C)


def nwd_bbox_loss_sinifi(temel, oran: float, C: float):
    """BboxLoss'u NWD terimi ekleyerek genisletir."""

    class NWDBboxLoss(temel):
        def forward(self, pred_dist, pred_bboxes, anchor_points, target_bboxes,
                    target_scores, target_scores_sum, fg_mask, imgsz, stride):
            SAYAC["cagri"] += 1
            fg = fg_mask.nonzero(as_tuple=True)
            weight = target_scores[fg].sum(-1, keepdim=True)
            p, t = pred_bboxes[fg], target_bboxes[fg]

            iou = bbox_iou(p, t, xywh=False, CIoU=True)
            kayip_iou = (1.0 - iou).squeeze(-1) if iou.ndim > 1 else (1.0 - iou)
            kayip_nwd = 1.0 - nwd(p, t, C)
            karma = (1.0 - oran) * kayip_iou + oran * kayip_nwd
            loss_iou = (karma.unsqueeze(-1) * weight).sum() / target_scores_sum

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

    return NWDBboxLoss


def main() -> int:
    a = argparse.ArgumentParser()
    # Varsayilan, kardes betiklerle (train_nwd_atayici / _uyarlanan /
    # train_kopyala_yapistir) AYNI: hepsi ayni kontrol koluyla kiyaslanmali,
    # yoksa ablasyon anlamsiz. Zorunlu tutuluyordu ve gece zinciri onu
    # vermeden cagiriyordu; kol sessizce dusuyordu.
    a.add_argument("--data", default="data/processed/yolo/visdrone_4sinif/dataset.yaml")
    a.add_argument("--model", default="yolo11n.pt")
    a.add_argument("--epochs", type=int, default=50)
    a.add_argument("--imgsz", type=int, default=640)
    a.add_argument("--batch", type=int, default=8)
    a.add_argument("--device", default="0")
    a.add_argument("--seed", type=int, default=42)
    a.add_argument("--workers", type=int, default=2)
    a.add_argument("--name", default="ab8_nwd")
    a.add_argument("--project", default=str(KOK / "runs" / "detect" / "logs" / "train"))
    a.add_argument("--oran", type=float, default=0.5,
                   help="NWD agirligi; 0 = saf CIoU (kontrol), 1 = saf NWD")
    a.add_argument("--C", type=float, default=2.0,
                   help="NWD normalizasyon sabiti, stride biriminde")
    ns = a.parse_args()

    # Yamayi modelin kayip nesnesi KURULMADAN once yerlestir: v8DetectionLoss
    # __init__ icinde modul-global BboxLoss'u okuyor.
    ul.BboxLoss = nwd_bbox_loss_sinifi(ul.BboxLoss, ns.oran, ns.C)
    print(f"[AB-8] NWD yamasi yerlestirildi: oran={ns.oran} C={ns.C}")

    from ultralytics import YOLO
    m = YOLO(ns.model)
    m.train(data=ns.data, epochs=ns.epochs, imgsz=ns.imgsz, batch=ns.batch,
            device=ns.device, seed=ns.seed, workers=ns.workers,
            name=ns.name, project=ns.project, exist_ok=True)

    # Sessiz basarisizlik denetimi: yama hic calismadiysa sonuc gecersiz.
    if SAYAC["cagri"] == 0:
        print("[AB-8] HATA: NWD kaybi hic cagrilmadi; yama tutmamis. "
              "Sonuc GECERSIZ, duz CIoU ile egitilmis olabilir.", file=sys.stderr)
        return 2
    print(f"[AB-8] dogrulama: NWD kaybi {SAYAC['cagri']} kez cagrildi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
