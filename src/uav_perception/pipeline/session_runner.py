"""FR_001-003, FR_019: butunlestirme hatti.

Butun moduller (NFR_002 geregi birbirinden bagimsiz da test edilebilir)
burada TEK kare akisinda birlestirilir. SessionRunner, somut siniflar
yerine protokolca uyumlu nesneler (dependency injection) kabul eder; boylece
torch/ultralytics kurulu olmadan da (sahte/stub bilesenlerle) test edilebilir.

Akis (bir kare icin):
  1) FR_004 goruntu kontrolu (bulanik/bozuk/tekrar)
  2) FR_005-006 nesne tespiti + parcali birlestirme
  3) FR_007-009 tasit takibi + kamera telafisi + hareket durumu
  4) FR_010-012 inis alani uygunlugu (UAP/UAI)
  5) FR_013-015 gorsel konum kestirimi
  6) FR_016-018 referans eslestirme (aktif referanslar icin)
  7) Y1 kanit vektoru + (esik verilmisse) Y2 cekinme
  8) FR_019 cikti dogrulama -> FramePrediction
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import cv2
import numpy as np

from uav_perception.evaluation.experiment_log import ExperimentRecord
from uav_perception.landing.suitability import LandingAreaSuitabilityEvaluator
from uav_perception.pipeline.output_schema import validate_payload
from uav_perception.quality import SafeFrameGuard, is_blurry, is_duplicate
from uav_perception.reference_matching.sift_matcher import SiftReferenceMatcher
from uav_perception.reliability.conformal import Threshold, decide
from uav_perception.reliability.evidence import (
    DEFAULT_LIMITS,
    EvidenceVector,
    FrameContext,
    Indicator,
    TrackStabilityMonitor,
    collect,
)
from uav_perception.schema import (
    LANDING_CLASSES,
    MOVING_CLASSES,
    BoundingBox,
    Detection,
    FramePrediction,
    FrameRecord,
    HealthStatus,
    LandingStatus,
    ObjectClass,
    ReferenceItem,
    ReferenceMatch,
    TranslationEstimate,
)
from uav_perception.timing import TOTAL, TimingSink, stage
from uav_perception.tracking.motion_compensation import CameraMotionEstimator
from uav_perception.tracking.motion_status import MotionStatusClassifier
from uav_perception.tracking.tracker import VehicleTracker


class DetectorProtocol(Protocol):
    def detect(self, image_bgr: np.ndarray) -> list[Detection]: ...


class OdometryProtocol(Protocol):
    def process_frame(self, gray_image: np.ndarray, health_status, gt_translation) -> TranslationEstimate: ...


@dataclass
class SessionRunnerConfig:
    class_url_base: str = "local://"
    blur_threshold: float = 0.01  # quality.is_blurry: normalize edilmis (/255) Laplacian varyans olcegi
    duplicate_mad_threshold: float = 0.5
    landing_match_iou: float = 0.3


class SessionRunner:
    def __init__(
        self,
        detector: DetectorProtocol,
        tracker: VehicleTracker,
        motion_estimator: CameraMotionEstimator,
        motion_classifier: MotionStatusClassifier,
        landing_evaluator: LandingAreaSuitabilityEvaluator,
        odometry: OdometryProtocol,
        reference_matcher: SiftReferenceMatcher,
        config: SessionRunnerConfig,
        experiment: ExperimentRecord | None = None,
        unknown_obstacle_scorer: Callable[[np.ndarray], float] | None = None,
        landing_threshold: Threshold | None = None,
        evidence_limits: dict[str, Indicator] | None = None,
    ):
        self.detector = detector
        self.tracker = tracker
        self.motion_estimator = motion_estimator
        self.motion_classifier = motion_classifier
        self.landing_evaluator = landing_evaluator
        self.odometry = odometry
        self.reference_matcher = reference_matcher
        self.cfg = config
        self.experiment = experiment
        self.unknown_obstacle_scorer = unknown_obstacle_scorer

        self.guard = SafeFrameGuard()
        self._prev_gray: np.ndarray | None = None
        self._active_references: list[ReferenceItem] = []
        self._track_last_center: dict[int, tuple[float, float]] = {}
        self._landing_tracks: dict[int, tuple[ObjectClass, BoundingBox]] = {}
        self._next_landing_id = 0
        self._track_monitor = TrackStabilityMonitor()

        # Y2 esigi (IYI/ORTA/ZAYIF gruplu); None ise cekinme uygulanmaz.
        self.landing_threshold = landing_threshold
        self.evidence_limits = evidence_limits or DEFAULT_LIMITS
        self.last_evidence: EvidenceVector | None = None
        self.last_abstentions = 0
        self.last_timings_ms: dict[str, float] = {}

    def set_references(self, references: list[ReferenceItem]) -> None:
        """Aktif referanslari ayarlar ve ozelliklerini onceden cikarir.

        Ozellik cikarma (prepare_reference) bilerek BURADA yapiliyor, cagiranin
        sorumluluguna birakilmiyor: unutuldugunda esleyici her kare icin sessizce
        "referans_hazirlanmadi" donuyor ve oturum, referans esleme hic calismamis
        olmasina ragmen hatasiz gorunuyor. reference_image_path verilmemis bir
        referans icin ozellik cikarilamaz; o durumda eski davranis surer.
        """
        self._active_references = list(references)
        for ref in references:
            if not ref.reference_image_path:
                continue
            gri = cv2.imread(str(ref.reference_image_path), cv2.IMREAD_GRAYSCALE)
            if gri is None:
                raise FileNotFoundError(f"referans goruntusu okunamadi: {ref.reference_image_path}")
            self.reference_matcher.prepare_reference(ref.reference_url, gri)

    @property
    def active_references(self) -> list[ReferenceItem]:
        """Kayit katmaninin (SessionStore) referanslari veritabanina yazabilmesi icin."""
        return list(self._active_references)

    # ------------------------------------------------------------ per-frame
    def process_frame(self, frame: FrameRecord, image_bgr: np.ndarray) -> FramePrediction:
        sink = TimingSink()
        errors_before = len(self.guard.errors)
        with stage(TOTAL, sink):
            prediction = self._process_frame(frame, image_bgr, sink)
        self.last_timings_ms = sink.durations_ms
        if self.experiment is not None:
            self.experiment.frame_count += 1
            self.experiment.error_count += len(self.guard.errors) - errors_before
        return prediction

    def _process_frame(self, frame: FrameRecord, image_bgr: np.ndarray, sink: TimingSink) -> FramePrediction:
        with stage("kalite", sink):
            gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)

            blurry, sharpness = self.guard.run_guarded(
                frame.sira_no, "blur_check", is_blurry, image_bgr, self.cfg.blur_threshold, default=(False, 0.0)
            )
            duplicate = self.guard.run_guarded(
                frame.sira_no,
                "duplicate_check",
                is_duplicate,
                gray,
                self._prev_gray,
                self.cfg.duplicate_mad_threshold,
                default=False,
            )
            frame.is_blurry = bool(blurry)
            frame.is_duplicate = bool(duplicate)

        with stage("tespit", sink):
            detections = self.guard.run_guarded(
                frame.sira_no, "detection", self.detector.detect, image_bgr, default=[]
            ) or []

        vehicle_dets = [d for d in detections if d.cls in MOVING_CLASSES]
        landing_dets = [d for d in detections if d.cls in LANDING_CLASSES]
        other_boxes_classes = [(d.box, d.cls) for d in detections]

        with stage("takip", sink):
            tracked_vehicles = self.guard.run_guarded(
                frame.sira_no, "tracking", self.tracker.update, frame.sira_no, vehicle_dets, default=[]
            ) or []

        with stage("kamera_telafisi", sink):
            motion_result = None
            if self._prev_gray is not None:
                motion_result = self.guard.run_guarded(
                    frame.sira_no,
                    "motion_compensation",
                    self.motion_estimator.estimate,
                    self._prev_gray,
                    gray,
                    [d.box for d in detections],
                    default=None,
                )

        final_detections: list[Detection] = []
        # FR_005: takipcinin iz acmadigi (yeni ya da dusuk guvenli) tasitlar da ciktida kalir;
        # hareketleri bilinmedigi icin SABIT yer tutucusuyla ve track_id'siz gonderilir.
        tracked_objects = {id(d) for d in tracked_vehicles}
        final_detections += [d for d in vehicle_dets if id(d) not in tracked_objects]

        with stage("hareket", sink):
            for det in tracked_vehicles:
                center = det.box.center()
                prev_center = self._track_last_center.get(det.track_id) if det.track_id is not None else None
                if motion_result is not None and det.track_id is not None:
                    decision = self.motion_classifier.update(det.track_id, prev_center, center, motion_result)
                    det.moving_status = decision.status
                if det.track_id is not None:
                    self._track_last_center[det.track_id] = center
                final_detections.append(det)

        with stage("inis", sink):
            landing_ids = self._associate_landing_areas(landing_dets, motion_result)
            for det, track_id in zip(landing_dets, landing_ids):
                unknown_score = self.unknown_obstacle_scorer(image_bgr) if self.unknown_obstacle_scorer else None
                obstacles_excluding_self = [
                    (box, cls) for box, cls in other_boxes_classes if cls not in LANDING_CLASSES
                ]
                decision = self.landing_evaluator.evaluate(
                    track_id, det.box, frame.image_width, frame.image_height, obstacles_excluding_self, unknown_score
                )
                det.landing_status = decision.status
                final_detections.append(det)

        for det in detections:
            if det.cls == ObjectClass.INSAN:
                final_detections.append(det)

        with stage("odometri", sink):
            translation = self.guard.run_guarded(
                frame.sira_no,
                "odometry",
                self.odometry.process_frame,
                gray,
                frame.health_status,
                frame.gt_translation,
                default=TranslationEstimate(x=0.0, y=0.0, z=0.0, track_lost=True),
            )

        reference_matches: list[ReferenceMatch] = []
        with stage("referans", sink):
            for ref in self._active_references:
                if ref.active_for(frame.frame_url):
                    match = self.guard.run_guarded(
                        frame.sira_no,
                        "reference_matching",
                        self.reference_matcher.match,
                        ref.reference_url,
                        gray,
                        default=ReferenceMatch(reference_url=ref.reference_url, found=False, rejection_reason="hata"),
                    )
                    reference_matches.append(match)

        with stage("kanit", sink):
            self.last_evidence = self.guard.run_guarded(
                frame.sira_no,
                "evidence",
                self._collect_evidence,
                gray,
                detections,
                tracked_vehicles,
                motion_result,
                reference_matches,
                sharpness,
                default=None,
            )
            self.last_abstentions = self._abstain_from_weak_landings(landing_dets)

        self._prev_gray = gray

        # Resmi istemci kurali: health_status==0 -> kendi kestirimimizi gonder;
        # health_status==1 -> sunucunun verdigi GT'yi aynen geri gonder;
        # health_status bilinmiyorsa (yerel oturumlarda oldugu gibi) hep
        # kendi kestirimimizi gonderiyoruz (FR_013-015 degerlendirmesi icin).
        if frame.health_status == HealthStatus.SAGLIKLI and frame.gt_translation is not None:
            gx, gy, gz = frame.gt_translation
            translations_out = [TranslationEstimate(x=gx, y=gy, z=gz)]
        else:
            translations_out = [translation]

        with stage("cikti", sink):
            prediction = FramePrediction(
                frame=frame.frame_url,
                detected_objects=final_detections,
                detected_translations=translations_out,
                reference_predictions=reference_matches,
            )
            payload = prediction.to_protocol_payload(self.cfg.class_url_base)
            validate_payload(payload)  # FR_019: gecersizse OutputSchemaError yukseltilir

        return prediction

    # ------------------------------------------------------------ yardimcilar
    def _associate_landing_areas(self, areas: list[Detection], motion_result) -> list[int]:
        """FR_012: inis alanini onceki karedeki ayni alanla (kamera telafili IoU) eslestirir.

        Bir karede gorunmeyen alanin gecmisi silinir; "N ardisik kare" kurali bozulmaz.
        """
        homography = motion_result.homography if motion_result is not None and motion_result.reliable else None
        candidates = []
        for track_id, (cls, box) in self._landing_tracks.items():
            dx = dy = 0.0
            if homography is not None:
                cx, cy = box.center()
                ex, ey = CameraMotionEstimator.compensate_point((cx, cy), homography)
                dx, dy = ex - cx, ey - cy
            expected = BoundingBox(
                top_left_x=box.top_left_x + dx,
                top_left_y=box.top_left_y + dy,
                bottom_right_x=box.bottom_right_x + dx,
                bottom_right_y=box.bottom_right_y + dy,
            )
            candidates += [(expected.iou(d.box), i, track_id) for i, d in enumerate(areas) if d.cls == cls]

        assigned: dict[int, int] = {}
        for iou, i, track_id in sorted(candidates, reverse=True):
            if iou >= self.cfg.landing_match_iou and i not in assigned and track_id not in assigned.values():
                assigned[i] = track_id
        for track_id in set(self._landing_tracks) - set(assigned.values()):
            self.landing_evaluator.reset_track(track_id)
        for i in range(len(areas)):
            if i not in assigned:
                assigned[i] = self._next_landing_id
                self._next_landing_id += 1
        self._landing_tracks = {assigned[i]: (d.cls, d.box) for i, d in enumerate(areas)}
        return [assigned[i] for i in range(len(areas))]

    def _collect_evidence(
        self, gray, detections, vehicles, motion_result, reference_matches, sharpness
    ) -> EvidenceVector:
        return collect(
            FrameContext(
                gray=gray,
                detections=detections,
                prev_gray=self._prev_gray,
                motion=motion_result,
                reference_matches=reference_matches,
                track_stability=self._track_monitor.update(vehicles),
                odometry_inlier_ratio=getattr(self.odometry, "last_inlier_ratio", None),
                scale_drift=getattr(self.odometry, "scale_drift", None),
                sharpness=sharpness,
            ),
            self.evidence_limits,
        )

    def _abstain_from_weak_landings(self, landing_dets: list[Detection]) -> int:
        """Y2: kaniti yetersiz "inilebilir" kararini geri ceker.

        Resmi protokolde "karar yok" degeri bulunmadigi icin guvenli deger (INILEMEZ)
        gonderilir; cekinme sayisi last_abstentions'ta ayri tutulur.
        """
        if self.landing_threshold is None:
            return 0
        grade = self.last_evidence.grade() if self.last_evidence is not None else None
        abstained = 0
        for det in landing_dets:
            if det.landing_status != LandingStatus.INILEBILIR:
                continue
            if grade is None or decide(det.confidence, self.landing_threshold, grade) == "cekin":
                det.landing_status = LandingStatus.INILEMEZ
                abstained += 1
        return abstained

    def run_over_frames(
        self,
        frames: Iterable[FrameRecord],
        load_image: Callable[[FrameRecord], np.ndarray],
        output_jsonl: str | Path,
        on_submitted: Callable[[FrameRecord], None] | None = None,
        on_processed: Callable[[FrameRecord, FramePrediction], None] | None = None,
    ) -> int:
        """FR_002-003: verilen kare kaynagini (yerel okuyucu, yerel sunucu
        benzetimi veya TEKNOFEST istemcisi - hepsi FrameRecord uretir)
        sirali olarak isler; her kare icin TEK paketi JSONL'e yazar.

        on_submitted, gercek sunucuda "basarili POST sonrasi sonraki kareye
        gec" davranisinin karsiligidir (LocalServerSimulator.acknowledge_submission
        veya TeknofestClient.submit_prediction basarili oldugunda cagrilmalidir).
        on_processed, kayit gibi yan isler icindir (bkz. pipeline/persistence.py).
        """
        out_path = Path(output_jsonl)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        count = 0
        with out_path.open("w", encoding="utf-8") as fh:
            for frame in frames:
                image = load_image(frame)
                prediction = self.process_frame(frame, image)
                payload = prediction.to_protocol_payload(self.cfg.class_url_base)
                fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
                if on_processed is not None:
                    on_processed(frame, prediction)
                if on_submitted is not None:
                    on_submitted(frame)
                count += 1
        return count
