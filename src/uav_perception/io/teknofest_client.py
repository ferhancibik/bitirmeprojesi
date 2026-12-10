"""TEKNOFEST Havacilikta Yapay Zeka Yarismasi resmi istemci bagdastiricisi.

Protokol, resmi depodan (TEKNOFEST-YARISMALAR/havacilikta-yapay-zeka-yarismasi,
klasor TAKIM_BAGLANTI_ARAYUZU/src/*.py) okunarak cikarilmistir; bu dosyada
ayrica bir "spec" belgesi yoktur, protokol kodun kendisidir. Asagidaki alan
adlari ve akis o koddan dogrulanmistir (2026 surumu):

    POST {base}auth/              form-data: username, password -> {"token": ...}
    GET  {base}progress/          -> {frame_index, total_frames, completed, session_name}
    GET  {base}frames/            -> [ {url, image_url, video_name}, ... ] (bir eleman)
    GET  {base}translation/       -> [ {health_status, translation_x/y/z, image_url}, ... ]
    GET  {base}reference/         -> [ {url, session, image_url, frame_start, frame_end,
                                         order, frame_start_image_url, frame_end_image_url}, ... ]
    POST {base}prediction/        body: schema.FramePrediction.to_protocol_payload(...)
                                   201 basarili, 406 kare zaten gonderilmis, 403 hiz limiti

Hiz limitleri (resmi istemci yorumlarindan): GET frames ~300/dk (bu istemci
~4 istek/s ile sinirlar), GET reference ~5/dk.

NFR_001 (cevrimdisi calisma) bu modulu ETKİLEMEZ: bu modul, tanim geregi,
yarisma sunucusuyla calisma zamani haberlesmesidir. Cevrimdisi gereksinimi
model/agirlik indirmeleri icindir (bkz. detection/detector.py).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional

import requests

from uav_perception.schema import FramePrediction, FrameRecord, HealthStatus, ReferenceItem


class RateLimitExceeded(RuntimeError):
    pass


class FrameStalledError(RuntimeError):
    """Resmi istemcideki 'aynı kare 5 kez tekrar donuyor' korumasinin karsiligi."""


@dataclass
class TeknofestConfig:
    base_url: str  # "/" ile bitmelidir
    team_name: str
    password: str
    min_frame_interval_sec: float = 0.25
    reference_poll_interval_sec: float = 12.0
    image_cache_dir: str = "data/local_sessions/_teknofest_cache"
    max_stalled_retries: int = 5


class TeknofestClient:
    """FR_001-003, FR_019: oturum baslatma, sirali kare alma, dogrulanmis gonderim."""

    def __init__(self, config: TeknofestConfig):
        self.cfg = config
        self._token: Optional[str] = None
        self._session = requests.Session()
        self._last_frame_request = 0.0
        self._last_reference_request = 0.0
        Path(self.cfg.image_cache_dir).mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ auth
    def login(self) -> None:
        resp = self._session.post(
            self.cfg.base_url + "auth/",
            data={"username": self.cfg.team_name, "password": self.cfg.password},
            timeout=15,
        )
        resp.raise_for_status()
        self._token = resp.json()["token"]

    def _headers(self) -> dict:
        if self._token is None:
            raise RuntimeError("Once login() cagirilmalidir")
        return {"Authorization": f"Token {self._token}"}

    # -------------------------------------------------------------- progress
    def get_progress(self) -> dict:
        resp = self._session.get(self.cfg.base_url + "progress/", headers=self._headers(), timeout=15)
        resp.raise_for_status()
        return resp.json()

    def has_active_session(self) -> bool:
        progress = self.get_progress()
        return bool(progress.get("session_name")) and not progress.get("completed", False)

    # ----------------------------------------------------------------- refs
    def fetch_references(self) -> list[ReferenceItem]:
        self._throttle_reference()
        resp = self._session.get(self.cfg.base_url + "reference/", headers=self._headers(), timeout=30)
        resp.raise_for_status()
        items = []
        for raw in resp.json():
            items.append(
                ReferenceItem(
                    reference_url=raw["url"],
                    frame_start_image_url=raw["frame_start_image_url"],
                    frame_end_image_url=raw["frame_end_image_url"],
                )
            )
        return items

    def download_reference_image(self, reference: ReferenceItem) -> str:
        return self._download_media(reference.reference_url, prefix="ref")

    def _throttle_reference(self) -> None:
        elapsed = time.monotonic() - self._last_reference_request
        if elapsed < self.cfg.reference_poll_interval_sec:
            time.sleep(self.cfg.reference_poll_interval_sec - elapsed)
        self._last_reference_request = time.monotonic()

    # ---------------------------------------------------------------- frames
    def _throttle_frames(self) -> None:
        elapsed = time.monotonic() - self._last_frame_request
        if elapsed < self.cfg.min_frame_interval_sec:
            time.sleep(self.cfg.min_frame_interval_sec - elapsed)
        self._last_frame_request = time.monotonic()

    def _get_current_frame_raw(self) -> Optional[dict]:
        self._throttle_frames()
        resp = self._session.get(self.cfg.base_url + "frames/", headers=self._headers(), timeout=30)
        resp.raise_for_status()
        items = resp.json()
        return items[0] if items else None

    def _get_translation_raw(self) -> Optional[dict]:
        resp = self._session.get(self.cfg.base_url + "translation/", headers=self._headers(), timeout=15)
        resp.raise_for_status()
        items = resp.json()
        return items[0] if items else None

    def _download_media(self, image_url: str, prefix: str) -> str:
        media_url = self.cfg.base_url + "media" + image_url
        resp = self._session.get(media_url, headers=self._headers(), timeout=30)
        resp.raise_for_status()
        safe_name = image_url.strip("/").replace("/", "_")
        out_path = Path(self.cfg.image_cache_dir) / f"{prefix}_{safe_name}"
        out_path.write_bytes(resp.content)
        return str(out_path)

    def iter_frames(self, session_id: str) -> Iterator[FrameRecord]:
        """FR_002-003: sunucu tarafinda da ayni ic veri yapisini uretir.

        Sunucu bir kareye tek gonderim kabul eder (406) ve prediction
        gonderilmeden sonraki kareye gecmez; bu yuzden bu generator tek
        basina "sirali calisma" garantisi vermez - cagiran taraf (session_runner)
        her kare icin predict_and_submit()'i cagirmadan next()'i tekrar
        istememelidir.
        """
        sira_no = 0
        stalled_count = 0
        last_frame_url: Optional[str] = None
        while True:
            raw = self._get_current_frame_raw()
            if raw is None:
                return  # oturum tamamlandi / aktif degil
            frame_url = raw["url"]
            if frame_url == last_frame_url:
                stalled_count += 1
                if stalled_count >= self.cfg.max_stalled_retries:
                    raise FrameStalledError(f"Kare ilerlemiyor: {frame_url}")
            else:
                stalled_count = 0
            last_frame_url = frame_url

            image_path = self._download_media(raw["image_url"], prefix="frame")
            translation_raw = self._get_translation_raw()
            health = None
            gt = None
            if translation_raw is not None:
                health = HealthStatus(int(translation_raw["health_status"]))
                if health == HealthStatus.SAGLIKLI:
                    gt = (
                        float(translation_raw["translation_x"]),
                        float(translation_raw["translation_y"]),
                        float(translation_raw["translation_z"]),
                    )

            import cv2

            img = cv2.imread(image_path)
            height, width = (img.shape[:2] if img is not None else (0, 0))

            yield FrameRecord(
                session_id=session_id,
                sira_no=sira_no,
                frame_url=frame_url,
                image_path=image_path,
                image_width=width,
                image_height=height,
                health_status=health,
                gt_translation=gt,
                is_corrupt=img is None,
            )
            sira_no += 1

    # ------------------------------------------------------------- submit
    def submit_prediction(self, prediction: FramePrediction) -> requests.Response:
        """FR_019: paket, schema.FramePrediction tarafindan zaten dogrulanmistir."""
        payload = prediction.to_protocol_payload(class_url_base=self.cfg.base_url)
        resp = self._session.post(
            self.cfg.base_url + "prediction/",
            json=payload,
            headers={**self._headers(), "Content-Type": "application/json"},
            timeout=30,
        )
        if resp.status_code == 403:
            raise RateLimitExceeded(resp.text)
        return resp
