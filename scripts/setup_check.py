"""NFR_001, NFR_005, NFR_009: kurulum dogrulamasi.

Python/kutuphane surumlerini, GPU erisimini ve model agirliklarinin
varligini kontrol eder; kurulum yonergesinin "ilk haftanin kabul kosulu"
oldugu notuyla uyumludur (gereksinim raporu, Gelistirme donanimi bolumu).

Kullanim:
    python scripts/setup_check.py
"""

from __future__ import annotations

import importlib
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_PACKAGES = [
    "numpy",
    "scipy",
    "cv2",
    "pydantic",
    "sqlalchemy",
    "yaml",
    "requests",
    "tqdm",
    "pytest",
]
OPTIONAL_ML_PACKAGES = ["torch", "ultralytics", "supervision"]


def check_package(name: str) -> tuple[bool, str]:
    try:
        mod = importlib.import_module(name)
        version = getattr(mod, "__version__", "?")
        return True, version
    except ImportError as exc:
        return False, str(exc)


def check_gpu() -> None:
    try:
        import torch
    except ImportError:
        print("  [UYARI] torch kurulu degil, GPU kontrolu atlandi.")
        return

    if torch.cuda.is_available():
        name = torch.cuda.get_device_name(0)
        total_gib = torch.cuda.get_device_properties(0).total_memory / (1024**3)
        print(f"  [OK] CUDA kullanilabilir: {name} ({total_gib:.1f} GiB)")
        if total_gib < 5.5:
            print("  [UYARI] NFR_005: tepe GPU bellek hedefi 5.5 GiB; bu GPU daha dusuk kapasiteli.")
    else:
        print("  [UYARI] CUDA bulunamadi; model CPU'da calisacak (cok daha yavas).")


def main() -> int:
    print(f"Python: {sys.version}")
    print(f"Platform: {platform.platform()}")
    print()

    print("Zorunlu paketler:")
    all_ok = True
    for pkg in REQUIRED_PACKAGES:
        ok, info = check_package(pkg)
        print(f"  {'[OK]' if ok else '[EKSIK]'} {pkg} {info if ok else ''}")
        all_ok = all_ok and ok

    print("\nML paketleri (detection/tracking icin gerekli):")
    for pkg in OPTIONAL_ML_PACKAGES:
        ok, info = check_package(pkg)
        print(f"  {'[OK]' if ok else '[EKSIK]'} {pkg} {info if ok else ''}")

    print("\nGPU:")
    check_gpu()

    print("\nModel agirliklari (NFR_001: cevrimdisi calisma icin onceden gerekli):")
    model_path = ROOT / "models" / "yolo11n_visdrone_v3.pt"  # config/default.yaml detection.model_path
    if model_path.exists():
        print(f"  [OK] {model_path}")
    else:
        print(f"  [EKSIK] {model_path} - detection/detector.py bu dosya olmadan calismaz.")

    print("\nKamera kalibrasyonu:")
    calib_path = ROOT / "config" / "camera_intrinsics.yaml"
    print(f"  [{'OK' if calib_path.exists() else 'EKSIK'}] {calib_path} (gercek deger girilmeli)")

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
