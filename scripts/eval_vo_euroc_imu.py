"""AB-17: gorsel odometriye jiroskop destekli YONELIM eklemenin etkisi.

Gerekce olculmustur, tahmin degildir. scripts/vo_teshis.py su uc seyi
gosterdi: (1) kare atlayip paralaksi buyutmek yonu duzeltmedi,
(2) gercek adim uzunlugunu vermek (oracle) de duzeltmedi, (3) VO'nun
biriktirdigi donus 100 karede 155 derece sapiyor -- gercek toplam
donusten buyuk. Yani eksik olan olcek degil YONELIM.

Bu betik yonelimi jiroskoptan alir (EuRoC imu0, 200 Hz) ve gorsel
biriktirmeyi devre disi birakir. Konum hala gorseldir; ivmeolcerden konum
tumlenmez.

Sapma (bias) dizinin ilk saniyelerinden kestirilir. Bunun gecerli olmasinin
KOSULU aracin o sirada durmasidir; betik kosulu yer gercegi hizindan
DOGRULAR ve saglanmazsa durur.

Kullanim:
    py scripts/eval_vo_euroc_imu.py
    py scripts/eval_vo_euroc_imu.py --sapma-saniye 0     # sapma duzeltmesi yok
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
sys.path.insert(0, str(KOK / "scripts"))

from eval_vo_euroc import (  # noqa: E402
    BOZULMA,
    CX,
    CY,
    DIZI,
    FX,
    FY,
    SAGLIKLI_ORAN,
    csv_oku,
    esle,
)

from uav_perception.odometry.gyro_orientation import GyroYonelim, sapma_kestir  # noqa: E402
from uav_perception.odometry.visual_odometry import (  # noqa: E402
    BaselineVisualOdometry,
    CameraIntrinsics,
    VisualOdometryConfig,
)
from uav_perception.schema import HealthStatus  # noqa: E402

# cam0/sensor.yaml T_BS: kamera eksenlerini govde eksenlerine goturur.
R_GOVDE_KAMERA = np.array([
    [0.0148655429818, -0.999880929698, 0.00414029679422],
    [0.999557249008, 0.0149672133247, 0.025715529948],
    [-0.0257744366974, 0.00375618835797, 0.999660727178]])

DURMA_ESIGI_CM_S = 5.0  # bundan hizliysa "duruyor" diyemeyiz


def adim_yonu(gercek: np.ndarray, tahmin: np.ndarray) -> dict:
    dg, dt = np.diff(gercek, axis=0), np.diff(tahmin, axis=0)
    ng, nt = np.linalg.norm(dg, axis=1), np.linalg.norm(dt, axis=1)
    m = (ng > 1e-4) & (nt > 1e-4)
    aci = np.degrees(np.arccos(np.clip(
        np.sum(dg[m] * dt[m], axis=1) / (ng[m] * nt[m]), -1.0, 1.0)))
    return {"yon_ortanca_derece": round(float(np.median(aci)), 1),
            "yon_90_uzeri_yuzde": round(float(100 * (aci > 90).mean()), 1)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sapma-saniye", type=float, default=2.0,
                    help="sapma kestirimi icin bastaki durus suresi; 0 = kapali")
    ap.add_argument("--oracle-olcek", action="store_true",
                    help="TAVAN deneyi: adim uzunlugunu yer gercegindan al. "
                         "Sonuc degil ust sinirdir; olcek kaynagi (stereo ya "
                         "da ivmeolcer) eklemeye deger mi onu gosterir.")
    ap.add_argument("--bilinen-donus", action="store_true",
                    help="otelemeyi recoverPose yerine bilinen-donus cozucusuyle bul")
    ns = ap.parse_args()

    kare_z, dosya = csv_oku(DIZI / "cam0" / "data.csv", 1)
    yg_z, yg_ham = csv_oku(DIZI / "state_groundtruth_estimate0" / "data.csv", 10)
    yg_konum = np.array([[float(v) for v in r[:3]] for r in yg_ham])
    yg_hiz = np.linalg.norm([[float(v) for v in r[7:10]] for r in yg_ham], axis=1)

    imu_z, imu_ham = csv_oku(DIZI / "imu0" / "data.csv", 3)
    omega = np.array([[float(v) for v in r] for r in imu_ham])

    sapma = None
    if ns.sapma_saniye > 0:
        pencere = (yg_z - yg_z[0]) / 1e9 <= ns.sapma_saniye
        en_hizli = float(yg_hiz[pencere].max() * 100)
        if en_hizli > DURMA_ESIGI_CM_S:
            raise SystemExit(
                f"sapma kestirilemez: ilk {ns.sapma_saniye} sn icinde arac "
                f"{en_hizli:.1f} cm/s'ye ciktiysa DURMUYOR demektir")
        n_ornek = int(((imu_z - imu_z[0]) / 1e9 <= ns.sapma_saniye).sum())
        sapma = sapma_kestir(omega, n_ornek)
        print(f"sapma {n_ornek} ornekten kestirildi (arac duruyor, en hizli "
              f"{en_hizli:.2f} cm/s): {np.round(sapma, 6)} rad/s")

    gyro = GyroYonelim(imu_z, omega, sapma=sapma)

    gecerli = (kare_z >= yg_z[0]) & (kare_z <= yg_z[-1])
    kare_z = kare_z[gecerli]
    dosya = [d for d, g in zip(dosya, gecerli, strict=True) if g]
    konum = yg_konum[esle(kare_z, yg_z)]
    n = len(dosya)

    K = np.array([[FX, 0, CX], [0, FY, CY], [0, 0, 1]])
    yapilandirma = VisualOdometryConfig(known_rotation_translation=ns.bilinen_donus)
    if ns.oracle_olcek:
        class _OracleVO(BaselineVisualOdometry):
            """Adim uzunlugunu disaridan alir. YALNIZ tavan olcmek icin."""

            sonraki_adim = 1.0

            def _metric_step(self, *_a, **_k) -> float:
                return self.sonraki_adim

        vo = _OracleVO(CameraIntrinsics(fx=FX, fy=FY, cx=CX, cy=CY), yapilandirma)
    else:
        vo = BaselineVisualOdometry(CameraIntrinsics(fx=FX, fy=FY, cx=CX, cy=CY),
                                    yapilandirma)
    sinir = int(n * SAGLIKLI_ORAN)
    tahmin = []
    for i, ad in enumerate(dosya):
        gri = cv2.undistort(cv2.imread(str(DIZI / "cam0" / "data" / ad),
                                       cv2.IMREAD_GRAYSCALE), K, BOZULMA)
        if ns.oracle_olcek:
            vo.sonraki_adim = (float(np.linalg.norm(konum[i] - konum[i - 1]))
                               if i else 1.0)
        saglikli = i < sinir
        e = vo.process_frame(
            gri,
            health_status=HealthStatus.SAGLIKLI if saglikli else HealthStatus.SAGLIKSIZ,
            gt_translation=tuple(konum[i]) if saglikli else None,
            orientation=gyro.kamera_yonelimi(int(kare_z[i]), R_GOVDE_KAMERA))
        tahmin.append([e.x, e.y, e.z])
        if (i + 1) % 800 == 0:
            print(f"  {i + 1}/{n}")

    tahmin = np.array(tahmin)
    hata = lambda a, b: round(float(np.linalg.norm(a - b, axis=1).mean()), 4)  # noqa: E731
    sonuc = {
        "deney": "AB-17: jiroskop destekli yonelim",
        "bilinen_donus_cozucusu": ns.bilinen_donus,
        "oracle_olcek": ns.oracle_olcek,
        "sapma_saniye": ns.sapma_saniye, "kare": n, "saglikli_kare": sinir,
        "saglikli_ortalama_m": hata(tahmin[:sinir], konum[:sinir]),
        "kesinti_ortalama_m": hata(tahmin[sinir:], konum[sinir:]),
        "saglikli_yon": adim_yonu(konum[:sinir], tahmin[:sinir]),
        "kesinti_yon": adim_yonu(konum[sinir:], tahmin[sinir:]),
        "taban_gorsel_yonelim": {"saglikli_ortalama_m": 1.1102,
                                 "kesinti_ortalama_m": 5.3782,
                                 "saglikli_yon_ortanca": 84.3,
                                 "kesinti_yon_ortanca": 91.8},
    }
    for k, v in sonuc.items():
        print(f"  {k:24s} {v}")
    ek = ("_oracle" if ns.oracle_olcek else "") + ("_bilinendonus" if ns.bilinen_donus else "") + ("" if ns.sapma_saniye else "_sapmasiz")
    cikti = KOK / "runs" / "degerlendirme" / f"vo_euroc_imu{ek}.json"
    cikti.write_text(json.dumps(sonuc, indent=2, ensure_ascii=False), encoding="utf-8")
    np.save(cikti.with_suffix(".tahmin.npy"), tahmin)
    np.save(cikti.with_suffix(".gercek.npy"), konum)
    print(f"yazildi: {cikti}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
