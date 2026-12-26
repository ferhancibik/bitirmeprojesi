"""NFR_007: bir sonucun hangi model, ayar, kod surumu ve tohumla uretildigi."""

from __future__ import annotations

import hashlib
import json
import platform
import random
import subprocess
import sys
from dataclasses import asdict, dataclass
from importlib import metadata
from pathlib import Path

PACKAGES = ("numpy", "opencv-python", "torch", "ultralytics", "supervision")


@dataclass(frozen=True)
class Provenance:
    model_path: str | None  # None: tespit modeli kullanilmadi
    model_sha256: str | None
    config_json: str
    config_sha256: str
    files_json: str  # sonucu etkileyen diger dosyalar: yol -> SHA-256
    git_commit: str | None  # None: git yok ya da depo degil
    git_diff_sha256: str | None  # commit'lenmemis izlenen degisikliklerin ozeti; None: temiz
    seed: int
    environment_json: str

    def to_dict(self) -> dict:
        return asdict(self)


def file_sha256(path: str | Path) -> str:
    with Path(path).open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def _git(root: Path, *args: str) -> bytes | None:
    try:
        return subprocess.run(["git", *args], cwd=root, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None


def _environment() -> dict[str, str]:
    versions = {"python": sys.version.split()[0], "sistem": platform.platform()}
    for name in PACKAGES:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            pass
    return versions


def collect_provenance(
    root: str | Path,
    config: dict,
    seed: int,
    model_path: str | Path | None = None,
    files: tuple[str | Path, ...] = (),
) -> Provenance:
    """files ve model_path, root'a gore ya da mutlak yoldur."""
    root = Path(root)
    config_json = json.dumps(config, sort_keys=True, ensure_ascii=False)
    commit = _git(root, "rev-parse", "HEAD")
    diff = _git(root, "diff", "HEAD", "--binary") if commit else None
    return Provenance(
        model_path=None if model_path is None else str(model_path),
        model_sha256=None if model_path is None else file_sha256(root / model_path),
        config_json=config_json,
        config_sha256=hashlib.sha256(config_json.encode()).hexdigest(),
        files_json=json.dumps({str(f): file_sha256(root / f) for f in files}, sort_keys=True),
        git_commit=commit.decode().strip() if commit else None,
        git_diff_sha256=hashlib.sha256(diff).hexdigest() if diff else None,
        seed=seed,
        environment_json=json.dumps(_environment(), sort_keys=True),
    )


def seed_everything(seed: int) -> None:
    """RANSAC (OpenCV), numpy ve varsa torch ureteclerini sabitler."""
    import cv2
    import numpy as np

    random.seed(seed)
    np.random.seed(seed)
    cv2.setRNGSeed(seed)
    if "torch" in sys.modules:
        sys.modules["torch"].manual_seed(seed)
