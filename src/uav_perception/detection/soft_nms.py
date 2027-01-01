"""Soft-NMS: ortusen kutuyu silmek yerine guvenini dusurur.

NEDEN. VisDrone kalabalik bir veri kumesi -- bir goruntude 461 tespit tavana
dayandigini olctuk. Sert NMS, esigi asan her komsuyu SILER; yan yana duran
iki gercek yaya varsa ikincisi kaybolur. Soft-NMS (Bodla vd., ICCV 2017)
silmek yerine guveni ortusmeyle orantili dusurur: gercekten ayri iki nesne
dusuk guvenle de olsa hayatta kalir, gercek kopya ise sifira yaklasip
zaten elenir.

NEDEN BU KOL UCUZ. Egitim yok. Yalniz cikarim zamani degisiyor, yani
saatler degil dakikalar. Gece kosan alti kolun hepsi 1,5 saatlik egitim
istedi; bu kol ayni sorunun cevabini GPU sirasi beklemeden verebiliyor.

UYGULAMA NOTU. Ultralytics'in non_max_suppression'i icinde
`scores = x[:, 4]` bir GORUNUMDUR; skoru yerinde degistirince cagiran
taraftaki `x` de degisir ve dusurulmus guvenler ciktiya yansir. Bu
dogrulandi (tests/test_soft_nms.py). Yansimasaydi kol yarim olurdu:
kutu kumesi degisir ama mAP eski skorlarla hesaplanirdi.
"""

from __future__ import annotations

import torch


def kutu_iou(tek: torch.Tensor, cok: torch.Tensor) -> torch.Tensor:
    """(4,) kutu ile (N,4) kutular arasinda IoU -> (N,)."""
    x1 = torch.max(tek[0], cok[:, 0])
    y1 = torch.max(tek[1], cok[:, 1])
    x2 = torch.min(tek[2], cok[:, 2])
    y2 = torch.min(tek[3], cok[:, 3])
    kesisim = (x2 - x1).clamp(min=0) * (y2 - y1).clamp(min=0)
    a1 = (tek[2] - tek[0]).clamp(min=0) * (tek[3] - tek[1]).clamp(min=0)
    a2 = (cok[:, 2] - cok[:, 0]).clamp(min=0) * (cok[:, 3] - cok[:, 1]).clamp(min=0)
    return kesisim / (a1 + a2 - kesisim + 1e-7)


def soft_nms(
    boxes: torch.Tensor,
    scores: torch.Tensor,
    sigma: float = 0.5,
    skor_esigi: float = 0.001,
    en_fazla: int = 30000,
) -> torch.Tensor:
    """Gauss agirlikli Soft-NMS. `scores` YERINDE guncellenir.

    Donus: tutulan kutularin indeksleri, guven sirasina gore.
    """
    n = boxes.shape[0]
    if n == 0:
        return torch.empty(0, dtype=torch.long, device=boxes.device)

    kalan = scores.argsort(descending=True)[:en_fazla]
    tutulan: list[torch.Tensor] = []
    while kalan.numel() > 0:
        en_iyi = kalan[0]
        tutulan.append(en_iyi)
        if kalan.numel() == 1:
            break
        digerleri = kalan[1:]
        iou = kutu_iou(boxes[en_iyi], boxes[digerleri])
        # Gauss zayiflatma: ortusme buyudukce guven duser ama SIFIRLANMAZ.
        scores[digerleri] = scores[digerleri] * torch.exp(-(iou ** 2) / sigma)
        hayatta = digerleri[scores[digerleri] > skor_esigi]
        if hayatta.numel() == 0:
            break
        kalan = hayatta[scores[hayatta].argsort(descending=True)]
    return torch.stack(tutulan)
