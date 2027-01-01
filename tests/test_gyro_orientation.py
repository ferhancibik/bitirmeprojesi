"""Jiroskop yonelim modulunun testleri.

Burada sinanan sey "kod cagrilabiliyor mu" degil, tumlemenin FIZIKSEL
olarak dogru olmasidir: bilinen acisal hiz bilinen donusu vermeli, donus
matrisleri ortogonal kalmali ve eksen sirasi karismamalidir. Yanlis eksen
sirasi ya da ters isaret, sessizce gecip butun VO sonuclarini bozardi.
"""

from __future__ import annotations

import numpy as np
import pytest

from uav_perception.odometry.gyro_orientation import (
    GyroYonelim,
    oteleme_yonu,
    sapma_kestir,
    us_donus,
)


def ornekler(omega_xyz, saniye=1.0, hz=200):
    n = int(saniye * hz) + 1
    zaman = (np.arange(n) * (1e9 / hz)).astype(np.int64)
    return zaman, np.tile(np.asarray(omega_xyz, dtype=float), (n, 1))


class TestUsDonus:
    def test_sifir_donus_birim_matris(self):
        assert np.allclose(us_donus(np.zeros(3)), np.eye(3))

    def test_ceyrek_tur_z_ekseni(self):
        R = us_donus([0.0, 0.0, np.pi / 2])
        assert np.allclose(R @ [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], atol=1e-12)

    @pytest.mark.parametrize("v", [[0.3, -0.7, 1.2], [1e-10, 0.0, 0.0], [np.pi, 0, 0]])
    def test_hep_ortogonal_ve_det_bir(self, v):
        R = us_donus(v)
        assert np.allclose(R.T @ R, np.eye(3), atol=1e-9)
        assert np.isclose(np.linalg.det(R), 1.0, atol=1e-9)

    def test_cok_kucuk_acida_sifira_bolme_yok(self):
        R = us_donus([1e-14, 1e-14, 1e-14])
        assert np.all(np.isfinite(R))


class TestGyroYonelim:
    def test_sabit_hiz_beklenen_aciyi_verir(self):
        zaman, w = ornekler([0.0, 0.0, 1.0])       # 1 rad/s, 1 saniye
        g = GyroYonelim(zaman, w)
        assert np.allclose(g.yonelim(zaman[-1]), us_donus([0, 0, 1.0]), atol=1e-9)

    def test_ilk_ornek_birim_matristir(self):
        zaman, w = ornekler([0.5, -0.2, 0.9])
        assert np.allclose(GyroYonelim(zaman, w).yonelim(zaman[0]), np.eye(3))

    def test_sapma_cikarilinca_donus_kalmaz(self):
        zaman, w = ornekler([0.0, 0.0, 0.4])       # tamami sapma olsun
        g = GyroYonelim(zaman, w, sapma=sapma_kestir(w, 20))
        assert np.allclose(g.yonelim(zaman[-1]), np.eye(3), atol=1e-9)

    def test_en_yakin_ornek_secilir(self):
        zaman, w = ornekler([0.0, 0.0, 1.0], saniye=0.1)
        g = GyroYonelim(zaman, w)
        # iki ornek arasinda, ikinciye 1 ns daha yakin bir an
        orta = int((zaman[3] + zaman[4]) // 2) + 1
        assert np.allclose(g.yonelim(orta), g.yonelim(zaman[4]))

    def test_kamera_yonelimi_benzerlik_donusumudur(self):
        zaman, w = ornekler([0.1, 0.2, 0.3])
        g = GyroYonelim(zaman, w)
        R_BC = us_donus([0.4, -0.1, 0.25])          # gelisiguzel ama gecerli
        Rc = g.kamera_yonelimi(zaman[-1], R_BC)
        assert np.allclose(Rc.T @ Rc, np.eye(3), atol=1e-9)
        # ayni donusun baska eksende ifadesi: aci korunur
        aci = lambda R: np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))  # noqa: E731
        assert np.isclose(aci(Rc), aci(g.yonelim(zaman[-1])), atol=1e-9)

    def test_birim_donusumde_degismez(self):
        zaman, w = ornekler([0.1, 0.2, 0.3])
        g = GyroYonelim(zaman, w)
        assert np.allclose(g.kamera_yonelimi(zaman[-1], np.eye(3)),
                           g.yonelim(zaman[-1]))

    @pytest.mark.parametrize("bozuk", ["uzunluk", "azornek", "sirasiz"])
    def test_bozuk_girdi_sessizce_gecmez(self, bozuk):
        zaman, w = ornekler([0.0, 0.0, 1.0], saniye=0.05)
        if bozuk == "uzunluk":
            arg = (zaman, w[:-1])
        elif bozuk == "azornek":
            arg = (zaman[:1], w[:1])
        else:
            arg = (zaman[::-1], w)
        with pytest.raises(ValueError):
            GyroYonelim(*arg)

    def test_hareket_varken_sapma_kestirimi_gercegi_siler(self):
        """Belgelenen KOSUL: sapma kestirimi yalniz arac dururken gecerlidir."""
        zaman, w = ornekler([0.0, 0.0, 1.0])       # gercek donus, sapma yok
        g = GyroYonelim(zaman, w, sapma=sapma_kestir(w, 50))
        assert np.allclose(g.yonelim(zaman[-1]), np.eye(3), atol=1e-9)  # donus SILINDI


def test_sapma_kestir_gecersiz_ornek_sayisi():
    _, w = ornekler([0.0, 0.0, 1.0], saniye=0.05)
    for n in (0, -3, len(w) + 1):
        with pytest.raises(ValueError):
            sapma_kestir(w, n)


class TestOtelemeYonu:
    """Donus bilinirken oteleme cozucusu.

    Sinanan sey "bir vektor donuyor mu" degil; KUCUK otelemede dogru yonu
    bulmasi, aykiri noktalara dayanmasi ve emin olamadiginda None donmesidir.
    Sessizce kotu bir yon dondurmek, bu projede en pahali hata turudur.
    """

    K = np.array([[458.654, 0.0, 367.215], [0.0, 457.296, 248.375], [0.0, 0.0, 1.0]])

    def sahne(self, rng, t_yon, oteleme_m=0.05, n=80, R=None):
        R = us_donus(rng.normal(0, 0.15, 3)) if R is None else R
        P = rng.uniform(-2.0, 2.0, (n, 3))
        P[:, 2] = rng.uniform(3.0, 9.0, n)
        p1 = (self.K @ P.T).T
        p1 = p1[:, :2] / p1[:, 2:]
        P2 = (R @ P.T).T + oteleme_m * t_yon
        p2 = (self.K @ P2.T).T
        p2 = p2[:, :2] / p2[:, 2:]
        return p1, p2, R

    @staticmethod
    def sapma_derece(bulunan, gercek):
        return float(np.degrees(np.arccos(np.clip(abs(bulunan @ gercek), -1.0, 1.0))))

    def test_kucuk_otelemede_dogru_yon(self):
        """5 cm oteleme: recoverPose'un coktugu bolge."""
        rng = np.random.default_rng(3)
        for _ in range(5):
            t = rng.normal(0, 1, 3)
            t /= np.linalg.norm(t)
            p1, p2, R = self.sahne(rng, t)
            assert self.sapma_derece(oteleme_yonu(p1, p2, R, self.K), t) < 1.0

    def test_aykiri_noktalara_dayanir(self):
        """Eslesmelerin %30'u bozuksa bile yon bulunmali."""
        rng = np.random.default_rng(11)
        t = np.array([0.3, -0.5, 0.81])
        t /= np.linalg.norm(t)
        p1, p2, R = self.sahne(rng, t, n=100)
        bozuk = rng.choice(100, size=30, replace=False)
        p2[bozuk] += rng.uniform(-60, 60, (30, 2))      # kacak takip
        assert self.sapma_derece(oteleme_yonu(p1, p2, R, self.K), t) < 3.0

    def test_ransac_aykiri_noktada_en_kucuk_karelerden_iyi(self):
        """RANSAC'in varlik sebebi olculur, varsayilmaz."""
        rng = np.random.default_rng(5)
        t = np.array([0.1, 0.2, 0.97])
        t /= np.linalg.norm(t)
        p1, p2, R = self.sahne(rng, t, n=100)
        bozuk = rng.choice(100, size=25, replace=False)
        p2[bozuk] += rng.uniform(-80, 80, (25, 2))
        ile = self.sapma_derece(oteleme_yonu(p1, p2, R, self.K), t)
        # deneme=1 + cok genis esik: pratikte tum noktalara en kucuk kareler
        hepsi = self.sapma_derece(
            oteleme_yonu(p1, p2, R, self.K, esik_piksel=1e9, deneme=1), t)
        assert ile < hepsi

    def test_az_eslesmede_none(self):
        rng = np.random.default_rng(2)
        t = np.array([0.0, 0.0, 1.0])
        p1, p2, R = self.sahne(rng, t, n=5)
        assert oteleme_yonu(p1, p2, R, self.K) is None

    def test_uyusmayan_uzunlukta_none(self):
        rng = np.random.default_rng(2)
        p1, p2, R = self.sahne(rng, np.array([0.0, 0.0, 1.0]), n=40)
        assert oteleme_yonu(p1, p2[:-3], R, self.K) is None

    def test_tamamen_gurultude_none_ya_da_reddedilir(self):
        """Hicbir tutarli hareket yokken guvenli davranis: None."""
        rng = np.random.default_rng(9)
        p1 = rng.uniform(0, 700, (60, 2))
        p2 = rng.uniform(0, 700, (60, 2))
        assert oteleme_yonu(p1, p2, np.eye(3), self.K, esik_piksel=0.3) is None

    def test_ayni_tohum_ayni_sonuc(self):
        """RANSAC rastgeledir; tekrar uretilebilirlik tohumla saglanir."""
        rng = np.random.default_rng(4)
        t = np.array([0.2, 0.3, 0.93])
        t /= np.linalg.norm(t)
        p1, p2, R = self.sahne(rng, t)
        a = oteleme_yonu(p1, p2, R, self.K, tohum=7)
        b = oteleme_yonu(p1, p2, R, self.K, tohum=7)
        assert np.allclose(a, b)
