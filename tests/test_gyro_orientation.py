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
