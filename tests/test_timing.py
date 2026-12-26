import json

import numpy as np
import pytest

from tests.test_session_runner import _frame, make_runner
from uav_perception.db import KanitVektoru, Kare, KareSure, get_session_factory
from uav_perception.evaluation.experiment_log import new_experiment
from uav_perception.pipeline.persistence import SessionStore
from uav_perception.reliability.evidence import INDICATORS
from uav_perception.timing import TOTAL, TimingSink, stage, summarize

STAGES = {
    "kalite", "tespit", "takip", "kamera_telafisi", "hareket", "inis",
    "odometri", "referans", "kanit", "cikti", TOTAL,
}


def _run(runner, tmp_path, n=3):
    rng = np.random.default_rng(0)
    store = SessionStore(tmp_path / "s.sqlite3", "s1", runner)
    runner.run_over_frames(
        [_frame(i + 1) for i in range(n)],
        lambda f: rng.integers(0, 255, size=(240, 320, 3), dtype=np.uint8),
        tmp_path / "out.jsonl",
        on_processed=store.save,
    )
    return get_session_factory(str(tmp_path / "s.sqlite3"))


def test_stage_records_time_even_on_error():
    sink = TimingSink()
    with pytest.raises(RuntimeError):
        with stage("x", sink):
            raise RuntimeError
    assert sink.durations_ms["x"] >= 0


def test_summary_percentiles():
    result = summarize([("a", float(v)) for v in range(1, 101)])
    assert result["a"] == {"n": 100, "p50": 50.5, "p95": pytest.approx(95.05), "maks": 100.0}


def test_all_stages_and_evidence_round_trip_through_db(tmp_path):
    factory = _run(make_runner([[], [], []]), tmp_path)
    with factory() as db:
        assert db.query(Kare).count() == 3
        assert {r.asama for r in db.query(KareSure)} == STAGES
        assert db.query(KareSure).count() == 3 * len(STAGES)
        row = db.query(KanitVektoru).first()
        assert all(isinstance(getattr(row, name), float) for name in INDICATORS)
        assert "tespit_guveni" in json.loads(row.eksik_json)


def test_rerun_replaces_previous_session(tmp_path):
    _run(make_runner([]), tmp_path, n=3)
    with _run(make_runner([]), tmp_path, n=2)() as db:
        assert db.query(Kare).count() == 2
        assert db.query(KareSure).count() == 2 * len(STAGES)
        assert db.query(KanitVektoru).count() == 2


def test_experiment_counts_each_error_once():
    class ExplodesOnce:
        calls = 0

        def detect(self, image):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError
            return []

    runner = make_runner([])
    runner.detector = ExplodesOnce()
    runner.experiment = new_experiment({}, {}, {})
    image = np.random.default_rng(0).integers(0, 255, size=(240, 320, 3), dtype=np.uint8)
    for i in range(3):
        runner.process_frame(_frame(i + 1), image)
    assert (runner.experiment.frame_count, runner.experiment.error_count) == (3, 1)
