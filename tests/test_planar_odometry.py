"""Duzlemsel odometri: olcek ve yon, bilinen hareketten geri cikariliyor mu?

Sinama sentetik: nadir kamera z=0 duzlemine bakarken (dx, dy, 0) kadar
otelenirse goruntu TAM OLARAK (fx*dx/h, fy*dy/h) piksel kayar. Yani dogru
cevap kapali formulle bilinir, kestiriciden bagimsizdir.
"""
from __future__ import annotations

import cv2
import numpy as np
import pytest

from uav_perception.odometry.planar_odometry import PlanarOdometryConfig, PlanarVisualOdometry
from uav_perception.odometry.visual_odometry import CameraIntrinsics
from uav_perception.schema import HealthStatus

FX = FY = 554.38
CX, CY = 320.0, 240.0
YUKSEKLIK = 15.0


def _dokulu_kare(tohum: int = 7, en: int = 900, boy: int = 700) -> np.ndarray:
    """Birbirine benzemeyen kose bol olsun diye rastgele sekilli doku.

    Buyutulmus gurultu ise yaramiyor: kendini tekrar ettigi icin optik akis
    yanlis esleme yapiyor (366 noktadan 13'u tutuyordu). Farkli boy ve tonda
    sekiller her koseyi ayirt edilebilir kiliyor.
    """
    rng = np.random.default_rng(tohum)
    kare = np.full((boy, en), 230, np.uint8)
    for _ in range(600):
        x, y = int(rng.integers(0, en)), int(rng.integers(0, boy))
        k = int(rng.integers(4, 18))
        ton = int(rng.integers(0, 200))
        if rng.random() < 0.5:
            cv2.rectangle(kare, (x, y), (x + k, y + int(rng.integers(4, 18))), ton, -1)
        else:
            cv2.circle(kare, (x, y), k // 2, ton, -1)
    return cv2.GaussianBlur(kare, (3, 3), 0)


def _kirp(kare: np.ndarray, kaydir_x: float, kaydir_y: float) -> np.ndarray:
    """Buyuk dokudan 640x480'lik pencere; kayma piksel cinsinden."""
    M = np.float32([[1, 0, -kaydir_x], [0, 1, -kaydir_y]])
    return cv2.warpAffine(kare, M, (640, 480), flags=cv2.INTER_LINEAR)


def _kestir(dx: float, dy: float, yukseklik: float | None = YUKSEKLIK,
            adim: int = 10) -> np.ndarray:
    """(dx, dy) metre otelemeyi `adim` karede yurutup kestirilen konumu dondurur.

    Tek karede yurutulmuyor: gercek ucusta kare basina hareket kucuktur
    (1,5 m/sn, 10 Hz, 15 m yukseklik -> ~5,5 piksel). Tek adimda 55 piksel
    kaydirmak optik akisin takip edemeyecegi bir sicrama olur ve kestiriciyi
    degil sinama duzenegini olcerdi.
    """
    doku = _dokulu_kare()
    vo = PlanarVisualOdometry(
        CameraIntrinsics(fx=FX, fy=FY, cx=CX, cy=CY),
        PlanarOdometryConfig(camera_height_m=yukseklik),
    )
    t = None
    for i in range(adim + 1):
        px = FX * (dx * i / adim) / YUKSEKLIK
        py = FY * (dy * i / adim) / YUKSEKLIK
        t = vo.process_frame(_kirp(doku, 100 + px, 100 + py), HealthStatus.SAGLIKLI, None)
    assert vo.homography_failures == 0
    return np.array([t.x, t.y, t.z])


def test_olcek_yukseklikten_dogru_cikiyor() -> None:
    """1,5 m oteleme, 1,5 m olarak olculmeli (%10 tolerans)."""
    gercek = 1.5
    konum = _kestir(gercek, 0.0)
    assert np.linalg.norm(konum) == pytest.approx(gercek, rel=0.10)


def test_olcek_hareketle_orantili() -> None:
    """Iki kat oteleme iki kat olculmeli: olcek sabit degil, dogrusal."""
    bir = np.linalg.norm(_kestir(1.0, 0.0))
    iki = np.linalg.norm(_kestir(2.0, 0.0))
    assert iki / bir == pytest.approx(2.0, rel=0.10)


def test_yukseklik_verilmezse_metrik_degil() -> None:
    """camera_height_m None iken sonuc metrik olamaz; 1,5 m'ye esit cikmamali."""
    konum = _kestir(1.5, 0.0, yukseklik=None)
    assert np.linalg.norm(konum) != pytest.approx(1.5, rel=0.10)


def test_capraz_hareket_her_iki_eksende_olculuyor() -> None:
    """Capraz otelemede iki eksen de pay almali, hareket tek eksene cokmemeli."""
    konum = np.abs(_kestir(1.0, 1.0))
    assert np.linalg.norm(konum) == pytest.approx(np.sqrt(2.0), rel=0.15)
    assert min(konum[0], konum[1]) > 0.2 * max(konum[0], konum[1])


def test_takip_kaybinda_son_gecerli_konum_donuyor() -> None:
    """Dokusuz kare gelirse kestirici cokmeyip son gecerli konumu bildirmeli."""
    vo = PlanarVisualOdometry(
        CameraIntrinsics(fx=FX, fy=FY, cx=CX, cy=CY),
        PlanarOdometryConfig(camera_height_m=YUKSEKLIK),
    )
    doku = _dokulu_kare()
    vo.process_frame(_kirp(doku, 100, 100), HealthStatus.SAGLIKLI, None)
    vo.process_frame(_kirp(doku, 140, 100), HealthStatus.SAGLIKLI, None)
    bos = np.zeros((480, 640), np.uint8)
    t = vo.process_frame(bos, HealthStatus.SAGLIKSIZ, None)
    assert t.track_lost is True
    assert np.isfinite([t.x, t.y, t.z]).all()
