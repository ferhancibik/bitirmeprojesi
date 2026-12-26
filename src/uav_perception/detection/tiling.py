"""Parcali cikarim (FR_006): goruntu ortusen parcalara bolunur, kutular birlestirilir."""

from __future__ import annotations

import numpy as np


def tile_windows(width: int, height: int, cols: int, rows: int, overlap: float = 0.2) -> list[tuple[int, int, int, int]]:
    """Goruntuyu tam kaplayan esit boyutlu pencereler (x1, y1, x2, y2).

    overlap: komsu pencerelerin ortusme payi, pencere boyutunun orani olarak.
    """
    if cols < 1 or rows < 1 or not 0.0 <= overlap < 1.0:
        raise ValueError("cols/rows >= 1 ve overlap [0, 1) olmalidir")

    def spans(size: int, count: int) -> list[tuple[int, int]]:
        length = min(size, int(np.ceil(size / (count - (count - 1) * overlap))))
        starts = np.linspace(0, size - length, count).round().astype(int)
        return [(int(s), int(s) + length) for s in starts]

    return [(x1, y1, x2, y2) for y1, y2 in spans(height, rows) for x1, x2 in spans(width, cols)]


def cut_by_tile(
    boxes: np.ndarray, window: tuple[int, int, int, int], width: int, height: int, margin: float = 2.0
) -> np.ndarray:
    """Goruntu kenari olmayan bir parca kenarina degen kutular (buyuk olasilikla kesik nesne).

    boxes tam goruntu koordinatindadir. Kesik nesneyi komsu parca ya da tam goruntu yakalar.
    """
    x1, y1, x2, y2 = window
    return (
        ((x1 > 0) & (boxes[:, 0] <= x1 + margin))
        | ((y1 > 0) & (boxes[:, 1] <= y1 + margin))
        | ((x2 < width) & (boxes[:, 2] >= x2 - margin))
        | ((y2 < height) & (boxes[:, 3] >= y2 - margin))
    )
