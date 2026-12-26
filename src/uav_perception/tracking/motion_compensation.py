"""FR_008: kamera telafisi.

Nesne bolgeleri disinda kalan arka plan ozellikleri eslestirilir; yeterli
geometrik destek oldugunda saglam bir 2B donusum (homografi) kestirilir.
Guvenilir olmayan donusumler kalite bilgisi olarak isaretlenir (duz zemin
varsayimi her sahnede gecerli degildir - yuksek binalar/farkli derinlikler
bu varsayimi bozabilir, bu yuzden support_ratio ve reprojection_error ayrica
raporlanir ve iki boyutlu kamera telafisi asla uc boyutlu konum kestirimiyle
(odometry/) karistirilmaz).
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from uav_perception.schema import BoundingBox


@dataclass
class MotionCompensationConfig:
    min_background_matches: int = 15
    ransac_reproj_threshold: float = 3.0
    ransac_confidence: float = 0.99
    max_features: int = 1000


@dataclass
class MotionCompensationResult:
    homography: np.ndarray | None  # None -> guvenilir degil
    match_count: int
    inlier_count: int
    support_ratio: float  # inlier / match
    mean_reprojection_error: float | None
    reliable: bool
    spatial_coverage: float = 0.0  # ic noktalarin dustugu goruntu izgarasi hucrelerinin orani


def _foreground_mask(shape: tuple[int, int], boxes: list[BoundingBox]) -> np.ndarray:
    mask = np.full(shape, 255, dtype=np.uint8)
    for box in boxes:
        x1, y1, x2, y2 = (int(v) for v in box.as_xyxy())
        mask[max(0, y1) : max(0, y2), max(0, x1) : max(0, x2)] = 0
    return mask


def _grid_coverage(points: np.ndarray, shape: tuple[int, int], grid: int = 4) -> float:
    """Noktalarin goruntuye yayilimi: dolu hucre / (grid x grid)."""
    if len(points) == 0:
        return 0.0
    height, width = shape
    cols = np.clip((points[:, 0] * grid / width).astype(int), 0, grid - 1)
    rows = np.clip((points[:, 1] * grid / height).astype(int), 0, grid - 1)
    return len(set(zip(rows.tolist(), cols.tolist()))) / grid**2


class CameraMotionEstimator:
    """Ardisik iki kare arasinda arka plan donusumunu kestirir."""

    def __init__(self, config: MotionCompensationConfig):
        self.cfg = config
        self._orb = cv2.ORB_create(nfeatures=config.max_features)
        self._matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)

    def estimate(
        self,
        prev_gray: np.ndarray,
        curr_gray: np.ndarray,
        foreground_boxes: list[BoundingBox],
    ) -> MotionCompensationResult:
        mask = _foreground_mask(prev_gray.shape[:2], foreground_boxes)

        kp1, des1 = self._orb.detectAndCompute(prev_gray, mask)
        kp2, des2 = self._orb.detectAndCompute(curr_gray, mask)

        if des1 is None or des2 is None or len(kp1) < 4 or len(kp2) < 4:
            return MotionCompensationResult(None, 0, 0, 0.0, None, reliable=False)

        matches = self._matcher.knnMatch(des1, des2, k=2)
        good = []
        for pair in matches:
            if len(pair) < 2:
                continue
            m, n = pair
            if m.distance < 0.75 * n.distance:
                good.append(m)

        if len(good) < self.cfg.min_background_matches:
            return MotionCompensationResult(None, len(good), 0, 0.0, None, reliable=False)

        src_pts = np.float32([kp1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst_pts = np.float32([kp2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)

        homography, inlier_mask = cv2.findHomography(
            src_pts,
            dst_pts,
            cv2.RANSAC,
            self.cfg.ransac_reproj_threshold,
            confidence=self.cfg.ransac_confidence,
        )

        if homography is None or inlier_mask is None:
            return MotionCompensationResult(None, len(good), 0, 0.0, None, reliable=False)

        inlier_count = int(inlier_mask.sum())
        support_ratio = inlier_count / len(good)

        projected = cv2.perspectiveTransform(src_pts, homography)
        errors = np.linalg.norm(projected - dst_pts, axis=2).flatten()
        mean_err = float(np.mean(errors[inlier_mask.flatten().astype(bool)])) if inlier_count > 0 else None

        reliable = inlier_count >= self.cfg.min_background_matches
        return MotionCompensationResult(
            homography=homography,
            match_count=len(good),
            inlier_count=inlier_count,
            support_ratio=support_ratio,
            mean_reprojection_error=mean_err,
            reliable=reliable,
            spatial_coverage=_grid_coverage(
                dst_pts.reshape(-1, 2)[inlier_mask.flatten().astype(bool)], curr_gray.shape[:2]
            ),
        )

    @staticmethod
    def compensate_point(point: tuple[float, float], homography: np.ndarray) -> tuple[float, float]:
        """Bir noktayi onceki kareden simdiki kareye telafi eder (arka plan
        hareketine gore beklenen konum)."""
        pts = np.float32([[point]])
        projected = cv2.perspectiveTransform(pts, homography)
        return float(projected[0, 0, 0]), float(projected[0, 0, 1])
