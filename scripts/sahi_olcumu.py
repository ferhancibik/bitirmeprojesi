"""SAHI dilimlemenin GERCEK bedelini ve kazancini olcer.

Neden: literatur taramasinda "SAHI butceyi oldurur" yazdik, ama bu akil
yurutmeydi, olcum degildi. Bu projenin tavri olcmek. Burada ayni goruntu
altkumesinde iki sey yan yana olculur:
  - duz cikarim: sure ve yakalanan gercek kutu sayisi
  - SAHI dilimleme: ayni ikisi
Boylece "kac ms'ye kac recall aliyoruz" sorusu sayiyla cevaplanir.

Olcum CPU'da yapilir, cunku sistemin hedef donanimi CPU.

Kullanim:
    py scripts/sahi_olcumu.py --n 40
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from PIL import Image

KOK = Path(__file__).resolve().parents[1]
KUME = KOK / "data" / "processed" / "yolo" / "visdrone_test"
MODEL = KOK / "models" / "yolo11n_visdrone_v3.pt"
CIKTI = KOK / "runs" / "degerlendirme" / "sahi_olcumu.json"
IOU_ESIGI = 0.5
GUVEN = 0.35  # boyut analizinde bulunan F1 tepe esigi


def iou(a, b) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    if x2 <= x1 or y2 <= y1:
        return 0.0
    k = (x2 - x1) * (y2 - y1)
    return k / ((a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - k)


def gercek_oku(etiket: Path, G: int, Y: int) -> list:
    kutular = []
    if not etiket.exists():
        return kutular
    for s in etiket.read_text(encoding="utf-8").splitlines():
        p = s.split()
        if len(p) != 5:
            continue
        c, cx, cy, w, h = int(p[0]), *map(float, p[1:])
        kutular.append((c, ((cx-w/2)*G, (cy-h/2)*Y, (cx+w/2)*G, (cy+h/2)*Y)))
    return kutular


def yakalanan(tahminler: list, gercekler: list) -> int:
    """Kac gercek kutu IoU>=0,5 ile eslesti (acgozlu, skora gore sirali)."""
    kullanilmis, n = set(), 0
    for sinif, kutu, _ in sorted(tahminler, key=lambda t: -t[2]):
        ei, eii = 0.0, -1
        for i, (gs, gk) in enumerate(gercekler):
            if i in kullanilmis or gs != sinif:
                continue
            v = iou(kutu, gk)
            if v > ei:
                ei, eii = v, i
        if ei >= IOU_ESIGI:
            kullanilmis.add(eii)
            n += 1
    return n


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--n", type=int, default=40, help="olculecek goruntu sayisi")
    a.add_argument("--imgsz", type=int, default=1600)
    ns = a.parse_args()

    from sahi import AutoDetectionModel
    from sahi.predict import get_sliced_prediction
    from ultralytics import YOLO

    goruntuler = sorted((KUME / "images" / "test").glob("*.jpg"))[:ns.n]
    print(f"{len(goruntuler)} goruntu, CPU, guven {GUVEN}, imgsz {ns.imgsz}")

    duz_model = YOLO(str(MODEL))
    # image_size ACIKCA verilir. Verilmezse SAHI model varsayilanini (640)
    # kullaniyor, bizim dedektorumuz ise her pencereyi 1600'de isliyordu;
    # o karsilastirma adil degildi ve bizim lehimize sapiyordu.
    sahi_model = AutoDetectionModel.from_pretrained(
        model_type="ultralytics", model_path=str(MODEL),
        confidence_threshold=GUVEN, device="cpu", image_size=ns.imgsz)

    toplam_gercek = 0
    duz_sure = duz_tutan = 0.0
    sahi_sure = sahi_tutan = 0.0
    duz_sure_l, sahi_sure_l = [], []

    for i, g in enumerate(goruntuler, 1):
        with Image.open(g) as im:
            G, Y = im.size
        gercekler = gercek_oku(KUME / "labels" / "test" / f"{g.stem}.txt", G, Y)
        toplam_gercek += len(gercekler)

        t0 = time.perf_counter()
        r = duz_model.predict(str(g), imgsz=ns.imgsz, conf=GUVEN,
                              device="cpu", verbose=False)[0]
        t1 = time.perf_counter()
        duz = [(int(c), tuple(float(v) for v in b), float(s))
               for c, b, s in zip(r.boxes.cls.tolist(),
                                  r.boxes.xyxy.tolist(), r.boxes.conf.tolist())]
        duz_sure_l.append(t1 - t0)
        duz_tutan += yakalanan(duz, gercekler)

        t0 = time.perf_counter()
        sr = get_sliced_prediction(
            str(g), sahi_model, slice_height=640, slice_width=640,
            overlap_height_ratio=0.2, overlap_width_ratio=0.2, verbose=0)
        t1 = time.perf_counter()
        sh = [(o.category.id, (o.bbox.minx, o.bbox.miny, o.bbox.maxx, o.bbox.maxy),
               o.score.value) for o in sr.object_prediction_list]
        sahi_sure_l.append(t1 - t0)
        sahi_tutan += yakalanan(sh, gercekler)

        if i % 10 == 0:
            print(f"  {i}/{len(goruntuler)}")

    duz_sure = sum(duz_sure_l) / len(duz_sure_l)
    sahi_sure = sum(sahi_sure_l) / len(sahi_sure_l)
    sonuc = {
        "goruntu": len(goruntuler), "toplam_gercek_kutu": toplam_gercek,
        "guven_esigi": GUVEN, "iou_esigi": IOU_ESIGI, "imgsz": ns.imgsz,
        "duz": {"ortalama_ms": duz_sure * 1000,
                "yakalanan": duz_tutan,
                "recall": duz_tutan / toplam_gercek if toplam_gercek else 0},
        "sahi": {"ortalama_ms": sahi_sure * 1000,
                 "yakalanan": sahi_tutan,
                 "recall": sahi_tutan / toplam_gercek if toplam_gercek else 0,
                 "dilim": "640x640, %20 ortusme"},
    }
    sonuc["sure_carpani"] = sahi_sure / duz_sure if duz_sure else 0
    sonuc["recall_farki"] = sonuc["sahi"]["recall"] - sonuc["duz"]["recall"]

    print(f"\nduz  : {duz_sure*1000:7.1f} ms  recall {sonuc['duz']['recall']:.3f}")
    print(f"SAHI : {sahi_sure*1000:7.1f} ms  recall {sonuc['sahi']['recall']:.3f}")
    print(f"sure {sonuc['sure_carpani']:.1f} kat, recall {sonuc['recall_farki']:+.3f}")

    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    CIKTI.write_text(json.dumps(sonuc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"yazildi: {CIKTI.relative_to(KOK)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
