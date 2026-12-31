"""K4 kayitlarini dogrular: kayit gozle degil sayiyla kontrol edilir.

Her ucus icin dort soru soruluyor:

1. Kare sayisi ve sure beklenen mi?           (10 Hz x 20 sn ~ 200 kare)
2. Kat edilen yol komut edilen hizla uyuyor mu? (v x t)
3. Kamera goruntusu zeminden tasmis mi?        (karede gokyuzu var mi)
4. Kareler gorsel odometrinin takip edebilecegi
   dokuyu tasiyor mu?                          (kose sayisi + ardisik fark)

4. madde onemli: kareler dolu gorunup de duz renkli olsaydi odometri
hicbir sey takip edemezdi, kayit da ise yaramazdi.

Kullanim:
  py -I scripts/k4_dogrula.py [--dizin sim/ucuslar] [--kare-ornek 3]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import cv2
import numpy as np

HFOV = 1.047        # radyan (ucus.sdf)
EN_AZ_KOSE = 100    # gorsel odometrinin karede aradigi asgari takip noktasi

# ucus.sdf: <background>0.6 0.7 0.85 1</background> -> BGR
GOK_BGR = np.array([217, 178, 153], dtype=np.int16)
GOK_TOLERANS = 12    # bu renge bu kadar yakin piksel "gokyuzu" sayiliyor
GOK_SINIR = 0.005    # karenin %0.5'inden fazlasi gokyuzuyse goruntu tasmistir


def _footprint_yari(z: float) -> float:
    """Kameranin z metre yukseklikte yere bakacagi yarim genislik (m).

    Genis kenar her iki eksene de uygulaniyor, yani bilerek kotu durum. Bu
    yuzden yalniz bilgi olarak raporlaniyor, gecti/kaldi olcutu DEGIL: goruntu
    gercekten zeminden tasmis mi sorusuna _gok_orani dogrudan cevap veriyor.
    Geometrik hesap kameranin hangi kenarinin hangi dunya eksenine dustugunu
    varsaymak zorunda; piksel sayimi varsayim yapmiyor.
    """
    return abs(z) * math.tan(HFOV / 2.0)


def _gok_orani(kareler: list[Path], adim: int = 10) -> tuple[float, str]:
    """Karelerdeki en yuksek gokyuzu piksel orani ve o karenin adi.

    Kamera zemin kenarindan tasarsa arkasinda gokyuzu gorunur. Arka plan
    rengi dokuda bulunmayan acik mavi oldugu icin bu dogrudan olculebiliyor.
    """
    en_cok, nerede = 0.0, ""
    for k in kareler[::adim] + kareler[-1:]:
        im = cv2.imread(str(k))
        if im is None:
            continue
        uzak = np.abs(im.astype(np.int16) - GOK_BGR).max(axis=2)
        oran = float((uzak < GOK_TOLERANS).sum()) / (im.shape[0] * im.shape[1])
        if oran > en_cok:
            en_cok, nerede = oran, k.name
    return en_cok, nerede


def _kose_ve_fark(kareler: list[Path], ornek: int) -> tuple[int, int, float]:
    """Ornek karelerde en az/en cok kose sayisi ve ardisik kare farki."""
    if len(kareler) < 2:
        return 0, 0, 0.0
    yerler = np.linspace(0, len(kareler) - 2, min(ornek, len(kareler) - 1))
    koseler, farklar = [], []
    for i in yerler.astype(int):
        a = cv2.imread(str(kareler[i]), cv2.IMREAD_GRAYSCALE)
        b = cv2.imread(str(kareler[i + 1]), cv2.IMREAD_GRAYSCALE)
        if a is None or b is None:
            continue
        p = cv2.goodFeaturesToTrack(a, maxCorners=2000, qualityLevel=0.01, minDistance=5)
        koseler.append(0 if p is None else len(p))
        farklar.append(float(np.mean(np.abs(a.astype(np.int16) - b.astype(np.int16)))))
    if not koseler:
        return 0, 0, 0.0
    return min(koseler), max(koseler), sum(farklar) / len(farklar)


def ucusu_incele(d: Path, ornek: int, zemin_yari: float) -> dict:
    s: dict = {"ad": d.name, "sorun": []}

    try:
        bilgi = json.loads((d / "ucus.json").read_text(encoding="utf-8"))
    except Exception as e:                                   # noqa: BLE001
        s["sorun"].append(f"ucus.json okunamadi: {e}")
        return s
    s["komut"] = (bilgi["vx"], bilgi["vy"], bilgi["vz"], bilgi["wz"])
    s["baslangic"] = bilgi["baslangic_pose"]
    hiz = math.sqrt(bilgi["vx"] ** 2 + bilgi["vy"] ** 2 + bilgi["vz"] ** 2)
    s["beklenen_yol"] = hiz * bilgi["sure_sn"]

    csv_yol = d / "gercek_konum.csv"
    if not csv_yol.exists():
        s["sorun"].append("gercek_konum.csv yok (parse_sim_odom.py kosmamis)")
        return s
    with csv_yol.open(encoding="utf-8") as f:
        satir = list(csv.DictReader(f))
    if not satir:
        s["sorun"].append("gercek_konum.csv bos")
        return s

    xyz = [(float(r["x"]), float(r["y"]), float(r["z"])) for r in satir]
    t = [float(r["t"]) for r in satir]
    s["kare"] = len(satir)
    s["sure"] = t[-1] - t[0]
    s["yol"] = sum(math.dist(a, b) for a, b in zip(xyz, xyz[1:]))
    s["yer_degistirme"] = math.dist(xyz[0], xyz[-1])
    s["yukseklik"] = (min(p[2] for p in xyz), max(p[2] for p in xyz))

    # Zemin sinirina kalan pay (temkinli hesap; bilgi amacli)
    pay = zemin_yari
    for x, y, z in xyz:
        yari = _footprint_yari(z)
        pay = min(pay, zemin_yari - abs(x) - yari, zemin_yari - abs(y) - yari)
    s["pay"] = pay

    kareler = sorted((d / "kareler").glob("*.png"))
    s["kare_dosya"] = len(kareler)
    s["kose_az"], s["kose_cok"], s["fark"] = _kose_ve_fark(kareler, ornek)
    s["gok"], s["gok_kare"] = _gok_orani(kareler)

    # Degerlendirme
    if s["kare"] < 150:
        s["sorun"].append(f"kare az ({s['kare']}, beklenen ~200)")
    if abs(s["sure"] - bilgi["sure_sn"]) > 3:
        s["sorun"].append(f"sure sapmasi ({s['sure']:.1f} sn, komut {bilgi['sure_sn']})")
    if s["beklenen_yol"] and abs(s["yol"] - s["beklenen_yol"]) / s["beklenen_yol"] > 0.15:
        s["sorun"].append(f"yol sapmasi ({s['yol']:.1f} m, beklenen {s['beklenen_yol']:.1f} m)")
    if s["gok"] > GOK_SINIR:
        s["sorun"].append(
            f"goruntu zeminden tasmis: {s['gok_kare']} karesinin "
            f"%{s['gok'] * 100:.1f}'i gokyuzu")
    if s["kose_az"] < EN_AZ_KOSE:
        s["sorun"].append(f"kose az ({s['kose_az']}, en az {EN_AZ_KOSE})")
    if s["fark"] < 1.0:
        s["sorun"].append(f"kareler neredeyse ayni (fark {s['fark']:.2f}) -- goruntu donmus olabilir")
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dizin", default="sim/ucuslar")
    ap.add_argument("--kare-ornek", type=int, default=3)
    ap.add_argument("--zemin", type=float, default=150.0, help="zemin kenari (m)")
    args = ap.parse_args()

    kok = Path(args.dizin)
    ucuslar = sorted(d for d in kok.iterdir() if d.is_dir())
    if not ucuslar:
        print(f"{kok} altinda ucus yok")
        return

    sonuc = [ucusu_incele(d, args.kare_ornek, args.zemin / 2.0) for d in ucuslar]

    bas = ["ucus", "kare", "sure sn", "yol m", "yer d. m", "yukseklik m",
           "kose (az-cok)", "ardisik fark", "gok %", "kenar payi m", "durum"]
    print("| " + " | ".join(bas) + " |")
    print("|" + "|".join("---" for _ in bas) + "|")
    for s in sonuc:
        if "kare" not in s:
            print(f"| {s['ad']} | - | - | - | - | - | - | - | - | - | HATA |")
            continue
        yuk = f"{s['yukseklik'][0]:.1f}-{s['yukseklik'][1]:.1f}"
        print(f"| {s['ad']} | {s['kare']} | {s['sure']:.1f} | {s['yol']:.1f} | "
              f"{s['yer_degistirme']:.1f} | {yuk} | "
              f"{s['kose_az']}-{s['kose_cok']} | {s['fark']:.1f} | "
              f"{s['gok'] * 100:.2f} | {s['pay']:.1f} | "
              f"{'GECTI' if not s['sorun'] else 'SORUN'} |")

    sorunlu = [s for s in sonuc if s["sorun"]]
    print()
    if sorunlu:
        print("## Sorunlar")
        for s in sorunlu:
            for x in s["sorun"]:
                print(f"- **{s['ad']}**: {x}")
        print()

    gecen = len(sonuc) - len(sorunlu)
    toplam_kare = sum(s.get("kare", 0) for s in sonuc)
    print(f"**{gecen}/{len(sonuc)} ucus gecti, toplam {toplam_kare} kare.**")
    if gecen >= 10:
        print("Vize raporunun istedigi 10 bagimsiz ucus sarti saglandi.")
    else:
        print(f"UYARI: rapor en az 10 ucus istiyor, elde {gecen} var.")


if __name__ == "__main__":
    main()
