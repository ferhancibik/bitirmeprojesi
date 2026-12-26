"""Dayaniklilik deneyleri icin kontrollu goruntu bozulmalari (6 tur x 0-5 siddet).

Ayni (goruntu, tur, siddet, tohum) her zaman ayni ciktiyi verir. Siddet 0 goruntuyu
degistirmez. Geometri korunur, bu yuzden etiket kutulari gecerli kalir.
"""

from __future__ import annotations

import cv2
import numpy as np

MAX_LEVEL = 5

# Siddet 1..5 parametreleri.
LEVELS: dict[str, tuple[float, ...]] = {
    "blur": (0.8, 1.5, 2.5, 4.0, 6.0),  # Gauss sigma [px]
    "motion": (5, 9, 15, 23, 33),  # hareket izi uzunlugu [px]
    "noise": (5, 12, 22, 35, 50),  # Gauss gurultusu std [0-255]
    "lowlight": (0.7, 0.5, 0.35, 0.22, 0.12),  # parlaklik carpani
    "jpeg": (60, 35, 20, 10, 5),  # JPEG kalitesi
    "fog": (0.15, 0.3, 0.45, 0.6, 0.75),  # sis orani
}
KINDS = tuple(LEVELS)


def _to_uint8(image: np.ndarray) -> np.ndarray:
    return np.clip(np.rint(image), 0, 255).astype(np.uint8)


def _motion_kernel(length: int, angle_deg: float) -> np.ndarray:
    kernel = np.zeros((length, length), np.float32)
    kernel[length // 2, :] = 1.0
    center = ((length - 1) / 2.0, (length - 1) / 2.0)
    kernel = cv2.warpAffine(kernel, cv2.getRotationMatrix2D(center, angle_deg, 1.0), (length, length))
    return kernel / kernel.sum()


def degrade(image: np.ndarray, kind: str, level: int, seed: int = 0) -> np.ndarray:
    """uint8 goruntunun bozulmus KOPYASINI dondurur; girdi degismez."""
    if kind not in LEVELS:
        raise ValueError(f"bilinmeyen bozulma: {kind!r}, secenekler: {KINDS}")
    if level not in range(MAX_LEVEL + 1):
        raise ValueError(f"siddet 0-{MAX_LEVEL} arasinda tam sayi olmalidir: {level!r}")
    if image.dtype != np.uint8:
        raise ValueError("goruntu uint8 olmalidir")
    if level == 0:
        return image.copy()

    value = LEVELS[kind][level - 1]
    # Tohum siddetten bagimsizdir: seviyeler ayni gurultu deseni/yonu ile karsilastirilir.
    rng = np.random.default_rng(seed)
    if kind == "blur":
        return cv2.GaussianBlur(image, (0, 0), value)
    if kind == "motion":
        return cv2.filter2D(image, -1, _motion_kernel(int(value), rng.uniform(0.0, 180.0)))
    if kind == "noise":
        return _to_uint8(image + rng.normal(0.0, 1.0, image.shape) * value)
    if kind == "lowlight":
        # Dusuk isikta sinyal azalirken sensor gurultusu kalir.
        return _to_uint8(image * value + rng.normal(0.0, 3.0, image.shape))
    if kind == "jpeg":
        ok, encoded = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, int(value)])
        if not ok:
            raise RuntimeError("JPEG kodlama basarisiz")
        return cv2.imdecode(encoded, cv2.IMREAD_GRAYSCALE if image.ndim == 2 else cv2.IMREAD_COLOR)
    # fog: derinlik haritasi olmadigi icin sis homojen kabul edilir.
    return _to_uint8(image * (1.0 - value) + 230.0 * value)
