"""Ablasyon kollarini ASIL OLCUTLE kiyasla: boyuta gore recall.

Neden mAP50 yetmez. Projenin olculen zaafi tek bir yerde: Insan KUCUK
kovada recall 0,284 (orta kovada 0,697), ve Insan kutularinin %90'i o
kovada. Butun mAP50 icinde bu sayi erir gider; bir kol kucuk kovayi
duzeltmeden mAP50'yi yukseltebilir ve biz de yanlis kolu secmis oluruz.
Bu yuzden her kol dogrudan kucuk-kova recall'u ile kiyaslanir.

Gurultu tabani: AB-7'nin uc tohumlu tekrarlarindan olculdu, mAP50'de
2 sigma = 0,0111. Bunun altinda kalan fark "iyilestirme" diye yazilmaz.
Bkz. runs/degerlendirme/tohum_gurultusu.json ve sekil11.

COCO kova tanimi: kucuk < 32^2, orta 32^2-96^2, buyuk > 96^2.

Kullanim:
    py scripts/ablasyon_karsilastir.py                      # bulunan tum kollar
    py scripts/ablasyon_karsilastir.py --kol ab18_nwdatayici_o0.5_C18.83
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "scripts"))
from boyut_ve_esik_analizi import gercekleri_oku, iou, kova_adi  # noqa: E402

TEST = KOK / "data/processed/yolo/visdrone_test/dataset.yaml"
SINIF = {0: "Tasit", 1: "Insan", 2: "UAP", 3: "UAI"}
IOU_ESIGI = 0.5
GUVEN = 0.25

# Ultralytics "project" yolunu kendi runs_dir'ine gore cozdugu icin
# agirliklar beklenmedik bir derinlikte cikabiliyor; yolu varsaymayiz.
ADAY_KOK = ["logs/train", "runs/detect/logs/train", "runs/detect/runs/detect/logs/train"]
KONTROL = "ab3_yolo11n_50"


def agirlik_bul(kosu: str) -> Path | None:
    for k in ADAY_KOK:
        p = KOK / k / kosu / "weights" / "best.pt"
        if p.exists():
            return p
    return None


# AB-7 kollari SENTETIK cesitlilik deneyinin kollari: baska veriyle egitildiler.
# Ayni tabloda gostermek elma-armut kiyasi olur, o yuzden varsayilan olarak
# disarida birakilir. --kol ile acikca istenirse yine olculur.
DISLANAN_ONEK = ("ab7_",)


def kollari_bul() -> list[str]:
    ad = set()
    for k in ADAY_KOK:
        d = KOK / k
        if d.is_dir():
            ad |= {p.name for p in d.iterdir()
                   if (p / "weights" / "best.pt").exists()
                   and not p.name.startswith(DISLANAN_ONEK)}
    return sorted(ad)


def kova_recall(model, gercek: dict, imgsz: int, device: str) -> dict:
    """Her sinif x kova icin yakalanan gercek kutu orani.

    Eslestirme acgozlu: her gercek kutu, ayni siniftan IoU >= 0,5 olan bir
    tahminle eslesirse yakalanmis sayilir. AP degil recall olcuyoruz --
    daha mutevazi ama kendi kodumuzla ucdan uca dogrulanabilir bir sayi.
    """
    goruntu_kok = KOK / "data/processed/yolo/visdrone_test/images/test"
    toplam: dict = defaultdict(int)
    yakalanan: dict = defaultdict(int)

    adlar = sorted(gercek)
    for i in range(0, len(adlar), 16):
        kume = adlar[i:i + 16]
        yollar = [str(goruntu_kok / f"{a}.jpg") for a in kume]
        sonuc = model.predict(yollar, imgsz=imgsz, conf=GUVEN, device=device,
                              verbose=False)
        for ad, r in zip(kume, sonuc, strict=True):
            tahmin = [(int(c), tuple(float(v) for v in b))
                      for c, b in zip(r.boxes.cls.tolist(),
                                      r.boxes.xyxy.tolist(), strict=True)]
            kullanildi = [False] * len(tahmin)
            for s, kutu in gercek[ad]:
                alan = (kutu[2] - kutu[0]) * (kutu[3] - kutu[1])
                anahtar = (SINIF.get(s, str(s)), kova_adi(alan))
                toplam[anahtar] += 1
                en_iyi, en_i = 0.0, -1
                for j, (ts, tk) in enumerate(tahmin):
                    if kullanildi[j] or ts != s:
                        continue
                    v = iou(kutu, tk)
                    if v > en_iyi:
                        en_iyi, en_i = v, j
                if en_iyi >= IOU_ESIGI:
                    kullanildi[en_i] = True
                    yakalanan[anahtar] += 1

    return {f"{a}/{b}": {"toplam": toplam[(a, b)],
                         "yakalanan": yakalanan[(a, b)],
                         "recall": round(yakalanan[(a, b)] / toplam[(a, b)], 4)}
            for (a, b) in sorted(toplam)}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--kol", action="append", default=None,
                   help="belirtilmezse bulunan tum kollar")
    a.add_argument("--imgsz", type=int, default=640)
    a.add_argument("--device", default="0")
    a.add_argument("--cikti", type=Path,
                   default=KOK / "runs/degerlendirme/ablasyon_kovalar.json")
    ns = a.parse_args()

    from ultralytics import YOLO

    kollar = ns.kol or kollari_bul()
    if not kollar:
        print("kol bulunamadi")
        return 1
    print(f"{len(kollar)} kol: {', '.join(kollar)}")

    gercek = gercekleri_oku()
    print(f"test kumesi: {len(gercek)} goruntu")

    eski = {}
    if ns.cikti.exists():
        eski = json.loads(ns.cikti.read_text(encoding="utf-8")).get("kollar", {})

    sonuc = dict(eski)
    for ad in kollar:
        if ad in sonuc:
            print(f"{ad}: onceden olculmus, atlaniyor")
            continue
        p = agirlik_bul(ad)
        if p is None:
            print(f"{ad}: agirlik yok, atlandi")
            continue
        print(f"{ad}: olculuyor...")
        m = YOLO(str(p))
        v = m.val(data=str(TEST), imgsz=ns.imgsz, device=ns.device,
                  verbose=False, plots=False)
        sonuc[ad] = {
            "map50": round(float(v.box.map50), 4),
            "map50_95": round(float(v.box.map), 4),
            "kovalar": kova_recall(m, gercek, ns.imgsz, ns.device),
        }
        ns.cikti.parent.mkdir(parents=True, exist_ok=True)
        ns.cikti.write_text(json.dumps({"kollar": sonuc}, indent=2,
                                       ensure_ascii=False), encoding="utf-8")

    esik = json.loads((KOK / "runs/degerlendirme/tohum_gurultusu.json")
                      .read_text(encoding="utf-8"))["iki_sigma"]
    k = sonuc.get(KONTROL, {})
    k_map = k.get("map50")
    k_kucuk = k.get("kovalar", {}).get("Insan/kucuk", {}).get("recall")

    print()
    print(f"{'kol':34s} {'mAP50':>7s} {'fark':>8s}  {'Insan/kucuk':>11s} {'fark':>8s}")
    print("-" * 76)
    for ad in sorted(sonuc):
        d = sonuc[ad]
        ku = d["kovalar"].get("Insan/kucuk", {}).get("recall")
        fm = f"{d['map50'] - k_map:+.4f}" if k_map is not None else "-"
        fk = f"{ku - k_kucuk:+.4f}" if (k_kucuk is not None and ku is not None) else "-"
        isaret = ""
        if k_map is not None and abs(d["map50"] - k_map) < esik and ad != KONTROL:
            isaret = "  (gurultu icinde)"
        print(f"{ad:34s} {d['map50']:7.4f} {fm:>8s}  "
              f"{(ku if ku is not None else float('nan')):11.4f} {fk:>8s}{isaret}")
    print()
    print(f"gurultu esigi (mAP50, 2 sigma): {esik:.4f}")
    print(f"yazildi: {ns.cikti}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
