"""Islenen oturumu veritabanina yazar: kare, gozlem, konum, sure ve kanit vektoru.

Referans eslesmeleri yazilmaz: Eslesme kaydi, referansin once Referans tablosuna
eklenmesini ister ve yerel oturumlarda henuz referans kaynagi yoktur.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from uav_perception.db import Gozlem, KanitVektoru, Kare, KareSure, Konum, Oturum, get_session_factory
from uav_perception.pipeline.session_runner import SessionRunner
from uav_perception.schema import FramePrediction, FrameRecord


class SessionStore:
    """`SessionRunner.run_over_frames(on_processed=store.save)` ile kullanilir.

    Ayni session_id ile yeniden calistirma, o oturumun ONCEKI kayitlarini siler.
    """

    def __init__(self, db_path: str | Path, session_id: str, runner: SessionRunner, kaynak: str = "local"):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._factory = get_session_factory(str(db_path))
        self._session_id = session_id
        self._runner = runner
        with self._factory() as db:
            previous = db.get(Oturum, session_id)
            if previous is not None:
                db.delete(previous)
                db.flush()
            db.add(Oturum(session_id=session_id, kaynak=kaynak))
            db.commit()

    def save(self, frame: FrameRecord, prediction: FramePrediction) -> None:
        kare = Kare(
            session_id=self._session_id,
            sira_no=frame.sira_no,
            frame_url=frame.frame_url,
            image_path=frame.image_path,
            image_width=frame.image_width,
            image_height=frame.image_height,
            is_blurry=frame.is_blurry,
            is_corrupt=frame.is_corrupt,
            is_duplicate=frame.is_duplicate,
            processed_at=datetime.now(timezone.utc),
        )
        for det in prediction.detected_objects:
            x1, y1, x2, y2 = det.box.as_xyxy()
            kare.gozlemler.append(
                Gozlem(
                    source="model",
                    cls=int(det.cls),
                    track_id=det.track_id,
                    confidence=det.confidence,
                    top_left_x=x1,
                    top_left_y=y1,
                    bottom_right_x=x2,
                    bottom_right_y=y2,
                    moving_status=int(det.moving_status),
                    landing_status=int(det.landing_status),
                )
            )
        if prediction.detected_translations:
            t = prediction.detected_translations[0]
            gt = frame.gt_translation or (None, None, None)
            kare.konum = Konum(
                health_status=int(frame.health_status) if frame.health_status is not None else None,
                pred_x=t.x,
                pred_y=t.y,
                pred_z=t.z,
                gt_x=gt[0],
                gt_y=gt[1],
                gt_z=gt[2],
                track_lost=t.track_lost,
                is_last_valid_fallback=t.is_last_valid_fallback,
            )
        kare.sureler = [KareSure(asama=k, sure_ms=v) for k, v in self._runner.last_timings_ms.items()]
        evidence = self._runner.last_evidence
        if evidence is not None:
            goruntu, geometri, takip = evidence.to_dimensions()
            kare.kanit = KanitVektoru(
                **evidence.values,
                eksik_json=json.dumps(sorted(evidence.missing)),
                goruntu_puani=goruntu,
                geometri_puani=geometri,
                takip_puani=takip,
                derece=evidence.grade(),
                cekinme_sayisi=self._runner.last_abstentions,
            )
        with self._factory() as db:
            db.add(kare)
            db.commit()
