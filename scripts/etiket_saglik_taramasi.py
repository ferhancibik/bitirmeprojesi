"""Bir YOLO veri kumesindeki etiketleri bicimsel ve mantiksal hatalara karsi tarar.

Neden: "etiket hatasi bulundu mu?" sorusuna "bakmadim" demek ile "taradim,
cikmadi" demek ayni sey degildir. Bu script o farki olusturur; bulgu
cikmamasi da raporlanabilir bir sonuctur.

Baktiklari:
  bicim        5 alan, sinif tam sayi, koordinatlar 0-1 araliginda
  dejenere     sifir ya da negatif en/boy
  tasma        kutu goruntu sinirini asiyor (merkez +- yari kenar)
  kopya        ayni sinifta birebir ayni kutu iki kez yazilmis
  dev kutu     kare alaninin %90'indan buyuk (genelde etiketleme hatasi)
  bos dosya    goruntu var, etiket dosyasi bos (negatif ornek mi, unutulmus mu?)

Kullanim:
    py scripts/etiket_saglik_taramasi.py --kume data/processed/yolo/visdrone_4sinif
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

TOLERANS = 1e-6  # kayan nokta yuvarlamasi icin; 1.0000001 tasma sayilmaz


def dosyayi_tara(yol: Path, sinif_sayisi: int) -> list[str]:
    """Tek etiket dosyasini tarar, bulunan sorunlarin listesini doner."""
    sorunlar: list[str] = []
    gorulen: set[tuple] = set()
    try:
        satirlar = yol.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return ["okunamadi (metin degil)"]

    if not [s for s in satirlar if s.strip()]:
        return ["bos dosya"]

    for no, satir in enumerate(satirlar, start=1):
        if not satir.strip():
            continue
        parca = satir.split()
        if len(parca) != 5:
            sorunlar.append(f"satir {no}: 5 alan bekleniyordu, {len(parca)} var")
            continue
        try:
            sinif = int(parca[0])
            mx, my, g, y = (float(v) for v in parca[1:])
        except ValueError:
            sorunlar.append(f"satir {no}: sayiya cevrilemedi")
            continue

        if not 0 <= sinif < sinif_sayisi:
            sorunlar.append(f"satir {no}: sinif {sinif} araligin disinda")
        if g <= 0 or y <= 0:
            sorunlar.append(f"satir {no}: dejenere kutu ({g:.4f}x{y:.4f})")
            continue
        for ad, v in (("mx", mx), ("my", my), ("g", g), ("y", y)):
            if not -TOLERANS <= v <= 1 + TOLERANS:
                sorunlar.append(f"satir {no}: {ad}={v:.4f} 0-1 disinda")
        if (mx - g / 2 < -TOLERANS or mx + g / 2 > 1 + TOLERANS
                or my - y / 2 < -TOLERANS or my + y / 2 > 1 + TOLERANS):
            sorunlar.append(f"satir {no}: kutu kare sinirini asiyor")
        if g * y > 0.90:
            sorunlar.append(f"satir {no}: kutu karenin %{g * y * 100:.0f}'ini kapliyor")

        anahtar = (sinif, round(mx, 6), round(my, 6), round(g, 6), round(y, 6))
        if anahtar in gorulen:
            sorunlar.append(f"satir {no}: birebir kopya kutu")
        gorulen.add(anahtar)
    return sorunlar


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kume", required=True, type=Path)
    ap.add_argument("--siniflar", type=int, default=4)
    ap.add_argument("--ornek", type=int, default=10, help="kac ornek sorun yazdirilsin")
    a = ap.parse_args()

    etiketler = sorted((a.kume / "labels").rglob("*.txt"))
    if not etiketler:
        raise SystemExit(f"etiket bulunamadi: {a.kume / 'labels'}")

    sayac: Counter[str] = Counter()
    ornekler: list[str] = []
    for yol in etiketler:
        for sorun in dosyayi_tara(yol, a.siniflar):
            tur = sorun.split(":")[-1].strip() if ":" in sorun else sorun
            tur = tur.split("(")[0].strip()
            sayac[tur] += 1
            if len(ornekler) < a.ornek:
                ornekler.append(f"{yol.relative_to(a.kume)} -> {sorun}")

    print(f"taranan etiket dosyasi: {len(etiketler)}")
    if not sayac:
        print("SONUC: hicbir sorun bulunamadi")
        return 0
    print("\nbulunanlar:")
    for tur, n in sayac.most_common():
        print(f"  {n:>7}  {tur}")
    print("\nornekler:")
    for o in ornekler:
        print(f"  {o}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
