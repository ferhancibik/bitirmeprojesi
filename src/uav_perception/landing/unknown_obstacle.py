"""FR_012 destek modulu: bilinmeyen (siniflandirilmamis) engel skoru.

Gereksinim raporunda ana yontem olarak once basit bir siniflandirici,
sonra (cekirdek-sonrasi) PatchCore benzeri anomali tespiti planlanmistir
[Roth ve ark., 2022]. Egitimli bir model HENUZ yoktur; bu dosya, egitim
tamamlanana kadar pipeline'in calismasini saglayan BASIT bir sezgisel
taban sunar: alanin kenar yogunlugu (Canny) ne kadar fazlaysa, "duz ve
bos olmayan bir yuzey" ihtimali o kadar yuksek kabul edilir.

ONEMLI: Bu sezgisel, gercek bir ogrenilmis anomali/siniflandirma modeli
DEGILDIR ve gereksinim raporundaki kabul olcutlerini (en az 10'ar
etiketli ornekle sinama) KARSILAMAZ. Yalnizca gelistirme asamasinda
pipeline'in uctan uca calismasini saglamak icindir; FR_012 kabul
senaryosu icin gercek bir egitilmis model/esik gerekir.
"""

from __future__ import annotations

import cv2
import numpy as np


def heuristic_unknown_obstacle_score(area_crop_gray: np.ndarray) -> float:
    """0 (bos/duz alan) ile 1 (dolu/engelli gorunen alan) arasinda bir skor."""
    if area_crop_gray.size == 0:
        return 0.0
    edges = cv2.Canny(area_crop_gray, 50, 150)
    edge_density = float(np.mean(edges > 0))
    return min(1.0, edge_density * 4.0)  # kaba olcekleme; esik dogrulama verisinde secilmelidir


def make_area_scorer(get_area_box):
    """session_runner.SessionRunner(unknown_obstacle_scorer=...) ile uyumlu
    bir callable uretir: tam goruntuyu alir, get_area_box() ile kirpar."""

    def scorer(image_bgr: np.ndarray) -> float:
        box = get_area_box()
        if box is None:
            return 0.0
        x1, y1, x2, y2 = (int(v) for v in box.as_xyxy())
        crop = image_bgr[max(0, y1) : y2, max(0, x1) : x2]
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.size else np.array([], dtype=np.uint8)
        return heuristic_unknown_obstacle_score(gray)

    return scorer
