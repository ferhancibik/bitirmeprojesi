"""AB-21: kucuk nesne kopyala-yapistir artirmasi.

NEDEN. Olculen en zayif sayimiz Insan kucuk kovada recall 0,284, ve Insan
kutularinin %90'i o kovada. Kisantal ve ark. (2019) bunun buyuk olcude bir
ORNEK SAYISI sorunu oldugunu gosterdi. AB-18/AB-20 sorunun atama tarafina,
bu kol VERI tarafina dokunuyor; ikisi dik eksenler, birlesebilirler.

NEDEN HAZIR AYARI KULLANMIYORUZ. Ultralytics'in `copy_paste` ayari bizde
calismaz: `apply_image` icinde `instances2.segments[...]` ile kontur ciziyor,
yani bolutleme maskesi istiyor; VisDrone etiketlerimiz kutu-only. Ayar zaten
varsayilan kapali (copy_paste: 0.0). Kutu tabanli surumu yazildi:
`src/uav_perception/artirma/kucuk_nesne.py`, 25 testi var.

BAGLAM KONTROLU ELENDI. "Yayayi agac tepesine yapistirma" fikri denendi ve
OLCULEREK curutuldu: 60 goruntude 916 cift: iki gercek insan konumunun cevre
rengi farki ortanca 19,2; gercek konumla rastgele nokta arasi 30,4. Esik
28'de gercek ciftlerin %63,9'u gecerken rastgelelerin %45,4'u geciyor --
ayirt etmiyor. Sebep: VisDrone'da insanlar her yerde, tek bir "insan
baglami" yok. Yetenek kodda duruyor, varsayilan kapali. Bkz. sekil12.

Kullanim:
    py scripts/train_kopyala_yapistir.py --tekrar 2 --p 0.5
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ultralytics import YOLO
from ultralytics.data.dataset import YOLODataset

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
from uav_perception.artirma import KucukNesneCogalt  # noqa: E402

DURUM: dict = {"cogalt": None, "takildi": 0}


def yamayi_kur(cogalt: KucukNesneCogalt) -> None:
    """build_transforms'u sarmalayip artirmayi Format'tan hemen once ekler.

    O noktada kutular mutlak xyxy biciminde olur; artirma da oyle bekliyor.
    Yalniz augment=True olan (yani egitim) kumesine takilir -- dogrulama
    kumesine artirma uygulanirsa olcum anlamini yitirir.
    """
    ozgun = YOLODataset.build_transforms

    def sarmal(self, hyp):
        t = ozgun(self, hyp)
        if getattr(self, "augment", False):
            t.insert(len(t.tolist()) - 1, cogalt)   # Format'tan hemen once
            DURUM["takildi"] += 1
        return t

    YOLODataset.build_transforms = sarmal


def on_ucus_kontrolu(cogalt, data_yaml: str, imgsz: int, ornek: int = 20) -> int:
    """Artirmanin gercekten kutu ekledigini EGITIMDEN ONCE, tek surecte dogrular.

    Neden egitimden once: 1,5 saatlik bir kol bittikten sonra "aslinda
    calismamis" demek pahali. Neden tek surecte: sayac ancak ayni surecte
    artarsa gorunur.
    """
    import yaml as _yaml
    from ultralytics.cfg import get_cfg
    from ultralytics.data.dataset import YOLODataset
    from ultralytics.utils import DEFAULT_CFG

    d = _yaml.safe_load(Path(data_yaml).read_text(encoding="utf-8"))
    tr = d["train"]
    if isinstance(tr, list):
        tr = tr[0]
    yol = Path(tr)
    if not yol.is_absolute():
        yol = Path(d.get("path", ".")) / tr

    hyp = get_cfg(DEFAULT_CFG)
    hyp.imgsz = imgsz
    ds = YOLODataset(img_path=str(yol), imgsz=imgsz, augment=True, hyp=hyp,
                     data={"names": d["names"], "channels": 3}, task="detect")
    once = cogalt.sayac["eklenen"]
    for i in range(min(ornek, len(ds))):
        _ = ds[i]
    return cogalt.sayac["eklenen"] - once


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--data", default=str(KOK / "data/processed/yolo/visdrone_4sinif/dataset.yaml"))
    a.add_argument("--model", default="yolo11n.pt")
    a.add_argument("--epochs", type=int, default=50)
    a.add_argument("--imgsz", type=int, default=640)
    a.add_argument("--batch", type=int, default=8)
    a.add_argument("--seed", type=int, default=42)
    a.add_argument("--device", default="0")
    a.add_argument("--sinif", type=int, default=1, help="1 = Insan")
    a.add_argument("--esik-px", type=float, default=32.0)
    a.add_argument("--tekrar", type=int, default=2)
    a.add_argument("--p", type=float, default=0.5)
    a.add_argument("--en-fazla", type=int, default=30)
    a.add_argument("--baglam-esigi", type=float, default=None,
                   help="olculup elendi; varsayilan kapali")
    a.add_argument("--name", default=None)
    ns = a.parse_args()

    cogalt = KucukNesneCogalt(
        sinif=ns.sinif, esik_px=ns.esik_px, tekrar=ns.tekrar, p=ns.p,
        en_fazla=ns.en_fazla, baglam_esigi=ns.baglam_esigi, tohum=ns.seed)
    DURUM["cogalt"] = cogalt
    yamayi_kur(cogalt)
    print(f"artirma kuruldu: sinif={ns.sinif} esik={ns.esik_px} "
          f"tekrar={ns.tekrar} p={ns.p} baglam={ns.baglam_esigi}")

    eklenen = on_ucus_kontrolu(cogalt, ns.data, ns.imgsz)
    if eklenen == 0:
        print("ON UCUS BASARISIZ: artirma bu veri kumesinde hic kutu eklemedi. "
              "Egitim baslatilmadi.", file=sys.stderr)
        return 2
    print(f"on ucus: {eklenen} kutu eklendi -- artirma calisiyor")

    ad = ns.name or f"ab21_kopyala_t{ns.tekrar}_p{ns.p:g}"
    YOLO(ns.model).train(
        data=ns.data, epochs=ns.epochs, imgsz=ns.imgsz, batch=ns.batch,
        seed=ns.seed, device=ns.device, name=ad,
        project=str(KOK / "logs" / "train"))

    # Sessiz basarisizliga karsi: yama takilmadiysa ya da hic kutu
    # eklenmediyse sonuc "artirma sonucu" degildir, oyle raporlanmamali.
    if DURUM["takildi"] == 0:
        print("YAMA TAKILMADI -- sonuc artirmayi yansitmiyor", file=sys.stderr)
        return 2
    # Egitim sonrasi sayac, veri yukleyici ISCI SURECLERINDE arttigi icin ana
    # surecte sifir kalir (Windows spawn). Bu yuzden burada KANIT degildir --
    # gercek kanit yukaridaki on ucus kontrolu. Ilk surumde bu ayrim yoktu ve
    # betik calisan bir kol icin "HIC KUTU EKLENMEDI" diye yanlis alarm verdi
    # (bkz. docs/elenenler_defteri.md D3).
    if cogalt.sayac["eklenen"] == 0:
        print("not: ana surec sayaci sifir -- workers>0 ile beklenen durum, "
              "kanit on ucus kontrolu")
    print(f"artirma {cogalt.sayac['goruntu']} goruntude calisti, "
          f"{cogalt.sayac['eklenen']} kutu eklendi, "
          f"{cogalt.sayac['baglam_reddi']} baglam reddi")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
