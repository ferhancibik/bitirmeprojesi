"""Y1: her karenin 13 gostergeli kanit vektoru.

Gostergeler ve gruplama sunumdaki tanima uyar (3 goruntu + 6 geometri + 4 takip).
Her gosterge [0, 1] puana cevrilir, grup puani gruptaki EN KOTU puandir ve
karenin notu uc grubun en kotusudur: iyi olcumler cokmus bir olcumu gizleyemez.

Olculemeyen gosterge iki ayri durumdur:
  - uygulanamaz (tasit yok, referans yok, ilk kare): `missing` icinde isaretlenir,
    notlamaya girmez; yerine notr bir sayi yazilir.
  - basarisiz (olcum denendi, sonuc cikmadi): en kotu deger yazilir ve notu dusurur.
Hic olculebilir gostergesi olmayan grup ORTA sayilir: kanit yoklugu iyi kanit degildir.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Literal

import cv2
import numpy as np

from uav_perception.quality import jpeg_blockiness, laplacian_variance, noise_sigma
from uav_perception.schema import BoundingBox, Detection, ReferenceMatch
from uav_perception.tracking.motion_compensation import MotionCompensationResult

Grade = Literal["IYI", "ORTA", "ZAYIF"]


@dataclass(frozen=True)
class Indicator:
    """`good` puan 1, `bad` puan 0 verir; arasi dogrusal. bad > good ise kucuk deger iyidir."""

    group: str
    bad: float
    good: float

    def score(self, value: float) -> float:
        return float(np.clip((value - self.bad) / (self.good - self.bad), 0.0, 1.0))

    @property
    def neutral(self) -> float:
        return (self.bad + self.good) / 2.0


GROUPS = ("goruntu", "geometri", "takip")

# Sinirlar BASLANGIC degeridir. Egitim/dogrulama verisinde ayarlanmali ve konformal
# kalibrasyondan ONCE sabitlenmelidir: grup tanimi kalibrasyon kumesine bakilarak
# secilirse Mondrian garantisi gecersiz olur.
INDICATORS: dict[str, Indicator] = {
    "netlik": Indicator("goruntu", bad=0.0, good=0.01),
    "isik_kontrast_sapmasi": Indicator("goruntu", bad=1.0, good=0.3),
    "tespit_guveni": Indicator("goruntu", bad=0.25, good=0.6),
    "eslesme_sayisi": Indicator("geometri", bad=15.0, good=100.0),
    "eslesme_orani": Indicator("geometri", bad=0.2, good=0.6),
    "izdusum_hatasi_px": Indicator("geometri", bad=3.0, good=1.0),
    "hizalama_hatasi": Indicator("geometri", bad=0.2, good=0.05),
    "nokta_dagilimi": Indicator("geometri", bad=0.1, good=0.6),
    "hedef_destegi": Indicator("geometri", bad=0.1, good=0.5),
    "iz_yasi": Indicator("takip", bad=0.0, good=10.0),
    "kimlik_degisimi_orani": Indicator("takip", bad=0.5, good=0.0),
    "odometri_sagligi": Indicator("takip", bad=0.2, good=0.7),
    "olcek_kaymasi": Indicator("takip", bad=0.3, good=0.05),
}

# Ayri gosterge degil, netlik olcusunun duzeltmesidir: gurultu ve JPEG blok izi Laplacian
# varyansini ARTIRIR ve kareyi oldugundan net gosterir (bkz. effective_sharpness).
SHARPNESS_CORRECTIONS: dict[str, Indicator] = {
    "gurultu_sigma": Indicator("duzeltme", bad=20.0, good=4.0),
    "jpeg_blok_izi": Indicator("duzeltme", bad=1.5, good=0.3),
}
DEFAULT_LIMITS: dict[str, Indicator] = {**INDICATORS, **SHARPNESS_CORRECTIONS}


def load_limits(path: str | Path) -> dict[str, Indicator]:
    """{"netlik": {"bad": .., "good": ..}, ...} dosyasini varsayilan sinirlarin ustune yazar."""
    limits = dict(DEFAULT_LIMITS)
    for name, entry in json.loads(Path(path).read_text(encoding="utf-8")).items():
        if name not in limits:
            raise ValueError(f"bilinmeyen gosterge: {name}")
        bad, good = float(entry["bad"]), float(entry["good"])
        if (good > bad) != (limits[name].good > limits[name].bad) or good == bad:
            raise ValueError(f"{name}: bad/good yonu gostergenin tanimina ters")
        limits[name] = replace(limits[name], bad=bad, good=good)
    return limits


@dataclass(frozen=True)
class EvidenceVector:
    values: dict[str, float]
    missing: frozenset[str] = field(default_factory=frozenset)
    limits: Mapping[str, Indicator] = field(default_factory=lambda: DEFAULT_LIMITS, repr=False)

    def __post_init__(self) -> None:
        if set(self.values) != set(INDICATORS):
            raise ValueError(f"13 gosterge bekleniyor, fark: {set(self.values) ^ set(INDICATORS)}")
        if not all(np.isfinite(v) for v in self.values.values()):
            raise ValueError("gosterge degerleri sonlu olmalidir")

    def to_dimensions(self) -> tuple[float, float, float]:
        """(goruntu, geometri, takip) grup puanlari."""
        scores = []
        for group in GROUPS:
            measured = [
                self.limits[name].score(value)
                for name, value in self.values.items()
                if self.limits[name].group == group and name not in self.missing
            ]
            scores.append(min(measured) if measured else 0.5)
        return scores[0], scores[1], scores[2]

    def grade(self) -> Grade:
        worst = min(self.to_dimensions())
        if worst >= 2 / 3:
            return "IYI"
        return "ORTA" if worst >= 1 / 3 else "ZAYIF"


class TrackStabilityMonitor:
    """Medyan iz yasi ve kimlik degisimi orani.

    Etiket olmadan gercek kimlik degisimi bilinemez. Vekil olcu: ilk kez gorulen bir
    iz, bu karede kaybolan baska bir izin onceki kutusunun ustunde (IoU >= 0.5) ise
    kimlik degismis sayilir.
    """

    def __init__(self, iou_threshold: float = 0.5) -> None:
        self._iou_threshold = iou_threshold
        self._ages: dict[int, int] = {}
        self._previous: dict[int, BoundingBox] = {}

    def update(self, vehicles: list[Detection]) -> tuple[float, float] | None:
        current = {d.track_id: d.box for d in vehicles if d.track_id is not None}
        vanished = [box for tid, box in self._previous.items() if tid not in current]
        switches = sum(
            1
            for tid, box in current.items()
            if tid not in self._ages and any(box.iou(old) >= self._iou_threshold for old in vanished)
        )
        for tid in current:
            self._ages[tid] = self._ages.get(tid, 0) + 1
        self._previous = current
        if not current:
            return None
        return float(np.median([self._ages[tid] for tid in current])), switches / len(current)


def effective_sharpness(
    gray: np.ndarray, limits: Mapping[str, Indicator] = DEFAULT_LIMITS, raw: float | None = None
) -> float:
    """Laplacian varyansi x gurultu ve JPEG duzeltmesinin kotusu (0-1)."""
    if raw is None:
        raw = laplacian_variance(gray)
    correction = min(
        limits["gurultu_sigma"].score(noise_sigma(gray)),
        limits["jpeg_blok_izi"].score(jpeg_blockiness(gray)),
    )
    # Ust sinir: cok dokulu karede buyuk ham deger, duzeltmeyi etkisiz birakmasin.
    return min(raw, limits["netlik"].good) * correction


def light_contrast_deviation(gray: np.ndarray) -> float:
    """0 = orta parlaklik ve yeterli kontrast, 1 = tamamen karanlik/patlamis ya da duz."""
    normalized_mean = float(gray.mean()) / 255.0
    contrast = float(gray.std()) / 255.0
    return max(abs(normalized_mean - 0.5) * 2.0, 1.0 - min(contrast / 0.15, 1.0))


def alignment_error(prev_gray: np.ndarray, gray: np.ndarray, homography: np.ndarray, width: int = 320) -> float:
    """Onceki kare homografiyle tasindiginda ortusen bolgede ortalama parlaklik farki (0-1)."""
    height, full_width = gray.shape[:2]
    scale = min(1.0, width / full_width)
    size = (max(1, round(full_width * scale)), max(1, round(height * scale)))
    to_small = np.diag([size[0] / full_width, size[1] / height, 1.0])
    small_h = to_small @ homography @ np.linalg.inv(to_small)
    prev_small = cv2.resize(prev_gray, size, interpolation=cv2.INTER_AREA)
    curr_small = cv2.resize(gray, size, interpolation=cv2.INTER_AREA)
    warped = cv2.warpPerspective(prev_small, small_h, size)
    overlap = cv2.warpPerspective(np.full_like(prev_small, 255), small_h, size) == 255
    if not overlap.any():
        return 1.0
    return float(cv2.absdiff(warped, curr_small)[overlap].mean()) / 255.0


@dataclass
class FrameContext:
    """Bir karenin modullerden gelen ara ciktilari."""

    gray: np.ndarray
    detections: list[Detection]
    prev_gray: np.ndarray | None = None
    motion: MotionCompensationResult | None = None  # prev_gray varken None: olcum basarisiz
    reference_matches: list[ReferenceMatch] = field(default_factory=list)
    track_stability: tuple[float, float] | None = None
    odometry_inlier_ratio: float | None = None
    scale_drift: float | None = None
    sharpness: float | None = None  # ham Laplacian varyansi; kalite adiminda hesaplandiysa


def collect(ctx: FrameContext, limits: Mapping[str, Indicator] = DEFAULT_LIMITS) -> EvidenceVector:
    measured: dict[str, float | None] = dict.fromkeys(INDICATORS)
    measured["netlik"] = effective_sharpness(ctx.gray, limits, ctx.sharpness)
    measured["isik_kontrast_sapmasi"] = light_contrast_deviation(ctx.gray)
    if ctx.detections:
        measured["tespit_guveni"] = float(np.mean([d.confidence for d in ctx.detections]))

    if ctx.prev_gray is not None:
        motion = ctx.motion
        measured["eslesme_sayisi"] = float(motion.match_count) if motion is not None else 0.0
        measured["eslesme_orani"] = 0.0
        measured["nokta_dagilimi"] = 0.0
        measured["izdusum_hatasi_px"] = limits["izdusum_hatasi_px"].bad
        measured["hizalama_hatasi"] = 1.0
        if motion is not None and motion.homography is not None:
            measured["eslesme_orani"] = motion.support_ratio
            measured["nokta_dagilimi"] = motion.spatial_coverage
            if motion.mean_reprojection_error is not None:
                measured["izdusum_hatasi_px"] = motion.mean_reprojection_error
            measured["hizalama_hatasi"] = alignment_error(ctx.prev_gray, ctx.gray, motion.homography)

    # Bulunamayan referans, kare kalitesinin kaniti degildir (hedef sahnede olmayabilir).
    supports = [m.support_ratio for m in ctx.reference_matches if m.found]
    if supports:
        measured["hedef_destegi"] = min(supports)

    if ctx.track_stability is not None:
        measured["iz_yasi"], measured["kimlik_degisimi_orani"] = ctx.track_stability
    measured["odometri_sagligi"] = ctx.odometry_inlier_ratio
    measured["olcek_kaymasi"] = ctx.scale_drift

    return EvidenceVector(
        values={k: limits[k].neutral if v is None else float(v) for k, v in measured.items()},
        missing=frozenset(k for k, v in measured.items() if v is None),
        limits=limits,
    )
