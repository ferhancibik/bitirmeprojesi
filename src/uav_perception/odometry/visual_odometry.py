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
from uav_perception.odometry.ground_scale import ground_distance, triangulate
from uav_perception.odometry.gyro_orientation import oteleme_yonu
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
    scale_drift_window: int = 10  # olcek kaymasi kac saglikli hizalama oncesine gore olculur
    # Kameranin zeminden yuksekligi [m]; None ise olcek kurtarma kapali (taban surum).
    camera_height_m: float | None = None
    ground_normal: tuple[float, float, float] = (0.0, 0.0, 1.0)  # kamera eksenlerinde zemine dogru; asagi bakan kamera
    # Zemin noktalarinin arandigi bolge (x0, y0, x1, y1), goruntu orani. None: poz noktalari kullanilir.
    # One bakan kamerada gerekir: guclu koseler zeminde degil bina ve araclardadir.
    ground_roi: tuple[float, float, float, float] | None = None
    # Disaridan yonelim verildiginde otelemeyi recoverPose yerine bilinen-donus
    # cozucusuyle bul. Gerekcesi olculdu: kareler arasi oteleme sahne derinligine
    # gore cok kucukse (quadrotorda ~2 cm) esas matris sifira yaklasir ve
    # recoverPose'un t kismi gurultuye doner. bkz. docs/hipotez_sonuclari.md
    known_rotation_translation: bool = False


class BaselineVisualOdometry:
    """FR_013: ilk kareden itibaren calisir (yalniz kesintide baslatilmaz)."""

    def __init__(self, intrinsics: CameraIntrinsics, config: VisualOdometryConfig):
        self.intrinsics = intrinsics
        self.cfg = config
        self._camera_matrix = intrinsics.as_matrix()

        self._prev_gray: np.ndarray | None = None
        self._prev_points: np.ndarray | None = None
        self._global_R = np.eye(3)  # kamera -> (olceksiz) dunya
        self._unscaled_position = np.zeros(3)
        # FR_014: yalniz SAGLIKLI anlara ait (olceksiz konum, gercek konum) ciftleri
        self._healthy_unscaled: list[np.ndarray] = []
        self._healthy_gt: list[np.ndarray] = []
        self._scale_history: list[float] = []
        self.camera_height_m = config.camera_height_m  # ucusta degisiyorsa her kareden once guncellenir
        self._step_length = 1.0
        self.ground_scale_failures = 0  # zemin duzlemi bulunamayan, son adim uzunlugu kullanilan kare sayisi
        self.last_inlier_ratio: float | None = None  # ilk karede tanimsiz; iz kaybinda 0.0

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
        if len(self._healthy_gt) < self.cfg.realign_min_healthy_samples:
            return
        src = np.array(self._healthy_unscaled)
        tgt = np.array(self._healthy_gt)
        fitted = umeyama_alignment(src, tgt)
        if fitted is not None:
            self._alignment = fitted
            self._scale_history.append(fitted.scale)

    @property
    def scale_drift(self) -> float | None:
        """Hizalama olceginin son saglikli penceredeki goreli degisimi.

        Kesintide yeni olcek gozlenemez; son bilinen deger korunur. Yeterli
        saglikli hizalama yoksa None (olculemiyor) doner.
        """
        window = self.cfg.scale_drift_window
        if len(self._scale_history) <= window:
            return None
        reference = self._scale_history[-1 - window]
        return abs(self._scale_history[-1] - reference) / reference

    def _ground_points(self, prev_gray: np.ndarray, gray: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Zemin bolgesinde ayri kose takibi; ileri-geri tutmayan noktalar atilir."""
        height, width = prev_gray.shape[:2]
        x0, y0, x1, y1 = self.cfg.ground_roi
        roi = np.zeros((height, width), np.uint8)
        roi[int(y0 * height):int(y1 * height), int(x0 * width):int(x1 * width)] = 255
        prev_pts = cv2.goodFeaturesToTrack(prev_gray, self.cfg.max_features, 0.01, 5, mask=roi)
        if prev_pts is None:
            empty = np.empty((0, 1, 2), np.float32)
            return empty, empty
        curr_pts, forward, _ = cv2.calcOpticalFlowPyrLK(prev_gray, gray, prev_pts, None)
        back, backward, _ = cv2.calcOpticalFlowPyrLK(gray, prev_gray, curr_pts, None)
        kept = (forward.ravel() > 0) & (backward.ravel() > 0)
        kept &= np.linalg.norm((back - prev_pts).reshape(-1, 2), axis=1) < 0.5
        return prev_pts[kept], curr_pts[kept]

    def _metric_step(self, prev_pts, curr_pts, mask, rotation, translation, gray) -> float:
        """Birim oteleme icin adim uzunlugu; yukseklik verilmediyse 1."""
        if self.camera_height_m is None:
            return 1.0
        if self.cfg.ground_roi is None:
            kept = mask.ravel().astype(bool)
            pair = prev_pts[kept], curr_pts[kept]
        else:
            pair = self._ground_points(self._prev_gray, gray)
        points = np.empty((0, 3))
        if len(pair[0]):
            points = triangulate(*pair, rotation, translation, self._camera_matrix)
        distance = ground_distance(points, self.cfg.ground_normal)
        if distance is None:
            self.ground_scale_failures += 1
        else:
            self._step_length = self.camera_height_m / distance
        return self._step_length

    # ------------------------------------------------------------- process
    def process_frame(
        self,
        gray_image: np.ndarray,
        health_status: HealthStatus | None,
        gt_translation: tuple[float, float, float] | None,
        orientation: np.ndarray | None = None,
    ) -> TranslationEstimate:
        """orientation: ILK kareye gore kamera yonelimi (3x3), disaridan.

        Verilmezse yonelim gorsel olarak biriktirilir (eski davranis, varsayilan).
        Verilirse biriktirme YAPILMAZ ve bu deger kullanilir. Gerekcesi olculdu:
        quadrotor ucusunda gorsel biriktirme 100 karede 155 derece sapiyor,
        gercek toplam donusten buyuk; bkz. docs/hipotez_sonuclari.md ve
        scripts/vo_teshis.py. Jiroskop bu pencerede cok daha guvenilirdir.
        """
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
                        if self.cfg.known_rotation_translation and orientation is not None:
                            # Donus disaridan bilindigi icin ayrisima gerek yok.
                            R_dis = np.asarray(orientation, float).T @ self._global_R
                            # Esas matrisin RANSAC'i zaten kacaklari isaretledi;
                            # cozucuye onlari vermemek bos yere gurultu tasirdi.
                            t_dis = oteleme_yonu(prev_pts, curr_pts,
                                                 R_dis, self._camera_matrix)
                            if t_dis is None:
                                self._track_lost = True
                                self._prev_gray = gray_image
                                self._prev_points = self._detect_features(gray_image)
                                self.last_inlier_ratio = 0.0
                                self._global_R = np.asarray(orientation, dtype=float)
                                return self._son_konum_dondur()
                            R, t = R_dis, t_dis.reshape(3, 1)
                        self._track_lost = False
                        # FR_015 notu: t BIRIM uzunluktadir (monokuler olcek belirsizligi, yukarida belgelendi)
                        # recoverPose x2 = R x1 + t verir; ikinci kameranin birinci
                        # kamera eksenlerindeki konumu bu yuzden -R^T t'dir.
                        step = self._metric_step(prev_pts, curr_pts, _mask_pose, R, t, gray_image)
                        self._unscaled_position = self._unscaled_position - step * (self._global_R @ (R.T @ t.flatten()))
                        if orientation is None:
                            self._global_R = self._global_R @ R.T
                        self.last_inlier_ratio = inliers / len(prev_pts)
                        self._prev_points = curr_pts.reshape(-1, 1, 2)

            self._prev_gray = gray_image
            if self._track_lost:
                # Eski noktalar artik _prev_gray'e ait degil; bu kareden yeniden basla.
                self._prev_points = self._detect_features(gray_image)
                self.last_inlier_ratio = 0.0

        if orientation is not None:
            # Konum guncellemesi yukarida BIR ONCEKI karenin yonelimini kullandi;
            # burada bu karenin yonelimi yazilir. Takip koptuysa da yazilir,
            # yoksa jiroskop zinciri kopar.
            self._global_R = np.asarray(orientation, dtype=float)

        if health_status == HealthStatus.SAGLIKLI and gt_translation is not None:
            self._healthy_unscaled.append(self._unscaled_position.copy())
            self._healthy_gt.append(np.array(gt_translation, dtype=float))
            self._try_realign()  # FR_014: yalniz o ana kadarki saglikli ciftlerle
        # Saglik 0: hizalama tazelenmez, mevcut hizalama korunur (sagliksiz
        # anlar hizalamada KULLANILMAZ).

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

    def _son_konum_dondur(self) -> TranslationEstimate:
        """Takip koptugunda donulecek deger; iki yerde ayni olmali."""
        if self._last_valid_world_position is not None:
            x, y, z = self._last_valid_world_position
            return TranslationEstimate(x=x, y=y, z=z, track_lost=True, is_last_valid_fallback=True)
        return TranslationEstimate(x=0.0, y=0.0, z=0.0, track_lost=True, is_last_valid_fallback=True)

    def reset(self) -> None:
        """FR_001: yeni oturumda eski izler ve hizalama temizlenir."""
        self.__init__(self.intrinsics, self.cfg)
