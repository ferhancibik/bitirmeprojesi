"""Nesne boyutuna gore basarim ve guven esigi taramasi.

Neden kendi eslestiricimiz: pycocotools bu makinede yok ve faster-coco-eval
Uygulama Denetimi ilkesi tarafindan engellendi. Burada hesaplanan sey AP degil,
dogrudan dogrulanabilir iki sey: IoU >= 0,5 esiginde yakalanan gercek kutu
orani (recall) ve esige gore precision/recall/F1 egrisi. Daha mutevazi ama
kendi kodumuzla ucdan uca dogrulanabilir.

COCO olcut tanimi kullanilir: kucuk < 32^2 piksel, orta 32^2-96^2, buyuk > 96^2.

Kullanim:
    py scripts/boyut_ve_esik_analizi.py
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from PIL import Image

KOK = Path(__file__).resolve().parents[1]
TAHMIN = KOK / "runs" / "degerlendirme" / "sistem_test" / "predictions.json"
KUME = KOK / "data" / "processed" / "yolo" / "visdrone_test"
CIKTI = KOK / "runs" / "degerlendirme" / "boyut_esik.json"

SINIF = {0: "Tasit", 1: "Insan", 2: "UAP", 3: "UAI"}
KOVA = [("kucuk", 0, 32 ** 2), ("orta", 32 ** 2, 96 ** 2), ("buyuk", 96 ** 2, float("inf"))]
IOU_ESIGI = 0.5


def kova_adi(alan: float) -> str:
    for ad, alt, ust in KOVA:
        if alt <= alan < ust:
            return ad
    return "buyuk"


def iou(a, b) -> float:
    """a, b: (x1, y1, x2, y2)."""
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    if x2 <= x1 or y2 <= y1:
        return 0.0
    kesisim = (x2 - x1) * (y2 - y1)
    aa = (a[2] - a[0]) * (a[3] - a[1])
    bb = (b[2] - b[0]) * (b[3] - b[1])
    return kesisim / (aa + bb - kesisim)


def gercekleri_oku() -> dict[str, list]:
    """YOLO etiketlerini piksel koordinatina cevirir."""
    gercek: dict[str, list] = {}
    etiket_kok = KUME / "labels" / "test"
    goruntu_kok = KUME / "images" / "test"
    for et in sorted(etiket_kok.glob("*.txt")):
        gor = goruntu_kok / f"{et.stem}.jpg"
        if not gor.exists():
            continue
        with Image.open(gor) as im:
            G, Y = im.size
        kutular = []
        for satir in et.read_text(encoding="utf-8").splitlines():
            p = satir.split()
            if len(p) != 5:
                continue
            s, cx, cy, w, h = int(p[0]), *map(float, p[1:])
            kutular.append((s, ((cx - w / 2) * G, (cy - h / 2) * Y,
                                (cx + w / 2) * G, (cy + h / 2) * Y)))
        gercek[et.stem] = kutular
    return gercek


def main() -> int:
    print("gercek etiketler okunuyor...")
    gercek = gercekleri_oku()
    toplam_gercek = sum(len(v) for v in gercek.values())
    print(f"  {len(gercek)} goruntu, {toplam_gercek} gercek kutu")

    print("tahminler okunuyor...")
    ham = json.loads(TAHMIN.read_text(encoding="utf-8"))
    tahmin: dict[str, list] = defaultdict(list)
    for t in ham:
        x, y, w, h = t["bbox"]
        tahmin[t["image_id"]].append(
            (t["category_id"] - 1, (x, y, x + w, y + h), t["score"]))
    print(f"  {len(ham)} tahmin")

    # --- Esik taramasi: her esikte TP/FP/FN say ---
    esikler = [round(0.05 * i, 2) for i in range(1, 19)]
    tarama = []
    for esik in esikler:
        tp = fp = 0
        for gid, gkutular in gercek.items():
            secili = sorted((t for t in tahmin.get(gid, []) if t[2] >= esik),
                            key=lambda t: -t[2])
            kullanilmis = set()
            for sinif, kutu, _ in secili:
                en_iyi, en_iyi_i = 0.0, -1
                for i, (gs, gk) in enumerate(gkutular):
                    if i in kullanilmis or gs != sinif:
                        continue
                    v = iou(kutu, gk)
                    if v > en_iyi:
                        en_iyi, en_iyi_i = v, i
                if en_iyi >= IOU_ESIGI:
                    kullanilmis.add(en_iyi_i)
                    tp += 1
                else:
                    fp += 1
        fn = toplam_gercek - tp
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        tarama.append({"esik": esik, "precision": p, "recall": r, "f1": f1,
                       "tp": tp, "fp": fp, "fn": fn})
        print(f"  esik {esik:.2f}  P {p:.3f}  R {r:.3f}  F1 {f1:.3f}")

    # --- Boyut kirilimi: en iyi F1 esiginde ---
    en_iyi = max(tarama, key=lambda d: d["f1"])
    esik = en_iyi["esik"]
    print(f"\nen iyi F1 esigi: {esik}  (F1 {en_iyi['f1']:.3f})")

    sayac: dict = defaultdict(lambda: {"gercek": 0, "yakalanan": 0})
    for gid, gkutular in gercek.items():
        secili = sorted((t for t in tahmin.get(gid, []) if t[2] >= esik),
                        key=lambda t: -t[2])
        kullanilmis = set()
        eslesen = set()
        for sinif, kutu, _ in secili:
            ei, eii = 0.0, -1
            for i, (gs, gk) in enumerate(gkutular):
                if i in kullanilmis or gs != sinif:
                    continue
                v = iou(kutu, gk)
                if v > ei:
                    ei, eii = v, i
            if ei >= IOU_ESIGI:
                kullanilmis.add(eii)
                eslesen.add(eii)
        for i, (gs, gk) in enumerate(gkutular):
            alan = (gk[2] - gk[0]) * (gk[3] - gk[1])
            anahtar = (SINIF.get(gs, str(gs)), kova_adi(alan))
            sayac[anahtar]["gercek"] += 1
            if i in eslesen:
                sayac[anahtar]["yakalanan"] += 1

    boyut = []
    print("\nboyuta gore yakalama orani (recall):")
    for (sinif, kova), v in sorted(sayac.items()):
        r = v["yakalanan"] / v["gercek"] if v["gercek"] else 0.0
        boyut.append({"sinif": sinif, "kova": kova, "gercek": v["gercek"],
                      "yakalanan": v["yakalanan"], "recall": r})
        print(f"  {sinif:6s} {kova:6s}  {v['yakalanan']:6d}/{v['gercek']:6d}  = {r:.3f}")

    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    CIKTI.write_text(json.dumps(
        {"iou_esigi": IOU_ESIGI, "en_iyi_f1_esigi": esik,
         "toplam_gercek": toplam_gercek, "tarama": tarama, "boyut": boyut},
        indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nyazildi: {CIKTI.relative_to(KOK)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
