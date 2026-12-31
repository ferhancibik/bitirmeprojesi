"""Gazebo'nun protobuf metin ciktisini kare basina gercek konuma cevirir.

Girdi:
  odom.txt         gz topic -e -t /model/iha/odometry ciktisi
  camera_info.txt  her karenin zaman damgasi (ayni hizda yayinlanir)
Cikti:
  gercek_konum.csv  kare, t, x, y, z, qw, qx, qy, qz
  kamera.json       fx, fy, cx, cy, bozulma  (gorsel odometrinin ihtiyaci)

Neden eslestirme gerekiyor: kareler diske sirali adla yaziliyor, zaman damgasi
tasimiyor. camera_info her kareyle ayni damgayi yayinladigi icin kare sirasini
zamana baglayan kopru o.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

_SAYI = r"-?\d+(?:\.\d+)?(?:e-?\d+)?"


def _mesajlara_bol(metin: str) -> list[str]:
    """Her mesaj 'header {' ile baslar; o sinirlardan boler."""
    yerler = [m.start() for m in re.finditer(r"^header \{", metin, re.M)]
    return [metin[a:b] for a, b in zip(yerler, yerler[1:] + [len(metin)])]


def _zaman(blok: str) -> float | None:
    m = re.search(r"stamp \{\s*sec:\s*(\d+)\s*(?:nsec:\s*(\d+))?", blok)
    if not m:
        return None
    return int(m.group(1)) + int(m.group(2) or 0) / 1e9


def _alan(blok: str, bolum: str, ad: str, varsayilan: float = 0.0) -> float:
    """pose { position { x: 1 } } gibi ic ice alanlardan deger ceker."""
    m = re.search(rf"{bolum} \{{(.*?)\n  \}}", blok, re.S)
    govde = m.group(1) if m else blok
    m2 = re.search(rf"\b{ad}:\s*({_SAYI})", govde)
    return float(m2.group(1)) if m2 else varsayilan


def _ic_parametreler(blok: str) -> dict | None:
    """camera_info'dan fx, fy, cx, cy ve bozulma katsayilarini cikarir.

    Elle hesaplamak yerine simulasyonun kendi bildirdigi degerler aliniyor:
    gorsel odometri yanlis odak uzakligiyla beslenirse olcek hatasi dogar ve
    hata kaynagi kameranin kendisi mi yoksa yontem mi, ayirt edilemez.
    """
    m = re.search(r"intrinsics \{(.*?)\n\}", blok, re.S)
    if not m:
        return None
    k = [float(x) for x in re.findall(rf"k:\s*({_SAYI})", m.group(1))]
    if len(k) < 9:
        return None
    b = re.search(r"distortion \{(.*?)\n\}", blok, re.S)
    bozulma = [float(x) for x in re.findall(rf"k:\s*({_SAYI})", b.group(1))] if b else []
    en = re.search(rf"^width:\s*({_SAYI})", blok, re.M)
    boy = re.search(rf"^height:\s*({_SAYI})", blok, re.M)
    return {
        "fx": k[0], "fy": k[4], "cx": k[2], "cy": k[5],
        "bozulma": bozulma,
        "genislik": int(float(en.group(1))) if en else None,
        "yukseklik": int(float(boy.group(1))) if boy else None,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ucus_dizini")
    args = ap.parse_args()
    d = Path(args.ucus_dizini)

    odom = _mesajlara_bol((d / "odom.txt").read_text(errors="ignore"))
    kayit = []
    for b in odom:
        t = _zaman(b)
        if t is None:
            continue
        kayit.append((
            t,
            _alan(b, "position", "x"), _alan(b, "position", "y"), _alan(b, "position", "z"),
            _alan(b, "orientation", "w", 1.0), _alan(b, "orientation", "x"),
            _alan(b, "orientation", "y"), _alan(b, "orientation", "z"),
        ))
    kayit.sort()

    ci = d / "camera_info.txt"
    if ci.exists():
        bloklar = _mesajlara_bol(ci.read_text(errors="ignore"))
        kare_t = sorted(t for t in (_zaman(b) for b in bloklar) if t)
        for b in bloklar:
            ic = _ic_parametreler(b)
            if ic:
                (d / "kamera.json").write_text(
                    json.dumps(ic, indent=2, ensure_ascii=False), encoding="utf-8")
                break
    else:
        kare_t = [t for t, *_ in kayit]

    kareler = sorted((d / "kareler").glob("*.png"))
    n = min(len(kareler), len(kare_t))

    with (d / "gercek_konum.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kare", "dosya", "t", "x", "y", "z", "qw", "qx", "qy", "qz"])
        for i in range(n):
            t = kare_t[i]
            en_yakin = min(kayit, key=lambda r: abs(r[0] - t))
            w.writerow([i, kareler[i].name, f"{t:.3f}"] + [f"{v:.6f}" for v in en_yakin[1:]])

    if n:
        ilk, son = kayit[0], kayit[-1]
        # Iki olcu ayri ayri gerekiyor: donusli ucusta yer degistirme yoldan
        # kisadir, sadece birine bakmak yanlis sonuc verir.
        yer_degistirme = sum((son[i] - ilk[i]) ** 2 for i in (1, 2, 3)) ** 0.5
        yol = sum(
            sum((b[i] - a[i]) ** 2 for i in (1, 2, 3)) ** 0.5
            for a, b in zip(kayit, kayit[1:])
        )
        print(f"{n} kare eslestirildi -> {d / 'gercek_konum.csv'}")
        print(f"  baslangic: ({ilk[1]:.2f}, {ilk[2]:.2f}, {ilk[3]:.2f})")
        print(f"  bitis    : ({son[1]:.2f}, {son[2]:.2f}, {son[3]:.2f})")
        print(f"  kat edilen yol: {yol:.2f} m   yer degistirme: {yer_degistirme:.2f} m"
              f"   sure: {son[0] - ilk[0]:.1f} sn")
    else:
        print("UYARI: eslestirilecek kare bulunamadi")


if __name__ == "__main__":
    main()
