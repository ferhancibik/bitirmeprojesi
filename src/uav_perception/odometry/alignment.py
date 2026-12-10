"""FR_014: hizalama - Umeyama benzerlik donusumu.

Monokuler goruntuden dogrudan metre olcegi elde edilemedigi icin, o ana
kadar alinan SAGLIKLI (health_status=1) konum ciftlerinden dönme, oteleme
ve olcek kestirilir [Umeyama, 1991]. Saglik degeri 0 iken sadece gorsel
kestirim kullanilir.

Yeterli hareket/geometri yoksa (ornek sayisi az veya noktalar essiz/kolineer)
hizalama guvenilir sayilmaz; cagiran taraf (visual_odometry.py) bu durumda
onceki hizalamayi (varsa) korumalidir.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class SimilarityTransform:
    scale: float
    rotation: np.ndarray  # 3x3
    translation: np.ndarray  # (3,)

    def apply(self, point: np.ndarray) -> np.ndarray:
        return self.scale * (self.rotation @ point) + self.translation


def umeyama_alignment(source_points: np.ndarray, target_points: np.ndarray) -> SimilarityTransform | None:
    """source_points: VO'nun olceksiz/goreli konumlari (N,3).
    target_points: ayni anlara ait gercek/saglikli konumlar (N,3).

    En az 3 noktali ve kolineer olmayan girdi gerekir; yetersizse None doner.
    """
    if source_points.shape[0] < 3 or source_points.shape != target_points.shape:
        return None

    mu_src = source_points.mean(axis=0)
    mu_tgt = target_points.mean(axis=0)
    src_centered = source_points - mu_src
    tgt_centered = target_points - mu_tgt

    var_src = (src_centered**2).sum(axis=1).mean()
    if var_src < 1e-9:
        return None  # hareket yok -> olcek belirsiz

    cov = (tgt_centered.T @ src_centered) / source_points.shape[0]
    U, D, Vt = np.linalg.svd(cov)

    S = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[-1, -1] = -1

    rotation = U @ S @ Vt
    scale = float(np.trace(np.diag(D) @ S) / var_src)
    translation = mu_tgt - scale * (rotation @ mu_src)

    if not np.isfinite(scale) or scale <= 0:
        return None

    return SimilarityTransform(scale=scale, rotation=rotation, translation=translation)
