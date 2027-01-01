"""AB-23 Shape-IoU kaybinin matematigi ve kucuk kutuda kararliligi."""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from uav_perception.kayiplar import shape_iou, shape_iou_kaybi  # noqa: E402


def kutu(*v):
    return torch.tensor([list(v)], dtype=torch.float32)


def test_ayni_kutu_bir_verir():
    k = kutu(10, 10, 20, 20)
    assert float(shape_iou(k, k)) == pytest.approx(1.0, abs=1e-5)


def test_kayma_cezalandiriliyor():
    hedef = kutu(10, 10, 20, 20)
    assert float(shape_iou(kutu(12, 10, 22, 20), hedef)) < float(shape_iou(hedef, hedef))


def test_uzak_kutu_negatife_gidiyor():
    assert float(shape_iou(kutu(100, 100, 110, 110), kutu(10, 10, 20, 20))) < 0


def test_kayip_sifir_ile_iki_arasinda_makul():
    hedef = kutu(10, 10, 20, 20)
    assert 0.0 <= float(shape_iou_kaybi(hedef, hedef)) < 1e-4


def test_kucuk_kutuda_patlamiyor():
    """AB-20'yi batiran sey buydu: kucuk kutuda geometrik ceza kararsizlasiyor.

    Shape-IoU'nun sekil cezasi exp(-omega) uzerinden doyumlu. 4 piksellik bir
    kutuda 1 piksellik kayma, kaybi sonlu ve makul bir araliksa kol guvenli.
    """
    hedef = kutu(100, 100, 104, 104)      # 4 px
    kaymis = kutu(101, 100, 105, 104)     # 1 px kayma
    k = float(shape_iou_kaybi(kaymis, hedef))
    assert torch.isfinite(torch.tensor(k))
    assert 0.0 < k < 2.0


def test_dejenere_kutu_nan_uretmiyor():
    """Sifir alanli kutu egitim sirasinda gelebilir; NaN butun kosuyu bozar."""
    k = shape_iou_kaybi(kutu(10, 10, 10, 10), kutu(10, 10, 20, 20))
    assert torch.isfinite(k).all()


def test_toplu_hesap_tek_tek_ile_ayni():
    a = torch.tensor([[0., 0., 10., 10.], [5., 5., 25., 15.]])
    b = torch.tensor([[1., 1., 11., 11.], [5., 5., 25., 25.]])
    toplu = shape_iou(a, b)
    for i in range(2):
        assert float(toplu[i]) == pytest.approx(
            float(shape_iou(a[i:i + 1], b[i:i + 1])), abs=1e-6)
