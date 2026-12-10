"""FR_020: deney ve katki kaydi.

Veri bolunmesi, model surumu, sure, hata, ayar ve katkilar izlenir; deneyin
tekrar calistirilabilmesi saglanir. Ayni veri+model+ayarla tekrar calistirmada
cikti sayisi ve semasi eslesmelidir (kabul senaryosu, gereksinim raporu 6.1).
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ExperimentRecord:
    experiment_id: str
    config_snapshot: dict
    model_versions: dict
    data_split: dict
    ablation_setup: str | None = None  # "A0" | "A1" | "A2" | "A3"
    notes: str | None = None
    started_at: float = field(default_factory=time.time)
    finished_at: float | None = None
    frame_count: int = 0
    error_count: int = 0

    def finish(self) -> None:
        self.finished_at = time.time()

    def duration_sec(self) -> float | None:
        if self.finished_at is None:
            return None
        return self.finished_at - self.started_at

    def to_dict(self) -> dict:
        return {
            "experiment_id": self.experiment_id,
            "config_snapshot": self.config_snapshot,
            "model_versions": self.model_versions,
            "data_split": self.data_split,
            "ablation_setup": self.ablation_setup,
            "notes": self.notes,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_sec": self.duration_sec(),
            "frame_count": self.frame_count,
            "error_count": self.error_count,
        }


def new_experiment(
    config_snapshot: dict,
    model_versions: dict,
    data_split: dict,
    ablation_setup: str | None = None,
    notes: str | None = None,
) -> ExperimentRecord:
    experiment_id = f"exp_{int(time.time())}_{uuid.uuid4().hex[:8]}"
    return ExperimentRecord(
        experiment_id=experiment_id,
        config_snapshot=config_snapshot,
        model_versions=model_versions,
        data_split=data_split,
        ablation_setup=ablation_setup,
        notes=notes,
    )


def append_jsonl(record: ExperimentRecord, log_path: str | Path) -> None:
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")
