"""AB-24 Soft-NMS: bastirma yerine zayiflatma, ve skorun YERINDE guncellenmesi."""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from uav_perception.detection.soft_nms import kutu_iou, soft_nms  # noqa: E402


def test_ortusen_kutu_silinmiyor_guveni_dusuyor():
    b = torch.tensor([[0., 0., 10., 10.], [1., 1., 11., 11.]])
    s = torch.tensor([0.9, 0.8])
    tutulan = soft_nms(b, s)
    assert len(tutulan) == 2, "Soft-NMS ortuseni silmemeli"
    assert float(s[1]) < 0.8, "ortusen kutunun guveni dusmeli"


def test_uzak_kutu_etkilenmiyor():
    b = torch.tensor([[0., 0., 10., 10.], [500., 500., 510., 510.]])
    s = torch.tensor([0.9, 0.7])
    soft_nms(b, s)
    assert float(s[1]) == pytest.approx(0.7, abs=1e-6)


def test_skor_yerinde_guncelleniyor():
    """Ultralytics'te scores = x[:, 4] bir GORUNUM; yerinde guncelleme
    olmazsa dusurulmus guvenler ciktiya yansimaz ve kol yarim kalir."""
    x = torch.tensor([[0., 0., 10., 10., 0.9, 0.],
                      [1., 1., 11., 11., 0.8, 0.]])
    gorunum = x[:, 4]
    soft_nms(x[:, :4], gorunum)
    assert float(x[1, 4]) < 0.8


def test_tam_ayni_kutu_eleniyor():
    b = torch.tensor([[0., 0., 10., 10.], [0., 0., 10., 10.]])
    s = torch.tensor([0.9, 0.05])
    tutulan = soft_nms(b, s, skor_esigi=0.01)
    assert len(tutulan) == 1


def test_bos_girdi():
    assert soft_nms(torch.empty(0, 4), torch.empty(0)).numel() == 0


def test_guven_sirasina_gore_donuyor():
    b = torch.tensor([[0., 0., 10., 10.], [500., 500., 510., 510.],
                      [900., 900., 910., 910.]])
    s = torch.tensor([0.3, 0.9, 0.6])
    assert soft_nms(b, s).tolist() == [1, 2, 0]


def test_kutu_iou_dogru():
    tek = torch.tensor([0., 0., 10., 10.])
    cok = torch.tensor([[0., 0., 10., 10.], [10., 10., 20., 20.]])
    iou = kutu_iou(tek, cok)
    assert float(iou[0]) == pytest.approx(1.0, abs=1e-5)
    assert float(iou[1]) == pytest.approx(0.0, abs=1e-5)
