"""AB-25: hayalet ureten gercek goruntuleri bulup sert negatif kumesi kurar.

NEDEN. Model gercek goruntulerde olmayan inis pisti goruyor; sinif basina
esik bunu 26'dan 14'e dusuruyor ama en kotusu (guven 0,904) esikten sag
cikiyor. Tanisi konuldu (docs/uap_uai_hayalet_tanisi.md): UAP ve UAI
basliklari en kaba olcekte birbirinin aynisi (kosinus benzerligi 0,998) ve
ikisi de tek bir sey ogrenmis -- "buyuk, duz, dikdortgen alan". Gercek
goruntude cati, otopark ve beton saha bu tanima uyuyor.

MEVCUT HATTA NE EKSIK. uap_finetune.yaml zaten "tekrar verisi" olarak gercek
VisDrone goruntuleri katiyor, ama bunlar RASTGELE negatif. Sert negatif,
modelin fiilen yanildigi goruntudur. Rastgele bir goruntu "burada UAP yok"
bilgisini zaten zayif tasir; modelin 0,9 guvenle yanildigi goruntu ise tam
olarak ogrenilmesi gereken karsi ornektir.

NE YAPAR. Dagitilan modeli gercek VisDrone egitim goruntulerinde kosturur,
UAP/UAI tahminlerini toplar ve en cok/en guvenli hayalet ureten goruntuleri
ayri bir kumeye kopyalar -- ETIKETLERI oldugu gibi, yani icinde UAP/UAI
etiketi olmadan. Boylece ince ayar sirasinda model ayni goruntude "burada
UAP YOK" gradyani alir.

DIKKAT: VisDrone egitim goruntulerinde gercek inis pisti bulunmadigini
varsayiyoruz. Bu varsayim veri kumesinin tanimindan geliyor (VisDrone sehir
trafigi etiketler, havacilik altyapisi etiketlemez) ve rapora varsayim
olarak yazilacak.

Kullanim:
    py scripts/sert_negatif_madenciligi.py --en-fazla 600
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
UAP, UAI = 2, 3


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--model", default=str(KOK / "models/yolo11n_visdrone_v3.pt"))
    a.add_argument("--kaynak", default=str(KOK / "data/processed/yolo/visdrone_4sinif/images/train"))
    a.add_argument("--cikti", default=str(KOK / "data/processed/sert_negatif"))
    a.add_argument("--guven", type=float, default=0.25)
    a.add_argument("--imgsz", type=int, default=1600)
    a.add_argument("--en-fazla", type=int, default=600)
    a.add_argument("--device", default="0")
    ns = a.parse_args()

    from ultralytics import YOLO

    kaynak = Path(ns.kaynak)
    goruntuler = sorted(p for p in kaynak.iterdir()
                        if p.suffix.lower() in {".jpg", ".png", ".jpeg"})
    print(f"taranacak goruntu: {len(goruntuler)}")

    model = YOLO(ns.model)
    bulgular: list[dict] = []
    for i in range(0, len(goruntuler), 16):
        obek = goruntuler[i:i + 16]
        for yol, r in zip(obek, model.predict(
                [str(p) for p in obek], imgsz=ns.imgsz, conf=ns.guven,
                device=ns.device, verbose=False)):
            sinif = r.boxes.cls.tolist()
            guven = r.boxes.conf.tolist()
            hayalet = [(int(c), float(g)) for c, g in zip(sinif, guven)
                       if int(c) in (UAP, UAI)]
            if hayalet:
                bulgular.append({
                    "goruntu": yol.name,
                    "sayi": len(hayalet),
                    "en_yuksek_guven": max(g for _, g in hayalet),
                    "uap": sum(1 for c, _ in hayalet if c == UAP),
                    "uai": sum(1 for c, _ in hayalet if c == UAI),
                })
        if (i // 16) % 25 == 0:
            print(f"  {i}/{len(goruntuler)}  hayaletli: {len(bulgular)}", flush=True)

    # En guvenli yanlislar once: ogrenilecek en cok sey onlarda.
    bulgular.sort(key=lambda b: (-b["en_yuksek_guven"], -b["sayi"]))
    secilen = bulgular[:ns.en_fazla]

    cikti = Path(ns.cikti)
    for alt in ("images/train", "labels/train"):
        (cikti / alt).mkdir(parents=True, exist_ok=True)
    etiket_kok = kaynak.parent.parent / "labels" / "train"
    for b in secilen:
        ad = b["goruntu"]
        shutil.copy2(kaynak / ad, cikti / "images/train" / ad)
        et = etiket_kok / (Path(ad).stem + ".txt")
        hedef = cikti / "labels/train" / (Path(ad).stem + ".txt")
        if et.exists():
            # Etiketi oldugu gibi aliyoruz: icinde UAP/UAI yok, olmamali da.
            satirlar = [s for s in et.read_text().splitlines()
                        if s.split() and int(s.split()[0]) not in (UAP, UAI)]
            hedef.write_text("\n".join(satirlar) + ("\n" if satirlar else ""))
        else:
            hedef.write_text("")

    ozet = {
        "taranan": len(goruntuler),
        "hayaletli_goruntu": len(bulgular),
        "secilen": len(secilen),
        "toplam_hayalet": sum(b["sayi"] for b in bulgular),
        "en_yuksek_guven": max((b["en_yuksek_guven"] for b in bulgular), default=0.0),
        "guven_esigi": ns.guven,
        "imgsz": ns.imgsz,
        "ilk_20": secilen[:20],
    }
    (KOK / "runs/degerlendirme").mkdir(parents=True, exist_ok=True)
    (KOK / "runs/degerlendirme/sert_negatif_ozet.json").write_text(
        json.dumps(ozet, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in ozet.items() if k != "ilk_20"},
                     indent=2, ensure_ascii=False))
    if not bulgular:
        print("HIC HAYALET BULUNMADI -- sert negatif kumesi kurulamadi")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
