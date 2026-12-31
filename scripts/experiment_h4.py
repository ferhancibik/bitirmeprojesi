"""H4: referans esleme -- yanlis kabul orani, IoU 0,25 ve 0,50 ayri.

Vize raporunun H4 hipotezi: *referans goruntusuyle esleme, geometrik
dogrulama eklendiginde daha guvenilir olur.* Ana olcut **yanlis kabul
orani**, iki IoU esiginde AYRI; karsilastirma tabani raporun kendi tanimiyla
"ayni ozellikler, geometrik dogrulama kapali".

SENTETIK NESNE YOK

Referans goruntusu, zemin dokusunun bilinen bir dunya noktasindaki GERCEK
kirpintisidir -- gercek sistemde de referans, hedefin havadan cekilmis
fotografidir. Hedef, IHA ucarken goruntuye kendiliginden girip cikiyor;
hangi karede gorunur oldugu benzetimin kesin konumundan biliniyor. Yani
hem olumlu hem olumsuz ornekler ve her ikisinin kesin kutusu, hicbir sey
bindirilmeden elde ediliyor.

TABANA GERCEK BIR KUTU VERILDI

Kodda baseline_similarity_only_match, kutu yerine (0,0,1,1) yer tutucusu
donduruyor; oyle bir kutu IoU ile puanlanamaz, her kabul pesinen yanlis
cikardi. Bu yuzden taban kolun kutusu, RANSAC'tan ONCEKI Lowe oranli
eslesmelerin cevreleyen kutusu olarak hesaplaniyor. Raporun tanimi zaten
bu: "ayni ozellikler, geometrik dogrulama kapali" -- ozellikler ve
eslesmeler var, yalniz dogrulama yok.

KOLLAR

  taban    : yalniz benzerlik (Lowe orani), geometrik dogrulama YOK
  sift     : uretimdeki SiftReferenceMatcher (RANSAC + destek orani denetimi)
  orb      : ayni mantik, ozellik cikarici ORB (AB-9 karsilastirmasi)

orb kolu uretim kod yolu DEGILDIR; ozellik cikarici karsilastirmasi icin
burada ayrica kuruluyor ve oyle raporlanmalidir.

Kullanim:
    py -I scripts/experiment_h4.py --out runs/experiments/h4/sonuc.json
"""
from __future__ import annotations

import argparse
import json
import sys
import zlib
from pathlib import Path

import cv2
import numpy as np

KOK = Path(__file__).resolve().parent.parent
for yol in (str(KOK / "src"), str(KOK / "scripts")):
    if yol not in sys.path:
        sys.path.insert(0, yol)

from experiment_h1 import izdusum, ucus_oku  # noqa: E402

from uav_perception.reference_matching.sift_matcher import (  # noqa: E402
    ReferenceMatcherConfig,
    SiftReferenceMatcher,
)
from uav_perception.schema import BoundingBox  # noqa: E402

HEDEF_M = 6.0           # referans hedefinin zemindeki kenar uzunlugu (metre).
# 12 m denendi ve BIRAKILDI: 15 m yukseklikte 443 piksele denk geliyor, 480
# piksellik karede zar zor sigiyor, 12-14 m yukseklikteki ucuslarda hic
# sigmiyordu ve o ucuslar sifir karar uretti. 6 m -> ~222 piksel.
IOU_ESIKLERI = (0.25, 0.50)


def _iou(a: BoundingBox, b: BoundingBox) -> float:
    return float(a.iou(b))


def gercek_kutu(dunya_merkez, konum, yaw, kam, W, H):
    """Hedefin bu karedeki kesin kutusu; goruntuye dusmuyorsa None."""
    yari = HEDEF_M / 2.0
    koseler = [izdusum(dunya_merkez + np.array([dx, dy]), konum, yaw, kam)
               for dx in (-yari, yari) for dy in (-yari, yari)]
    us = [c[0] for c in koseler]
    vs = [c[1] for c in koseler]
    if max(us) < 0 or max(vs) < 0 or min(us) > W or min(vs) > H:
        return None
    return BoundingBox(top_left_x=min(us), top_left_y=min(vs),
                       bottom_right_x=max(us), bottom_right_y=max(vs))


def _gorunur_oran(kutu: BoundingBox, W: int, H: int) -> float:
    gx = max(0.0, min(kutu.bottom_right_x, W) - max(kutu.top_left_x, 0.0))
    gy = max(0.0, min(kutu.bottom_right_y, H) - max(kutu.top_left_y, 0.0))
    tam = (kutu.bottom_right_x - kutu.top_left_x) * (kutu.bottom_right_y - kutu.top_left_y)
    return (gx * gy / tam) if tam > 0 else 0.0


def referansi_cikar(ucus: dict, dunya_merkez, kam):
    """Hedefin goruntu merkezine en yakin dustugu kareden referans kirpintisi."""
    en_iyi, en_iyi_i = None, -1
    for i in range(len(ucus["kareler"])):
        gri = None
        k = gercek_kutu(dunya_merkez, ucus["konum"][i], float(ucus["yaw"][i]), kam, 10**6, 10**6)
        if k is None:
            continue
        mu = (k.top_left_x + k.bottom_right_x) / 2
        mv = (k.top_left_y + k.bottom_right_y) / 2
        d = (mu - kam["cx"]) ** 2 + (mv - kam["cy"]) ** 2
        if en_iyi is None or d < en_iyi:
            en_iyi, en_iyi_i = d, i
        del gri
    if en_iyi_i < 0:
        return None, -1
    gri = cv2.imread(str(ucus["kareler"][en_iyi_i]), cv2.IMREAD_GRAYSCALE)
    if gri is None:
        return None, -1
    H, W = gri.shape
    k = gercek_kutu(dunya_merkez, ucus["konum"][en_iyi_i], float(ucus["yaw"][en_iyi_i]), kam, W, H)
    if k is None or _gorunur_oran(k, W, H) < 0.999:
        return None, -1
    x0, y0 = int(max(0, k.top_left_x)), int(max(0, k.top_left_y))
    x1, y1 = int(min(W, k.bottom_right_x)), int(min(H, k.bottom_right_y))
    if x1 - x0 < 40 or y1 - y0 < 40:
        return None, -1
    return gri[y0:y1, x0:x1].copy(), en_iyi_i


def _kutudan(pts) -> BoundingBox | None:
    """Nokta bulutundan kutu. Bulut bir noktaya cokmusse None doner.

    Cokmus kutu, kolun hedefi YERLESTIREMEDIGI anlamina gelir; puanlamada
    "bulundu ama kutusu esigi tutturamadi" olarak, yani yanlis kabul olarak
    sayilir. Kutuyu yapay olarak buyutmek, olmayan bir yerlestirmeyi varmis
    gibi gosterirdi.
    """
    import numpy as _np
    a = _np.asarray(pts, dtype=float).reshape(-1, 2)
    x0, y0, x1, y1 = a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max()
    if x1 - x0 < 2.0 or y1 - y0 < 2.0:
        return None
    return BoundingBox(top_left_x=float(x0), top_left_y=float(y0),
                       bottom_right_x=float(x1), bottom_right_y=float(y1))


def _taban_kutu(ref_gri, kare_gri, cikarici, eslestirici, lowe, en_az):
    """Yalniz benzerlik: Lowe oranli eslesmelerin cevreleyen kutusu."""
    kp1, d1 = cikarici.detectAndCompute(ref_gri, None)
    kp2, d2 = cikarici.detectAndCompute(kare_gri, None)
    if d1 is None or d2 is None or len(kp1) < 2 or len(kp2) < 2:
        return False, None, 0
    çiftler = eslestirici.knnMatch(d1, d2, k=2)
    iyi = [m for m, n in (c for c in çiftler if len(c) == 2) if m.distance < lowe * n.distance]
    if len(iyi) < en_az:
        return False, None, len(iyi)
    pts = np.array([kp2[m.trainIdx].pt for m in iyi])
    return True, _kutudan(pts), len(iyi)


def _orb_kutu(ref_gri, kare_gri, cfg):
    orb = cv2.ORB_create(nfeatures=2000)
    kp1, d1 = orb.detectAndCompute(ref_gri, None)
    kp2, d2 = orb.detectAndCompute(kare_gri, None)
    if d1 is None or d2 is None or len(kp1) < 2 or len(kp2) < 2:
        return False, None
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    çiftler = bf.knnMatch(d1, d2, k=2)
    iyi = [m for m, n in (c for c in çiftler if len(c) == 2) if m.distance < cfg.lowe_ratio * n.distance]
    if len(iyi) < cfg.min_inliers:
        return False, None
    src = np.float32([kp1[m.queryIdx].pt for m in iyi]).reshape(-1, 1, 2)
    dst = np.float32([kp2[m.trainIdx].pt for m in iyi]).reshape(-1, 1, 2)
    Hm, mask = cv2.findHomography(src, dst, cv2.RANSAC, cfg.ransac_reproj_threshold)
    if Hm is None or mask is None or int(mask.sum()) < cfg.min_inliers:
        return False, None
    h, w = ref_gri.shape[:2]
    kose = np.float32([[0, 0], [w, 0], [w, h], [0, h]]).reshape(-1, 1, 2)
    try:
        don = cv2.perspectiveTransform(kose, Hm).reshape(-1, 2)
    except cv2.error:
        return False, None
    return True, _kutudan(don)


def ucusu_kos(ucus: dict, hedef_sayi: int, cfg, gorunur_en_az: float, tohum: int) -> list[dict]:
    kam = ucus["kamera"]
    rng = np.random.default_rng(tohum)
    kayitlar = []
    sift_cikarici = cv2.SIFT_create()
    sift_eslestirici = cv2.BFMatcher()

    for hedef_no in range(hedef_sayi):
        k = int(rng.integers(len(ucus["konum"]) // 4, 3 * len(ucus["konum"]) // 4))
        merkez = ucus["konum"][k][:2] + rng.uniform(-2.0, 2.0, 2)
        ref, ref_i = referansi_cikar(ucus, merkez, kam)
        if ref is None:
            continue
        url = f"{ucus['ad']}#hedef{hedef_no}"
        esleyici = SiftReferenceMatcher(cfg)
        esleyici.prepare_reference(url, ref)

        for i in range(0, len(ucus["kareler"]), 4):      # her 4. kare: komsu kareler neredeyse ayni
            if i == ref_i:
                continue                                  # referansin alindigi kare sayilmaz
            gri = cv2.imread(str(ucus["kareler"][i]), cv2.IMREAD_GRAYSCALE)
            if gri is None:
                continue
            H, W = gri.shape
            gk = gercek_kutu(merkez, ucus["konum"][i], float(ucus["yaw"][i]), kam, W, H)
            # UC kategori. Ilk surumde "kismi gorunur" kareler "hedef yok"
            # sayilmisti ve bu YANLISTI: 222 piksellik hedef kareden cikarken
            # yari gorunur oldugu karelerde eslesme bulmak dogru davranistir,
            # yanlis kabul degil. O yuzden kismi kareler iki paydadan da
            # cikarildi ve ayrica raporlaniyor.
            oran = 0.0 if gk is None else _gorunur_oran(gk, W, H)
            if oran >= gorunur_en_az:
                kategori = "var"
            elif oran <= 0.0:
                kategori = "yok"
            else:
                kategori = "kismi"

            s = esleyici.match(url, gri)
            t_bulundu, t_kutu, _ = _taban_kutu(ref, gri, sift_cikarici, sift_eslestirici,
                                               cfg.lowe_ratio, cfg.min_inliers)
            o_bulundu, o_kutu = _orb_kutu(ref, gri, cfg)

            kayitlar.append({
                "kategori": kategori,
                "gorunur_oran": round(oran, 3),
                "gercek": gk if kategori == "var" else None,
                "taban": (t_bulundu, t_kutu),
                "sift": (bool(s.found), s.box),
                "orb": (o_bulundu, o_kutu),
            })
    return kayitlar


def olc(kayitlar: list[dict], kol: str) -> dict:
    out = {}
    olumsuz = [k for k in kayitlar if k["kategori"] == "yok"]
    olumlu = [k for k in kayitlar if k["kategori"] == "var"]
    kismi = [k for k in kayitlar if k["kategori"] == "kismi"]
    out["kismi_kare"] = len(kismi)
    out["kismi_kabul_orani"] = (round(sum(1 for k in kismi if k[kol][0]) / len(kismi), 4)
                                if kismi else None)
    # Hedef hic yokken "bulundu" demek: IoU esiginden bagimsiz yanlis kabul
    yok_iken_kabul = sum(1 for k in olumsuz if k[kol][0])
    out["hedef_yokken_kabul_orani"] = (round(yok_iken_kabul / len(olumsuz), 4)
                                       if olumsuz else None)
    out["olumsuz_kare"] = len(olumsuz)
    out["olumlu_kare"] = len(olumlu)
    for esik in IOU_ESIKLERI:
        ad = f"iou_{str(esik).replace('.', '')}"
        # Yanlis kabul: "bulundu" dedi ama ya hedef yok ya da kutu esigi tutturamadi
        yanlis = yok_iken_kabul
        dogru = 0
        for k in olumlu:
            bulundu, kutu = k[kol]
            if not bulundu:
                continue
            if kutu is not None and _iou(kutu, k["gercek"]) >= esik:
                dogru += 1
            else:
                yanlis += 1
        kabul = sum(1 for k in (olumlu + olumsuz) if k[kol][0])
        out[ad] = {
            "yanlis_kabul_orani": round(yanlis / kabul, 4) if kabul else None,
            "bulma_orani": round(dogru / len(olumlu), 4) if olumlu else None,
            "kabul": kabul, "yanlis": yanlis, "dogru": dogru,
        }
    return out


def _kararli_tohum(taban: int, ad: str) -> int:
    """Ucus adindan KARARLI tohum.

    Burada once hash(ad) kullanilmisti ve bu bir kusurdu: Python'da dize
    hash'i surec basina rastgelelestirilir (PYTHONHASHSEED), yani ayni komut
    her kosuda FARKLI yerlesim uretiyordu ve belgelerdeki sayilar yeniden
    uretilemiyordu. crc32 surecten bagimsizdir.
    """
    return taban + zlib.crc32(ad.encode("utf-8")) % 1000


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ucuslar", default="sim/ucuslar")
    ap.add_argument("--out", required=True)
    ap.add_argument("--hedef", type=int, default=2, help="ucus basina hedef sayisi")
    ap.add_argument("--gorunur-en-az", type=float, default=0.9,
                    help="hedef 'var' sayilmasi icin kare icinde kalmasi gereken oran")
    ap.add_argument("--tohum", type=int, default=42)
    args = ap.parse_args()

    cfg = ReferenceMatcherConfig()
    dizinler = [d for d in sorted(Path(args.ucuslar).iterdir())
                if d.is_dir() and (d / "gercek_konum.csv").exists()]
    hepsi = []
    for d in dizinler:
        u = ucus_oku(d)
        k = ucusu_kos(u, args.hedef, cfg, args.gorunur_en_az, _kararli_tohum(args.tohum, d.name))
        hepsi.extend(k)
        print(f"  {u['ad']}: {len(k)} karar", flush=True)

    if not hepsi:
        print("karar uretilemedi")
        return 1

    sonuc = {
        "ayar": {"hedef_m": HEDEF_M, "ucus_basina_hedef": args.hedef,
                 "gorunur_en_az": args.gorunur_en_az, "ucus": len(dizinler),
                 "min_inliers": cfg.min_inliers, "lowe_ratio": cfg.lowe_ratio,
                 "ransac_px": cfg.ransac_reproj_threshold, "tohum": args.tohum},
        "toplam_karar": len(hepsi),
        "taban": olc(hepsi, "taban"),
        "sift": olc(hepsi, "sift"),
        "orb": olc(hepsi, "orb"),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(sonuc, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")

    print(f"\n{'kol':8s} {'IoU0,25 yanlis':>15s} {'IoU0,50 yanlis':>15s} "
          f"{'IoU0,50 bulma':>14s} {'yokken kabul':>13s}")
    for kol in ("taban", "sift", "orb"):
        r = sonuc[kol]
        print(f"{kol:8s} {str(r['iou_025']['yanlis_kabul_orani']):>15s} "
              f"{str(r['iou_05']['yanlis_kabul_orani']):>15s} "
              f"{str(r['iou_05']['bulma_orani']):>14s} "
              f"{str(r['hedef_yokken_kabul_orani']):>13s}")
    print("->", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
