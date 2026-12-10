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
  7) FR_019 cikti dogrulama -> FramePrediction
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Optional, Protocol

import cv2
import numpy as np

from uav_perception.evaluation.experiment_log import ExperimentRecord
from uav_perception.landing.suitability import LandingAreaSuitabilityEvaluator
from uav_perception.pipeline.output_schema import validate_payload
from uav_perception.quality import SafeFrameGuard, is_blurry, is_duplicate
from uav_perception.reference_matching.sift_matcher import SiftReferenceMatcher
from uav_perception.schema import (
    Detection,
    FramePrediction,
    FrameRecord,
    HealthStatus,
    MOVING_CLASSES,
    LANDING_CLASSES,
    ObjectClass,
    ReferenceItem,
    ReferenceMatch,
    TranslationEstimate,
)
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
        experiment: Optional[ExperimentRecord] = None,
        unknown_obstacle_scorer: Optional[Callable[[np.ndarray], float]] = None,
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

    def set_references(self, references: list[ReferenceItem]) -> None:
        self._active_references = references

    # ------------------------------------------------------------ per-frame
    def process_frame(self, frame: FrameRecord, image_bgr: np.ndarray) -> FramePrediction:
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)

        blurry, _score = self.guard.run_guarded(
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

        detections = self.guard.run_guarded(
            frame.sira_no, "detection", self.detector.detect, image_bgr, default=[]
        ) or []

        vehicle_dets = [d for d in detections if d.cls in MOVING_CLASSES]
        landing_dets = [d for d in detections if d.cls in LANDING_CLASSES]
        other_boxes_classes = [(d.box, d.cls) for d in detections]

        tracked_vehicles = self.guard.run_guarded(
            frame.sira_no, "tracking", self.tracker.update, frame.sira_no, vehicle_dets, default=[]
        ) or []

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
        for det in tracked_vehicles:
            center = det.box.center()
            prev_center = self._track_last_center.get(det.track_id) if det.track_id is not None else None
            if motion_result is not None and det.track_id is not None:
                decision = self.motion_classifier.update(det.track_id, prev_center, center, motion_result)
                det.moving_status = decision.status
            if det.track_id is not None:
                self._track_last_center[det.track_id] = center
            final_detections.append(det)

        for det in landing_dets:
            track_id = det.track_id if det.track_id is not None else hash(det.box.as_xyxy()) % (2**31)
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

        prediction = FramePrediction(
            frame=frame.frame_url,
            detected_objects=final_detections,
            detected_translations=translations_out,
            reference_predictions=reference_matches,
        )

        payload = prediction.to_protocol_payload(self.cfg.class_url_base)
        validate_payload(payload)  # FR_019: gecersizse OutputSchemaError yukseltilir

        if self.experiment is not None:
            self.experiment.frame_count += 1
            self.experiment.error_count += len(self.guard.errors)

        return prediction

    def run_over_frames(
        self,
        frames: Iterable[FrameRecord],
        load_image: Callable[[FrameRecord], np.ndarray],
        output_jsonl: str | Path,
        on_submitted: Optional[Callable[[FrameRecord], None]] = None,
    ) -> int:
        """FR_002-003: verilen kare kaynagini (yerel okuyucu, yerel sunucu
        benzetimi veya TEKNOFEST istemcisi - hepsi FrameRecord uretir)
        sirali olarak isler; her kare icin TEK paketi JSONL'e yazar.

        on_submitted, gercek sunucuda "basarili POST sonrasi sonraki kareye
        gec" davranisinin karsiligidir (LocalServerSimulator.acknowledge_submission
        veya TeknofestClient.submit_prediction basarili oldugunda cagrilmalidir).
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
                if on_submitted is not None:
                    on_submitted(frame)
                count += 1
        return count
