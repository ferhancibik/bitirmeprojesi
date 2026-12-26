"""FR_005-006: nesne tespiti (Insan, Tasit, UAP, UAI) + parcali goruntu birlestirme.

NFR_001 (cevrimdisi calisma): model agirligi onceden diskte bulunmalidir;
bu sinif calisma zamaninda hicbir agirlik indirmez. Henuz egitilmemis bir
model_path verilirse acik bir hata firlatir (bkz. scripts/train_detector.py).

Ultralytics'in sinif sirasi, egitim veri kumesinin data.yaml'indaki sirayla
belirlenir; bu nedenle model->ObjectClass eslemesi yapilandirmadan
(class_name_map) okunur, sabit [0,1,2,3] varsayilmaz.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from uav_perception.detection.tiling import cut_by_tile, tile_windows
from uav_perception.schema import (
    LANDING_CLASSES,
    BoundingBox,
    Detection,
    LandingStatus,
    MovingStatus,
    ObjectClass,
)

DEFAULT_CLASS_NAME_MAP = {
    "tasit": ObjectClass.TASIT,
    "insan": ObjectClass.INSAN,
    "uap": ObjectClass.UAP,
    "uai": ObjectClass.UAI,
    # YOLO egitim veri kumelerinde sik kullanilan Ingilizce karsiliklari da kabul edilir
    "vehicle": ObjectClass.TASIT,
    "car": ObjectClass.TASIT,
    "person": ObjectClass.INSAN,
    "human": ObjectClass.INSAN,
}


@dataclass
class DetectorConfig:
    model_path: str
    conf_threshold: float = 0.25
    device: str = "cpu"
    # Verilmezse ultralytics modelin EGITIM boyutunu kullanir (ince ayarli model: 512).
    imgsz: int = 640
    max_det: int = 300  # goruntu (parcalida: parca) basina en cok kutu
    # (sutun, satir): verilirse parcalar tam goruntuye EK olarak islenir (FR_006)
    tile_grid: tuple[int, int] | None = None
    iou_merge_threshold: float = 0.50
    class_name_map: dict[str, ObjectClass] | None = None


class ObjectDetector:
    """Ultralytics YOLO (YOLOv10/v8 ailesi) etrafinda ince bir sarmalayici."""

    def __init__(self, config: DetectorConfig):
        self.cfg = config
        model_file = Path(config.model_path)
        if not model_file.exists():
            raise FileNotFoundError(
                f"Model agirligi bulunamadi: {model_file}. "
                "NFR_001 geregi calisma zamaninda indirme yapilmaz; once "
                "scripts/train_detector.py ile 4 sinifli modeli egitip kaydedin "
                "(veya gecici duz-COCO agirligini bu yola kopyalayin)."
            )
        from ultralytics import YOLO  # gecikmeli import: torch kurulu degilse modul import edilebilsin

        self._model = YOLO(str(model_file))
        self._name_map = config.class_name_map or DEFAULT_CLASS_NAME_MAP

    def _resolve_class(self, yolo_class_name: str) -> ObjectClass | None:
        return self._name_map.get(yolo_class_name.strip().lower())

    def detect(self, image_bgr: np.ndarray) -> list[Detection]:
        """FR_005: ozgun goruntu koordinatlarinda kutu; sinirlar icinde kirpilir."""
        height, width = image_bgr.shape[:2]
        detections = self._detect_window(image_bgr, (0, 0, width, height))
        if self.cfg.tile_grid is None:
            return detections
        for window in tile_windows(width, height, *self.cfg.tile_grid):
            detections += self._detect_window(image_bgr, window)
        return merge_tiled_boxes(detections, self.cfg.iou_merge_threshold)

    def _detect_window(self, image_bgr: np.ndarray, window: tuple[int, int, int, int]) -> list[Detection]:
        height, width = image_bgr.shape[:2]
        left, top, right, bottom = window
        results = self._model.predict(
            image_bgr[top:bottom, left:right],
            conf=self.cfg.conf_threshold,
            imgsz=self.cfg.imgsz,
            max_det=self.cfg.max_det,
            device=self.cfg.device,
            verbose=False,
        )
        detections: list[Detection] = []
        for result in results:
            names = result.names
            for box in result.boxes:
                cls_name = names[int(box.cls[0])]
                mapped = self._resolve_class(cls_name)
                if mapped is None:
                    continue  # bu projenin 4 sinifi disindaki ciktilar atlanir
                x1, y1, x2, y2 = (float(v) for v in box.xyxy[0].tolist())
                x1, y1, x2, y2 = x1 + left, y1 + top, x2 + left, y2 + top
                if cut_by_tile(np.array([[x1, y1, x2, y2]]), window, width, height)[0]:
                    continue
                bbox = BoundingBox(
                    top_left_x=x1, top_left_y=y1, bottom_right_x=x2, bottom_right_y=y2
                ).clipped(width, height)
                # Ham tespit aninda hareket/inis kararlari henuz bilinmez (bunlar
                # pipeline'da takip/kamera-telafisi ve inis-uygunlugu adimlarinda
                # belirlenir); Detection semasi Tasit/UAP-UAI icin -1'i kabul
                # etmedigi icin burada noturn bir yer tutucu (SABIT/INILEMEZ)
                # verilir, session_runner.py bunu gercek degerle degistirir.
                moving_status = MovingStatus.SABIT if mapped == ObjectClass.TASIT else MovingStatus.TASIT_DEGIL
                landing_status = (
                    LandingStatus.INILEMEZ if mapped in LANDING_CLASSES else LandingStatus.INIS_ALANI_DEGIL
                )
                detections.append(
                    Detection(
                        cls=mapped,
                        box=bbox,
                        confidence=float(box.conf[0]),
                        moving_status=moving_status,
                        landing_status=landing_status,
                    )
                )
        return detections


def merge_tiled_boxes(detections: list[Detection], iou_threshold: float = 0.50) -> list[Detection]:
    """FR_006: parcali cikarimdan gelen yinelenen kutulari birlestirir (basit NMS).

    Taban IoU esigi 0.50'dir; 0.40/0.50/0.60 yalniz dogrulama verisinde
    karsilastirilir (gereksinim raporu 6.1 notu) - bu yuzden parametrik birakilmistir.
    """
    by_class: dict[ObjectClass, list[Detection]] = {}
    for det in detections:
        by_class.setdefault(det.cls, []).append(det)

    merged: list[Detection] = []
    for cls, dets in by_class.items():
        dets_sorted = sorted(dets, key=lambda d: d.confidence, reverse=True)
        kept: list[Detection] = []
        for det in dets_sorted:
            if all(det.box.iou(k.box) < iou_threshold for k in kept):
                kept.append(det)
        merged.extend(kept)
    return merged
