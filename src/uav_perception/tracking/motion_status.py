"""FR_009: hareket durumu.

Kamera telafisi uygulandiktan sonra kalan hareket ve kisa gecmis
gozlemlerle tasitin hareketli/hareketsiz oldugu belirlenir. Eşikler
YALNIZCA dogrulama verisinde secilmelidir; buradaki degerler
config/default.yaml'daki baslangic placeholder'larindir ve secim
gerekcesi deney kaydina (FR_020) yazilmalidir.

Onemli ayrim (H1 hipotezi): iz kimliginin korunmasi (tracking/tracker.py)
ile "tasitin dunyaya gore hareketli oldugu" karari FARKLI seylerdir. Takip
cikisi dogrudan hareket etiketi olarak KULLANILMAZ.
"""

from __future__ import annotations

from dataclasses import dataclass

from uav_perception.schema import MovingStatus
from uav_perception.tracking.motion_compensation import CameraMotionEstimator, MotionCompensationResult


@dataclass
class MotionStatusConfig:
    displacement_px_threshold: float = 4.0
    history_window: int = 5


@dataclass
class MotionDecision:
    status: MovingStatus
    compensated_displacement_px: float
    is_uncertain: bool  # NFR_008: dusuk kalite -> karar belirsiz, metinle gosterilmeli


class MotionStatusClassifier:
    """Her tasit track_id'si icin kompanse edilmis yer degistirme gecmisini tutar."""

    def __init__(self, config: MotionStatusConfig):
        self.cfg = config
        self._compensated_history: dict[int, list[float]] = {}

    def update(
        self,
        track_id: int,
        prev_center: tuple[float, float] | None,
        curr_center: tuple[float, float],
        motion_result: MotionCompensationResult,
    ) -> MotionDecision:
        history = self._compensated_history.setdefault(track_id, [])

        if prev_center is None or motion_result.homography is None:
            # Ilk gozlem veya guvenilir arka plan donusumu yok: kalan hareket
            # olcule(bile)mez -> yalniz ham merkez farkini kaydet (dusuk guvenle).
            displacement = 0.0
            uncertain = True
        else:
            expected_x, expected_y = CameraMotionEstimator.compensate_point(prev_center, motion_result.homography)
            dx = curr_center[0] - expected_x
            dy = curr_center[1] - expected_y
            displacement = (dx**2 + dy**2) ** 0.5
            uncertain = not motion_result.reliable

        history.append(displacement)
        if len(history) > self.cfg.history_window:
            history.pop(0)

        avg_displacement = sum(history) / len(history)
        status = (
            MovingStatus.HAREKETLI
            if avg_displacement >= self.cfg.displacement_px_threshold
            else MovingStatus.SABIT
        )
        return MotionDecision(status=status, compensated_displacement_px=avg_displacement, is_uncertain=uncertain)

    def reset_track(self, track_id: int) -> None:
        self._compensated_history.pop(track_id, None)


@dataclass
class BaselineMotionDecision:
    """H1 karsilastirma tabani: 'yalniz kutu merkezinin ham yer degistirmesi'
    (gereksinim raporu, Tablo - Karsilastirma tabani)."""

    status: MovingStatus
    raw_displacement_px: float


def baseline_raw_center_motion(
    prev_center: tuple[float, float] | None,
    curr_center: tuple[float, float],
    threshold_px: float,
) -> BaselineMotionDecision:
    if prev_center is None:
        return BaselineMotionDecision(MovingStatus.SABIT, 0.0)
    dx = curr_center[0] - prev_center[0]
    dy = curr_center[1] - prev_center[1]
    raw = (dx**2 + dy**2) ** 0.5
    status = MovingStatus.HAREKETLI if raw >= threshold_px else MovingStatus.SABIT
    return BaselineMotionDecision(status, raw)
