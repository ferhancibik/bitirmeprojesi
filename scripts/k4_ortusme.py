"""Ucuslarin yer ayak izleri birbirine ne kadar biniyor, onu olcer.

Neden gerekli: vize raporunun esli bootstrap protokolu "bagimsiz ucus" istiyor.
Ayni zemin seridinin uzerinden gecen iki ucusun goruntu icerigi birbirinin
tekrari olur; o ikisi iki bagimsiz gozlem sayilamaz. Bu yuzden bagimsizlik
iddiasi lafla degil olculerek konuluyor.

Yontem: her ucusun her karesinde kameranin yere bastigi alan, o yukseklikteki
cevrel daireyle isaretleniyor. Daire gercek dikdortgen goruntuden genis, yani
ortusmeyi oldugundan FAZLA gosterir; dusuk cikarsa iddia saglamdir. Bu secim
bilerek yapildi: kameranin hangi kenarinin hangi dunya eksenine dustugunu
varsaymak zorunda kalmamak icin.

Kullanim:
  py -I scripts/k4_ortusme.py [--dizin sim/ucuslar] [--harita sim/ornek/k4_koridorlar.png]
"""
from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

import numpy as np

HFOV = 1.047     # radyan (ucus.sdf)


def _kapsam(csv_yol: Path, gx: np.ndarray, gy: np.ndarray) -> np.ndarray:
    m = np.zeros(gx.shape, bool)
    with csv_yol.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            x, y, z = float(r["x"]), float(r["y"]), float(r["z"])
            yari = z * math.tan(HFOV / 2.0)
            m |= ((gx - x) ** 2 + (gy - y) ** 2) <= yari * yari
    return m


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dizin", default="sim/ucuslar")
    ap.add_argument("--zemin", type=float, default=150.0, help="zemin kenari (m)")
    ap.add_argument("--adim", type=float, default=0.25, help="izgara cozunurlugu (m)")
    ap.add_argument("--harita", default="", help="koridor haritasi PNG yolu (bos = yazma)")
    args = ap.parse_args()

    yari = args.zemin / 2.0
    n = int(args.zemin / args.adim)
    eksen = np.linspace(-yari, yari, n)
    gx, gy = np.meshgrid(eksen, eksen)
    hucre = args.adim ** 2

    kapsam: dict[str, np.ndarray] = {}
    for d in sorted(Path(args.dizin).iterdir()):
        f = d / "gercek_konum.csv"
        if d.is_dir() and f.exists():
            kapsam[d.name] = _kapsam(f, gx, gy)
    if not kapsam:
        raise SystemExit(f"{args.dizin} altinda gercek_konum.csv bulunamadi")

    print("| ucus | kapsanan alan m2 | zeminin yuzdesi |")
    print("|---|---|---|")
    for k, m in kapsam.items():
        print(f"| {k} | {m.sum() * hucre:.0f} | %{m.sum() / m.size * 100:.1f} |")

    ad = list(kapsam)
    ciftler = []
    for i in range(len(ad)):
        for j in range(i + 1, len(ad)):
            a, b = kapsam[ad[i]], kapsam[ad[j]]
            kucuk = min(a.sum(), b.sum())
            ciftler.append(((a & b).sum() / kucuk * 100 if kucuk else 0.0, ad[i], ad[j]))
    ciftler.sort(reverse=True)

    ort = sum(o for o, _, _ in ciftler) / len(ciftler)
    print(f"\n**Ikili ortusme** (kesisimin kucuk ayak izine orani), {len(ciftler)} cift:")
    print(f"- ortalama: %{ort:.1f}")
    print(f"- en yuksek: %{ciftler[0][0]:.1f}  ({ciftler[0][1]} / {ciftler[0][2]})")
    print(f"- %10'u asan cift sayisi: {sum(1 for o, _, _ in ciftler if o > 10)}")

    birlesim = np.zeros(gx.shape, bool)
    for m in kapsam.values():
        birlesim |= m
    toplam = sum(m.sum() for m in kapsam.values()) * hucre
    print(f"\n- ayak izlerinin toplami : {toplam:.0f} m2")
    print(f"- birlesik kapsam        : {birlesim.sum() * hucre:.0f} m2 "
          f"(zeminin %{birlesim.sum() / birlesim.size * 100:.0f}'i)")
    print(f"- tekrar sayilan alan    : {toplam - birlesim.sum() * hucre:.0f} m2")

    if ort <= 10:
        print("\nOrtalama ortusme %10'un altinda: ucuslar ayri koridorlarda, "
              "bagimsiz gozlem sayilabilirler.")
    else:
        print(f"\nUYARI: ortalama ortusme %{ort:.0f}. Ucuslar ayni zemin seritlerini "
              "paylasiyor, bagimsizlik iddiasi zayif.")

    if args.harita:
        import cv2
        gorsel = np.full((n, n, 3), 40, np.uint8)
        for i, (k, m) in enumerate(kapsam.items()):
            renk = np.array(cv2.applyColorMap(
                np.uint8([[int(255 * i / max(1, len(kapsam) - 1))]]),
                cv2.COLORMAP_HSV)[0, 0], np.uint8)
            gorsel[m] = renk
        gorsel[birlesim & (sum(m.astype(np.uint8) for m in kapsam.values()) > 1)] = (255, 255, 255)
        yol = Path(args.harita)
        yol.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(yol), cv2.flip(gorsel, 0))
        print(f"\nkoridor haritasi -> {yol} (beyaz = birden fazla ucusun gectigi yer)")


if __name__ == "__main__":
    main()
