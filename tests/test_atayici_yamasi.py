"""Atayici yamalarinin (AB-18, AB-20) gercekten takildigini sinar.

Neden bu test var. Yama, ultralytics'in IC yapisina dayaniyor:
`v8DetectionLoss.__init__` modul-global `TaskAlignedAssigner` adini
okuyor, biz de o adi degistiriyoruz. Ultralytics bir surum sonra o
satiri degistirirse yama SESSIZCE tutmaz; egitim normal kosar, sonuc
"NWD sonucu" diye raporlanir ve aslinda taban modeldir. Bu sessiz
basarisizlik en kotu turdendir, cunku sayilar makul gorunur.

Egitim betikleri de kendi icinde kontrol ediyor ve tutmazsa 2 koduyla
duruyor; bu test ayni seyi CI'da, GPU harcamadan yakalar.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "scripts"))

torch = pytest.importorskip("torch")
pytest.importorskip("ultralytics")

AGIRLIK = KOK / "models" / "yolo11n.pt"
pytestmark = pytest.mark.skipif(
    not AGIRLIK.exists(), reason="yolo11n.pt yok (NFR_001: calisma aninda indirilmez)"
)

# 11 px'lik bir Insan kutusu (olculen ortalama) ve 5 px kayma.
GT = torch.tensor([[100.0, 100.0, 111.0, 111.0]])
PD = torch.tensor([[105.0, 105.0, 116.0, 116.0]])


def _atayici(yama_kur=None):
    """Istege bagli yamayla bir v8DetectionLoss kurar ve atayicisini dondurur."""
    import ultralytics.utils.loss as ul
    from ultralytics import YOLO
    from ultralytics.utils.tal import TaskAlignedAssigner

    ozgun = ul.TaskAlignedAssigner
    try:
        if yama_kur is not None:
            ul.TaskAlignedAssigner = yama_kur(TaskAlignedAssigner)
        return YOLO(str(AGIRLIK)).model.init_criterion().assigner
    finally:
        ul.TaskAlignedAssigner = ozgun


@pytest.fixture(scope="module")
def taban():
    return _atayici()


def test_taban_atayici_varsayimlarimiz(taban):
    """Mekanizma gerekcemiz bu sayilara dayaniyor; degisirlerse haberimiz olsun."""
    assert taban.beta == 6.0, "IoU'nun ussu degismis; AB-18'in gerekcesi bu usse dayaniyor"
    assert taban.alpha == 0.5
    assert type(taban).__name__ == "TaskAlignedAssigner"


def test_taban_kucuk_kutuda_gercekten_cokuyor(taban):
    """Sorunun varligini test olarak sabitler."""
    v = float(taban.iou_calculation(GT, PD))
    assert v < 0.15
    assert v ** taban.beta < 1e-5        # pratikte sifir


def test_ab18_yamasi_takiliyor_ve_olcutu_yukseltiyor(taban):
    from train_nwd_atayici import nwd_atayici_sinifi

    a = _atayici(lambda t: nwd_atayici_sinifi(t, 0.5, 18.83))
    assert type(a).__name__ == "NWDTaskAlignedAssigner"
    yeni = float(a.iou_calculation(GT, PD))
    assert yeni > float(taban.iou_calculation(GT, PD))
    assert yeni ** a.beta > 1e-4         # artik yarisabilir


def test_ab20_yamasi_takiliyor_ve_daha_agresif(taban):
    """Uyarlanan agirlik 11 px'te 0,878; sabit 0,5'ten daha cok NWD katar."""
    from train_nwd_atayici import nwd_atayici_sinifi
    from train_nwd_uyarlanan import uyarlanan_atayici_sinifi

    sabit = _atayici(lambda t: nwd_atayici_sinifi(t, 0.5, 18.83))
    uyar = _atayici(lambda t: uyarlanan_atayici_sinifi(t, 18.83, 1.0, 6.0))
    assert type(uyar).__name__ == "UyarlananNWDAssigner"
    assert float(uyar.iou_calculation(GT, PD)) > float(sabit.iou_calculation(GT, PD))


def test_buyuk_kutuda_uyarlanan_geri_cekiliyor():
    """Tasarimin kalbi: CIoU calisiyorsa NWD karismamali."""
    from train_nwd_uyarlanan import uyarlanan_atayici_sinifi

    a = _atayici(lambda t: uyarlanan_atayici_sinifi(t, 18.83, 1.0, 6.0))
    taban = _atayici()
    buyuk_gt = torch.tensor([[0.0, 0.0, 200.0, 200.0]])
    buyuk_pd = torch.tensor([[5.0, 5.0, 205.0, 205.0]])
    fark_buyuk = (float(a.iou_calculation(buyuk_gt, buyuk_pd))
                  - float(taban.iou_calculation(buyuk_gt, buyuk_pd)))
    fark_kucuk = float(a.iou_calculation(GT, PD)) - float(taban.iou_calculation(GT, PD))
    assert fark_kucuk > fark_buyuk, "uyarlanan agirlik buyuk kutuda da ayni etkiyi yapiyor"
