"""AB-16 (kismi, sentetik): bilinen yukseklikten olcek, kesintide hizlanan ucusta ne kadar ise yarar?

Kesin izdusum + piksel gurultusu kullanilir; ozellik takibi hatasi YOKTUR, sonuc iyimserdir.

Kullanim:
    py scripts/ablation_scale.py --out runs/ablation/ab16_olcek/sonuc.json
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]

from test_ground_scale import HEIGHT, ExactTrackVO, flight  # noqa: E402

from uav_perception.schema import HealthStatus  # noqa: E402

CASES = {  # piksel gurultusu, bina orani, kesintide yukseklik olcum hatasi
    "gurultu 0,1 px": (0.1, 0.2, 0.0), "gurultu 0,5 px": (0.5, 0.2, 0.0), "gurultu 1,0 px": (1.0, 0.2, 0.0),
    "noktalarin yarisi bina": (0.1, 0.5, 0.0), "kesintide yukseklik %10 yanlis": (0.1, 0.2, 0.1),
}


def outage_error(noise, buildings, drift, scaled, seed):
    poses = flight()
    vo = ExactTrackVO(poses, HEIGHT if scaled else None, noise, buildings)
    vo._rng = np.random.default_rng(seed)
    errors = []
    for i, (_, c) in enumerate(poses):
        healthy = i < 60
        if scaled and not healthy:
            vo.camera_height_m = HEIGHT * (1 + drift)
        est = vo.process_frame(np.zeros((10, 10), np.uint8), HealthStatus.SAGLIKLI if healthy else HealthStatus.SAGLIKSIZ,
                               tuple(c) if healthy else None)
        errors.append(np.linalg.norm(np.array([est.x, est.y, est.z]) - c))
    return float(np.mean(errors[60:]))


parser = argparse.ArgumentParser()
parser.add_argument("--out", required=True)
out = Path(parser.parse_args().out)
result = {}
for name, case in CASES.items():
    result[name] = {}
    for arm, scaled in (("taban", False), ("yukseklikten_olcek", True)):
        values = [outage_error(*case, scaled, seed) for seed in (42, 43, 44)]
        result[name][arm] = {"ortalama_m": round(float(np.mean(values)), 2), "en_kotu_m": round(max(values), 2)}
    print(name, result[name], flush=True)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
