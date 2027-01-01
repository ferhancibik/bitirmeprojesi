"""Shape-IoU: kutunun SEKLINI ve OLCEGINI agirliklandiran kutu kaybi.

NEDEN. Gece kosan dort kol (AB-18/20/8/21) kayip ve atama geometrisinde
gurultu bandini asamadi. Tarama 5 kayip ekseninde kucuk nesne icin en
dogrudan kaniti olan yontemi Shape-IoU olarak gosterdi (arXiv 2312.17663):
yazarlari YOLOv8/YOLOv7'de SIoU uzerine +0,5-0,6 mAP50:95 bildiriyor ve ayni
makalede kucuk nesne icin Shape-NWD turevini de oneriyorlar.

FIKIR. CIoU gibi kayiplar merkez mesafesini ve en-boy oranini kutunun
kendi olcegine bakmadan cezalandirir. Shape-IoU cezalari kutunun sekline
gore agirliklandirir: ince uzun bir kutuda yatay kayma ile dikey kayma ayni
sey degildir. Kucuk nesnede bu fark orantili olarak buyuktur.

BIZIM NEGATIF SONUCUMUZLA ILISKISI. AB-20'de NWD agirligini kutu boyuna
gore uyarlamak ZARAR verdi (-0,0184). InterpIoU (arXiv 2507.12420) bunun
nedenini soyluyor: geometrik ceza terimleri kucuk kutularda kararsizlasiyor.
Shape-IoU'nun cezalari exp(-omega) uzerinden DOYUMLU -- omega buyudukce
terim 1'e yaklasir, patlamaz. Yani AB-20'yi batiran seye karsi yapisal bir
onlemi var. Kol bu yuzden secildi: ayni eksende ama farkli bir dayanikli
matematikle.
"""

from __future__ import annotations

import torch

EPS = 1e-7


def shape_iou(p: torch.Tensor, t: torch.Tensor, olcek: float = 0.7) -> torch.Tensor:
    """Shape-IoU degeri (1 = mukemmel ortusme) -- xyxy kutular icin.

    p, t: (N, 4) xyxy. Donus: (N,).

    `olcek` makaledeki sekil agirligi ussu; veri kumesine gore ayarlanir,
    yazarlarin varsayilani 0,7.
    """
    pw = (p[:, 2] - p[:, 0]).clamp(min=0)
    ph = (p[:, 3] - p[:, 1]).clamp(min=0)
    tw = (t[:, 2] - t[:, 0]).clamp(min=0)
    th = (t[:, 3] - t[:, 1]).clamp(min=0)

    # Saf IoU
    kesisim = (torch.min(p[:, 2], t[:, 2]) - torch.max(p[:, 0], t[:, 0])).clamp(min=0) * \
              (torch.min(p[:, 3], t[:, 3]) - torch.max(p[:, 1], t[:, 1])).clamp(min=0)
    birlesim = pw * ph + tw * th - kesisim + EPS
    iou = kesisim / birlesim

    # Sekil agirliklari: hedef kutunun en-boy orani belirler.
    tw_s = tw.clamp(min=EPS) ** olcek
    th_s = th.clamp(min=EPS) ** olcek
    toplam = (tw_s + th_s).clamp(min=EPS)
    ww = 2.0 * tw_s / toplam
    hh = 2.0 * th_s / toplam

    # En kucuk kapsayan kutunun kosegen karesi
    cw = torch.max(p[:, 2], t[:, 2]) - torch.min(p[:, 0], t[:, 0])
    ch = torch.max(p[:, 3], t[:, 3]) - torch.min(p[:, 1], t[:, 1])
    c2 = cw.pow(2) + ch.pow(2) + EPS

    # Merkez mesafesi -- x'e hh, y'ye ww ile agirliklandirilir (makaledeki gibi)
    dx = ((p[:, 0] + p[:, 2]) - (t[:, 0] + t[:, 2])).pow(2) / 4.0
    dy = ((p[:, 1] + p[:, 3]) - (t[:, 1] + t[:, 3])).pow(2) / 4.0
    mesafe = hh * dx / c2 + ww * dy / c2

    # Sekil cezasi: exp ile DOYUMLU, bu yuzden kucuk kutuda patlamiyor
    omega_w = hh * (pw - tw).abs() / torch.max(pw, tw).clamp(min=EPS)
    omega_h = ww * (ph - th).abs() / torch.max(ph, th).clamp(min=EPS)
    sekil = (1.0 - torch.exp(-omega_w)).pow(4) + (1.0 - torch.exp(-omega_h)).pow(4)

    return iou - mesafe - 0.5 * sekil


def shape_iou_kaybi(p: torch.Tensor, t: torch.Tensor, olcek: float = 0.7) -> torch.Tensor:
    """1 - Shape-IoU."""
    return 1.0 - shape_iou(p, t, olcek)
