"""FR_021: kaydedilmis bir oturumu inceleme katmani.

Bu paket **yalnizca okur**. Gereksinimin acik sarti, inceleme arayuzu kapaliyken
cekirdek islemenin surmesidir; bunun karsiligi burada mimari bir kural olarak
duruyor: inceleme kodu isleme hattini cagirmaz, ona bir sey yazmaz ve onun
calismasina baglanmaz. Veritabani neyse onu gosterir.
"""

from uav_perception.review.reader import (
    SessionNotFound,
    frame_detail,
    session_frames,
    session_overview,
    sessions,
)

__all__ = [
    "SessionNotFound",
    "frame_detail",
    "session_frames",
    "session_overview",
    "sessions",
]
