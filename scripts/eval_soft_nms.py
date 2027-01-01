"""AB-24: Soft-NMS'i dagitilan modelde olcer (EGITIM YOK).

Ayni agirlik, ayni veri, tek fark NMS. Once sert NMS (kontrol), sonra
Soft-NMS. Gerekce ve uygulama notu:
src/uav_perception/detection/soft_nms.py

SESSIZ BASARISIZLIK. Yama ultralytics'in nms_boxes'ini degistiriyor;
tutmazsa iki olcum de sert NMS ile kosar ve aralarinda fark cikmaz --
"Soft-NMS fark etmedi" diye yanlis rapor ederdik. Bu yuzden yama cagri
sayaci tutuyor ve sifirsa betik hata ile cikiyor.

SIGMA TARAMASI. Tek sigma degerinde olcup "Soft-NMS zarar verir" demek,
AB-20'de yapilan hatanin aynisi olur (tek ayarda olcup mahkum etmek).
--sigma virgulle ayrilmis liste alir: kontrol bir kez olculur, her sigma
icin ayri Soft-NMS olcumu yapilir.

TUTULAN KUTU SAYACI. Soft-NMS kutu silmez, skorunu dusurur; o yuzden sert
NMS'ten cok daha fazla kutu dondurur. Kutu sayisini her iki kolda da
sayiyoruz ki cokusun sebebi tahmin degil olcum olsun.

Kullanim:
    py scripts/eval_soft_nms.py --sigma 0.5,1.0,2.0
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))

SAYAC = {"cagri": 0}
ISTAT: dict[str, dict[str, int]] = {}


def olc(model_yolu: str, data: str, imgsz: int, max_det: int,
        device: str, ad: str) -> dict:
    from ultralytics import YOLO

    # workers=0: bu makinede ayri veri yukleme surecleri guvenilir degil.
    # 2 Ocak gecesi sigma taramasi sigma=0,5 kolunu bitirdikten sonra
    # "DataLoader worker exited unexpectedly" ile dustu; ayni hata temiz
    # gecikme olcumunu ve AB-23 egitimini de dusurmustu. Degerlendirmede
    # veri yuklemeyi ana surece almak isin tamamlanmasini garanti ediyor.
    r = YOLO(model_yolu).val(
        data=data, imgsz=imgsz, max_det=max_det, conf=0.001, device=device,
        verbose=False, plots=False, project=str(KOK / "runs/degerlendirme"),
        name=ad, exist_ok=True, workers=0)
    d = {"mAP50": float(r.box.map50), "mAP50_95": float(r.box.map)}
    for i, ap in enumerate(r.box.ap50.tolist()):
        d[f"sinif{i}_mAP50"] = float(ap)
    return d


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--model", default=str(KOK / "models/yolo11n_visdrone_v3.pt"))
    a.add_argument("--data", default=str(KOK / "data/processed/yolo/visdrone_test/dataset.yaml"))
    a.add_argument("--imgsz", type=int, default=1600)
    a.add_argument("--max-det", type=int, default=1500)
    a.add_argument("--device", default="0")
    a.add_argument("--sigma", default="0.5",
                   help="tek deger ya da virgulle ayrilmis liste: 0.5,1.0,2.0")
    a.add_argument("--skor-esigi", type=float, default=0.001)
    ns = a.parse_args()

    sigmalar = [float(p) for p in str(ns.sigma).split(",") if p.strip()]
    import ultralytics.utils.nms as un
    ozgun_nms = un.nms_boxes

    def sayan(boxes, scores, iou, rotated=False):
        i = ozgun_nms(boxes, scores, iou, rotated=rotated)
        d = ISTAT.setdefault("sert", {"cagri": 0, "kutu": 0})
        d["cagri"] += 1
        d["kutu"] += len(i)
        return i

    un.nms_boxes = sayan
    print("[AB-24] kontrol olcumu (sert NMS)...", flush=True)
    kontrol = olc(ns.model, ns.data, ns.imgsz, ns.max_det, ns.device, "snms_kontrol")
    sert = ISTAT.get("sert", {"cagri": 0, "kutu": 0})
    kontrol["kutu_ortalama"] = sert["kutu"] / max(sert["cagri"], 1)
    print(f"  sert NMS : mAP50={kontrol['mAP50']:.4f} "
          f"(goruntu basi {kontrol['kutu_ortalama']:.0f} kutu)", flush=True)

    from uav_perception.detection.soft_nms import soft_nms

    kollar = []
    for sg in sigmalar:
        anahtar = f"soft{sg}"

        def yamali(boxes, scores, iou, rotated=False, _sg=sg, _ad=anahtar):
            SAYAC["cagri"] += 1
            i = soft_nms(boxes, scores, sigma=_sg, skor_esigi=ns.skor_esigi)
            d = ISTAT.setdefault(_ad, {"cagri": 0, "kutu": 0})
            d["cagri"] += 1
            d["kutu"] += len(i)
            return i

        un.nms_boxes = yamali
        onceki = SAYAC["cagri"]
        print(f"[AB-24] Soft-NMS sigma={sg} olculuyor...", flush=True)
        yumusak = olc(ns.model, ns.data, ns.imgsz, ns.max_det, ns.device,
                      f"snms_soft_{sg}")
        if SAYAC["cagri"] == onceki:
            print(f"YAMA TUTMADI (sigma={sg}) -- sert NMS ile kostu",
                  file=sys.stderr)
            return 2
        st = ISTAT[anahtar]
        yumusak["kutu_ortalama"] = st["kutu"] / max(st["cagri"], 1)
        yumusak["sigma"] = sg
        yumusak["fark_mAP50"] = yumusak["mAP50"] - kontrol["mAP50"]
        yumusak["kutu_kat"] = yumusak["kutu_ortalama"] / max(kontrol["kutu_ortalama"], 1)
        kollar.append(yumusak)
        print(f"  sigma={sg}: mAP50={yumusak['mAP50']:.4f} "
              f"({yumusak['fark_mAP50']:+.4f}), goruntu basi "
              f"{yumusak['kutu_ortalama']:.0f} kutu "
              f"({yumusak['kutu_kat']:.1f} kat)", flush=True)

    un.nms_boxes = ozgun_nms

    sonuc = {
        "sert_nms": kontrol,
        "soft_nms_kollari": kollar,
        "sigmalar": sigmalar,
        "nms_cagri": SAYAC["cagri"],
        "imgsz": ns.imgsz,
        "max_det": ns.max_det,
        "skor_esigi": ns.skor_esigi,
    }
    (KOK / "runs/degerlendirme").mkdir(parents=True, exist_ok=True)
    (KOK / "runs/degerlendirme/soft_nms_tarama.json").write_text(
        json.dumps(sonuc, indent=2, ensure_ascii=False), encoding="utf-8")
    print()
    print(f"{'kol':12}{'mAP50':>9}{'fark':>10}{'kutu/goruntu':>14}")
    print(f"{'sert NMS':12}{kontrol['mAP50']:9.4f}{'--':>10}"
          f"{kontrol['kutu_ortalama']:14.0f}")
    for k in kollar:
        print(f"{'sigma ' + str(k['sigma']):12}{k['mAP50']:9.4f}"
              f"{k['fark_mAP50']:+10.4f}{k['kutu_ortalama']:14.0f}")
    print(f"[AB-24] dogrulama: NMS yamasi {SAYAC['cagri']} kez cagrildi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
