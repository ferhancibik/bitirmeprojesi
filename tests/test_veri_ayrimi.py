"""NFR_006: veri ayrimi. Belgenin soyledigini kod da zorlasin.

docs/veri_bolunmesi.md "calib ve test, birbirleriyle ya da train/val ile
hicbir dizi veya birebir ayni goruntu paylasmiyor" diyor. Bu simdiye kadar
yalniz belgede yaziliydi; bolunme yeniden kurulursa garanti sessizce kirilir
ve bunu ancak sonuclar iyimser ciktiginda - yani cok gec - fark ederiz.

Burada kunyenin kendisi denetleniyor (data/splits/visdrone.json): her goruntu
icin dizi kimligi ve sha256 var, yani hem "ayni dizi" hem "birebir ayni dosya"
sizintisi yakalanabiliyor.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

KUNYE = Path(__file__).resolve().parents[1] / "data" / "splits" / "visdrone.json"

# docs/veri_bolunmesi.md'deki sayilar. Degisirlerse belge de degismeli:
# testin kirilmasi, belgeyle kodun birbirinden kopmasini engeller.
BEKLENEN_SAYILAR = {"train": 6471, "val": 548, "calib": 573, "test": 1037}
BEKLENEN_ORTAK_DIZI = 24


@pytest.fixture(scope="module")
def kunye() -> dict:
    return json.loads(KUNYE.read_text(encoding="utf-8"))


def _diziler(kunye: dict, ad: str) -> set[str]:
    return {k["sequence"] for k in kunye["splits"][ad]}


def _ozetler(kunye: dict, ad: str) -> set[str]:
    return {k["sha256"] for k in kunye["splits"][ad]}


def test_bolum_sayilari_belgeyle_ayni(kunye):
    gercek = {ad: len(k) for ad, k in kunye["splits"].items()}
    assert gercek == BEKLENEN_SAYILAR


@pytest.mark.parametrize("olculen", ["calib", "test"])
def test_olcum_bolumleri_egitimle_dizi_paylasmaz(kunye, olculen):
    """En onemli sart: olcum kumeleri egitimi gormemis olmali."""
    egitim = _diziler(kunye, "train") | _diziler(kunye, "val")
    ortak = _diziler(kunye, olculen) & egitim
    assert not ortak, f"{olculen} egitimle dizi paylasiyor: {sorted(ortak)[:5]}"


@pytest.mark.parametrize("olculen", ["calib", "test"])
def test_olcum_bolumleri_egitimle_birebir_goruntu_paylasmaz(kunye, olculen):
    """Dizi kimlikleri farkli olsa bile ayni dosya iki bolumde olabilir;
    sha256 bunu yakalar."""
    egitim = _ozetler(kunye, "train") | _ozetler(kunye, "val")
    ortak = _ozetler(kunye, olculen) & egitim
    assert not ortak, f"{olculen} egitimle birebir ayni {len(ortak)} goruntu paylasiyor"


def test_calib_ve_test_ayrik(kunye):
    """Konformal esik calib'de kurulup test'te dogrulaniyor; ortusurlerse
    olculen risk kendi esigini dogrulamis olur."""
    assert not (_diziler(kunye, "calib") & _diziler(kunye, "test"))
    assert not (_ozetler(kunye, "calib") & _ozetler(kunye, "test"))


def test_train_val_ortakligi_buyumemis(kunye):
    """Resmi VisDrone bolunmesi train ve val arasinda 24 dizi paylasiyor.
    Bu BILINEN ve belgelenmis bir kusur; val sonucu bu yuzden iyimser ve
    rapora test sonucu yaziliyor. Test, sayinin sessizce BUYUMEDIGINI
    dogruluyor - kapatmayi degil, bilinenin disina cikmamayi."""
    bildirilen = set(kunye["train_val_shared_sequences"])
    assert len(bildirilen) == BEKLENEN_ORTAK_DIZI
    gercek = _diziler(kunye, "train") & _diziler(kunye, "val")
    assert gercek == bildirilen, "train/val ortakligi kunyede yazandan farkli"


def test_bolumler_kendi_icinde_tekrarsiz(kunye):
    for ad, kayitlar in kunye["splits"].items():
        dosyalar = [k["file"] for k in kayitlar]
        assert len(dosyalar) == len(set(dosyalar)), f"{ad} ayni dosyayi iki kez iceriyor"


def test_tohum_kayitli(kunye):
    """Bolunme yeniden uretilebilir olmali (NFR_007 ile ayni gerekce)."""
    assert kunye["seed"] == 42
