"""FR_013-015: baseline gorsel odometrinin GERCEK video verisiyle testi.

KITTI odometry sequence 00'in ilk 151 karesinden olusan kucuk, acik kaynakli
bir ornek kullanilir (kaynak: github.com/Transportation-Inspection/visual_odometry,
KITTI Vision Benchmark'tan alinmis grayscale goruntuler + resmi ground-truth
pozlar). Bu, projenin su ana kadar SADECE sentetik veriyle test edilen
odometry/visual_odometry.py modulunun ilk gercek-veri dogrulamasidir.

Senaryo (FR_014/FR_015, H3 ile ayni ruhta): karelerin ilk %60'i "saglikli
GPS" olarak isaretlenir (VO, her karede ground truth ile yeniden hizalanir).
Son %40'inda GPS kesintisi simule edilir (ground truth VO'ya VERILMEZ,
sadece degerlendirme icin saklanir). Boylece kesinti sirasinda VO'nun tek
basina ne kadar sapabildigi gercek sayilarla olculur.

Kullanim:
    python scripts/eval_vo_kitti_sample.py                       # taban
    python scripts/eval_vo_kitti_sample.py --camera-height 1.65  # yukseklikten olcek (AB-16 kol B)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from uav_perception.evaluation.metrics import mean_euclidean_error, rmse  # noqa: E402
from uav_perception.odometry.visual_odometry import (  # noqa: E402
    BaselineVisualOdometry,
    CameraIntrinsics,
    VisualOdometryConfig,
)
from uav_perception.schema import HealthStatus  # noqa: E402

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "kitti_vo_sample"
HEALTHY_FRACTION = 0.6


def load_poses(path: Path) -> np.ndarray:
    """KITTI format: her satir 3x4 [R|t] matrisinin duz-acilmis hali (12 sayi)."""
    rows = []
    for line in path.read_text().strip().splitlines():
        vals = [float(v) for v in line.split()]
        t = np.array([vals[3], vals[7], vals[11]])
        rows.append(t)
    return np.array(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--camera-height", type=float, help="KITTI'de kamera yerden 1,65 m; verilmezse taban surum")
    args = parser.parse_args()
    image_paths = sorted(DATA_DIR.glob("images/*.png"))
    if not image_paths:
        raise SystemExit(f"Goruntu bulunamadi: {DATA_DIR / 'images'}")
    gt_positions = load_poses(DATA_DIR / "poses.txt")
    n = min(len(image_paths), len(gt_positions))
    image_paths = image_paths[:n]
    gt_positions = gt_positions[:n]

    # KITTI sequence 00 resmi kalibrasyonu (CameraParams.txt'den)
    intrinsics = CameraIntrinsics(fx=718.856, fy=718.856, cx=607.1928, cy=185.2157)
    vo = BaselineVisualOdometry(intrinsics, VisualOdometryConfig(
        camera_height_m=args.camera_height, ground_normal=(0.0, 1.0, 0.0),
        ground_roi=(0.25, 0.6, 0.75, 1.0)))  # one bakan kamera: zemin +y

    healthy_until = int(n * HEALTHY_FRACTION)
    preds = []
    for i, img_path in enumerate(image_paths):
        gray = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
        is_healthy = i < healthy_until
        health_status = HealthStatus.SAGLIKLI if is_healthy else HealthStatus.SAGLIKSIZ
        gt_translation = tuple(gt_positions[i]) if is_healthy else None
        est = vo.process_frame(gray, health_status=health_status, gt_translation=gt_translation)
        preds.append([est.x, est.y, est.z])

    preds = np.array(preds)

    # Teshis icin diziler saklanir (scripts/vo_teshis.py bunlari okur).
    kayit = Path(__file__).resolve().parent.parent / "runs" / "degerlendirme"
    kayit.mkdir(parents=True, exist_ok=True)
    np.save(kayit / "vo_kitti.tahmin.npy", preds)
    np.save(kayit / "vo_kitti.gercek.npy", gt_positions)
    np.save(kayit / "vo_kitti.sinir.npy", np.array([healthy_until]))

    healthy_err = mean_euclidean_error(preds[:healthy_until], gt_positions[:healthy_until])
    healthy_rmse = rmse(preds[:healthy_until], gt_positions[:healthy_until])
    outage_err = mean_euclidean_error(preds[healthy_until:], gt_positions[healthy_until:])
    outage_rmse = rmse(preds[healthy_until:], gt_positions[healthy_until:])
    overall_err = mean_euclidean_error(preds, gt_positions)

    print(f"Toplam kare: {n} (saglikli: {healthy_until}, kesinti: {n - healthy_until})")
    print(f"Saglikli bolum  - ortalama Oklid hatasi: {healthy_err:.3f} m, RMSE: {healthy_rmse:.3f} m")
    print(f"Kesinti bolumu  - ortalama Oklid hatasi: {outage_err:.3f} m, RMSE: {outage_rmse:.3f} m")
    if args.camera_height:
        print(f"Zemin duzlemi bulunamayan kare: {vo.ground_scale_failures}")
    print(f"Tum dizi        - ortalama Oklid hatasi: {overall_err:.3f} m")

    out_path = Path(__file__).resolve().parent.parent / "docs" / (
        "vo_kitti_sample_trajectory_olcekli.png" if args.camera_height else "vo_kitti_sample_trajectory.png")
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        plt.figure(figsize=(6, 6))
        plt.plot(gt_positions[:, 0], gt_positions[:, 2], "g-", label="Ground truth")
        plt.plot(preds[:healthy_until, 0], preds[:healthy_until, 2], "b-", label="VO (saglikli, hizalaniyor)")
        plt.plot(preds[healthy_until:, 0], preds[healthy_until:, 2], "r-", label="VO (GPS kesintisi)")
        plt.axvline(x=0, color="gray", linestyle=":", linewidth=0.5)
        plt.xlabel("x (m)")
        plt.ylabel("z (m)")
        plt.legend()
        plt.title(("Yukseklikten olcekli VO" if args.camera_height else "Taban VO") + " - KITTI ornek dizi")
        plt.axis("equal")
        plt.savefig(out_path, dpi=120)
        print(f"Yorunge grafigi kaydedildi: {out_path}")
    except ImportError:
        pass


if __name__ == "__main__":
    main()
