"""Kucuk nesne kopyala-yapistir artirmasinin testleri.

Burada sinanan sey "kod patliyor mu" degil, artirmanin ETIKETI BOZMAMASI:
eklenen her kutunun altinda gercekten o nesnenin pikselleri olmali, hicbir
kopya var olan bir nesnenin ustune basmamali ve hedef disindaki siniflara
dokunulmamalidir. Bunlardan biri sessizce bozulursa egitim verisi kirlenir
ve sonuc "iyilesme" gibi gorunup aslinda etiket gurultusu olur.
"""

from __future__ import annotations

import numpy as np
import pytest

from uav_perception.artirma import (
    KucukNesneCogalt,
    kenar_yumusat,
    uygun_konum_bul,
)


def sahne(kutular, siniflar, boy=(200, 200)):
    """Gurultulu arka plan + verilen kutular; her kutuya ayirt edilir desen.

    `Instances` BURADA aliniyor, modul basinda degil: CI ultralytics kurmuyor
    (agir paketler bilerek disarida, bkz. .github/workflows/test.yml) ve modul
    basindaki bir import butun dosyayi toplama hatasina dusururdu. Boylece
    ultralytics gerektirmeyen sekiz test CI'da da kosuyor; gerisi atlaniyor.
    Projenin kendi deseni de bu: detector.py YOLO'yu fonksiyon icinde aliyor.
    """
    Instances = pytest.importorskip("ultralytics.utils.instance").Instances
    rng = np.random.default_rng(0)
    im = rng.integers(0, 60, (*boy, 3), dtype=np.uint8)
    for (x1, y1, x2, y2) in kutular:
        im[int(y1):int(y2), int(x1):int(x2)] = 230
    k = np.asarray(kutular, np.float32).reshape(-1, 4)   # bos liste (0,) gelir, (0,4) olmali
    inst = Instances(
        bboxes=k,
        segments=None, keypoints=None,
        bbox_format="xyxy", normalized=False,
    )
    return {
        "img": im,
        "instances": inst,
        "cls": np.asarray(siniflar, np.float32).reshape(-1, 1),
    }


class TestKenarYumusat:
    def test_aralik_ve_bicim(self):
        a = kenar_yumusat(np.zeros((10, 12, 3), np.uint8))
        assert a.shape == (10, 12, 1)
        assert a.min() >= 0.0 and a.max() <= 1.0

    def test_kenar_merkezden_dusuk(self):
        a = kenar_yumusat(np.zeros((20, 20, 3), np.uint8), pay=3)[..., 0]
        assert a[0, 10] < a[10, 10]
        assert a[10, 0] < a[10, 10]
        assert a[10, 10] == pytest.approx(1.0)

    def test_minik_yama_patlamaz(self):
        for h, w in ((1, 1), (2, 2), (1, 9)):
            a = kenar_yumusat(np.zeros((h, w, 3), np.uint8))
            assert a.shape == (h, w, 1)

    def test_bos_yama(self):
        assert kenar_yumusat(np.zeros((0, 5, 3), np.uint8)).shape == (0, 5, 1)


class TestUygunKonum:
    def test_bos_sahnede_bulur(self):
        rng = np.random.default_rng(1)
        y = uygun_konum_bul(10, 10, 100, 100, np.zeros((0, 4), np.float32), rng)
        assert y is not None
        assert 0 <= y[0] <= 90 and 0 <= y[1] <= 90

    def test_yama_goruntuden_buyukse_none(self):
        rng = np.random.default_rng(1)
        assert uygun_konum_bul(200, 10, 100, 100, np.zeros((0, 4), np.float32), rng) is None
        assert uygun_konum_bul(0, 10, 100, 100, np.zeros((0, 4), np.float32), rng) is None

    def test_dolu_sahnede_none_doner_ustune_basmaz(self):
        # Butun goruntuyu kaplayan bir kutu: hicbir yer uygun degil.
        rng = np.random.default_rng(1)
        dolu = np.array([[0, 0, 100, 100]], np.float32)
        assert uygun_konum_bul(20, 20, 100, 100, dolu, rng, deneme=40) is None

    def test_bulunan_yer_ortusmuyor(self):
        rng = np.random.default_rng(2)
        mevcut = np.array([[0, 0, 60, 100]], np.float32)
        for _ in range(20):
            y = uygun_konum_bul(15, 15, 100, 100, mevcut, rng, deneme=60)
            if y is None:
                continue
            x, yy = y
            kesis_x = max(0, min(x + 15, 60) - max(x, 0))
            assert kesis_x * 15 / (15 * 15) < 0.10 + 1e-6


class TestCogalt:
    def test_kucuk_hedef_cogaltilir(self):
        L = sahne([[10, 10, 24, 24]], [1])
        n0 = len(L["instances"])
        c = KucukNesneCogalt(sinif=1, esik_px=32, tekrar=2, p=1.0, tohum=0)
        out = c(L)
        assert len(out["instances"]) > n0
        assert len(out["cls"]) == len(out["instances"])
        assert set(np.asarray(out["cls"]).reshape(-1).tolist()) == {1.0}

    def test_eklenen_kutunun_altinda_gercekten_nesne_var(self):
        L = sahne([[10, 10, 24, 24]], [1])
        c = KucukNesneCogalt(sinif=1, esik_px=32, tekrar=3, p=1.0, tohum=3)
        out = c(L)
        im = out["img"]
        kutu = np.asarray(out["instances"].bboxes)
        for x1, y1, x2, y2 in kutu[1:]:
            kesit = im[int(y1) + 2:int(y2) - 2, int(x1) + 2:int(x2) - 2]
            assert kesit.size > 0
            # desen 230; arka plan < 60. Merkez parlak olmali.
            assert kesit.mean() > 150

    def test_buyuk_nesne_cogaltilmaz(self):
        L = sahne([[10, 10, 90, 90]], [1])          # kenar 80 px > esik
        c = KucukNesneCogalt(sinif=1, esik_px=32, tekrar=2, p=1.0, tohum=0)
        assert len(c(L)["instances"]) == 1

    def test_baska_sinifa_dokunulmaz(self):
        L = sahne([[10, 10, 24, 24]], [0])          # Tasit
        c = KucukNesneCogalt(sinif=1, esik_px=32, tekrar=2, p=1.0, tohum=0)
        out = c(L)
        assert len(out["instances"]) == 1
        assert out["img"].sum() == L["img"].sum()

    def test_en_fazla_butcesi_asilmaz(self):
        L = sahne([[5 + 20 * i, 5, 15 + 20 * i, 15] for i in range(8)], [1] * 8)
        c = KucukNesneCogalt(sinif=1, esik_px=32, tekrar=5, p=1.0, en_fazla=4, tohum=0)
        out = c(L)
        assert len(out["instances"]) <= 8 + 4

    def test_p_sifir_hicbir_sey_yapmaz(self):
        L = sahne([[10, 10, 24, 24]], [1])
        onceki = L["img"].copy()
        out = KucukNesneCogalt(sinif=1, p=0.0, tohum=0)(L)
        assert len(out["instances"]) == 1
        assert np.array_equal(out["img"], onceki)

    def test_ayni_tohum_ayni_sonuc(self):
        a = KucukNesneCogalt(sinif=1, esik_px=32, tekrar=2, p=1.0, tohum=7)(
            sahne([[10, 10, 24, 24]], [1]))
        b = KucukNesneCogalt(sinif=1, esik_px=32, tekrar=2, p=1.0, tohum=7)(
            sahne([[10, 10, 24, 24]], [1]))
        assert np.allclose(np.asarray(a["instances"].bboxes),
                           np.asarray(b["instances"].bboxes))
        assert np.array_equal(a["img"], b["img"])

    def test_kopyalar_mevcut_nesnenin_ustune_basmaz(self):
        L = sahne([[10, 10, 24, 24], [100, 100, 140, 140]], [1, 0])
        c = KucukNesneCogalt(sinif=1, esik_px=32, tekrar=4, p=1.0, tohum=11)
        out = c(L)
        kutu = np.asarray(out["instances"].bboxes)
        buyuk = kutu[1]
        for k in kutu[2:]:
            kx = max(0.0, min(k[2], buyuk[2]) - max(k[0], buyuk[0]))
            ky = max(0.0, min(k[3], buyuk[3]) - max(k[1], buyuk[1]))
            alan = max((k[2] - k[0]) * (k[3] - k[1]), 1e-6)
            assert kx * ky / alan < 0.10 + 1e-6

    def test_bos_sahne_patlamaz(self):
        L = sahne([], [], boy=(50, 50))
        assert len(KucukNesneCogalt(p=1.0, tohum=0)(L)["instances"]) == 0

    @pytest.mark.parametrize("kwargs", [
        {"tekrar": 0}, {"p": 1.5}, {"p": -0.1}, {"esik_px": 0},
    ])
    def test_gecersiz_ayar_hata_verir(self, kwargs):
        with pytest.raises(ValueError):
            KucukNesneCogalt(**kwargs)


class TestBaglamKontrolu:
    """Baglam kontrolu VARSAYILAN OLARAK KAPALI; olculup yetersiz bulundu.

    Yine de yetenek kodda duruyor, o yuzden calistigi sinanir.
    """

    def test_varsayilan_kapali(self):
        assert KucukNesneCogalt().baglam_esigi is None

    def test_cok_kucuk_esik_yapistirmayi_engeller(self):
        L = sahne([[10, 10, 24, 24]], [1])
        c = KucukNesneCogalt(sinif=1, esik_px=32, tekrar=3, p=1.0,
                             baglam_esigi=0.001, tohum=0)
        out = c(L)
        assert len(out["instances"]) == 1          # hicbiri kabul edilmedi
        assert c.sayac["baglam_reddi"] > 0

    def test_buyuk_esik_naif_gibi_davranir(self):
        L = sahne([[10, 10, 24, 24]], [1])
        c = KucukNesneCogalt(sinif=1, esik_px=32, tekrar=3, p=1.0,
                             baglam_esigi=1e6, tohum=0)
        assert len(c(L)["instances"]) > 1

    def test_gecersiz_baglam_esigi(self):
        with pytest.raises(ValueError):
            KucukNesneCogalt(baglam_esigi=0.0)
