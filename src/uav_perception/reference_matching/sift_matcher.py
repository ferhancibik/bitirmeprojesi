"""FR_016-018: referans nesnenin bulunmasi ve reddedilmesi (RGB-RGB cekirdek
yontem: SIFT + RANSAC [Lowe 2004; Fischler & Bolles 1981]).

Tasarim kurallari (gereksinim raporu 9.1 ve vize raporu "Referans nesnenin
bulunmasi" bolumu):
  - Referans ozellikleri OTURUM BASINDA hesaplanir ve YENIDEN KULLANILIR (FR_016).
  - Arka planin eslesmesi TEK BASINA "hedef bulundu" kanitlamaz: nokta
    sayisina degil, noktalarin HEDEF BOLGEYE dagilimina, geometrik desteğe
    (RANSAC inlier) ve kutunun gecerliligine bakilir (FR_017).
  - Her referans icin zorunlu kutu uretilmez: yetersiz destek -> found=False
    + rejection_reason (NFR_008: metinle gosterilen gerekce).
  - Termal-RGB farkli bir deney grubu olarak ayri raporlanir (FR_018);
    bu dosya yalnizca RGB-RGB cekirdek yontemi uygular. Termal-RGB icin
    cekirdek-sonrasi RIFT karsilastirmasi planlanmistir (henuz uygulanmadi).
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from uav_perception.schema import BoundingBox, ReferenceMatch


@dataclass
class ReferenceMatcherConfig:
    min_inliers: int = 8
    ransac_reproj_threshold: float = 5.0
    homography_min_support: int = 8
    lowe_ratio: float = 0.75


@dataclass
class ReferenceFeatures:
    reference_url: str
    keypoints: list
    descriptors: np.ndarray
    image_shape: tuple[int, int]


class SiftReferenceMatcher:
    def __init__(self, config: ReferenceMatcherConfig):
        self.cfg = config
        self._sift = cv2.SIFT_create()
        self._matcher = cv2.BFMatcher()
        self._reference_cache: dict[str, ReferenceFeatures] = {}

    def prepare_reference(self, reference_url: str, reference_image_gray: np.ndarray) -> None:
        """FR_016: oturum basinda bir kez cagrilir; sonuc oturum boyunca saklanir."""
        kp, des = self._sift.detectAndCompute(reference_image_gray, None)
        self._reference_cache[reference_url] = ReferenceFeatures(
            reference_url=reference_url,
            keypoints=kp,
            descriptors=des,
            image_shape=reference_image_gray.shape[:2],
        )

    def match(self, reference_url: str, frame_gray: np.ndarray) -> ReferenceMatch:
        ref = self._reference_cache.get(reference_url)
        if ref is None:
            return ReferenceMatch(
                reference_url=reference_url, found=False, rejection_reason="referans_hazirlanmadi"
            )
        if ref.descriptors is None or len(ref.keypoints) < 4:
            return ReferenceMatch(
                reference_url=reference_url, found=False, rejection_reason="referansta_yetersiz_ozellik"
            )

        frame_kp, frame_des = self._sift.detectAndCompute(frame_gray, None)
        if frame_des is None or len(frame_kp) < 4:
            return ReferenceMatch(reference_url=reference_url, found=False, rejection_reason="karede_ozellik_yok")

        raw_matches = self._matcher.knnMatch(ref.descriptors, frame_des, k=2)
        good = []
        for pair in raw_matches:
            if len(pair) < 2:
                continue
            m, n = pair
            if m.distance < self.cfg.lowe_ratio * n.distance:
                good.append(m)

        if len(good) < self.cfg.homography_min_support:
            return ReferenceMatch(
                reference_url=reference_url,
                found=False,
                inlier_count=0,
                support_ratio=0.0,
                rejection_reason=f"yetersiz_eslesme({len(good)})",
            )

        src_pts = np.float32([ref.keypoints[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst_pts = np.float32([frame_kp[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)

        homography, inlier_mask = cv2.findHomography(
            src_pts, dst_pts, cv2.RANSAC, self.cfg.ransac_reproj_threshold
        )
        if homography is None:
            return ReferenceMatch(
                reference_url=reference_url,
                found=False,
                inlier_count=0,
                support_ratio=0.0,
                rejection_reason="homografi_kestirilemedi",
            )

        inlier_count = int(inlier_mask.sum())
        support_ratio = inlier_count / len(good)

        if inlier_count < self.cfg.min_inliers:
            return ReferenceMatch(
                reference_url=reference_url,
                found=False,
                inlier_count=inlier_count,
                support_ratio=support_ratio,
                rejection_reason=f"gecersiz_geometrik_destek(inlier={inlier_count})",
            )

        h, w = ref.image_shape
        ref_corners = np.float32([[0, 0], [w, 0], [w, h], [0, h]]).reshape(-1, 1, 2)
        projected_corners = cv2.perspectiveTransform(ref_corners, homography)
        xs = projected_corners[:, 0, 0]
        ys = projected_corners[:, 0, 1]
        box = BoundingBox(
            top_left_x=float(xs.min()),
            top_left_y=float(ys.min()),
            bottom_right_x=float(xs.max()),
            bottom_right_y=float(ys.max()),
        ).clipped(frame_gray.shape[1], frame_gray.shape[0])

        return ReferenceMatch(
            reference_url=reference_url,
            found=True,
            box=box,
            inlier_count=inlier_count,
            support_ratio=support_ratio,
        )


def baseline_similarity_only_match(
    reference_url: str, support_count: int, similarity_threshold: int = 8
) -> ReferenceMatch:
    """H4 karsilastirma tabani: 'yalniz benzerlik puani kullanma' (geometrik
    dogrulama VE hedef bolge denetimi OLMADAN) - gereksinim raporu hipotez
    karsilastirma tablosu."""
    found = support_count >= similarity_threshold
    return ReferenceMatch(
        reference_url=reference_url,
        found=found,
        box=None if not found else BoundingBox(top_left_x=0, top_left_y=0, bottom_right_x=1, bottom_right_y=1),
        rejection_reason=None if found else "benzerlik_esigi_altinda",
    )
