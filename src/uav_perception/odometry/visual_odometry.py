"""FR_013-015: gorsel konum kestirimi (odometri) - BASLANGIC TABAN SURUMU.

ONEMLI SINIRLAMA (lutfen okuyun): Gereksinim raporunda ana yontem olarak
ORB-SLAM3 planlanmistir [gereksinim raporu 9.1]. ORB-SLAM3, Windows'ta
derlenmesi agir bir C++ kutuphanesidir (Pangolin, g2o, DBoW2, Eigen3
bagimliliklari); bu oturumda otomatik kurulamadi. Bunun yerine, pipeline'in
UCTAN UCA calisip test edilebilmesi icin OpenCV tabanli basit bir monokuler
VO (ozellik takibi + Essential Matrix + recoverPose) yazilmistir.

Bu taban surumun bilinen zaafi: recoverPose yalnizca BIRIM uzunlukta
oteleme vektoru dondurur (monokuler olcek belirsizligi); ardisik adimlarin
gercek hiz farkini yansitmadigi icin biriktirilen "olceksiz" yorungenin
SEKLI de GERCEK yorungeden sapabilir. Bu, saglikli segmentlerle yapilan
Umeyama hizalamasinin (alignment.py) duzeltebildigi bir hata degil; bu
yuzden kesinti deneylerinde bu taban surumun hatasi ayrica raporlanmali ve
ORB-SLAM3'e (Docker uzerinden) gecis bir sonraki iş paketi olarak
isaretlenmelidir (bkz. docs/odometry_notes.md).
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from uav_perception.odometry.alignment import SimilarityTransform, umeyama_alignment
from uav_perception.schema import HealthStatus, TranslationEstimate


@dataclass
class CameraIntrinsics:
    fx: float
    fy: float
    cx: float
    cy: float

    def as_matrix(self) -> np.ndarray:
        return np.array([[self.fx, 0, self.cx], [0, self.fy, self.cy], [0, 0, 1]], dtype=np.float64)


@dataclass
class VisualOdometryConfig:
    min_tracked_points: int = 30
    max_features: int = 400
    min_essential_inliers: int = 12
    realign_min_healthy_samples: int = 5


class BaselineVisualOdometry:
    """FR_013: ilk kareden itibaren calisir (yalniz kesintide baslatilmaz)."""

    def __init__(self, intrinsics: CameraIntrinsics, config: VisualOdometryConfig):
        self.intrinsics = intrinsics
        self.cfg = config
        self._camera_matrix = intrinsics.as_matrix()

        self._prev_gray: np.ndarray | None = None
        self._prev_points: np.ndarray | None = None
        self._global_R = np.eye(3)
        self._unscaled_position = np.zeros(3)
        self._unscaled_trajectory: list[np.ndarray] = [self._unscaled_position.copy()]
        self._gt_trajectory: list[np.ndarray] = [np.zeros(3)]  # ilk GT bilinmiyorsa 0 kabul edilir

        self._alignment: SimilarityTransform | None = None
        self._last_valid_world_position: np.ndarray | None = None
        self._track_lost = False

    # ---------------------------------------------------------------- utils
    def _detect_features(self, gray: np.ndarray) -> np.ndarray:
        corners = cv2.goodFeaturesToTrack(
            gray, maxCorners=self.cfg.max_features, qualityLevel=0.01, minDistance=7
        )
        return corners if corners is not None else np.empty((0, 1, 2), dtype=np.float32)

    def _track(self, prev_gray: np.ndarray, curr_gray: np.ndarray, prev_points: np.ndarray):
        curr_points, status, _err = cv2.calcOpticalFlowPyrLK(prev_gray, curr_gray, prev_points, None)
        status = status.flatten().astype(bool)
        return prev_points[status], curr_points[status]

    def _try_realign(self) -> None:
        if len(self._gt_trajectory) < self.cfg.realign_min_healthy_samples:
            return
        src = np.array(self._unscaled_trajectory)
        tgt = np.array(self._gt_trajectory)
        fitted = umeyama_alignment(src, tgt)
        if fitted is not None:
            self._alignment = fitted

    # ------------------------------------------------------------- process
    def process_frame(
        self,
        gray_image: np.ndarray,
        health_status: HealthStatus | None,
        gt_translation: tuple[float, float, float] | None,
    ) -> TranslationEstimate:
        is_first_frame = self._prev_gray is None

        if is_first_frame:
            self._prev_gray = gray_image
            self._prev_points = self._detect_features(gray_image)
            self._track_lost = False
        else:
            assert self._prev_points is not None and self._prev_gray is not None
            if len(self._prev_points) < self.cfg.min_tracked_points:
                self._prev_points = self._detect_features(self._prev_gray)

            if len(self._prev_points) < 8:
                self._track_lost = True
            else:
                prev_pts, curr_pts = self._track(self._prev_gray, gray_image, self._prev_points)
                if len(prev_pts) < 8:
                    self._track_lost = True
                else:
                    E, mask = cv2.findEssentialMat(
                        prev_pts, curr_pts, self._camera_matrix, method=cv2.RANSAC, prob=0.999, threshold=1.0
                    )
                    inliers = int(mask.sum()) if mask is not None else 0
                    if E is None or inliers < self.cfg.min_essential_inliers:
                        self._track_lost = True
                    else:
                        _, R, t, _mask_pose = cv2.recoverPose(E, prev_pts, curr_pts, self._camera_matrix, mask=mask)
                        self._track_lost = False
                        # FR_015 notu: t BIRIM uzunluktadir (monokuler olcek belirsizligi, yukarida belgelendi)
                        self._unscaled_position = self._unscaled_position + (self._global_R @ t.flatten())
                        self._global_R = R @ self._global_R
                        self._prev_points = curr_pts.reshape(-1, 1, 2)

            self._prev_gray = gray_image

        self._unscaled_trajectory.append(self._unscaled_position.copy())

        if health_status == HealthStatus.SAGLIKLI and gt_translation is not None:
            self._gt_trajectory.append(np.array(gt_translation))
            self._try_realign()  # FR_014: yalniz o ana kadarki saglikli ciftlerle
        else:
            # Saglik 0: hizalama tazelenmez, mevcut hizalama korunur (sagliksiz
            # alanlar hizalamada KULLANILMAZ).
            if self._gt_trajectory:
                self._gt_trajectory.append(self._gt_trajectory[-1])

        if self._track_lost:
            if self._last_valid_world_position is not None:
                x, y, z = self._last_valid_world_position
                return TranslationEstimate(x=x, y=y, z=z, track_lost=True, is_last_valid_fallback=True)
            return TranslationEstimate(x=0.0, y=0.0, z=0.0, track_lost=True, is_last_valid_fallback=True)

        if self._alignment is not None:
            world_pos = self._alignment.apply(self._unscaled_position)
        else:
            world_pos = self._unscaled_position  # henuz hizalama yok: olceksiz goreli konum

        self._last_valid_world_position = world_pos
        return TranslationEstimate(x=float(world_pos[0]), y=float(world_pos[1]), z=float(world_pos[2]))

    def reset(self) -> None:
        """FR_001: yeni oturumda eski izler ve hizalama temizlenir."""
        self.__init__(self.intrinsics, self.cfg)
