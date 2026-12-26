import hashlib
import json
import subprocess

import numpy as np
import pytest

from tests.test_session_runner import _frame, make_runner
from uav_perception.db import Gozlem, Kare, KosuKimligi, Oturum, get_session_factory
from uav_perception.pipeline.persistence import SessionStore, trace_decision
from uav_perception.provenance import collect_provenance


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    (root / "model.pt").write_bytes(b"agirlik")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run([*git, "init", "-q"], cwd=root, check=True)
    subprocess.run([*git, "add", "."], cwd=root, check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ilk"], cwd=root, check=True)
    return root


def test_decision_leads_back_to_model_config_and_code(repo, tmp_path):
    runner = make_runner([])
    db_path = tmp_path / "s.sqlite3"
    provenance = collect_provenance(repo, {"b": 1, "a": 2}, 42, "model.pt", files=("model.pt",))
    store = SessionStore(db_path, "s1", runner, provenance=provenance)
    image = np.zeros((240, 320, 3), np.uint8)
    runner.run_over_frames([_frame(1)], lambda f: image, tmp_path / "o.jsonl", on_processed=store.save)
    with get_session_factory(str(db_path))() as db:
        kare = db.query(Kare).one()
        gozlem = Gozlem(
            source="model", cls=0, confidence=0.9, top_left_x=0, top_left_y=0,
            bottom_right_x=5, bottom_right_y=5, moving_status=0, landing_status=-1,
        )
        kare.gozlemler.append(gozlem)
        db.commit()
        observation = gozlem.observation_id

    found = trace_decision(db_path, observation)

    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True)
    digest = hashlib.sha256(b"agirlik").hexdigest()
    assert (found["oturum"], found["sira_no"]) == ("s1", 1)
    assert found["kosu"]["model_sha256"] == digest
    assert json.loads(found["kosu"]["files_json"]) == {"model.pt": digest}
    assert json.loads(found["kosu"]["config_json"]) == {"a": 2, "b": 1}
    assert found["kosu"]["git_commit"] == head.stdout.strip()
    assert found["kosu"]["git_diff_sha256"] is None
    assert found["kosu"]["seed"] == 42


def test_uncommitted_change_is_visible(repo):
    clean = collect_provenance(repo, {}, 0)
    (repo / "model.pt").write_bytes(b"degisti")
    dirty = collect_provenance(repo, {}, 0)
    assert clean.git_commit == dirty.git_commit
    assert clean.git_diff_sha256 is None and dirty.git_diff_sha256 is not None


def test_config_digest_ignores_key_order_but_not_values(tmp_path):
    digests = [collect_provenance(tmp_path, c, 0).config_sha256 for c in ({"a": 1, "b": 2}, {"b": 2, "a": 1}, {"a": 1, "b": 3})]
    assert digests[0] == digests[1] != digests[2]


def test_rerun_replaces_provenance(tmp_path):
    for seed in (1, 2):
        SessionStore(tmp_path / "s.sqlite3", "s1", make_runner([]), provenance=collect_provenance(tmp_path, {}, seed))
    with get_session_factory(str(tmp_path / "s.sqlite3"))() as db:
        assert db.query(Oturum).count() == 1
        assert db.query(KosuKimligi).one().seed == 2


def test_unknown_decision_raises(tmp_path):
    get_session_factory(str(tmp_path / "s.sqlite3"))
    with pytest.raises(KeyError):
        trace_decision(tmp_path / "s.sqlite3", 99)
