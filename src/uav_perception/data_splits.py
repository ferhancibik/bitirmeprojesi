"""Sizintisiz veri bolme: resmi train/val korunur, test-dev calib/test'e ayrilir.

Bolme birimi GORUNTU degil CEKIM DIZISIDIR: ayni diziden kareler birbirine cok
benzer, iki kumeye dagilirsa kalibrasyon ve test bagimsiz olmaz.

VisDrone-DET adlari `0000001_02999_d_0000005` bicimindedir; ilk alan cekim dizisi
sayilir. Bu, dosya adindan yapilan bir cikarimdir, veri kumesinin yazili garantisi degildir.
"""

from __future__ import annotations

import hashlib
import random
from collections import Counter, defaultdict
from pathlib import Path

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}
SPLITS = ("train", "val", "calib", "test")


def sequence_id(path: str | Path) -> str:
    return Path(path).stem.split("_")[0]


def list_images(directory: str | Path) -> list[Path]:
    images = sorted(p for p in Path(directory).iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)
    if not images:
        raise ValueError(f"goruntu bulunamadi: {directory}")
    return images


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_splits(
    train_dir: str | Path,
    val_dir: str | Path,
    testdev_dir: str | Path,
    seed: int = 42,
    calib_fraction: float = 0.5,
) -> dict:
    """Bolme bildirimini (manifest) uretir; dosyalari kopyalamaz ya da degistirmez.

    test-dev dizileri rastgele karistirilip bolunur. Boyuta gore dengeleme YAPILMAZ:
    rastgele atama, konformal garantinin istedigi degistirilebilirligi korur.
    """
    if not 0.0 < calib_fraction < 1.0:
        raise ValueError("calib_fraction (0, 1) araliginda olmalidir")
    train, val, testdev = (list_images(d) for d in (train_dir, val_dir, testdev_dir))
    hashes = {p: _sha256(p) for p in (*train, *val, *testdev)}

    # Egitimde gorulmus bir dizi ya da birebir ayni goruntu calib/test'e giremez.
    seen_sequences = {sequence_id(p) for p in (*train, *val)}
    seen_hashes = {hashes[p] for p in (*train, *val)}
    tainted = seen_sequences | {sequence_id(p) for p in testdev if hashes[p] in seen_hashes}

    by_sequence: dict[str, list[Path]] = defaultdict(list)
    for path in testdev:
        by_sequence[sequence_id(path)].append(path)
    usable = sorted(set(by_sequence) - tainted)
    if len(usable) < 2:
        raise ValueError("calib ve test icin en az iki kullanilabilir dizi gerekir")
    random.Random(seed).shuffle(usable)
    cut = min(max(round(len(usable) * calib_fraction), 1), len(usable) - 1)

    members = {
        "train": train,
        "val": val,
        "calib": sorted(p for s in usable[:cut] for p in by_sequence[s]),
        "test": sorted(p for s in usable[cut:] for p in by_sequence[s]),
    }
    return {
        "seed": seed,
        "calib_fraction": calib_fraction,
        "excluded_testdev_sequences": sorted(set(by_sequence) & tainted),
        # Resmi bolme degistirilmez; ortak dizi varsa val sonucu iyimser olabilir.
        "train_val_shared_sequences": sorted(
            {sequence_id(p) for p in train} & {sequence_id(p) for p in val}
        ),
        "splits": {
            name: [{"file": p.name, "sequence": sequence_id(p), "sha256": hashes[p]} for p in paths]
            for name, paths in members.items()
        },
    }


def summarize_splits(manifest: dict) -> dict[str, dict]:
    """Kume basina goruntu / dizi sayisi ve en buyuk dizinin payi."""
    result = {}
    for name in SPLITS:
        counts = Counter(item["sequence"] for item in manifest["splits"][name])
        total = sum(counts.values())
        result[name] = {
            "goruntu": total,
            "dizi": len(counts),
            "en_buyuk_dizi_payi": max(counts.values()) / total,
        }
    return result
