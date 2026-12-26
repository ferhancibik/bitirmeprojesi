"""FR_004: goruntu kontrolu.

Eksik, bozuk, tekrarlanan ve belirgin bulanik goruntu isaretlenir; bu
sorunlarin uygulamayi kontrolsuz kapatmasi onlenir (NFR_004).

Bulanıklık olcusu: normalize gri goruntunun Laplacian varyansi
(gereksinim raporu 6.1, FR_004 notu). Esik, dogrulama verisinde
temiz/bulanik ornekler uzerinden secilmelidir; buradaki varsayilan deger
yalnizca baslangic placeholder'idir ve deney kaydina (FR_020) yazilmalidir.
"""

from __future__ import annotations

import cv2
import numpy as np


def laplacian_variance(gray_image: np.ndarray) -> float:
    """Normalize edilmis gri goruntunun Laplacian varyansi."""
    normalized = gray_image.astype(np.float64) / 255.0
    return float(cv2.Laplacian(normalized, cv2.CV_64F).var())


def noise_sigma(gray_image: np.ndarray, block: int = 16) -> float:
    """Gurultu standart sapmasi [0-255]; Immerkaer (1996) cekirdegi.

    Doku gurultu sanilmasin diye en duz %10'luk bloklara bakilir. Tamamen karanlik/patlamis
    bloklarda gurultu kirpildigi icin bunlar atlanir. Hiz icin her dort blok satirindan biri islenir.
    """
    kernel = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], np.float32) / 6.0
    height, width = gray_image.shape
    width -= width % block
    stds = []
    for y in range(0, height - block + 1, 4 * block):
        strip = gray_image[y : y + block, :width].astype(np.float32)
        response = cv2.filter2D(strip, cv2.CV_32F, kernel).reshape(block, -1, block)
        means = strip.reshape(block, -1, block).mean(axis=(0, 2))
        usable = (means > 15) & (means < 240)
        stds.append(np.sqrt((response**2).mean(axis=(0, 2)))[usable])
    values = np.concatenate(stds) if stds else np.empty(0)
    return float(np.percentile(values, 10)) if values.size else 0.0


def jpeg_blockiness(gray_image: np.ndarray) -> float:
    """8x8 blok sinirlarindaki parlaklik sicramasinin komsu piksellere gore fazlasi (0 = iz yok).

    Izgaranin goruntunun sol ustunden basladigi varsayilir: sikistirildiktan SONRA yeniden
    boyutlandirilmis ya da kirpilmis goruntude iz bulunamaz.
    """
    if min(gray_image.shape) < 17:
        return 0.0
    excess = []
    for view in (gray_image, gray_image.T):
        steps = np.abs(np.diff(view[::8].astype(np.float32), axis=1)).mean(axis=0)
        phase = np.arange(len(steps)) % 8
        inside = (steps[phase == 6].mean() + steps[phase == 0].mean()) / 2.0
        excess.append((steps[phase == 7].mean() - inside) / (inside + 1.0))
    return float(max(0.0, np.mean(excess)))


def is_blurry(image_bgr: np.ndarray, threshold: float = 0.01) -> tuple[bool, float]:
    """threshold, /255 normalize edilmis goruntunun Laplacian varyansi
    olceğindedir (tipik degerler ~0-5 araligi, 0-255 olcekli klasik
    "100" esiginden COK farklidir). Bu sadece baslangic degeridir; FR_004
    geregi gercek esik dogrulama verisindeki temiz/bulanik orneklerle
    secilmelidir."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    score = laplacian_variance(gray)
    return score < threshold, score


def is_duplicate(image_bgr: np.ndarray, previous_bgr: np.ndarray | None, mad_threshold: float = 0.5) -> bool:
    """Ardisik karenin ortalama mutlak farki (MAD) cok kucukse tekrar sayilir."""
    if previous_bgr is None:
        return False
    if image_bgr.shape != previous_bgr.shape:
        return False
    diff = cv2.absdiff(image_bgr, previous_bgr)
    mad = float(np.mean(diff))
    return mad < mad_threshold


class SafeFrameGuard:
    """NFR_004: modul/protokol/goruntu hatalarini ayri kaydeder, uygulamayi
    kontrolsuz kapatmaz. Hata enjeksiyonu testlerinde (FR_004 kabul senaryosu)
    kullanilir."""

    def __init__(self) -> None:
        self.errors: list[dict] = []

    def record(self, frame_sira_no: int, kind: str, detail: str) -> None:
        self.errors.append({"sira_no": frame_sira_no, "kind": kind, "detail": detail})

    def run_guarded(self, frame_sira_no: int, kind: str, fn, *args, default=None, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - FR_004: kontrolsuz kapanma olmamali
            self.record(frame_sira_no, kind, repr(exc))
            return default
