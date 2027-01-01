"""SPD-Conv kolunun (AB-22) sessizce duz modele donmedigini guvenceye alir.

Buradaki testler hiz icin degil, DURUSTLUK icin: yama tutmazsa egitim normal
kosar ve sonucu "SPD-Conv sonucu" diye raporlariz. Ayni tuzaga AB-18/AB-20'de
de karsi onlem alinmisti.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("ultralytics")

from uav_perception.modeller import SPDConv, spd_ile_degistir  # noqa: E402


def test_uzayi_kanala_kanali_dortler_boyutu_yariler():
    x = torch.randn(2, 8, 16, 16)
    y = SPDConv.uzayi_kanala(x)
    assert y.shape == (2, 32, 8, 8)


def test_hicbir_piksel_kaybolmuyor():
    """SPD'nin butun iddiasi bu: indirgeme bilgi kaybetmiyor.

    Stride'li konvolusyon piksellerin dortte ucunu atar; space-to-depth
    hepsini kanala tasir. Girdideki her deger ciktida bir kez bulunmali.
    """
    x = torch.arange(1 * 1 * 4 * 4, dtype=torch.float32).reshape(1, 1, 4, 4)
    y = SPDConv.uzayi_kanala(x)
    assert sorted(y.flatten().tolist()) == sorted(x.flatten().tolist())


def test_tek_sayili_kenar_patlatmiyor():
    x = torch.randn(1, 4, 7, 9)
    y = SPDConv.uzayi_kanala(x)
    assert y.shape[0] == 1 and y.shape[1] == 16


def test_cikti_sekli_stride2_conv_ile_ayni():
    from ultralytics.nn.modules.conv import Conv

    ozgun = Conv(16, 32, 3, 2)
    spd = SPDConv(ozgun, 16, 32, 3)
    x = torch.randn(1, 16, 64, 64)
    with torch.no_grad():
        assert spd(x).shape == ozgun(x).shape


def test_degistirme_yalniz_stride2_conv_u_hedefler():
    from ultralytics.nn.modules.conv import Conv

    net = torch.nn.Module()
    net.model = torch.nn.Sequential(
        Conv(3, 16, 3, 2),   # 0 stride 2  -> degismeli
        Conv(16, 16, 3, 1),  # 1 stride 1  -> DEGISMEMELI
    )
    degisen = spd_ile_degistir(net, (0, 1))
    assert degisen == [0]
    assert isinstance(net.model[0], SPDConv)
    assert isinstance(net.model[1], Conv)


def test_ultralytics_nitelikleri_tasiniyor():
    """i/f/type/np tasinmazsa model kurulumu sessizce bozulur."""
    from ultralytics.nn.modules.conv import Conv

    ozgun = Conv(8, 16, 3, 2)
    ozgun.i, ozgun.f, ozgun.type, ozgun.np = 3, -1, "Conv", 1234
    spd = SPDConv(ozgun, 8, 16, 3)
    assert (spd.i, spd.f, spd.type, spd.np) == (3, -1, "Conv", 1234)
