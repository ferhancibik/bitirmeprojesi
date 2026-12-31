"""FR_002, FR_003: yerel dosyadan kare okuma akisi.

Yerel okuyucu ve TEKNOFEST sunucu bagdastiricisi (teknofest_client.py) AYNI
ic veri yapisini (schema.FrameRecord) uretir; pipeline.session_runner ikisini
de ayni "FrameSource" protokolu uzerinden kullanir (NFR_002: modulerlik).

Kare siralamasi dosya adindaki sira numarasina gore yapilir; sira ihlali
(FR_003) burada erkenden tespit edilir.

Isteğe bagli meta.jsonl: her satir bir kareye karsilik gelir ve
{"sira_no": int, "health_status": 0|1|null, "gt_translation": [x,y,z]|null}
alanlarini tasiyabilir (sentetik oturumlar / Mid-Air gibi konum etiketli
veri kaynaklari icin). Bos satirlar ve '#' ile baslayan yorum satirlari
atlanir.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import cv2

from uav_perception.schema import FrameRecord, HealthStatus


class SequenceOrderError(RuntimeError):
    """FR_003: yerel benzetimde sira ihlali tespit edildiginde yukseltilir."""


@dataclass
class _FrameMeta:
    health_status: int | None = None
    gt_translation: tuple[float, float, float] | None = None


class LocalFrameSource:
    """images_dir icindeki kareleri sira numarasina gore sirali okur.

    Dosya adlandirmasi: ``{sira_no:06d}{suffix}`` (orn. ``000001.jpg``).
    sira_no, dosya adindan cikarilir; eksik/atlanmis sira_no FR_004'teki
    "eksik goruntu" durumuna; tekrarlanan sira_no ise FR_004'teki
    "tekrarlanan goruntu" durumuna isaretlenir.
    """

    def __init__(self, images_dir: str | Path, pattern: str = "*.jpg", meta_file: str = "meta.jsonl"):
        self.images_dir = Path(images_dir)
        if not self.images_dir.is_dir():
            raise FileNotFoundError(f"Oturum klasoru bulunamadi: {self.images_dir}")
        self.pattern = pattern
        self._meta = self._load_meta(self.images_dir / meta_file)
        self._paths = self._collect_sorted_paths()

    @staticmethod
    def _load_meta(meta_path: Path) -> dict[int, _FrameMeta]:
        meta: dict[int, _FrameMeta] = {}
        if not meta_path.exists():
            return meta
        with meta_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                # Bos satirlar ve '#' ile baslayan yorumlar atlanir. Yorum
                # destegi, oturumun kaynagini ve health_status gibi SENARYO
                # alanlarinin olculmus veri olmadigini verinin yaninda
                # yazabilmek icin var; bu notu ayri bir dosyaya koymak,
                # klasoru acan birinin onu gormemesi demek olurdu.
                if not line or line.startswith("#"):
                    continue
                rec = json.loads(line)
                gt = rec.get("gt_translation")
                meta[int(rec["sira_no"])] = _FrameMeta(
                    health_status=rec.get("health_status"),
                    gt_translation=tuple(gt) if gt is not None else None,
                )
        return meta

    def _collect_sorted_paths(self) -> list[Path]:
        paths = sorted(self.images_dir.glob(self.pattern), key=lambda p: self._extract_index(p))
        seen: set[int] = set()
        for p in paths:
            idx = self._extract_index(p)
            if idx in seen:
                raise SequenceOrderError(f"Tekrarlanan sira_no: {idx} ({p.name})")
            seen.add(idx)
        return paths

    @staticmethod
    def _extract_index(path: Path) -> int:
        digits = "".join(ch for ch in path.stem if ch.isdigit())
        if not digits:
            raise SequenceOrderError(f"Dosya adindan sira_no cikarilamadi: {path.name}")
        return int(digits)

    def __len__(self) -> int:
        return len(self._paths)

    def iter_frames(self, session_id: str) -> Iterator[FrameRecord]:
        last_sira = -1
        for path in self._paths:
            sira_no = self._extract_index(path)
            if sira_no <= last_sira:
                raise SequenceOrderError(
                    f"Sira ihlali: beklenen > {last_sira}, gelen {sira_no} ({path.name})"
                )
            last_sira = sira_no

            is_corrupt = False
            width = height = 0
            img = cv2.imread(str(path))
            if img is None:
                is_corrupt = True
            else:
                height, width = img.shape[:2]

            meta = self._meta.get(sira_no, _FrameMeta())
            yield FrameRecord(
                session_id=session_id,
                sira_no=sira_no,
                frame_url=f"local://{path.name}",
                image_path=str(path),
                image_width=width,
                image_height=height,
                health_status=HealthStatus(meta.health_status) if meta.health_status is not None else None,
                gt_translation=meta.gt_translation,
                is_corrupt=is_corrupt,
            )

    def load_image(self, frame: FrameRecord):
        img = cv2.imread(frame.image_path)
        if img is None:
            raise OSError(f"Goruntu okunamadi (bozuk?): {frame.image_path}")
        return img
