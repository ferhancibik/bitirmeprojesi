"""FR_013-015: baseline gorsel odometrinin GERCEK IHA ucusuyla testi (EuRoC).

Neden bu kume: su ana kadar VO yalnizca sentetik veriyle ve KITTI'nin 151
karelik bir orneginde sinandi. KITTI bir OTOMOBIL: duzlemsel, one dogru,
yavas donen bir hareket. Bizim projemiz IHA. EuRoC ise gercek bir quadrotor
ucusu -- 6 serbestlik dereceli, ic mekan, hizli donuslu. Yani bu, modulun
ilk kez KENDI gorev profilinde sinanmasidir.

ETH Zurich Research Collection, DOI 10.3929/ethz-b-000690084, V1_01_easy.
Yer gercegi Vicon (200 Hz); goruntu cam0 (20 Hz, 752x480, gri).

Senaryo eval_vo_kitti_sample.py ile AYNI tutuldu ki iki kume
karsilastirilabilsin: karelerin ilk %60'i saglikli GPS (VO her karede yer
gercegiyle yeniden hizalanir), son %40'inda GPS kesintisi (yer gercegi VO'ya
VERILMEZ, yalniz degerlendirmede kullanilir).

Olcek notu: modul sagl, sagliklı karelerden olcek+donus+oteleme benzerlik
donusumu uyduruyor (_try_realign), dolayisiyla monokuler olcek belirsizligi
ve Vicon/kamera cerceve farki protokolun icinde cozuluyor. Zemin duzlemi
olcegi (camera_height_m) KULLANILMAZ: ic mekan ucusunda kamera yuksekligi
sabit degil.

Kullanim:
    py scripts/eval_vo_euroc.py
    py scripts/eval_vo_euroc.py --max-kare 800
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "src"))

from uav_perception.evaluation.metrics import mean_euclidean_error, rmse  # noqa: E402
from uav_perception.odometry.visual_odometry import (  # noqa: E402
    BaselineVisualOdometry,
    CameraIntrinsics,
    VisualOdometryConfig,
)
from uav_perception.schema import HealthStatus  # noqa: E402

DIZI = KOK / "data" / "raw" / "euroc_acilmis" / "V1_01_easy" / "mav0"
SAGLIKLI_ORAN = 0.6

# cam0/sensor.yaml'dan, birebir
FX, FY, CX, CY = 458.654, 457.296, 367.215, 248.375
BOZULMA = np.array([-0.28340811, 0.07395907, 0.00019359, 1.76187114e-05])


def csv_oku(yol: Path, sutun: int) -> tuple[np.ndarray, list[str]]:
    """EuRoC CSV: ilk satir yorum, ilk alan nanosaniye zaman damgasi."""
    zaman, deger = [], []
    for satir in yol.read_text(encoding="utf-8").splitlines():
        if not satir or satir.startswith("#"):
            continue
        parca = satir.split(",")
        zaman.append(int(parca[0]))
        deger.append(parca[1:1 + sutun] if sutun > 1 else parca[1])
    return np.array(zaman, dtype=np.int64), deger


def esle(kare_z: np.ndarray, yg_z: np.ndarray) -> np.ndarray:
    """Her kareye EN YAKIN yer gercegi orneginin indisi (Vicon 200 Hz, kare 20 Hz).

    searchsorted tek basina yeterli degil: ekleme noktasini verir, en yakini
    degil. Iki komsudan yakin olan secilir. Ayrica cagiran taraf, yer gercegi
    araligi disinda kalan kareleri ATMALIDIR -- V1_01_easy'de Vicon ilk
    kareden ~1 saniye SONRA basliyor, bunlar kenetlenirse sapma 38 ms'e cikar.
    """
    sag = np.searchsorted(yg_z, kare_z).clip(1, len(yg_z) - 1)
    sol = sag - 1
    yakin_sol = np.abs(kare_z - yg_z[sol]) <= np.abs(yg_z[sag] - kare_z)
    return np.where(yakin_sol, sol, sag)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-kare", type=int, default=0, help="0 = hepsi")
    ap.add_argument("--kare-atla", type=int, default=1,
                    help="her N. kare islenir. Teshis: 20 Hz'de kare basina "
                         "hareket ~2 cm; monokuler esas matris bu kadar kucuk "
                         "otelemede yon kestiremez. Atlamak paralaksi buyutur.")
    ns = ap.parse_args()

    kare_z, dosya = csv_oku(DIZI / "cam0" / "data.csv", 1)
    yg_z, yg_ham = csv_oku(DIZI / "state_groundtruth_estimate0" / "data.csv", 3)
    yg_konum = np.array([[float(v) for v in r] for r in yg_ham])

    # Yer gercegi araligi disindaki kareler ATILIR, kenetlenmez.
    gecerli = (kare_z >= yg_z[0]) & (kare_z <= yg_z[-1])
    atilan = int((~gecerli).sum())
    kare_z = kare_z[gecerli]
    dosya = [d for d, g in zip(dosya, gecerli, strict=True) if g]

    indis = esle(kare_z, yg_z)
    konum = yg_konum[indis]
    n = len(kare_z) if not ns.max_kare else min(ns.max_kare, len(kare_z))
    dosya, konum = dosya[:n], konum[:n]
    if ns.kare_atla > 1:
        dosya, konum = dosya[::ns.kare_atla], konum[::ns.kare_atla]
        n = len(dosya)

    sapma_ms = float(np.abs(kare_z[:n] - yg_z[indis[:n]]).mean() / 1e6)
    print(f"kare {n} (yer gercegi araligi disinda {atilan} kare atildi), "
          f"ortalama zaman damgasi sapmasi {sapma_ms:.2f} ms")
    if sapma_ms > 5.0:                      # Vicon 200 Hz -> en fazla 2,5 ms olmali
        raise SystemExit(f"eslestirme bozuk: ortalama sapma {sapma_ms:.2f} ms")

    K = np.array([[FX, 0, CX], [0, FY, CY], [0, 0, 1]])
    vo = BaselineVisualOdometry(
        CameraIntrinsics(fx=FX, fy=FY, cx=CX, cy=CY),
        VisualOdometryConfig())  # zemin olcegi YOK: ic mekan, yukseklik sabit degil

    sinir = int(n * SAGLIKLI_ORAN)
    tahmin = []
    for i, ad in enumerate(dosya):
        gri = cv2.imread(str(DIZI / "cam0" / "data" / ad), cv2.IMREAD_GRAYSCALE)
        if gri is None:
            raise SystemExit(f"okunamadi: {ad}")
        gri = cv2.undistort(gri, K, BOZULMA)   # EuRoC kareleri bozuk; duzeltilmeden
        saglikli = i < sinir                   # esas matris geometrisi yanlis cikar
        kestirim = vo.process_frame(
            gri,
            health_status=HealthStatus.SAGLIKLI if saglikli else HealthStatus.SAGLIKSIZ,
            gt_translation=tuple(konum[i]) if saglikli else None)
        tahmin.append([kestirim.x, kestirim.y, kestirim.z])
        if (i + 1) % 400 == 0:
            print(f"  {i + 1}/{n}")

    tahmin = np.array(tahmin)
    sonuc = {
        "dizi": "EuRoC V1_01_easy", "kare_atla": ns.kare_atla, "kare": n, "atilan_kare": atilan, "saglikli_kare": sinir,
        "kesinti_kare": n - sinir, "zaman_sapmasi_ms": round(sapma_ms, 3),
        "saglikli_ortalama_m": round(float(mean_euclidean_error(tahmin[:sinir], konum[:sinir])), 4),
        "saglikli_rmse_m": round(float(rmse(tahmin[:sinir], konum[:sinir])), 4),
        "kesinti_ortalama_m": round(float(mean_euclidean_error(tahmin[sinir:], konum[sinir:])), 4),
        "kesinti_rmse_m": round(float(rmse(tahmin[sinir:], konum[sinir:])), 4),
        "tum_dizi_ortalama_m": round(float(mean_euclidean_error(tahmin, konum)), 4),
        "yol_uzunlugu_m": round(float(np.linalg.norm(np.diff(konum, axis=0), axis=1).sum()), 2),
    }
    for k, v in sonuc.items():
        print(f"  {k:24s} {v}")

    ek = "" if ns.kare_atla == 1 else f"_atla{ns.kare_atla}"
    cikti = KOK / "runs" / "degerlendirme" / f"vo_euroc{ek}.json"
    cikti.parent.mkdir(parents=True, exist_ok=True)
    cikti.write_text(json.dumps(sonuc, indent=2, ensure_ascii=False), encoding="utf-8")
    np.save(cikti.with_suffix(".tahmin.npy"), tahmin)
    np.save(cikti.with_suffix(".gercek.npy"), konum)
    print(f"yazildi: {cikti}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
