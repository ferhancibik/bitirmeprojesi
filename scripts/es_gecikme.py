"""Es-gecikme model secimi: "hangi model" degil, "butcede hangi (model, cozunurluk)".

Neden bu olcum. Rapordaki hiz tablosu modelleri SABIT cozunurlukte kiyasliyor
(n@1600 33 ms / 0,594; s@1600 50 ms / 0,625) ve s butceyi astigi icin eleniyor.
Ama dagitimda sabit olan sey cozunurluk degil, 33 ms'lik GECIKME BUTCESI.
Daha buyuk bir model daha dusuk cozunurlukte ayni butceye sigabilir ve daha
iyi olabilir. Bu soru hic sorulmamisti.

Yeniden egitim gerekmez: cikarim cozunurlugu egitimden bagimsiz degistirilir.
Egitim/cikarim olcek uyumsuzlugunun bedeli de olcunun icinde cikar -- nitekim
SAHI dilimlerini 640'tan 1600'e buyutmek recall'u DUSURMUSTU, yani bedel
gercek.

Olculen: her kol icin GPU gecikmesi (isinma turu ATILIR) ve test mAP50.
Isinma neden onemli: ilk olculen kol model yukleme bedelini odeyip haksiz
yavas gorunuyor. Bu tuzaga bu projede bir kez dusuldu.

Kullanim:
    py scripts/es_gecikme.py --butce-ms 33
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
from ultralytics import YOLO

KOK = Path(__file__).resolve().parents[1]
TEST = KOK / "data/processed/yolo/visdrone_test/dataset.yaml"

KOLLAR = [
    ("yolo11n", "ab3_yolo11n_50"),
    ("yolo11n+P2", "m5_yolo11n_p2_50"),
    ("yolo11s", "ab2_yolo11s_50"),
    ("yolo11m", "ab3_yolo11m_50"),
]

# Ultralytics "project" yolunu kendi runs_dir'ine gore cozuyor, bu yuzden
# agirliklar logs/train/ yerine runs/detect/logs/train/ altinda cikabiliyor.
# Yolu varsaymak yerine adaylari sirayla deneriz.
ADAY_KOK = ["logs/train", "runs/detect/logs/train", "runs/detect/runs/detect/logs/train"]


def agirlik_bul(kosu: str) -> Path | None:
    for k in ADAY_KOK:
        p = KOK / k / kosu / "weights" / "best.pt"
        if p.exists():
            return p
    return None
COZUNURLUK = [640, 960, 1280, 1600]
# Sistem yapilandirmasiyla ayni: config/default.yaml detection.max_det.
# 300 ile olculmusse mAP tavanlaniyor -- test goruntulerinde 461 nesneye
# kadar var ve ultralytics bunu uyari olarak da soyluyor.
MAX_DET = 1000

# Surecte ilk olcum mu? (asagida, isinma turu sayisini belirler)
_ILK_OLCUM = True
GUVEN = 0.25


def gecikme_olc(model: YOLO, imgsz: int, device: str, n: int = 40) -> dict:
    """UCTAN UCA ortalama sure [ms]: on isleme + cikarim + NMS.

    Ilk surum yalnizca ham ileri gecisi (model.model(x)) ve SIFIR tensor
    olcuyordu. Iki yonden yaniltici oldugu fark edildi:
      - NMS disarida kaliyordu. P2 baslikli model cok daha fazla aday kutu
        uretir; NMS bedeli kollar arasinda esit degil, yani siralamayi
        degistirebilir.
      - Sifir tensorde hic tespit cikmaz, dolayisiyla NMS bedava gorunur.
    Simdi GERCEK test goruntuleri kullaniliyor ve ultralytics'in kendi
    sure dokumu (preprocess/inference/postprocess) toplaniyor. Sistemin
    odedigi sure budur; 33 ms butcesi de buna karsi anlamlidir.

    Isinma turlari olcume girmez: ilk olculen kol model yukleme bedelini
    odeyip haksiz yavas gorunuyordu, bu tuzaga bu projede bir kez dusuldu.
    """
    goruntu = sorted(
        str(q) for q in (KOK / "data/processed/yolo/visdrone_test/images/test").iterdir()
        if q.suffix.lower() in (".jpg", ".png"))
    # Surecteki ILK olcum daha uzun isinir. 6 goruntu CUDA baglami ve cudnn
    # autotune bedelini yutmaya yetmiyor: 2 Ocak 05:00'te ayni kol iki kez
    # olculunce 640 piksel okumasi 16,3 ve 11,6 ms cikti (4,7 ms fark), oysa
    # 960/1280/1600 okumalari 1 ms icinde tekrarlandi. Sapma her seferinde
    # surecte ILK olculen cozunurlukte; yani bu bir model ozelligi degil,
    # surec baslangici bedeli.
    global _ILK_OLCUM
    isinma_turu = 4 if _ILK_OLCUM else 1
    _ILK_OLCUM = False
    isinma, olcum = goruntu[:6], goruntu[6:6 + n]

    # DIKKAT: olcum kumesi HER CAGRIDA ayni goruntuler olmali. Isinmayi
    # uzatmak icin yeni goruntu almak (goruntu[24:24+n] gibi) olcum
    # penceresini kaydirir; baska goruntuler baska nesne sayisi, yani baska
    # postprocess suresi ve baska mAP demektir. Onun yerine AYNI 6 goruntu
    # birden cok kez gecirilir.
    for _tur in range(isinma_turu):             # ISINMA -- olcume girmez
        for g in isinma:
            model.predict(g, imgsz=imgsz, device=device, max_det=MAX_DET,
                          conf=GUVEN, verbose=False)
    if torch.cuda.is_available():
        torch.cuda.synchronize()

    top = {"preprocess": 0.0, "inference": 0.0, "postprocess": 0.0}
    for g in olcum:
        r = model.predict(g, imgsz=imgsz, device=device, max_det=MAX_DET,
                          conf=GUVEN, verbose=False)[0]
        for k in top:
            top[k] += float(r.speed.get(k, 0.0))
    k = len(olcum)
    d = {a: round(v / k, 2) for a, v in top.items()}
    d["toplam"] = round(sum(d.values()), 2)
    return d


def tutarlilik_bekcisi(sonuc: list[dict]) -> list[str]:
    """Ayni model icin cozunurluk arttikca sure de artmali.

    SESSIZ BASARISIZLIK BEKCISI. 1 Ocak 2027 olcumunde yolo11m 1280 pikselde
    960 pikselden HIZLI cikti (60,3 ms < 92,8 ms). Bu fiziksel olarak
    imkansiz: ayni model, daha cok piksel, daha az sure olamaz. Sebep
    olcumun paylasilan islemcide yapilmis olmasiydi. Boyle bir tablo
    sessizce rapora girmesin diye betik hata ile cikar.
    """
    ihlal: list[str] = []
    modeller: dict[str, list[dict]] = {}
    for k in sonuc:
        modeller.setdefault(k["model"], []).append(k)
    for ad, kollar in modeller.items():
        sirali = sorted(kollar, key=lambda k: k["imgsz"])
        for onceki, simdiki in zip(sirali, sirali[1:]):
            if simdiki["ms"] < onceki["ms"]:
                ihlal.append(
                    f"{ad}: {simdiki['imgsz']} px {simdiki['ms']:.1f} ms, "
                    f"{onceki['imgsz']} px {onceki['ms']:.1f} ms "
                    f"-- buyuk cozunurluk daha hizli gorunuyor"
                )
    return ihlal


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--butce-ms", type=float, default=33.0)
    a.add_argument("--device", default="0")
    a.add_argument("--cikti", type=Path,
                   default=KOK / "runs/degerlendirme/es_gecikme.json")
    # Tek kolu bastan olcmek icin. Olcum hijyen kontrolu bir kolu "kirli"
    # isaretlediginde butun tabloyu (16 satir, ~18 dk) yeniden olcmek yerine
    # yalnizca o kol tekrar olculebilir. Kolun BUTUN cozunurlukleri birlikte
    # olculur, cunku kirlilik testi cozunurluk-sure siralamasina bakiyor.
    a.add_argument("--kol", default="",
                   help="virgulle ayrilmis kol adlari; bos = hepsi")
    ns = a.parse_args()

    sonuc = []
    secili = [s.strip() for s in ns.kol.split(",") if s.strip()]
    kollar = [(k_ad, k_kosu) for k_ad, k_kosu in KOLLAR
              if not secili or k_ad in secili]
    if secili and not kollar:
        print("kol adi taninmadi. Gecerli adlar: "
              + ", ".join(k_ad for k_ad, _ in KOLLAR))
        return 2
    for ad, kosu in kollar:
        p = agirlik_bul(kosu)
        if p is None:
            print(f"ATLANDI {ad}: {kosu} agirligi bulunamadi")
            continue
        for imgsz in COZUNURLUK:
            model = YOLO(str(p))
            model.to(f"cuda:{ns.device}" if torch.cuda.is_available() else "cpu")
            sure = gecikme_olc(model, imgsz, ns.device)
            ms = sure["toplam"]
            # workers=0: veri yukleme ANA SURECTE yapilir.
            # Iki gerekce var. (1) Dayaniklilik: ayri worker surecleri bu
            # makinede iki kez "DataLoader worker exited unexpectedly" ile
            # coktu (AB-23 egitimi ve 2 Ocak gecesi temiz olcum) -- 15 GB RAM
            # paylasilirken baska bir Python sureci calisirsa worker oluyor.
            # (2) Dogruluk: olctugumuz sey model hizidir, veri yukleme degil;
            # worker sayisi olcume girmemeli.
            m = model.val(data=str(TEST), imgsz=imgsz, device=ns.device,
                          max_det=MAX_DET, conf=0.001, verbose=False,
                          plots=False, workers=0)
            kayit = {
                "model": ad, "imgsz": imgsz, "ms": ms, "sure_dokumu": sure,
                "map50": round(float(m.box.map50), 4),
                "map50_95": round(float(m.box.map), 4),
                "butceye_siger": ms <= ns.butce_ms,
            }
            # sinif bazinda (0 Tasit, 1 Insan)
            try:
                kayit["map50_insan"] = round(float(m.box.ap50[1]), 4)
            except Exception:
                pass
            sonuc.append(kayit)
            print(f"{ad:12s} @{imgsz:5d}  {ms:6.1f} ms "
                  f"(on {sure['preprocess']:.1f} + cik {sure['inference']:.1f} + "
                  f"NMS {sure['postprocess']:.1f})  mAP50 {kayit['map50']:.4f}"
                  f"  {'SIGAR' if kayit['butceye_siger'] else 'asiyor'}")

    ns.cikti.parent.mkdir(parents=True, exist_ok=True)
    ns.cikti.write_text(json.dumps(
        {"butce_ms": ns.butce_ms, "kollar": sonuc}, indent=2, ensure_ascii=False),
        encoding="utf-8")

    sigan = [k for k in sonuc if k["butceye_siger"]]
    print()
    if sigan:
        en = max(sigan, key=lambda k: k["map50"])
        print(f"{ns.butce_ms:g} ms butcesinde en iyi: "
              f"{en['model']} @{en['imgsz']} -> mAP50 {en['map50']:.4f} ({en['ms']:.1f} ms)")
    else:
        print("hicbir kol butceye sigmadi")
    print(f"yazildi: {ns.cikti}")

    ihlal = tutarlilik_bekcisi(sonuc)
    if ihlal:
        print()
        print("OLCUM KIRLI -- cozunurluk/sure siralamasi ters:")
        for satir in ihlal:
            print("  " + satir)
        print("Makine olcum sirasinda bos degildi. Bu tablo rapora GIRMEMELI;")
        print("olcumu hicbir is kosmazken tekrarla.")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
