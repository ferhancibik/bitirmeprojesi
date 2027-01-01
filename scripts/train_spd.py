"""AB-22: SPD-Conv kolu -- stride'li indirgeme yerine space-to-depth.

NEDEN. Gece kosan dort mudahale (AB-18/20/8/21) tek eksende toplanmisti:
atama ve kayip geometrisi, bir de veri. Dordu de gurultu bandini asmadi.
SPD-Conv bambaska bir eksen: MIMARI. Sunkara ve Luo (ECML PKDD 2022)
stride'li konvolusyonun ince ayrintiyi attigini ve bu kaybin en cok kucuk
nesnede acittigini gosterdi.

BIZIM SORUMUZ LITERATURDEKINDEN FARKLI. Yayinlar SPD-Conv'u sabit
cozunurlukte olcuyor. Bizim en guclu bulgumuz ise "parayi kapasiteye degil
cozunurluge harca" idi ve 33 ms butcesi altinda calisiyoruz. Bu yuzden
sordugumuz sey: **SPD-Conv, cozunurluk artisinin es-gecikme altinda ucuz
ikamesi mi?** Yani 640'ta SPD-Conv, 1600'un kazancinin ne kadarini
gecikmenin cok altinda veriyor?

NEDEN YALNIZ ERKEN KATMANLAR. SPDConv girdi kanalini dortledigi icin agirlik
dort katina cikar. Butun stride'li katmanlari degistirmek modeli sismanlatir
ve gecikme butcesini patlatir. Kucuk nesne P3 basligindan cikiyor; oraya
giden yol ilk uc indirgemeden (0, 1, 3) geciyor. Gec katmanlar (5, 7) buyuk
nesne icindir. Olculen maliyet: 2,62 M -> 2,75 M parametre (+%4,8).

SESSIZ BASARISIZLIK. Ultralytics egitime baslarken modeli get_model ile
YENIDEN kurar; modeli disarida degistirip train() cagirmak yamayi sessizce
silerdi ve duz yolo11n egitip sonucu "SPD-Conv sonucu" diye raporlardik.
Bu yuzden yama get_model'in kendisine takiliyor ve degistirilen katman
sayisi egitim sonunda dogrulaniyor. Sayac ana surecte tutuluyor -- AB-21'de
veri yukleyici sayaci islerin ayri surecte kosmasi yuzunden sifir kalmisti
(bkz. elenenler defteri D3).

Kullanim:
    py scripts/train_spd.py --katmanlar 0,1,3
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ultralytics import YOLO
from ultralytics.models.yolo.detect import DetectionTrainer

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
from uav_perception.modeller import spd_ile_degistir  # noqa: E402

DURUM: dict = {"degisen": None, "cagri": 0}


def yamayi_kur(indeksler: tuple[int, ...]) -> None:
    ozgun = DetectionTrainer.get_model

    def sarmal(self, cfg=None, weights=None, verbose=True):
        model = ozgun(self, cfg, weights, verbose)
        # Onceden egitilmis agirliklar ozgun() icinde YUKLENDIKTEN sonra
        # degistiriyoruz: boylece degismeyen katmanlar pretrained kaliyor,
        # yalniz SPD katmanlarinin konvolusyonu sifirdan basliyor.
        DURUM["degisen"] = spd_ile_degistir(model, indeksler)
        DURUM["cagri"] += 1
        return model

    DetectionTrainer.get_model = sarmal


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--data", default=str(KOK / "data/processed/yolo/visdrone_4sinif/dataset.yaml"))
    a.add_argument("--model", default="yolo11n.pt")
    a.add_argument("--epochs", type=int, default=50)
    a.add_argument("--imgsz", type=int, default=640)
    a.add_argument("--batch", type=int, default=8)
    a.add_argument("--seed", type=int, default=42)
    a.add_argument("--device", default="0")
    a.add_argument("--katmanlar", default="0,1,3",
                   help="SPD ile degistirilecek stride-2 Conv indeksleri")
    a.add_argument("--name", default=None)
    ns = a.parse_args()

    indeksler = tuple(int(x) for x in ns.katmanlar.split(","))
    yamayi_kur(indeksler)
    print(f"SPD yamasi kuruldu: katmanlar={indeksler}")

    ad = ns.name or f"ab22_spd_{'_'.join(str(i) for i in indeksler)}"
    YOLO(ns.model).train(
        data=ns.data, epochs=ns.epochs, imgsz=ns.imgsz, batch=ns.batch,
        seed=ns.seed, device=ns.device, name=ad,
        project=str(KOK / "logs" / "train"))

    if DURUM["cagri"] == 0:
        print("YAMA TAKILMADI -- sonuc SPD-Conv'u yansitmiyor", file=sys.stderr)
        return 2
    if not DURUM["degisen"] or len(DURUM["degisen"]) != len(indeksler):
        print(f"EKSIK DEGISIM: {DURUM['degisen']} beklenen {indeksler} "
              "-- sonuc SPD-Conv'u yansitmiyor", file=sys.stderr)
        return 2
    print(f"[AB-22] dogrulama: {len(DURUM['degisen'])} katman degistirildi "
          f"{DURUM['degisen']}, get_model {DURUM['cagri']} kez cagrildi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
