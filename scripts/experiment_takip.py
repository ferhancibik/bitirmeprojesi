"""D5: takibin nicel olcumu -- MOTA, IDF1 ve kimlik degisimi.

Proje durum raporunda "7 numarali eski kusur" olarak gecen eksik: takip
niteliksel olarak anlatiliyordu, olculmemisti. Bu betik onu olcuyor.

NEDEN BOZULMA TARAMASI

Kusursuz tespit beslenirse MOTA ~1,0 cikar ve hicbir sey ogretmez. Bilgi
veren sey, tespit bozuldukca takibin nasil dagildigidir -- AB-8'in sordugu
sey de budur. Bu yuzden tek sayi degil, bozulma seviyesine gore egri
raporlaniyor.

Bozulma iki bicimde, ikisi de gercek tespit kusurlarini taklit eder:
  dusme orani : tespit o karede hic gelmez (kacirma)
  kutu gurultusu : kutu kenarlari piksel cinsinden kayar (yerlestirme hatasi)

SAHNE VE GERCEK ETIKET

H1 ile ayni kurulus: K4 ucuslarina yorungesi bilinen nesneler bindiriliyor,
izdusum optik akisla dogrulanmis formulle hesaplaniyor. Her nesnenin kimligi
ve kutusu kurulus geregi KESIN; takipcinin atadigi kimlikle karsilastiriliyor.

OLCUTLER

  MOTA = 1 - (FN + FP + IDSW) / GT            [Bernardin ve Stiedl, 2008]
  IDF1 = 2*IDTP / (2*IDTP + IDFP + IDFN)      [Ristani ve ark., 2016]

MOTA 1'den kucuk her degeri alabilir, negatif de olabilir. IDF1 kimligin
butun dizi boyunca korunmasini olcer; eslesme, kimlik ciftleri uzerinde
global Macar algoritmasiyla kuruluyor (kare kare degil).

Kullanim:
    py -I scripts/experiment_takip.py --out runs/experiments/takip/sonuc.json
"""
from __future__ import annotations

import argparse
import json
import sys
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

KOK = Path(__file__).resolve().parent.parent
for yol in (str(KOK / "src"), str(KOK / "scripts")):
    if yol not in sys.path:
        sys.path.insert(0, yol)

from experiment_h1 import KUTU_BOY, KUTU_EN, izdusum, ucus_oku  # noqa: E402

from uav_perception.schema import BoundingBox, Detection, MovingStatus, ObjectClass  # noqa: E402
from uav_perception.tracking.tracker import TrackerConfig, VehicleTracker  # noqa: E402

ESLESME_IOU = 0.5


def _iou(a, b) -> float:
    return float(a.iou(b))


def _kutu(m, en=KUTU_EN, boy=KUTU_BOY) -> BoundingBox:
    return BoundingBox(top_left_x=m[0] - en / 2, top_left_y=m[1] - boy / 2,
                       bottom_right_x=m[0] + en / 2, bottom_right_y=m[1] + boy / 2)


def nesneleri_kur_takip(ucus: dict, sayi: int, hiz_araligi, tohum: int) -> list[dict]:
    """Takip olcumu icin nesne uretir.

    H1'in ureteci BURADA KULLANILAMADI ve nedeni olculdu: orada nesneler
    rastgele yonde 4 m/s gidiyor, IHA'nin ~17 m genisligindeki ayak izinden
    ortalama 6 KAREDE cikiyorlar. 6 karelik bir iz ByteTrack tarafindan hic
    onaylanmaz; olculen sey takip degil, nesnenin kadrajdan cikis hizi olurdu
    (ilk kosuda GT 607, FN 487 -- yani olcum anlamsizdi).

    Burada senaryo gercek kullanima gore kuruluyor: IHA bir yolu izliyor,
    araclar yol boyunca gidiyor. Nesne hizi IHA'nin yer hizina yakin ve yonu
    ucus yonunun +-45 derecesi icinde; boylece nesneler kadrajda kalir ve
    gercekten TAKIP edilirler.
    """
    rng = np.random.default_rng(tohum)
    n_kare = len(ucus["konum"])
    nesneler = []
    for i in range(sayi):
        # Nesneler ize yayilsin ki hepsi ayni anda girip cikmasin
        k = int((i + 0.5) / sayi * n_kare * 0.8) + int(n_kare * 0.1)
        taban = ucus["konum"][k][:2] + rng.uniform(-6.0, 6.0, 2)
        yon = float(ucus["yaw"][k]) + float(rng.uniform(-np.pi / 4, np.pi / 4))
        hiz = float(rng.uniform(*hiz_araligi))
        nesneler.append({
            "id": i,
            "baslangic": taban,
            "hiz": np.array([np.cos(yon), np.sin(yon)]) * hiz,
            "t0": k / 10.0,
        })
    return nesneler


def ucusu_kos(ucus: dict, nesneler: list[dict], fps: int, dusme: float,
              gurultu: float, tohum: int) -> list[dict]:
    """Kare kare (gercek kimlik -> kutu) ve (iz kimligi -> kutu) ciftleri."""
    kam = ucus["kamera"]
    rng = np.random.default_rng(tohum)
    W, H = int(kam["genislik"]), int(kam["yukseklik"])
    takipci = VehicleTracker(TrackerConfig(), frame_rate=fps)
    kareler = []

    for i in range(len(ucus["kareler"])):
        t = i / fps
        gercek, beslenen = {}, []
        for n in nesneler:
            xy = n["baslangic"] + n["hiz"] * (t - n["t0"])
            m = izdusum(xy, ucus["konum"][i], float(ucus["yaw"][i]), kam)
            if not (KUTU_EN <= m[0] < W - KUTU_EN and KUTU_BOY <= m[1] < H - KUTU_BOY):
                continue
            gercek[n["id"]] = _kutu(m)
            if rng.random() < dusme:
                continue                                   # tespit kacirildi
            sapma = rng.normal(0.0, gurultu, 2) if gurultu > 0 else np.zeros(2)
            # moving_status semayi memnun etmek icin degil: bu nesneler kurulus
            # geregi HAREKETLI. Takipci bu alani kullanmiyor.
            beslenen.append(Detection(cls=ObjectClass.TASIT, box=_kutu(m + sapma),
                                      confidence=float(rng.uniform(0.6, 0.95)),
                                      moving_status=MovingStatus.HAREKETLI))
        izler = takipci.update(i, beslenen)
        kareler.append({
            "gercek": gercek,
            "iz": {int(d.track_id): d.box for d in izler if d.track_id is not None},
        })
    return kareler


def _dizi_say(kareler: list[dict]) -> dict:
    """TEK bir ucusun sayimlari."""
    gt = fp = fn = idsw = 0
    onceki_eslesme: dict[int, int] = {}          # gercek kimlik -> iz kimligi
    ortak: dict[tuple[int, int], int] = defaultdict(int)
    gercek_sayim: dict[int, int] = defaultdict(int)
    iz_sayim: dict[int, int] = defaultdict(int)

    for kare in kareler:
        g_ids = list(kare["gercek"])
        i_ids = list(kare["iz"])
        gt += len(g_ids)
        for g in g_ids:
            gercek_sayim[g] += 1
        for z in i_ids:
            iz_sayim[z] += 1

        eslesme: dict[int, int] = {}
        if g_ids and i_ids:
            maliyet = np.ones((len(g_ids), len(i_ids)))
            for a, g in enumerate(g_ids):
                for b, z in enumerate(i_ids):
                    maliyet[a, b] = 1.0 - _iou(kare["gercek"][g], kare["iz"][z])
            satir, sutun = linear_sum_assignment(maliyet)
            for a, b in zip(satir, sutun):
                if 1.0 - maliyet[a, b] >= ESLESME_IOU:
                    eslesme[g_ids[a]] = i_ids[b]
                    ortak[(g_ids[a], i_ids[b])] += 1

        fn += len(g_ids) - len(eslesme)
        fp += len(i_ids) - len(eslesme)
        for g, z in eslesme.items():
            # Kimlik degisimi: ayni gercek nesne ONCE baska bir izle eslesmisti
            if g in onceki_eslesme and onceki_eslesme[g] != z:
                idsw += 1
            onceki_eslesme[g] = z

    # IDF1: kimlik ciftleri uzerinde GLOBAL eslesme (kare kare degil)
    g_list, z_list = sorted(gercek_sayim), sorted(iz_sayim)
    idtp = 0
    if g_list and z_list:
        M = np.zeros((len(g_list), len(z_list)))
        for a, g in enumerate(g_list):
            for b, z in enumerate(z_list):
                M[a, b] = -ortak.get((g, z), 0)
        satir, sutun = linear_sum_assignment(M)
        idtp = int(-M[satir, sutun].sum())
    idfn = sum(gercek_sayim.values()) - idtp
    idfp = sum(iz_sayim.values()) - idtp
    return {"GT": gt, "FP": fp, "FN": fn, "IDSW": idsw,
            "IDTP": idtp, "IDFP": idfp, "IDFN": idfn}


def olc(diziler: list[list[dict]]) -> dict:
    """Cok dizili olcum: her ucus AYRI eslestirilir, sayimlar toplanir.

    Ilk surumde 12 ucus tek dizi gibi havuzlanmisti ve bu YANLISTI: gercek
    kimlikler her ucusta 0'dan basliyor, iz kimlikleri de her ucusta yeni bir
    takipciden geliyor. Havuzlanmis hesap, ucus sinirlarinda sahte kimlik
    degisimi uretiyor ve global kimlik eslesmesinde farkli ucuslarin nesnelerini
    ayni nesne saniyordu (kusursuz tespitte MOTA 0,983 iken IDF1 0,13 cikiyordu;
    tutarsizlik boyle yakalandi). MOT'ta dogrusu da budur: olcut, veri kumesi
    genelinde sayimlarin TOPLAMINDAN hesaplanir.
    """
    t = {"GT": 0, "FP": 0, "FN": 0, "IDSW": 0, "IDTP": 0, "IDFP": 0, "IDFN": 0}
    for kareler in diziler:
        for k, v in _dizi_say(kareler).items():
            t[k] += v
    mota = 1.0 - (t["FN"] + t["FP"] + t["IDSW"]) / t["GT"] if t["GT"] else None
    payda = 2 * t["IDTP"] + t["IDFP"] + t["IDFN"]
    idf1 = 2 * t["IDTP"] / payda if payda else None
    return {"MOTA": round(mota, 4) if mota is not None else None,
            "IDF1": round(idf1, 4) if idf1 is not None else None,
            "kimlik_degisimi": t["IDSW"], "FP": t["FP"], "FN": t["FN"],
            "GT": t["GT"], "IDTP": t["IDTP"], "IDFP": t["IDFP"], "IDFN": t["IDFN"],
            "dizi": len(diziler)}


def _kararli_tohum(taban: int, ad: str) -> int:
    return taban + zlib.crc32(ad.encode("utf-8")) % 1000


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ucuslar", default="sim/ucuslar")
    ap.add_argument("--out", required=True)
    ap.add_argument("--hareketli", type=int, default=8)
    ap.add_argument("--hiz-alt", type=float, default=1.0)
    ap.add_argument("--hiz-ust", type=float, default=2.5)
    ap.add_argument("--fps", type=int, default=10)
    ap.add_argument("--tohum", type=int, default=42)
    ap.add_argument("--dusme", type=float, nargs="+",
                    default=[0.0, 0.1, 0.2, 0.3, 0.5])
    ap.add_argument("--gurultu", type=float, nargs="+", default=[0.0, 2.0, 5.0, 10.0])
    args = ap.parse_args()

    dizinler = [d for d in sorted(Path(args.ucuslar).iterdir())
                if d.is_dir() and (d / "gercek_konum.csv").exists()]
    ucuslar = [(d.name, ucus_oku(d)) for d in dizinler]

    def tara(dusme: float, gurultu: float) -> dict:
        diziler = []
        for ad, u in ucuslar:
            n = nesneleri_kur_takip(u, args.hareketli, (args.hiz_alt, args.hiz_ust),
                                    _kararli_tohum(args.tohum, ad))
            diziler.append(ucusu_kos(u, n, args.fps, dusme, gurultu,
                                     _kararli_tohum(args.tohum, ad)))
        return olc(diziler)

    sonuc = {"ayar": {"hareketli": args.hareketli,
                      "hiz_m_s": [args.hiz_alt, args.hiz_ust],
                      "fps": args.fps, "eslesme_iou": ESLESME_IOU,
                      "ucus": len(ucuslar), "tohum": args.tohum},
             "dusme_taramasi": {}, "gurultu_taramasi": {}}

    print("tespit dusme orani taramasi (kutu gurultusu 0):")
    for d in args.dusme:
        r = tara(d, 0.0)
        sonuc["dusme_taramasi"][str(d)] = r
        print(f"  dusme %{100*d:4.0f}: MOTA {r['MOTA']:>8} IDF1 {r['IDF1']:>7} "
              f"kimlik degisimi {r['kimlik_degisimi']:>4}", flush=True)

    print("kutu gurultusu taramasi (dusme 0):")
    for g in args.gurultu:
        r = tara(0.0, g)
        sonuc["gurultu_taramasi"][str(g)] = r
        print(f"  gurultu {g:4.1f} px: MOTA {r['MOTA']:>8} IDF1 {r['IDF1']:>7} "
              f"kimlik degisimi {r['kimlik_degisimi']:>4}", flush=True)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(sonuc, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    print("->", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
