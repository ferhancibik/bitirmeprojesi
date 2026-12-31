"""Duzlemsel sahne icin gorsel odometri (asagi bakan IHA kamerasi).

NEDEN AYRI BIR KESTIRICI GEREKIYOR

Taban surum (visual_odometry.py) Essential Matrix + recoverPose kullaniyor.
Bu, sahnede DERINLIK FARKI olmasini gerektirir. KITTI'de vardir: binalar,
direkler, agaclar. Asagi bakan bir IHA kamerasi duz araziye baktiginda ise
butun noktalar TEK DUZLEM uzerindedir ve Essential Matrix o durumda tek bir
cozum vermez (klasik duzlemsel dejenerelik; Hartley & Zisserman, bolum 11.9).

Olculdu, varsayilmadi -- K4'un 12 benzetim ucusunda:

    homografi ic nokta orani      : %99,4 - %99,9   (sahne tek duzlem)
    ardisik karelerde yon degisimi: ortanca 81 derece, en buyuk 179 derece

Ikinci satir belirleyici: IHA sabit hizla DUZ ucarken tahmin edilen hareket
yonunun kareden kareye 81 derece oynamasi fiziksel olarak imkansizdir; yon
cozumu rastgeledir. Bu kestirici o yuzden homografi ayristirmasi kullanir,
duzlemsel sahnenin dogru araci odur.

OLCEK

cv2.decomposeHomographyMat otelemeyi duzlem uzakligina bolunmus halde verir
(t/d). Nadir kamerada d dogrudan yerden yuksekliktir, dolayisiyla metrik
oteleme t * yukseklik olur. Taban surumde olcek ucgenlemeden kurtarilmaya
calisilir; burada gerek yok, duzlem varsayimi olcegi dogrudan veriyor.

Poz birlestirme kurali taban surumle AYNI tutuldu (x2 = R x1 + t; ikinci
kameranin birinci kamera eksenlerindeki konumu -R^T t), yoksa iki kol
karsilastirilamazdi.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from uav_perception.odometry.alignment import umeyama_alignment
from uav_perception.odometry.visual_odometry import CameraIntrinsics
from uav_perception.schema import HealthStatus, TranslationEstimate


@dataclass
class PlanarOdometryConfig:
    max_features: int = 400
    min_tracked_points: int = 30
    min_homography_inliers: int = 20
    ransac_reproj_px: float = 2.0
    realign_min_healthy_samples: int = 5
    # Nadir kamerada zemin normali optik eksen dogrultusundadir; cozum bunu
    # bilinen kabul ediyor (bkz. _coz_homografi).
    beklenen_normal: tuple[float, float, float] = (0.0, 0.0, 1.0)
    # Homografinin ilk iki sutunu arasindaki dikligin kabul edilen sapmasi
    dikey_tolerans: float = 0.25
    # Kameranin zeminden yuksekligi [m]. None ise oteleme birimsizdir.
    camera_height_m: float | None = None
    _: int = field(default=0, repr=False)


def _coz_homografi(H: np.ndarray, K: np.ndarray, K_ters: np.ndarray,
                   dikey_tolerans: float) -> tuple[np.ndarray, np.ndarray] | None:
    """Homografiyi (R, t/d) ciftine cozer; duzlem normali BILINIYOR varsayimiyla.

    cv2.decomposeHomographyMat kullanilmiyor. Nedeni olculdu: nadir kamera duz
    zemin uzerinde saf oteleme yaparken o islev dort cozum uretiyor ve
    aralarindan secim kararsiz kaliyor -- ayni 1,0 m'lik hareket icin kah 0,22
    kah 1,21 m, hatta isareti ters cikiyordu.

    Burada normal zaten biliniyor (nadir kamerada optik eksen dogrultusu), yani
    ayristirmaya hic gerek yok. X2 = R X1 + t ve duzlem n^T X = d olmak uzere
        K^-1 H K = lambda (R + t n^T / d)
    n = (0,0,1) icin bu, R'nin ilk iki sutununu DOGRUDAN verir; ucuncu sutun
    ikisinin vektorel carpimidir ve geriye t/d kalir. Kapali formul, secim yok.

    Dogrulandi: bilinen (0,30, 0) m hareket icin t = -0,306; capraz
    (0,15, 0,15) icin |t| = 0,212 = 0,15*karekok(2).
    """
    Hn = K_ters @ H @ K
    lam = (np.linalg.norm(Hn[:, 0]) + np.linalg.norm(Hn[:, 1])) / 2.0
    if not np.isfinite(lam) or lam < 1e-9:
        return None
    Hn = Hn / lam
    r0, r1 = Hn[:, 0], Hn[:, 1]
    # Ilk iki sutun birim ve birbirine dik degilse homografi bozuktur.
    if abs(float(r0 @ r1)) > dikey_tolerans:
        return None
    r2 = np.cross(r0, r1)
    R = np.column_stack([r0, r1, r2])
    t_bolu_d = Hn[:, 2] - r2
    if not np.isfinite(R).all() or not np.isfinite(t_bolu_d).all():
        return None
    return R, t_bolu_d


class PlanarVisualOdometry:
    """Duzlemsel sahnede calisan gorsel odometri; arayuzu taban surumle ayni."""

    def __init__(self, intrinsics: CameraIntrinsics, config: PlanarOdometryConfig):
        self.intrinsics = intrinsics
        self.cfg = config
        self.camera_height_m = config.camera_height_m
        self._camera_matrix = intrinsics.as_matrix()
        self._beklenen_normal = np.asarray(config.beklenen_normal, float)
        self._camera_matrix_tersi = np.linalg.inv(self._camera_matrix)
        self._prev_gray: np.ndarray | None = None
        self._prev_points: np.ndarray | None = None
        self._unscaled_position = np.zeros(3)
        self._global_R = np.eye(3)
        self._alignment = None
        self._healthy_unscaled: list[np.ndarray] = []
        self._healthy_gt: list[np.ndarray] = []
        self._last_valid_world_position: np.ndarray | None = None
        self._track_lost = False
        self.last_inlier_ratio = 0.0
        self.homography_failures = 0

    def _detect(self, gray: np.ndarray) -> np.ndarray:
        p = cv2.goodFeaturesToTrack(gray, self.cfg.max_features, 0.01, 5)
        return p if p is not None else np.empty((0, 1, 2), np.float32)

    def _track(self, prev_gray, gray, prev_points):
        curr, durum, _ = cv2.calcOpticalFlowPyrLK(prev_gray, gray, prev_points, None)
        if curr is None:
            bos = np.empty((0, 2), np.float32)
            return bos, bos
        tut = durum.ravel() == 1
        return prev_points.reshape(-1, 2)[tut], curr.reshape(-1, 2)[tut]

    def _try_realign(self) -> None:
        if len(self._healthy_gt) < self.cfg.realign_min_healthy_samples:
            return
        uygun = umeyama_alignment(np.array(self._healthy_unscaled), np.array(self._healthy_gt))
        if uygun is not None:
            self._alignment = uygun

    def process_frame(self, gray_image: np.ndarray, health_status: HealthStatus | None,
                      gt_translation: tuple[float, float, float] | None) -> TranslationEstimate:
        if self._prev_gray is None:
            self._prev_gray = gray_image
            self._prev_points = self._detect(gray_image)
            self._track_lost = False
        else:
            if self._prev_points is None or len(self._prev_points) < self.cfg.min_tracked_points:
                self._prev_points = self._detect(self._prev_gray)
            onceki, simdiki = self._track(self._prev_gray, gray_image, self._prev_points)
            if len(onceki) < self.cfg.min_tracked_points:
                self._track_lost = True
            else:
                H, maske = cv2.findHomography(onceki, simdiki, cv2.RANSAC,
                                              self.cfg.ransac_reproj_px)
                ic = int(maske.sum()) if maske is not None else 0
                coz = (_coz_homografi(H, self._camera_matrix, self._camera_matrix_tersi,
                                      self.cfg.dikey_tolerans)
                       if H is not None and ic >= self.cfg.min_homography_inliers else None)
                if coz is None:
                    self._track_lost = True
                    self.homography_failures += 1
                else:
                    R, t_bolu_d = coz
                    # t/d -> metrik: nadir kamerada d, yerden yukseklik.
                    adim = 1.0 if self.camera_height_m is None else float(self.camera_height_m)
                    self._track_lost = False
                    self._unscaled_position = (self._unscaled_position
                                               - adim * (self._global_R @ (R.T @ t_bolu_d)))
                    self._global_R = self._global_R @ R.T
                    self.last_inlier_ratio = ic / len(onceki)
                    self._prev_points = simdiki.reshape(-1, 1, 2).astype(np.float32)

            self._prev_gray = gray_image
            if self._track_lost:
                self._prev_points = self._detect(gray_image)
                self.last_inlier_ratio = 0.0

        if health_status == HealthStatus.SAGLIKLI and gt_translation is not None:
            self._healthy_unscaled.append(self._unscaled_position.copy())
            self._healthy_gt.append(np.array(gt_translation, float))
            self._try_realign()

        if self._track_lost and self._last_valid_world_position is not None:
            x, y, z = self._last_valid_world_position
            return TranslationEstimate(x=x, y=y, z=z, track_lost=True, is_last_valid_fallback=True)

        konum = (self._alignment.apply(self._unscaled_position)
                 if self._alignment is not None else self._unscaled_position)
        self._last_valid_world_position = konum
        return TranslationEstimate(x=float(konum[0]), y=float(konum[1]), z=float(konum[2]))

    def reset(self) -> None:
        self.__init__(self.intrinsics, self.cfg)
