"""Bilinen kamera yuksekligi + duz zemin varsayimiyla adim olcegi (AB-16, kol B).

recoverPose otelemeyi birim uzunlukta verir. Ayni birimde ucgenlenen zemin noktalarinin
duzlemi kameradan d uzakliktaysa gercek adim uzunlugu yukseklik / d'dir.

Varsayimlar: zemin yerel olarak duz, zemin yonu kamera eksenlerinde yaklasik biliniyor ve
yukseklik (barometre, lazer ya da sabit montaj) olculuyor. Biri bozulursa olcek de bozulur.
"""

from __future__ import annotations

import cv2
import numpy as np


def triangulate(
    prev_pts: np.ndarray, curr_pts: np.ndarray, rotation: np.ndarray, translation: np.ndarray, camera: np.ndarray
) -> np.ndarray:
    """Onceki kameranin eksenlerinde (N,3) noktalar; iki kameranin da onunde olmayanlar atilir."""
    first = camera @ np.eye(3, 4)
    second = camera @ np.column_stack([rotation, translation.reshape(3)])
    points = cv2.triangulatePoints(
        first, second, prev_pts.reshape(-1, 2).T.astype(float), curr_pts.reshape(-1, 2).T.astype(float)
    )
    with np.errstate(divide="ignore", invalid="ignore"):
        points = (points[:3] / points[3]).T
    depth_second = points @ rotation[2] + translation.reshape(3)[2]
    return points[np.isfinite(points).all(axis=1) & (points[:, 2] > 0) & (depth_second > 0)]


def ground_distance(
    points: np.ndarray,
    normal: tuple[float, float, float],
    *,
    max_tilt_deg: float = 10.0,
    tolerance: float = 0.03,
    min_inliers: int = 15,
    iterations: int = 200,
    seed: int = 0,
) -> float | None:
    """Kameradan zemin duzlemine uzaklik (oteleme biriminde). Guvenilir duzlem yoksa None.

    `normal` kameradan zemine bakan yondur; bulunan duzlem ondan en cok `max_tilt_deg` sapabilir.
    `tolerance` duzlem uzakliginin oranidir, cunku ucgenlemenin birimi adim uzunlugudur.
    """
    if len(points) < min_inliers:
        return None
    prior = np.asarray(normal, float) / np.linalg.norm(normal)
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(iterations):
        a, b, c = points[rng.choice(len(points), 3, replace=False)]
        candidate = np.cross(b - a, c - a)
        length = np.linalg.norm(candidate)
        if length < 1e-12:
            continue
        candidate = candidate / length
        candidate = candidate if candidate @ prior > 0 else -candidate
        distance = candidate @ a
        if distance <= 0 or candidate @ prior < np.cos(np.deg2rad(max_tilt_deg)):
            continue
        inliers = np.abs(points @ candidate - distance) < tolerance * distance
        if best is None or inliers.sum() > best.sum():
            best = inliers
    if best is None or best.sum() < min_inliers:
        return None
    ground = points[best]
    centre = ground.mean(axis=0)
    fitted = np.linalg.svd(ground - centre)[2][-1]
    return float(abs(fitted @ centre))
