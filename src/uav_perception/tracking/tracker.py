"""FR_007: takip. Tasitlar iz kimlikleriyle iliskilendirilir; kaybolan ve
yeniden goren izler kaydedilir.

ByteTrack (Zhang ve ark., 2022) uygulamasi icin `supervision` kutuphanesi
kullanilir: dusuk guvenli tespitlerin de uygun iliskilendirmeyle takibe
katki saglayabilmesi fikri aynen korunur, ancak iz kimligi korunmasi ile
"tasitin dunyaya gore hareketli oldugu" karari AYRI tutulur (motion_status.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from uav_perception.schema import Detection


@dataclass
class TrackState:
    track_id: int
    last_seen_sira_no: int
    lost: bool = False
    history_centers: list[tuple[float, float]] = field(default_factory=list)


@dataclass
class TrackerConfig:
    track_thresh: float = 0.5
    match_thresh: float = 0.8
    track_buffer: int = 30


class VehicleTracker:
    """Yalniz Tasit sinifi uzerinde calisir (FR_007); diger siniflar takip
    edilmez (hareket karari yalniz tasitlar icin anlamlidir)."""

    def __init__(self, config: TrackerConfig, frame_rate: int = 10):
        import supervision as sv

        self._byte_track = sv.ByteTrack(
            track_activation_threshold=config.track_thresh,
            minimum_matching_threshold=config.match_thresh,
            lost_track_buffer=config.track_buffer,
            frame_rate=frame_rate,
        )
        self._history: dict[int, TrackState] = {}
        self._sv = sv

    def update(self, sira_no: int, vehicle_detections: list[Detection]) -> list[Detection]:
        """Tasit tespitlerine iz kimligi atar; gecmis merkezleri gunceller."""
        if not vehicle_detections:
            # Bu cagrinin SONUCU kullanilmiyor ama kendisi gerekli: ByteTrack bir
            # kare ilerlemeli ki kayip iz tamponu (lost_track_buffer) yaslansin.
            # Kaldirilirsa tespitsiz karelerde izler hic eskimez.
            self._byte_track.update_with_detections(self._empty_detections())
            self._mark_lost(sira_no)
            return []

        xyxy = np.array([d.box.as_xyxy() for d in vehicle_detections], dtype=np.float32)
        confidence = np.array([d.confidence for d in vehicle_detections], dtype=np.float32)
        class_id = np.zeros(len(vehicle_detections), dtype=int)

        sv_detections = self._sv.Detections(xyxy=xyxy, confidence=confidence, class_id=class_id)
        tracked = self._byte_track.update_with_detections(sv_detections)

        out: list[Detection] = []
        matched_ids: set[int] = set()
        for i in range(len(tracked)):
            track_id = int(tracked.tracker_id[i])
            matched_ids.add(track_id)
            x1, y1, x2, y2 = tracked.xyxy[i]
            det = self._closest_original(vehicle_detections, (x1, y1, x2, y2))
            det.track_id = track_id
            state = self._history.setdefault(track_id, TrackState(track_id, sira_no))
            state.last_seen_sira_no = sira_no
            state.lost = False
            state.history_centers.append(det.box.center())
            out.append(det)

        self._mark_lost(sira_no, except_ids=matched_ids)
        return out

    def _empty_detections(self):
        return self._sv.Detections.empty()

    @staticmethod
    def _closest_original(detections: list[Detection], xyxy: tuple[float, float, float, float]) -> Detection:
        target = np.array(xyxy)
        best = min(detections, key=lambda d: float(np.sum((np.array(d.box.as_xyxy()) - target) ** 2)))
        return best

    def _mark_lost(self, sira_no: int, except_ids: set[int] | None = None) -> None:
        except_ids = except_ids or set()
        for track_id, state in self._history.items():
            if track_id not in except_ids:
                state.lost = True

    def history_for(self, track_id: int) -> TrackState | None:
        return self._history.get(track_id)
