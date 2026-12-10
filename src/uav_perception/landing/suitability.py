"""FR_010-012: inis alani uygunlugu.

FR_010 Alan gorunurlugu: UAP/UAI alaninin TAMAMI goruntu icinde olmalidir;
       kismi alan asla "uygun" bildirilmez.
FR_011 Engel analizi: insan, tasit VE bilinmeyen (siniflandirilmamis) nesneler
       degerlendirilir. Dort sinifli tespitin bos sonucu ("hicbir sey
       bulunamadi") tek basina uygunluk kaniti SAYILMAZ.
FR_012 Birlesik karar + zamansal tutarlilik: gecmiste bos gorunen alanin
       GUNCEL engeli gizlemesine izin verilmez (yeni engel aninda gecersiz
       kilar); gecmis, yalniz tek karelik kararsizligi azaltmak icin
       (N ardisik "uygun" kareyi dogrulamak icin) kullanilir - "her zaman
       uygun degil" seklinde kolay bir ortalamaya izin verilmez (bkz. FR_012
       kabul olcusu: sadece 'tum alanlari uygun degil' diyerek basari
       elde edilmesi onlenecektir).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from uav_perception.schema import BoundingBox, LandingStatus, ObjectClass


@dataclass
class LandingSuitabilityConfig:
    require_full_visibility: bool = True
    visibility_margin_px: float = 0.0
    known_obstacle_classes: tuple[ObjectClass, ...] = (ObjectClass.INSAN, ObjectClass.TASIT)
    unknown_obstacle_score_threshold: float = 0.5
    temporal_confirmation_frames: int = 10


@dataclass
class LandingDecision:
    status: LandingStatus
    reasons: list[str] = field(default_factory=list)  # NFR_008: metinle de gosterilir
    is_uncertain: bool = False


def is_fully_visible(area_box: BoundingBox, image_width: int, image_height: int, margin: float = 0.0) -> bool:
    """FR_010: alanin bir bolumu goruntu disinda kaliyorsa False."""
    return (
        area_box.top_left_x >= margin
        and area_box.top_left_y >= margin
        and area_box.bottom_right_x <= image_width - margin
        and area_box.bottom_right_y <= image_height - margin
    )


def has_known_obstacle(
    area_box: BoundingBox, other_detections_boxes_classes: list[tuple[BoundingBox, ObjectClass]], known_classes
) -> bool:
    """FR_011: alan uzerinde insan/tasit varligi (perspektif nedeniyle alanin
    uzerinde GORUNEN yakin engeller sartname etiket kuraline gore
    degerlendirilir; burada basit kutu-kesisimi kullanilir)."""
    for box, cls in other_detections_boxes_classes:
        if cls in known_classes and area_box.iou(box) > 0.0:
            return True
    return False


class LandingAreaSuitabilityEvaluator:
    """Her UAP/UAI track_id'si icin zamansal gecmisi tutar (FR_012)."""

    def __init__(self, config: LandingSuitabilityConfig):
        self.cfg = config
        self._consecutive_clear: dict[int, int] = {}

    def evaluate(
        self,
        track_id: int,
        area_box: BoundingBox,
        image_width: int,
        image_height: int,
        other_detections_boxes_classes: list[tuple[BoundingBox, ObjectClass]],
        unknown_obstacle_score: float | None,
    ) -> LandingDecision:
        reasons: list[str] = []

        if self.cfg.require_full_visibility and not is_fully_visible(
            area_box, image_width, image_height, self.cfg.visibility_margin_px
        ):
            self._consecutive_clear[track_id] = 0
            return LandingDecision(LandingStatus.INILEMEZ, ["alan_kismi_gorunur"], is_uncertain=False)

        known_obstacle = has_known_obstacle(
            area_box, other_detections_boxes_classes, set(self.cfg.known_obstacle_classes)
        )
        if known_obstacle:
            reasons.append("bilinen_engel_insan_veya_tasit")

        unknown_obstacle = False
        uncertain = unknown_obstacle_score is None
        if unknown_obstacle_score is not None:
            unknown_obstacle = unknown_obstacle_score >= self.cfg.unknown_obstacle_score_threshold
            if unknown_obstacle:
                reasons.append(f"bilinmeyen_engel_skoru={unknown_obstacle_score:.2f}")

        current_frame_clear = not known_obstacle and not unknown_obstacle

        if not current_frame_clear:
            # FR_012: guncel engel, gecmis "uygun" kararini HEMEN gecersiz kilar.
            self._consecutive_clear[track_id] = 0
            return LandingDecision(LandingStatus.INILEMEZ, reasons, is_uncertain=uncertain)

        # Alan bu karede bos gorunuyor: tek karelik kararsizligi azaltmak icin
        # N ardisik bos kareyi bekleriz (yalniz bu karenin bos olmasi yetmez).
        streak = self._consecutive_clear.get(track_id, 0) + 1
        self._consecutive_clear[track_id] = streak

        if streak >= self.cfg.temporal_confirmation_frames:
            return LandingDecision(LandingStatus.INILEBILIR, ["gorunurluk_ve_engel_kontrolu_gecti"], uncertain)

        reasons.append(f"zamansal_dogrulama_bekleniyor({streak}/{self.cfg.temporal_confirmation_frames})")
        return LandingDecision(LandingStatus.INILEMEZ, reasons, is_uncertain=True)

    def reset_track(self, track_id: int) -> None:
        self._consecutive_clear.pop(track_id, None)


def baseline_detection_only_suitability(
    other_detections_boxes_classes: list[tuple[BoundingBox, ObjectClass]], area_box: BoundingBox
) -> LandingStatus:
    """H2 karsilastirma tabani: 'yalniz insan/tasit tespitine dayanan uygunluk
    karari' (gereksinim raporu hipotez karsilastirma tablosu)."""
    for box, cls in other_detections_boxes_classes:
        if cls in (ObjectClass.INSAN, ObjectClass.TASIT) and area_box.iou(box) > 0.0:
            return LandingStatus.INILEMEZ
    return LandingStatus.INILEBILIR
