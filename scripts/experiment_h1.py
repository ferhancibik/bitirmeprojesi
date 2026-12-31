"""H1 (AB-11): kamera hareketini homografiyle telafi etmek gerekli mi?

Vize raporunun H1 hipotezi: *taşıt hareketi, kamera hareketi telafi edilerek
doğru sınıflandırılır.* Ana ölçüt **makro F1**, karşılaştırma tabanı ise
raporun kendi tanımıyla "aynı izler, kamera telafisi kapalı".

NEDEN BU SAHNE

Makro F1 icin hem HAREKETLI hem SABIT nesne, ikisinin de KESIN etiketiyle
gerekiyor. K4 ucuslari kamera hareketini gercek veriyor (benzetimden kesin
konumla), ama zemindeki her sey duruyor; tek basina yalniz "sabit" sinifi
var, makro F1 tanimsiz kalirdi.

Bu yuzden sahneye bilinen yorungeli nesneler bindiriliyor:
  - SABIT nesneler : dunya konumu sabit, goruntude YALNIZ kamera yuzunden kayar
  - HAREKETLI olanlar: dunya konumu bilinen hizla degisir
Etiket tanim geregi kesin; tahmin edilmiyor, olculmuyor, biliniyor.

Tespit edici KULLANILMIYOR. Deneyin degiskeni telafinin kendisi; kutular
zaten bilindigi icin araya tespit hatasi sokmanin anlami yok (AB-11 tespiti
degil telafiyi sinamak icin tanimlandi).

PROJEKSIYON DOGRULANIYOR

Dunya noktasini goruntuye tasiyan formul yanlis olsaydi, sabit nesneler de
hareketli gorunur ve deney kendi kusurunu olcerdi. Bu yuzden kosu basinda bir
gecit var: sabit nesnelerin izdusumu, ARKA PLANDAN bagimsiz olarak olculen
homografinin tasidigi yerle karsilastiriliyor. Ortalama sapma esigi asarsa
deney calismadan durur.

Kullanim:
    py -I scripts/experiment_h1.py --out runs/experiments/h1/sonuc.json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import zlib
from pathlib import Path

import cv2
import numpy as np

KOK = Path(__file__).resolve().parent.parent
if str(KOK / "src") not in sys.path:
    sys.path.insert(0, str(KOK / "src"))

from uav_perception.schema import BoundingBox, MovingStatus  # noqa: E402
from uav_perception.tracking.motion_compensation import (  # noqa: E402
    CameraMotionEstimator,
    MotionCompensationConfig,
)
from uav_perception.tracking.motion_status import (  # noqa: E402
    MotionStatusClassifier,
    MotionStatusConfig,
    baseline_raw_center_motion,
)

KUTU_EN, KUTU_BOY = 46, 24      # bindirilen tasitin piksel boyu (yaklasik gercek olcek)


def _yaw(qw: float, qx: float, qy: float, qz: float) -> float:
    return float(np.arctan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz)))


def ucus_oku(d: Path) -> dict:
    with (d / "gercek_konum.csv").open(encoding="utf-8") as f:
        satir = list(csv.DictReader(f))
    kam = json.loads((d / "kamera.json").read_text(encoding="utf-8"))
    return {
        "ad": d.name,
        "kareler": [d / "kareler" / r["dosya"] for r in satir],
        "konum": np.array([[float(r["x"]), float(r["y"]), float(r["z"])] for r in satir]),
        "yaw": np.array([_yaw(float(r["qw"]), float(r["qx"]), float(r["qy"]), float(r["qz"]))
                         for r in satir]),
        "kamera": kam,
    }


def izdusum(dunya_xy: np.ndarray, kamera_konum: np.ndarray, yaw: float, kam: dict):
    """Zemindeki (X, Y, 0) noktasini goruntu pikseline tasir (nadir kamera).

    Eksen yonleri VARSAYILMADI, olculdu: sensorun 90 derece pitch'i goruntu
    eksenlerini govde eksenlerine gore ceviriyor. duz_01'de kamera +x yonunde
    0,15 m giderken arka planin olculen kaymasi (0, +5,58) px, buyuklugu ise
    f*0,15/h = 5,54 px. Yani govdenin ileri ekseni goruntunun v eksenine, ters
    isaretle dusuyor. Sag el kurali kalan ekseni belirliyor (optik eksen dunya
    -z): u ekseni govdenin sol ekseninin tersi.

    Isaretlerin dogrulugunu deneyin basindaki gecit sinar: yanlis olsalardi
    sabit nesneler de hareketli gorunurdu.
    """
    h = float(kamera_konum[2])
    dx = dunya_xy[0] - kamera_konum[0]
    dy = dunya_xy[1] - kamera_konum[1]
    ileri = dx * np.cos(yaw) + dy * np.sin(yaw)
    sol = -dx * np.sin(yaw) + dy * np.cos(yaw)
    return (kam["cx"] - kam["fx"] * sol / h, kam["cy"] - kam["fy"] * ileri / h)


def nesneleri_kur(ucus: dict, sabit_sayi: int, hareketli_sayi: int,
                  hiz_m_s: float, tohum: int) -> list[dict]:
    """Kameranin gorus alanina dusen, yorungesi bilinen nesneler uretir.

    Nesneler kamera izinin etrafina dagitiliyor ki butun kare boyunca
    goruntude kalsinlar; kaybolan nesne iz olusturamaz.
    """
    rng = np.random.default_rng(tohum)
    nesneler = []
    for i in range(sabit_sayi + hareketli_sayi):
        hareketli = i >= sabit_sayi
        # Iz boyunca rastgele bir ana yakin, yanal olarak dar bir serit icinde
        k = int(rng.integers(len(ucus["konum"]) // 4, 3 * len(ucus["konum"]) // 4))
        taban = ucus["konum"][k][:2] + rng.uniform(-3.0, 3.0, 2)
        aci = float(rng.uniform(0, 2 * np.pi))
        nesneler.append({
            "id": i,
            "baslangic": taban,
            "hiz": np.array([np.cos(aci), np.sin(aci)]) * (hiz_m_s if hareketli else 0.0),
            "gercek": MovingStatus.HAREKETLI if hareketli else MovingStatus.SABIT,
        })
    return nesneler


def _bindir(kare: np.ndarray, merkez, desen: np.ndarray) -> None:
    """Nesne desenini kareye yerlestirir (yerinde degistirir)."""
    u, v = int(round(merkez[0])), int(round(merkez[1]))
    bh, bw = desen.shape[:2]
    y0, x0 = v - bh // 2, u - bw // 2
    y1, x1 = y0 + bh, x0 + bw
    if y0 < 0 or x0 < 0 or y1 > kare.shape[0] or x1 > kare.shape[1]:
        return
    kare[y0:y1, x0:x1] = desen


def _desenler(tohum: int, sayi: int) -> list[np.ndarray]:
    """Birbirinden ayirt edilebilir tasit benzeri desenler."""
    rng = np.random.default_rng(tohum)
    out = []
    for _ in range(sayi):
        d = np.full((KUTU_BOY, KUTU_EN), int(rng.integers(30, 90)), np.uint8)
        cv2.rectangle(d, (4, 4), (KUTU_EN - 5, KUTU_BOY - 5), int(rng.integers(150, 240)), -1)
        cv2.rectangle(d, (10, 8), (KUTU_EN - 11, KUTU_BOY - 9), int(rng.integers(20, 70)), -1)
        out.append(d)
    return out


def ucusu_kos(ucus: dict, nesneler: list[dict], fps: int, esik_px: float,
              gecit_px: float) -> dict:
    kam = ucus["kamera"]
    tahminci = CameraMotionEstimator(MotionCompensationConfig())
    siniflayici = MotionStatusClassifier(MotionStatusConfig(displacement_px_threshold=esik_px))
    desen = _desenler(11, len(nesneler))

    onceki_gri = None
    onceki_merkez: dict[int, tuple[float, float]] = {}
    sonuc = {"telafili": [], "telafisiz": [], "gercek": []}
    gecit_sapma: list[float] = []

    for i in range(len(ucus["kareler"])):
        gri = cv2.imread(str(ucus["kareler"][i]), cv2.IMREAD_GRAYSCALE)
        if gri is None:
            continue
        t = i / fps
        merkezler, kutular = {}, []
        for n in nesneler:
            xy = n["baslangic"] + n["hiz"] * t
            m = izdusum(xy, ucus["konum"][i], float(ucus["yaw"][i]), kam)
            if not (KUTU_EN <= m[0] < gri.shape[1] - KUTU_EN
                    and KUTU_BOY <= m[1] < gri.shape[0] - KUTU_BOY):
                continue
            merkezler[n["id"]] = m
            _bindir(gri, m, desen[n["id"]])
            kutular.append(BoundingBox(
                top_left_x=m[0] - KUTU_EN / 2, top_left_y=m[1] - KUTU_BOY / 2,
                bottom_right_x=m[0] + KUTU_EN / 2, bottom_right_y=m[1] + KUTU_BOY / 2))

        if onceki_gri is not None:
            telafi = tahminci.estimate(onceki_gri, gri, kutular)
            for n in nesneler:
                kimlik = n["id"]
                if kimlik not in merkezler or kimlik not in onceki_merkez:
                    continue
                onceki, simdiki = onceki_merkez[kimlik], merkezler[kimlik]
                karar = siniflayici.update(kimlik, onceki, simdiki, telafi)
                taban = baseline_raw_center_motion(onceki, simdiki, esik_px)
                sonuc["telafili"].append(karar.status)
                sonuc["telafisiz"].append(taban.status)
                sonuc["gercek"].append(n["gercek"])
                # Gecit: SABIT nesnede izdusum ile homografinin tasidigi yer ortusmeli
                if n["gercek"] == MovingStatus.SABIT and telafi.homography is not None:
                    gecit_sapma.append(karar.compensated_displacement_px)

        onceki_gri = gri
        onceki_merkez = merkezler

    return {"kararlar": sonuc, "gecit_sapma_px": gecit_sapma, "gecit_esigi_px": gecit_px}


def makro_f1(gercek: list, tahmin: list) -> dict:
    siniflar = [MovingStatus.HAREKETLI, MovingStatus.SABIT]
    f1ler, ayrinti = [], {}
    for s in siniflar:
        tp = sum(1 for g, t in zip(gercek, tahmin) if g == s and t == s)
        fp = sum(1 for g, t in zip(gercek, tahmin) if g != s and t == s)
        fn = sum(1 for g, t in zip(gercek, tahmin) if g == s and t != s)
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        f1ler.append(f1)
        ayrinti[s.name] = {"P": round(p, 4), "R": round(r, 4), "F1": round(f1, 4),
                           "TP": tp, "FP": fp, "FN": fn}
    return {"makro_f1": round(sum(f1ler) / len(f1ler), 4), "siniflar": ayrinti}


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
    ap.add_argument("--sabit", type=int, default=6)
    ap.add_argument("--hareketli", type=int, default=6)
    ap.add_argument("--hiz", type=float, default=4.0, help="hareketli nesne hizi (m/sn)")
    ap.add_argument("--esik-px", type=float, default=4.0)
    ap.add_argument("--gecit-px", type=float, default=3.0,
                    help="sabit nesnede kabul edilen ortalama kalan yer degistirme")
    ap.add_argument("--fps", type=int, default=10)
    ap.add_argument("--tohum", type=int, default=42)
    args = ap.parse_args()

    dizinler = [d for d in sorted(Path(args.ucuslar).iterdir())
                if d.is_dir() and (d / "gercek_konum.csv").exists()]
    toplam = {"telafili": [], "telafisiz": [], "gercek": []}
    ucus_basina, gecit_hepsi = {}, []

    for d in dizinler:
        u = ucus_oku(d)
        n = nesneleri_kur(u, args.sabit, args.hareketli, args.hiz, _kararli_tohum(args.tohum, d.name))
        r = ucusu_kos(u, n, args.fps, args.esik_px, args.gecit_px)
        for k in toplam:
            toplam[k].extend(r["kararlar"][k])
        gecit_hepsi.extend(r["gecit_sapma_px"])
        if r["kararlar"]["gercek"]:
            ucus_basina[u["ad"]] = {
                "telafili": makro_f1(r["kararlar"]["gercek"], r["kararlar"]["telafili"])["makro_f1"],
                "telafisiz": makro_f1(r["kararlar"]["gercek"], r["kararlar"]["telafisiz"])["makro_f1"],
            }
        print(f"  {u['ad']}: {len(r['kararlar']['gercek'])} karar", flush=True)

    if not toplam["gercek"]:
        print("karar uretilemedi")
        return 1

    gecit_ort = float(np.mean(gecit_hepsi)) if gecit_hepsi else float("inf")
    gecit_gecti = gecit_ort <= args.gecit_px
    print(f"\nGECIT: sabit nesnede ortalama kalan yer degistirme {gecit_ort:.2f} px "
          f"(esik {args.gecit_px}) -> {'GECTI' if gecit_gecti else 'KALDI'}")
    if not gecit_gecti:
        print("Izdusum ya da telafi guvenilmez; sonuc yazilmadi.")
        return 1

    sonuc = {
        "ayar": {"sabit": args.sabit, "hareketli": args.hareketli, "hiz_m_s": args.hiz,
                 "esik_px": args.esik_px, "fps": args.fps, "ucus": len(dizinler),
                 "tohum": args.tohum},
        "gecit": {"sabit_nesne_kalan_yer_degistirme_px": round(gecit_ort, 2),
                  "esik_px": args.gecit_px, "gecti": gecit_gecti},
        "toplam_karar": len(toplam["gercek"]),
        "telafili": makro_f1(toplam["gercek"], toplam["telafili"]),
        "telafisiz": makro_f1(toplam["gercek"], toplam["telafisiz"]),
        "ucus_basina_makro_f1": ucus_basina,
    }
    sonuc["kazanim_makro_f1"] = round(
        sonuc["telafili"]["makro_f1"] - sonuc["telafisiz"]["makro_f1"], 4)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(sonuc, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"\nmakro F1  telafili: {sonuc['telafili']['makro_f1']}  "
          f"telafisiz: {sonuc['telafisiz']['makro_f1']}  "
          f"kazanim: {sonuc['kazanim_makro_f1']}")
    y = sonuc["telafisiz"]["siniflar"]["SABIT"]
    print(f"telafisiz kolda duran nesnelerin yanlis 'hareketli' sayilma orani: "
          f"%{100 * y['FN'] / max(1, y['TP'] + y['FN']):.1f}")
    print("->", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
