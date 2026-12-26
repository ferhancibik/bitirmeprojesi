"""AB-14: bulaniklik olcutlerinin karsilastirilmasi (yer gercegi: degrade()).

Tek degisken olcuttur; goruntuler, bozulma ve tohum aynidir. AUC, bulanik goruntuye temizden
dusuk puan verme olasiligidir (0,5 = yazi tura). Buyuk dizi sonucu belirlemesin diye test
kumesinin her dizisinden en cok --per-sequence goruntu alinir; aralik dizi bootstrap'idir.

Kullanim:
    py scripts/ablation_blur_metric.py --out-json runs/ablation/ab14_bulaniklik/sonuc.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from scipy.stats import rankdata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.degradation import degrade  # noqa: E402
from uav_perception.quality import laplacian_variance  # noqa: E402

SEED = 42
CASES = {
    "blur1": (("blur", 1),), "blur2": (("blur", 2),), "blur3": (("blur", 3),),
    "motion1": (("motion", 1),), "motion2": (("motion", 2),), "motion3": (("motion", 3),),
    # Zor durum: gurultu yuksek frekans ekler, bulanik goruntuyu keskin gosterebilir.
    "blur2+noise1": (("blur", 2), ("noise", 1)),
}


def tenengrad(gray: np.ndarray) -> float:
    g = gray.astype(np.float32) / 255.0
    return float(np.mean(cv2.Sobel(g, cv2.CV_32F, 1, 0) ** 2 + cv2.Sobel(g, cv2.CV_32F, 0, 1) ** 2))


def brenner(gray: np.ndarray) -> float:
    g = gray.astype(np.float32) / 255.0
    return float(np.mean((g[:, 2:] - g[:, :-2]) ** 2))


def fft_high_energy(gray: np.ndarray, cutoff: float = 0.25) -> float:
    """Nyquist'in cutoff katindan yuksek frekanslarin enerji payi (ortalama parlaklik haric)."""
    g = gray.astype(np.float32) / 255.0
    power = np.abs(np.fft.rfft2(g - g.mean())) ** 2
    radius = np.hypot(np.fft.fftfreq(g.shape[0])[:, None], np.fft.rfftfreq(g.shape[1])[None]) / 0.5
    return float(power[radius > cutoff].sum() / max(power.sum(), 1e-12))


METRICS = {"laplacian": laplacian_variance, "tenengrad": tenengrad, "brenner": brenner, "fft": fft_high_energy}


def auc(clean: np.ndarray, blurred: np.ndarray) -> float:
    ranks = rankdata(np.r_[clean, blurred])
    n, m = len(clean), len(blurred)
    return float((ranks[:n].sum() - n * (n + 1) / 2) / (n * m))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="data/splits/visdrone.json")
    parser.add_argument("--images", default="data/raw/VisDrone2019-DET-test-dev/images")
    parser.add_argument("--per-sequence", type=int, default=10)
    parser.add_argument("--out-json", required=True)
    args = parser.parse_args()

    rng = np.random.default_rng(SEED)
    by_sequence = defaultdict(list)
    for item in json.loads(Path(args.manifest).read_text(encoding="utf-8"))["splits"]["test"]:
        by_sequence[item["sequence"]].append(item["file"])
    chosen = [
        (sequence, str(name))
        for sequence, names in sorted(by_sequence.items())
        for name in sorted(rng.choice(sorted(names), min(args.per_sequence, len(names)), replace=False))
    ]
    units = np.array([sequence for sequence, _ in chosen])
    values = {m: {c: [] for c in ("temiz", *CASES)} for m in METRICS}
    elapsed = dict.fromkeys(METRICS, 0.0)
    for index, (_, name) in enumerate(chosen):
        clean = cv2.imread(str(Path(args.images) / name))
        versions = {"temiz": clean}
        for case, steps in CASES.items():
            image = clean
            for kind, level in steps:
                image = degrade(image, kind, level, seed=SEED + index)
            versions[case] = image
        for case, image in versions.items():
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            for metric, function in METRICS.items():
                start = time.perf_counter()
                values[metric][case].append(function(gray))
                elapsed[metric] += time.perf_counter() - start

    sequences = np.unique(units)
    positions = [np.flatnonzero(units == s) for s in sequences]
    draws = [np.concatenate([positions[i] for i in rng.integers(0, len(sequences), len(sequences))]) for _ in range(1000)]
    result = {"tohum": SEED, "goruntu": len(chosen), "dizi": len(sequences), "olcutler": {}}
    for metric in METRICS:
        clean = np.array(values[metric]["temiz"])
        row = {"ms": round(1000 * elapsed[metric] / (len(chosen) * (1 + len(CASES))), 2)}
        for case in CASES:
            blurred = np.array(values[metric][case])
            low, high = np.quantile([auc(clean[d], blurred[d]) for d in draws], (0.025, 0.975))
            row[case] = [round(auc(clean, blurred), 3), round(float(low), 3), round(float(high), 3)]
        result["olcutler"][metric] = row
        print(metric, row, flush=True)
    out = Path(args.out_json)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
