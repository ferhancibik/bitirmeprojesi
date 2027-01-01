"""FR_001-003: yerel bir oturumu (data/local_sessions/<isim>) butun
pipeline'dan gecirir ve sonuclari logs/ altina JSONL olarak yazar.

Henuz egitilmis bir tespit modeli yoksa --detector none ile bos tespit
donen bir sahte detektorle calistirilabilir; boylece kamera telafisi,
inis uygunlugu, odometri ve referans eslestirme hemen test edilebilir
(NFR_002: moduller bagimsiz denenebilir).

Kullanim:
    python scripts/run_local_session.py --session demo --detector none
    python scripts/run_local_session.py --session demo --detector real
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.io.local_reader import LocalFrameSource  # noqa: E402
from uav_perception.landing.suitability import (  # noqa: E402
    LandingAreaSuitabilityEvaluator,
    LandingSuitabilityConfig,
)
from uav_perception.odometry.visual_odometry import (  # noqa: E402
    BaselineVisualOdometry,
    CameraIntrinsics,
    VisualOdometryConfig,
)
from uav_perception.pipeline.persistence import SessionStore  # noqa: E402
from uav_perception.pipeline.session_runner import SessionRunner, SessionRunnerConfig  # noqa: E402
from uav_perception.provenance import collect_provenance, seed_everything  # noqa: E402
from uav_perception.reference_matching.sift_matcher import (  # noqa: E402
    ReferenceMatcherConfig,
    SiftReferenceMatcher,
)
from uav_perception.reliability.evidence import load_limits  # noqa: E402
from uav_perception.schema import Detection, ReferenceItem  # noqa: E402
from uav_perception.tracking.motion_compensation import (  # noqa: E402
    CameraMotionEstimator,
    MotionCompensationConfig,
)
from uav_perception.tracking.motion_status import MotionStatusClassifier, MotionStatusConfig  # noqa: E402


class NullDetector:
    """--detector none: hicbir sey tespit etmez (pipeline iskeletini test icin)."""

    def detect(self, image_bgr: np.ndarray) -> list[Detection]:
        return []


def _sinif_esikleri(det_cfg: dict) -> dict | None:
    """Yapilandirmadaki sinif adlarini ObjectClass'a cevirir.

    Bilinmeyen bir sinif adi SESSIZCE atlanmaz: yazim hatasi yuzunden
    koruma devre disi kalir ve biz onun acik oldugunu sanirdik.
    """
    from uav_perception.schema import ObjectClass

    ham = det_cfg.get("class_conf_thresholds")
    if not ham:
        return None
    esik = {}
    for ad, deger in ham.items():
        try:
            esik[ObjectClass[str(ad).upper()]] = float(deger)
        except KeyError:
            gecerli = ", ".join(e.name for e in ObjectClass)
            raise ValueError(
                f"class_conf_thresholds icinde bilinmeyen sinif: {ad!r}. "
                f"Gecerli adlar: {gecerli}"
            ) from None
    return esik


def build_detector(kind: str, cfg: dict):
    if kind == "none":
        return NullDetector()
    from uav_perception.detection.detector import DetectorConfig, ObjectDetector

    det_cfg = cfg["detection"]
    return ObjectDetector(
        DetectorConfig(
            model_path=str(ROOT / det_cfg["model_path"]),
            conf_threshold=det_cfg["conf_threshold"],
            device=det_cfg["device"],
            imgsz=det_cfg["imgsz"],
            max_det=det_cfg["max_det"],
            tile_grid=tuple(det_cfg["tile_grid"]) if det_cfg["tile_inference"] else None,
            iou_merge_threshold=det_cfg["iou_merge_threshold"],
            class_conf_thresholds=_sinif_esikleri(det_cfg),
        )
    )


def build_tracker(kind: str, cfg: dict):
    if kind == "none":
        class NullTracker:
            def update(self, sira_no, vehicle_detections):
                return []

        return NullTracker()
    from uav_perception.tracking.tracker import TrackerConfig, VehicleTracker

    t_cfg = cfg["tracking"]
    return VehicleTracker(TrackerConfig(**t_cfg))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--session", default="demo")
    parser.add_argument("--detector", choices=["none", "real"], default="none")
    parser.add_argument("--config", default=str(ROOT / "config" / "default.yaml"))
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)

    seed_everything(cfg["session"]["seed"])

    images_dir = ROOT / "data" / "local_sessions" / args.session
    if not images_dir.exists():
        print(f"Oturum klasoru yok: {images_dir}. Once scripts/make_demo_session.py calistirin.")
        return 1

    source = LocalFrameSource(images_dir)

    intrinsics_cfg = yaml.safe_load(open(ROOT / "config" / "camera_intrinsics.yaml", encoding="utf-8"))
    intrinsics = CameraIntrinsics(
        fx=intrinsics_cfg["fx"], fy=intrinsics_cfg["fy"], cx=intrinsics_cfg["cx"], cy=intrinsics_cfg["cy"]
    )

    limits_path = ROOT / cfg["evidence"]["limits_path"]
    runner = SessionRunner(
        detector=build_detector(args.detector, cfg),
        tracker=build_tracker(args.detector, cfg),
        motion_estimator=CameraMotionEstimator(MotionCompensationConfig(**cfg["motion_compensation"])),
        motion_classifier=MotionStatusClassifier(MotionStatusConfig(**cfg["motion_status"])),
        landing_evaluator=LandingAreaSuitabilityEvaluator(
            LandingSuitabilityConfig(
                require_full_visibility=cfg["landing"]["require_full_visibility"],
                unknown_obstacle_score_threshold=cfg["landing"]["unknown_obstacle_score_threshold"],
                temporal_confirmation_frames=cfg["landing"]["temporal_memory_frames"],
            )
        ),
        odometry=BaselineVisualOdometry(intrinsics, VisualOdometryConfig()),
        reference_matcher=SiftReferenceMatcher(ReferenceMatcherConfig(**cfg["reference_matching_kwargs"]))
        if "reference_matching_kwargs" in cfg
        else SiftReferenceMatcher(
            ReferenceMatcherConfig(
                min_inliers=cfg["reference_matching"]["min_inliers"],
                ransac_reproj_threshold=cfg["reference_matching"]["ransac_reproj_threshold"],
                homography_min_support=cfg["reference_matching"]["homography_min_support"],
            )
        ),
        config=SessionRunnerConfig(
            class_url_base="local://",
            blur_threshold=cfg["quality"]["blur_threshold"],
            duplicate_mad_threshold=cfg["quality"]["duplicate_mad_threshold"],
        ),
        evidence_limits=load_limits(limits_path) if limits_path.exists() else None,
    )

    output_path = ROOT / "logs" / f"session_{args.session}.jsonl"
    db_path = ROOT / cfg["session"]["db_path"]
    files = [ROOT / "config" / "camera_intrinsics.yaml", limits_path]
    provenance = collect_provenance(
        ROOT,
        cfg,
        cfg["session"]["seed"],
        model_path=cfg["detection"]["model_path"] if args.detector == "real" else None,
        files=tuple(f.relative_to(ROOT).as_posix() for f in files if f.exists()),
    )
    # FR_016-018: yapilandirmada referans tanimliysa isleme hattina ver. Yoksa
    # referans esleme asamasi hic calismaz (oturum yine hatasiz gorunur), bu
    # yuzden kac referansin yuklendigi ekrana basiliyor.
    # Referanslar oturumun KENDI klasorunden okunur (references/kunye.json),
    # yapilandirmadan degil: her oturumun referansi farklidir ve yapilandirmaya
    # sabit yol yazmak, baska bir oturum kosuldugunda sessizce yanlis referansi
    # yukler. Kunye yoksa referans esleme asamasi calismaz.
    kunye_yolu = images_dir / "references" / "kunye.json"
    ham_referanslar = []
    if kunye_yolu.exists():
        ham_referanslar = json.loads(kunye_yolu.read_text(encoding="utf-8")).get("referanslar", [])
    referanslar = [
        ReferenceItem(**{k: v for k, v in r.items() if k != "beklenen"}) for r in ham_referanslar
    ]
    for r in referanslar:
        r.reference_image_path = str(ROOT / r.reference_image_path) if r.reference_image_path else None
    if referanslar:
        runner.set_references(referanslar)
    print(f"Aktif referans: {len(referanslar)}")

    store = SessionStore(db_path, args.session, runner, provenance=provenance)
    count = runner.run_over_frames(
        frames=source.iter_frames(args.session),
        load_image=source.load_image,
        output_jsonl=output_path,
        on_processed=store.save,
    )

    print(f"{count} kare islendi -> {output_path}")
    print(f"Sure ve kanit kayitlari -> {db_path}")
    print(f"Hata sayisi: {len(runner.guard.errors)}")
    if runner.guard.errors:
        for err in runner.guard.errors[:10]:
            print(f"  kare {err['sira_no']}: {err['kind']} -> {err['detail']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
