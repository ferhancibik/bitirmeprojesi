import pytest

from uav_perception.data_splits import build_splits, sequence_id, summarize_splits


def _make(directory, sequences, frames=3, content=None):
    directory.mkdir()
    for seq in sequences:
        for i in range(frames):
            name = f"{seq:07d}_{i:05d}_d_{i:07d}.jpg"
            (directory / name).write_bytes(content or f"{seq}-{i}".encode())
    return directory


@pytest.fixture
def dirs(tmp_path):
    return (
        _make(tmp_path / "train", range(0, 6)),
        _make(tmp_path / "val", range(6, 9)),
        _make(tmp_path / "testdev", [2, 7, *range(20, 30)]),  # 2 ve 7 egitimde de var
    )


def _sequences(manifest, name):
    return {item["sequence"] for item in manifest["splits"][name]}


def test_sequence_id_from_visdrone_name():
    assert sequence_id("a/0000001_02999_d_0000005.jpg") == "0000001"


def test_no_sequence_or_content_is_shared_with_calib_and_test(dirs):
    manifest = build_splits(*dirs)
    calib, test = _sequences(manifest, "calib"), _sequences(manifest, "test")
    trained = _sequences(manifest, "train") | _sequences(manifest, "val")
    assert not calib & test and not (calib | test) & trained
    assert len(calib) == len(test) == 5
    assert manifest["excluded_testdev_sequences"] == ["0000002", "0000007"]
    hashes = {n: {i["sha256"] for i in items} for n, items in manifest["splits"].items()}
    assert not hashes["calib"] & hashes["test"]


def test_identical_image_under_new_name_excludes_its_sequence(dirs, tmp_path):
    (dirs[2] / "0000025_99999_d_0000099.jpg").write_bytes(b"0-0")  # train'deki goruntunun kopyasi
    assert "0000025" in build_splits(*dirs)["excluded_testdev_sequences"]


def test_same_seed_same_split_and_other_seed_differs(dirs):
    assert build_splits(*dirs) == build_splits(*dirs)
    assert any(
        _sequences(build_splits(*dirs), "calib") != _sequences(build_splits(*dirs, seed=s), "calib")
        for s in range(5)
    )


def test_official_train_val_overlap_is_reported(tmp_path):
    train, val = _make(tmp_path / "train", [1, 2]), _make(tmp_path / "val", [2, 3])
    manifest = build_splits(train, val, _make(tmp_path / "t", [10, 11]))
    assert manifest["train_val_shared_sequences"] == ["0000002"]


def test_summary_and_too_few_sequences(dirs, tmp_path):
    summary = summarize_splits(build_splits(*dirs))
    assert summary["train"] == {"goruntu": 18, "dizi": 6, "en_buyuk_dizi_payi": pytest.approx(1 / 6)}
    with pytest.raises(ValueError):
        build_splits(dirs[0], dirs[1], _make(tmp_path / "one", [50]))
