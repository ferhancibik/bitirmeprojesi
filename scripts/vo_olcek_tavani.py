"""TAVAN DENEYI: adim uzunlugu bilinseydi VO ne kadar iyi olurdu?

Bu bir SONUC DEGIL, bir ust sinirdir. Gercek adim uzunlugu yer gercegindan
okunup VO'ya veriliyor (oracle). Amac, stereo ya da IMU yazmadan once
"adim uzunlugunu bilmek sorunu cozer mi" sorusunu ucuza yanitlamak.

Teshis (scripts/vo_teshis.py) sunu gosterdi: camera_height_m verilmediginde
_metric_step her kare icin 1.0 donuyor, yani VO her karede ayni mesafe kat
edildigini varsayiyor. Otomobilde (sabit hiz) bu yaklasik dogru, yon hatasi
1,6 derece. Quadrotorda degil: karelerin %5'i neredeyse duruyor ve VO o
karelerde de tam boy adim ekliyor, ustelik oteleme sifira yakinken
recoverPose'un yonu gurultu. Yon hatasi 92 derece, yani rastgele.

Eger bu deney yon hatasini belirgin dusururse cozum nettir: olcegi disaridan
ver (EuRoC'ta stereo cifti ya da 200 Hz IMU hazir duruyor, ikisi de
kullanilmiyor). Dusurmezse sorun baska yerdedir ve stereo yazmak bos emek
olurdu.

Kullanim:
    py scripts/vo_olcek_tavani.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "src"))

from uav_perception.odometry.visual_odometry import (  # noqa: E402
    BaselineVisualOdometry,
    CameraIntrinsics,
    VisualOdometryConfig,
)
from uav_perception.schema import HealthStatus  # noqa: E402

sys.path.insert(0, str(KOK / "scripts"))
from eval_vo_euroc import BOZULMA, CX, CY, DIZI, FX, FY, SAGLIKLI_ORAN, csv_oku, esle  # noqa: E402


class OracleOlcekVO(BaselineVisualOdometry):
    """Adim uzunlugunu disaridan alir. Yalniz TAVAN olcmek icindir."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.sonraki_adim = 1.0

    def _metric_step(self, *_a, **_k) -> float:
        return self.sonraki_adim


def main() -> int:
    kare_z, dosya = csv_oku(DIZI / "cam0" / "data.csv", 1)
    yg_z, yg_ham = csv_oku(DIZI / "state_groundtruth_estimate0" / "data.csv", 3)
    yg_konum = np.array([[float(v) for v in r] for r in yg_ham])
    gecerli = (kare_z >= yg_z[0]) & (kare_z <= yg_z[-1])
    kare_z = kare_z[gecerli]
    dosya = [d for d, g in zip(dosya, gecerli, strict=True) if g]
    konum = yg_konum[esle(kare_z, yg_z)]
    n = len(dosya)

    K = np.array([[FX, 0, CX], [0, FY, CY], [0, 0, 1]])
    vo = OracleOlcekVO(CameraIntrinsics(fx=FX, fy=FY, cx=CX, cy=CY),
                       VisualOdometryConfig())
    sinir = int(n * SAGLIKLI_ORAN)
    tahmin = []
    for i, ad in enumerate(dosya):
        gri = cv2.undistort(cv2.imread(str(DIZI / "cam0" / "data" / ad),
                                       cv2.IMREAD_GRAYSCALE), K, BOZULMA)
        # ORACLE: gercek adim uzunlugu. Bu yuzden sonuc bir ust sinirdir.
        vo.sonraki_adim = (float(np.linalg.norm(konum[i] - konum[i - 1]))
                           if i else 1.0)
        saglikli = i < sinir
        e = vo.process_frame(gri,
                             health_status=HealthStatus.SAGLIKLI if saglikli
                             else HealthStatus.SAGLIKSIZ,
                             gt_translation=tuple(konum[i]) if saglikli else None)
        tahmin.append([e.x, e.y, e.z])
        if (i + 1) % 800 == 0:
            print(f"  {i + 1}/{n}")

    tahmin = np.array(tahmin)
    dg, dt = np.diff(konum[sinir:], axis=0), np.diff(tahmin[sinir:], axis=0)
    ng, nt = np.linalg.norm(dg, axis=1), np.linalg.norm(dt, axis=1)
    m = (ng > 1e-4) & (nt > 1e-4)
    aci = np.degrees(np.arccos(np.clip(
        np.sum(dg[m] * dt[m], axis=1) / (ng[m] * nt[m]), -1, 1)))
    hata = float(np.linalg.norm(tahmin[sinir:] - konum[sinir:], axis=1).mean())

    sonuc = {"deney": "TAVAN (oracle olcek) -- sonuc degil, ust sinir",
             "kare": n, "kesinti_ortalama_m": round(hata, 4),
             "yon_ortanca_derece": round(float(np.median(aci)), 1),
             "yon_90_uzeri_yuzde": round(float(100 * (aci > 90).mean()), 1),
             "karsilastirma_olceksiz": {"kesinti_ortalama_m": 5.3782,
                                        "yon_ortanca_derece": 91.8}}
    for k, v in sonuc.items():
        print(f"  {k:26s} {v}")
    (KOK / "runs" / "degerlendirme" / "vo_olcek_tavani.json").write_text(
        json.dumps(sonuc, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
