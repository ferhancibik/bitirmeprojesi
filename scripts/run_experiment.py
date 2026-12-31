"""B5: YAML ile tanimli deney. Ayni ayar + tohum -> ayni sonuc.jsonl.

Model ve cikarim ayari config/default.yaml'dan gelir. Cikti: runs/experiments/<ad>/
  sonuc.jsonl  kosul basina bir satir (yalniz sonuc; zaman ve sure icermez)
  kimlik.json  deney ayari, model/kod/ortam ozeti ve sure (provenance.py)
  tespitler.npz  tespit basina puan/kayip/grup/dizi (git'e girmez)

Kullanim:
    python scripts/run_experiment.py --config config/experiments/h1_h2_h4.yaml --device 0
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from calibrate_detections import image_grade  # noqa: E402
from evaluate_inference import average_precision, match, predict  # noqa: E402

from uav_perception.degradation import degrade  # noqa: E402
from uav_perception.provenance import collect_provenance, seed_everything  # noqa: E402
from uav_perception.reliability.conformal import (  # noqa: E402
    MARGINAL,
    GroupThreshold,
    Threshold,
    calibrate,
    evaluate,
)
from uav_perception.reliability.detection_risk import false_positive_losses, read_ignored_regions  # noqa: E402
from uav_perception.reliability.evidence import FrameContext, collect, load_limits  # noqa: E402

BOX = ("top_left_x", "top_left_y", "bottom_right_x", "bottom_right_y")


def run_condition(model, items, raw: Path, labels: dict, detection: dict, device, limits, kind, level, seed):
    """(tespit kayitlari, sinif bazinda AP). Tek cikarimdan ikisi birden hesaplanir."""
    cols, rows = detection["tile_grid"] if detection["tile_inference"] else (1, 1)
    config = (detection["imgsz"], cols, rows)
    records, stats = [], []
    for index, item in enumerate(items):
        image = cv2.imread(str(raw / "images" / item["file"]))
        if level > 0:
            image = degrade(image, kind, level, seed=seed + index)
        found = predict(model, image, config, device, detection["iou_merge_threshold"], detection["max_det"])
        stem = Path(item["file"]).stem
        truth = labels.get(stem, [])
        boxes = np.array([[t[k] for k in BOX] for t in truth], float).reshape(-1, 4)
        classes = np.array([t["cls"] for t in truth], float)
        stats.append(match(found, torch.from_numpy(np.column_stack([classes, boxes])).float()))
        kept = found[found[:, 4] > detection["conf_threshold"]].numpy()
        losses = false_positive_losses(
            kept[:, :4], kept[:, 5], kept[:, 4], boxes, classes,
            read_ignored_regions(raw / "annotations" / f"{stem}.txt"),
        )
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        grade = image_grade(collect(FrameContext(gray=gray, detections=[]), limits).to_dimensions()[0])
        records += [(s, v, grade, item["sequence"]) for s, v in zip(kept[:, 4], losses) if not np.isnan(v)]
    s, v, g, u = zip(*records)
    data = {"scores": np.array(s, float), "losses": np.array(v), "groups": np.array(g), "units": np.array(u)}
    return data, average_precision(stats)


def empirical_threshold(data: dict, alpha: float) -> float:
    """Duzeltmesiz ayar: val'de dizi ortalamali riski alpha'yi asmayan en kucuk esik."""
    for limit in np.r_[-np.inf, np.unique(data["scores"])]:
        rule = Threshold(alpha, {MARGINAL: GroupThreshold(float(limit), 0)})
        if evaluate(data["scores"], data["losses"], rule, units=data["units"]).risk <= alpha:
            return float(limit)
    return float("inf")


def measure(data: dict, threshold: Threshold, grouped: bool) -> dict:
    r = evaluate(data["scores"], data["losses"], threshold, data["groups"] if grouped else None, data["units"])
    selective = None if np.isnan(r.selective_risk) else round(r.selective_risk, 4)
    return {"risk": round(r.risk, 4), "secici_risk": selective, "cekinme": round(abs(r.abstention_rate), 4)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--max-images", type=int, help="ayardaki max_images yerine")
    parser.add_argument("--out", help="varsayilan runs/experiments/<ad>")
    args = parser.parse_args()

    from ultralytics import YOLO

    experiment = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    system = yaml.safe_load((ROOT / "config" / "default.yaml").read_text(encoding="utf-8"))
    if args.max_images:
        experiment["max_images"] = args.max_images
    seed, alpha = experiment["seed"], experiment["alpha"]
    seed_everything(seed)
    started = time.time()
    detection = system["detection"]
    limits_path = system["evidence"]["limits_path"]
    identity = collect_provenance(
        ROOT, {"deney": experiment, "sistem": system}, seed, detection["model_path"], (limits_path, experiment["manifest"])
    )
    out = Path(args.out) if args.out else ROOT / "runs" / "experiments" / experiment["ad"]
    out.mkdir(parents=True, exist_ok=True)

    model = YOLO(str(ROOT / detection["model_path"]))
    limits = load_limits(ROOT / limits_path)
    splits = json.loads((ROOT / experiment["manifest"]).read_text(encoding="utf-8"))["splits"]
    sources = {
        name: (splits[name][: experiment["max_images"]], ROOT / s["raw"],
               json.loads((ROOT / s["labels"]).read_text(encoding="utf-8")))
        for name, s in experiment["kumeler"].items()
    }

    def collect_split(name: str, kind=None, level: int = 0):
        print(name, kind, level, flush=True)
        return run_condition(model, *sources[name], detection, args.device, limits, kind, level, seed)

    data = {name: collect_split(name) for name in ("val", "calib", "test")}
    calib = data["calib"][0]
    single = calibrate(calib["scores"], calib["losses"], alpha, units=calib["units"])
    mondrian = calibrate(calib["scores"], calib["losses"], alpha, calib["groups"], calib["units"])
    lines, dump = [], {}

    def add(kind, level, result):
        found, ap = result
        dump.update({f"{kind}{level}/{k}": v for k, v in found.items()})
        lines.append({"deney": "H1_H2", "tur": kind, "seviye": level, **ap, "tespit": len(found["scores"]),
                      "tek_esik": measure(found, single, False), "mondrian": measure(found, mondrian, True)})

    for kind in experiment["kinds"]:
        for level in experiment["levels"]:
            add(kind, level, data["test"] if level == 0 else collect_split("test", kind, level))
    for a in experiment["alpha_listesi"]:
        rules = {
            "kalibrasyonsuz": -np.inf,
            "sabit_0.5": 0.5,
            "val_ayarli": empirical_threshold(data["val"][0], a),
            "konformal": calibrate(calib["scores"], calib["losses"], a, units=calib["units"]).for_group(None),
        }
        for name, limit in rules.items():
            rule = Threshold(a, {MARGINAL: GroupThreshold(float(limit), 0)})
            lines.append({"deney": "H4", "alpha": a, "yontem": name, "esik": str(limit),
                          **measure(data["test"][0], rule, False)})
    for name in ("val", "calib"):
        dump.update({f"{name}/{k}": v for k, v in data[name][0].items()})

    (out / "sonuc.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in lines), encoding="utf-8", newline="\n")
    np.savez_compressed(out / "tespitler.npz", **dump)
    (out / "kimlik.json").write_text(
        json.dumps({**identity.to_dict(), "sure_s": round(time.time() - started)}, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n")
    print(f"{len(lines)} satir -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
