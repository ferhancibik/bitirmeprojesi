"""Yerel sunucu benzetimi (FR_001-003, NFR_003).

Gercek TEKNOFEST sunucusu olmadan, onun temel davranis kurallarini
(tek gonderim/kare, sira disi atlama yok, kare sunucu tarafindan
"ilerletilmeden" ayni kare tekrar donulur) yerel olarak uygular. Boylece
pipeline.session_runner, gercek sunucuya baglanmadan once bu kurallara
karsi test edilebilir (bkz. vize raporu: "yerel sunucu benzetiminde kare
alma, isleme, paket dogrulama ve gonderim sirasi sinanacaktir").
"""

from __future__ import annotations

from uav_perception.io.local_reader import LocalFrameSource
from uav_perception.schema import FrameRecord


class DuplicateSubmissionError(RuntimeError):
    """Gercek sunucudaki HTTP 406'nin yerel karsiligi: kare zaten gonderilmis."""


class LocalServerSimulator:
    def __init__(self, images_dir: str, session_id: str, pattern: str = "*.jpg"):
        self._source = LocalFrameSource(images_dir, pattern=pattern)
        self._session_id = session_id
        self._frames = list(self._source.iter_frames(session_id))
        self._cursor = 0
        self._submitted: set[int] = set()

    @property
    def total_frames(self) -> int:
        return len(self._frames)

    def progress(self) -> dict:
        return {
            "frame_index": self._cursor,
            "total_frames": self.total_frames,
            "completed": self._cursor >= self.total_frames,
            "session_name": self._session_id,
        }

    def current_frame(self) -> FrameRecord | None:
        """Gercek /frames/ endpoint'i gibi: gonderim yapilmadan ilerlemez."""
        if self._cursor >= len(self._frames):
            return None
        return self._frames[self._cursor]

    def load_image(self, frame: FrameRecord):
        return self._source.load_image(frame)

    def acknowledge_submission(self, frame: FrameRecord) -> None:
        """Basarili POST /prediction/ sonrasi cagrilir; sonraki kareye gecer."""
        if frame.sira_no in self._submitted:
            raise DuplicateSubmissionError(f"Kare zaten gonderilmis: sira_no={frame.sira_no}")
        self._submitted.add(frame.sira_no)
        self._cursor += 1
