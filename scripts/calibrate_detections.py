"""Gercek tespitlerle konformal esik: calib'de turetilir, test'te BIR KEZ olculur.

Ornek   : hattin guven esigini (0,25) gecen her tespit kutusu
Puan    : modelin guveni
Kayip   : 1 = etiketle eslesmeyen tespit (IoU < 0,5 ya da yanlis sinif)
Birim   : cekim dizisi (docs/veri_bolunmesi.md)
Grup    : goruntu puani IYI / ORTA / ZAYIF. Tek tek fotografta geometri ve takip olculemez;
          `tespit_guveni` puanla ayni bilgi oldugu ve siniri ayarlanmadigi icin disaridadir.

Yontemler: esiksiz, tek esik, gruba kosullu (Mondrian). Bozulmus test, kalibrasyonun temiz
goruntuyle yapilip kosulun degistigi durumu gosterir; garanti orada gecerli DEGILDIR.

Kullanim:
    python scripts/calibrate_detections.py --from-experiment runs/experiments/h1_h2_h4/tespitler.npz \
        --dump data/processed/konformal_tespitler.npz \
        --out-json docs/konformal_gercek.json --out-threshold config/detection_threshold.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.degradation import KINDS, degrade  # noqa: E402
from uav_perception.detection.detector import DetectorConfig, ObjectDetector  # noqa: E402
from uav_perception.reliability.conformal import calibrate, evaluate  # noqa: E402
from uav_perception.reliability.detection_risk import (  # noqa: E402
    false_positive_losses,
    read_ignored_regions,
)
from uav_perception.reliability.evidence import FrameContext, collect, load_limits  # noqa: E402

GRADES = ("IYI", "ORTA", "ZAYIF")
FIELDS = ("scores", "losses", "groups", "units")


def image_grade(score: float) -> str:
    return "IYI" if score >= 2 / 3 else "ORTA" if score >= 1 / 3 else "ZAYIF"


def run(detector, items, raw: Path, labels: dict, limits, kind: str | None, level: int) -> dict[str, np.ndarray]:
    rows: list[tuple[float, float, str, str]] = []
    for index, item in enumerate(items):
        image = cv2.imread(str(raw / "images" / item["file"]))
        if kind is not None:
            image = degrade(image, kind, level, seed=index)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        grade = image_grade(collect(FrameContext(gray=gray, detections=[]), limits).to_dimensions()[0])
        found = detector.detect(image)
        stem = Path(item["file"]).stem
        truth = labels.get(stem, [])
        keys = ("top_left_x", "top_left_y", "bottom_right_x", "bottom_right_y")
        scores = np.array([d.confidence for d in found])
        losses = false_positive_losses(
            np.array([[getattr(d.box, k) for k in keys] for d in found], float).reshape(-1, 4),
            np.array([int(d.cls) for d in found]),
            scores,
            np.array([[t[k] for k in keys] for t in truth], float).reshape(-1, 4),
            np.array([t["cls"] for t in truth]),
            read_ignored_regions(raw / "annotations" / f"{stem}.txt"),
        )
        rows += [(s, v, grade, item["sequence"]) for s, v in zip(scores, losses) if not np.isnan(v)]
    s, v, g, u = zip(*rows)
    return {"scores": np.array(s), "losses": np.array(v), "groups": np.array(g), "units": np.array(u)}


def report(data: dict, threshold, grouped: bool, mask=None) -> dict | None:
    mask = np.ones(len(data["scores"]), bool) if mask is None else mask
    if not mask.any():
        return None
    r = evaluate(
        data["scores"][mask], data["losses"][mask], threshold,
        data["groups"][mask] if grouped else None, data["units"][mask],
    )
    return {"risk": r.risk, "secici_risk": r.selective_risk, "cekinme": r.abstention_rate,
            "dizi": r.n_units, "tespit": int(mask.sum())}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", help="varsayilan: config/default.yaml")
    parser.add_argument("--from-experiment", help="run_experiment.py tespitler.npz; cikarim yinelenmez")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--manifest", default="data/splits/visdrone.json")
    parser.add_argument("--raw", default="data/raw/VisDrone2019-DET-test-dev")
    parser.add_argument("--labels", default="data/processed/visdrone_testdev_4class/labels_4class.json")
    parser.add_argument("--limits", default="config/evidence_limits.json")
    parser.add_argument("--calib-split", default="calib")
    parser.add_argument("--test-split", default="test")
    parser.add_argument("--alpha", type=float, default=0.10)
    parser.add_argument("--level", type=int, default=3, help="bozulmus test siddeti")
    parser.add_argument("--max-images", type=int, help="yalniz kod denemesi icin")
    parser.add_argument("--dump", help="her tespitin puan/kayip/grup/dizi kaydi (npz); egri icin")
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-threshold", required=True)
    args = parser.parse_args()

    splits = json.loads(Path(args.manifest).read_text(encoding="utf-8"))["splits"]
    labels = json.loads(Path(args.labels).read_text(encoding="utf-8"))
    limits = load_limits(args.limits)
    raw = Path(args.raw)
    calib_items, test_items = (splits[n][: args.max_images] for n in (args.calib_split, args.test_split))
    if args.from_experiment:
        with np.load(args.from_experiment) as z:
            saved = {k: z[k] for k in z.files}

        def test_condition(kind, level):
            return {k: saved[f"{kind or KINDS[0]}{level}/{k}"] for k in FIELDS}

        calib = {k: saved[f"calib/{k}"] for k in FIELDS}
    else:
        system = yaml.safe_load((ROOT / "config" / "default.yaml").read_text(encoding="utf-8"))["detection"]
        detector = ObjectDetector(DetectorConfig(
            model_path=args.model or system["model_path"], conf_threshold=system["conf_threshold"],
            device=args.device, imgsz=system["imgsz"], max_det=system["max_det"],
            tile_grid=tuple(system["tile_grid"]) if system["tile_inference"] else None,
            iou_merge_threshold=system["iou_merge_threshold"],
        ))

        def test_condition(kind, level):
            return run(detector, test_items, raw, labels, limits, kind, level)

        calib = run(detector, calib_items, raw, labels, limits, None, 0)
    single = calibrate(calib["scores"], calib["losses"], args.alpha, units=calib["units"])
    mondrian = calibrate(calib["scores"], calib["losses"], args.alpha, calib["groups"], calib["units"])
    no_threshold = calibrate([0.5], [0.0], 0.99)  # -inf: her tespiti kabul et
    methods = {"esiksiz": (no_threshold, False), "tek_esik": (single, False), "mondrian": (mondrian, True)}

    result = {
        "alpha": args.alpha,
        "esikler": {
            "tek_esik": {g: [str(t.value), t.n_units] for g, t in single.groups.items()},
            "mondrian": {g: [str(t.value), t.n_units] for g, t in mondrian.groups.items()},
        },
        "sonuclar": {},
    }
    conditions = [("calib", calib)]
    for kind in (None, *KINDS):
        name = "test_temiz" if kind is None else f"test_{kind}{args.level}"
        conditions.append((name, test_condition(kind, 0 if kind is None else args.level)))
    if args.dump:
        np.savez_compressed(args.dump, **{f"{n}/{k}": v for n, d in conditions for k, v in d.items()})
    for name, data in conditions:
        entry = {}
        for method, (threshold, grouped) in methods.items():
            entry[method] = {"hepsi": report(data, threshold, grouped)}
            for grade in GRADES:
                entry[method][grade] = report(data, threshold, grouped, data["groups"] == grade)
        result["sonuclar"][name] = entry
        print(f"\n{name}")
        for method, groups in entry.items():
            for group, r in groups.items():
                if r:
                    print(f"  {method:<9}{group:<6} risk {r['risk']:.3f}  secici {r['secici_risk']:.3f}  "
                          f"cekinme %{r['cekinme'] * 100:.0f}  dizi {r['dizi']}  tespit {r['tespit']}")
    print("\nesikler:", json.dumps(result["esikler"]))
    mondrian.save(args.out_threshold)
    Path(args.out_json).write_text(json.dumps(result, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
