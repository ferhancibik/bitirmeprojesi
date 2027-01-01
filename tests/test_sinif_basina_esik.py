"""Sinif basina guven esiginin testleri.

Neden bu ozellik var: UAP ve UAI yalnizca sentetik veriyle egitildi ve
gercek goruntude hayalet inis pisti uretiyorlar -- test kumesinde 1037
karenin 25'inde, en yuksegi 0,904 guvenle. Esigi yalniz o iki sinif icin
yukseltmek, Tasit/Insan basarimina dokunmadan bu hatayi yariya indiriyor.

Burada sinanan sey: suzgec DOGRU sinifa uygulaniyor mu, digerlerine
dokunuyor mu, ve etkisiz kalacagi bir ayar sessizce kabul ediliyor mu.
Sonuncusu onemli: esik kuresel tabanin altinda kalirsa hicbir sey yapmaz
ve biz "koruma var" sanirdik.
"""

from __future__ import annotations

import numpy as np
import pytest

from uav_perception.detection.detector import (
    DEFAULT_CLASS_NAME_MAP,
    DetectorConfig,
    ObjectDetector,
)
from uav_perception.schema import ObjectClass


class _Box:
    def __init__(self, xyxy, conf, cls):
        self.xyxy = np.array([xyxy], float)
        self.conf = [conf]
        self.cls = [cls]


class _Model:
    """Her karede iki kutu dondurur: bir Tasit, bir UAP; guvenleri ayarlanir."""

    def __init__(self, tasit_guven: float, uap_guven: float):
        self._g = (tasit_guven, uap_guven)

    def predict(self, image, **_):
        t, u = self._g
        kutular = [_Box([10, 10, 30, 30], t, 0), _Box([50, 50, 80, 80], u, 2)]
        return [type("R", (), {"names": {0: "Tasit", 2: "UAP"}, "boxes": kutular})()]


def _dedektor(model, **cfg_ek) -> ObjectDetector:
    d = ObjectDetector.__new__(ObjectDetector)
    d.cfg = DetectorConfig(model_path="yok.pt", conf_threshold=0.25,
                           class_name_map=DEFAULT_CLASS_NAME_MAP, **cfg_ek)
    d._sinif_esigi = dict(d.cfg.class_conf_thresholds or {})
    d._name_map = DEFAULT_CLASS_NAME_MAP
    d._model = model
    return d


def _bulunanlar(d, image):
    return [x.cls for x in d._detect_window(image, (0, 0, 100, 100))]


IMG = np.zeros((100, 100, 3), np.uint8)


def test_esik_verilmezse_ikisi_de_gecer():
    d = _dedektor(_Model(0.9, 0.5))
    assert set(_bulunanlar(d, IMG)) == {ObjectClass.TASIT, ObjectClass.UAP}


def test_uap_esigi_dusuk_guveni_eler():
    d = _dedektor(_Model(0.9, 0.5),
                  class_conf_thresholds={ObjectClass.UAP: 0.75})
    bulunan = _bulunanlar(d, IMG)
    assert ObjectClass.UAP not in bulunan
    assert ObjectClass.TASIT in bulunan          # digeri etkilenmedi


def test_uap_esigi_yuksek_guveni_gecirir():
    d = _dedektor(_Model(0.9, 0.85),
                  class_conf_thresholds={ObjectClass.UAP: 0.75})
    assert ObjectClass.UAP in _bulunanlar(d, IMG)


def test_tasit_esigi_uap_i_etkilemez():
    d = _dedektor(_Model(0.3, 0.5),
                  class_conf_thresholds={ObjectClass.TASIT: 0.75})
    bulunan = _bulunanlar(d, IMG)
    assert ObjectClass.TASIT not in bulunan
    assert ObjectClass.UAP in bulunan


def test_tam_esikte_gecer():
    d = _dedektor(_Model(0.9, 0.75),
                  class_conf_thresholds={ObjectClass.UAP: 0.75})
    assert ObjectClass.UAP in _bulunanlar(d, IMG)


def test_kuresel_tabanin_altindaki_esik_sessizce_kabul_edilmez():
    """Etkisiz bir ayar "koruma var" yanilgisi yaratmamali."""
    cfg = DetectorConfig(model_path="yok.pt", conf_threshold=0.25,
                         class_conf_thresholds={ObjectClass.UAP: 0.10})
    with pytest.raises(ValueError, match="kucuk"):
        ObjectDetector(cfg)
