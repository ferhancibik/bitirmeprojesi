"""Ortak veri yapisi (gereksinim raporu FC-GR-01, bolum 5.1 ve 6.3).

Butun moduller (tespit, takip, inis uygunlugu, odometri, referans eslestirme)
aynı kare kimligini (session_id, sira_no) kullanir. Bu modul, oturum ici
akan veriyi (in-memory) ve TEKNOFEST resmi protokolune gonderilecek paketi
(POST /prediction/) pydantic modelleri olarak tanimlar.

Resmi alan adlari (TAKIM_BAGLANTI_ARAYUZU/src/*.py, 2026 deposu) uzerinden
dogrulanmistir:
    detected_objects:      cls, landing_status, moving_status,
                            top_left_x/y, bottom_right_x/y  (hepsi str)
    detected_translations: x, y, z (health_status=0 oldugunda gonderilir)
    reference_predictions: reference, frame, top_left_x/y, bottom_right_x/y
"""

from __future__ import annotations

from enum import IntEnum
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class ObjectClass(IntEnum):
    """Resmi sinif kimlikleri (gereksinim raporu 6.3)."""

    TASIT = 0
    INSAN = 1
    UAP = 2
    UAI = 3


LANDING_CLASSES = {ObjectClass.UAP, ObjectClass.UAI}
MOVING_CLASSES = {ObjectClass.TASIT}


class MovingStatus(IntEnum):
    TASIT_DEGIL = -1
    SABIT = 0
    HAREKETLI = 1


class LandingStatus(IntEnum):
    INIS_ALANI_DEGIL = -1
    INILEMEZ = 0
    INILEBILIR = 1


class HealthStatus(IntEnum):
    """Konum sagligi: 0 = GPS/konum verisi yok, 1 = konum verisi var."""

    SAGLIKSIZ = 0
    SAGLIKLI = 1


class BoundingBox(BaseModel):
    """Ozgun goruntu koordinatlarinda piksel kutusu (FR_005)."""

    top_left_x: float
    top_left_y: float
    bottom_right_x: float
    bottom_right_y: float

    @model_validator(mode="after")
    def _check_order(self) -> "BoundingBox":
        if self.bottom_right_x <= self.top_left_x or self.bottom_right_y <= self.top_left_y:
            raise ValueError("bottom_right, top_left'in sagi-altinda olmalidir")
        return self

    def clipped(self, width: int, height: int) -> "BoundingBox":
        """Kutuyu goruntu sinirlari icine kirpar (FR_005: kutular sinirlar icinde kalmali)."""
        return BoundingBox(
            top_left_x=max(0.0, min(self.top_left_x, width - 1)),
            top_left_y=max(0.0, min(self.top_left_y, height - 1)),
            bottom_right_x=max(1.0, min(self.bottom_right_x, width)),
            bottom_right_y=max(1.0, min(self.bottom_right_y, height)),
        )

    def iou(self, other: "BoundingBox") -> float:
        ix1 = max(self.top_left_x, other.top_left_x)
        iy1 = max(self.top_left_y, other.top_left_y)
        ix2 = min(self.bottom_right_x, other.bottom_right_x)
        iy2 = min(self.bottom_right_y, other.bottom_right_y)
        iw = max(0.0, ix2 - ix1)
        ih = max(0.0, iy2 - iy1)
        inter = iw * ih
        if inter <= 0:
            return 0.0
        area_a = (self.bottom_right_x - self.top_left_x) * (self.bottom_right_y - self.top_left_y)
        area_b = (other.bottom_right_x - other.top_left_x) * (other.bottom_right_y - other.top_left_y)
        union = area_a + area_b - inter
        return inter / union if union > 0 else 0.0

    def center(self) -> tuple[float, float]:
        return (
            (self.top_left_x + self.bottom_right_x) / 2.0,
            (self.top_left_y + self.bottom_right_y) / 2.0,
        )

    def as_xyxy(self) -> tuple[float, float, float, float]:
        return (self.top_left_x, self.top_left_y, self.bottom_right_x, self.bottom_right_y)


class Detection(BaseModel):
    """Dahili (in-memory) tespit kaydi. Protokol paketine cevirmeden once
    FR_019'daki kurallar burada da dogrulanir."""

    cls: ObjectClass
    box: BoundingBox
    confidence: float = Field(ge=0.0, le=1.0)
    track_id: Optional[int] = None
    moving_status: MovingStatus = MovingStatus.TASIT_DEGIL
    landing_status: LandingStatus = LandingStatus.INIS_ALANI_DEGIL

    @model_validator(mode="after")
    def _check_status_combination(self) -> "Detection":
        """Veri tasarimi 6.3: tasitta moving in {0,1} & landing=-1;
        insanda ikisi de -1; inis alaninda landing in {0,1} & moving=-1."""
        if self.cls in MOVING_CLASSES:
            if self.landing_status != LandingStatus.INIS_ALANI_DEGIL:
                raise ValueError("Tasit icin landing_status -1 olmalidir")
            if self.moving_status == MovingStatus.TASIT_DEGIL:
                raise ValueError("Tasit icin moving_status 0 veya 1 olmalidir")
        elif self.cls in LANDING_CLASSES:
            if self.moving_status != MovingStatus.TASIT_DEGIL:
                raise ValueError("Inis alani icin moving_status -1 olmalidir")
            if self.landing_status == LandingStatus.INIS_ALANI_DEGIL:
                raise ValueError("Inis alani icin landing_status 0 veya 1 olmalidir")
        else:  # INSAN
            if self.moving_status != MovingStatus.TASIT_DEGIL or self.landing_status != LandingStatus.INIS_ALANI_DEGIL:
                raise ValueError("Insan icin moving_status ve landing_status -1 olmalidir")
        return self

    def to_protocol_dict(self, class_url_base: str) -> dict:
        """Resmi protokol alanlarina cevirir (hepsi str, DetectedObject.create_payload)."""
        return {
            "cls": f"{class_url_base}classes/{int(self.cls) + 1}/",
            "landing_status": str(int(self.landing_status)),
            "moving_status": str(int(self.moving_status)),
            "top_left_x": str(self.box.top_left_x),
            "top_left_y": str(self.box.top_left_y),
            "bottom_right_x": str(self.box.bottom_right_x),
            "bottom_right_y": str(self.box.bottom_right_y),
        }


class TranslationEstimate(BaseModel):
    """Konum kestirimi ciktisi (FR_013-015). health_status=0 iken gonderilir."""

    x: float
    y: float
    z: float
    track_lost: bool = False
    is_last_valid_fallback: bool = False  # FR_015: son gecerli tahmini kullanma durumu ayri isaretli olmali


class ReferenceItem(BaseModel):
    """GET /reference/ ile gelen referans aday nesnesi."""

    reference_url: str
    frame_start_image_url: str
    frame_end_image_url: str
    reference_image_path: Optional[str] = None

    def active_for(self, frame_image_url: str) -> bool:
        """Resmi istemcide string karsilastirmasiyla yapilan araligi kontrol eder."""
        return self.frame_start_image_url <= frame_image_url <= self.frame_end_image_url


class ReferenceMatch(BaseModel):
    """FR_016-017: bulma/reddetme karari, gerekceyle birlikte (NFR_008)."""

    reference_url: str
    found: bool
    box: Optional[BoundingBox] = None
    inlier_count: int = 0
    support_ratio: float = 0.0
    rejection_reason: Optional[str] = None  # found=False ise bos olmamalidir

    @model_validator(mode="after")
    def _check_reason(self) -> "ReferenceMatch":
        if not self.found and self.box is None and self.rejection_reason is None:
            raise ValueError("found=False icin rejection_reason bos olamaz (NFR_008)")
        if self.found and self.box is None:
            raise ValueError("found=True icin box gerekli")
        return self


class FrameRecord(BaseModel):
    """Bir karenin oturum ici tekil kimligi (FR_002-003)."""

    session_id: str
    sira_no: int = Field(ge=0)
    frame_url: str
    image_path: str
    image_width: int
    image_height: int
    health_status: Optional[HealthStatus] = None
    gt_translation: Optional[tuple[float, float, float]] = None
    is_blurry: bool = False
    is_corrupt: bool = False
    is_duplicate: bool = False


class FramePrediction(BaseModel):
    """POST /prediction/ govdesi (FR_019: cikti dogrulama)."""

    frame: str
    detected_objects: list[Detection] = Field(default_factory=list)
    detected_translations: list[TranslationEstimate] = Field(default_factory=list)
    reference_predictions: list[ReferenceMatch] = Field(default_factory=list)

    def to_protocol_payload(self, class_url_base: str) -> dict:
        return {
            "frame": self.frame,
            "detected_objects": [d.to_protocol_dict(class_url_base) for d in self.detected_objects],
            "detected_translations": [
                {"x": str(t.x), "y": str(t.y), "z": str(t.z)} for t in self.detected_translations
            ],
            "reference_predictions": [
                {
                    "reference": r.reference_url,
                    "frame": self.frame,
                    "top_left_x": str(r.box.top_left_x),
                    "top_left_y": str(r.box.top_left_y),
                    "bottom_right_x": str(r.box.bottom_right_x),
                    "bottom_right_y": str(r.box.bottom_right_y),
                }
                for r in self.reference_predictions
                if r.found and r.box is not None
            ],
        }
