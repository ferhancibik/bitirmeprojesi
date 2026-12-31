"""D2: UAP/UAI isaretlerini A4'e basilabilir PDF olarak uretir.

Neden gerekli: UAP (inilebilir alan isareti) ve UAI (inilemez alan isareti)
dogada bulunan nesneler degildir; yarisma sahasina konan/boyanan isaretlerdir.
Bu yuzden "gercek ornek" toplamanin yolu, sartnamedeki isareti BASIP
yukaridan fotograflamaktir.

Olculer 2026 TEKNOFEST Havacilikta Yapay Zeka Teknik Sartnamesi, bolum 2.1.2
(s. 13), Sekil 7/8'den alindi (bkz. docs/veri_indirme_notlari.md):
  UAP : 4,5 m capinda daire, acik mavi RGB(136,208,241), beyaz "UAP" yazisi
  UAI : 4,5 m capinda daire, kirmizi  RGB(231,35,39),  beyaz "UAI" yazisi

Her sayfada tek bir daire var ve capi sayfanin kenarina yaziliyor; cunku
fotografin hangi yukseklige karsilik geldigi capa baglidir (bkz. --rapor).

Kullanim:
    py scripts/make_isaret_baski.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

from reportlab.lib.colors import Color, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]

# ReportLab'in gomulu Helvetica'sinda Turkce "I" (U+0130) YOKTUR: o harf
# dolu bir kutu olarak basilir. Isaretin uzerindeki yazi tam da "UAI"
# oldugu icin gercek bir TrueType yazi tipi kaydediliyor.
YAZI = "Helvetica-Bold"
for _aday in ("C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
    if Path(_aday).exists():
        pdfmetrics.registerFont(TTFont("IsaretKalin", _aday))
        YAZI = "IsaretKalin"
        break

UAP = ("UAP", Color(136 / 255, 208 / 255, 241 / 255))
UAI = ("UAİ", Color(231 / 255, 35 / 255, 39 / 255))

GERCEK_CAP_M = 4.5  # sartname: 4,5 m

# Basilacak caplar (mm). Farkli cap = farkli benzetilen yukseklik; tek bir
# mesafeden cekip bile yukseklik cesitliligi elde edilebilsin diye birkac tane.
CAPLAR_MM = [190, 120, 70, 40]


def _sayfa(c: canvas.Canvas, ad: str, renk: Color, cap_mm: float) -> None:
    genislik, yukseklik = A4
    cap = cap_mm * mm
    mx, my = genislik / 2, yukseklik / 2

    c.setFillColor(renk)
    c.circle(mx, my, cap / 2, stroke=0, fill=1)

    # Beyaz kalin yazi, capin ~%32'si (sentetik ureticiyle ayni oran)
    punto = cap * 0.32 / mm * 2.83
    c.setFillColor(white)
    c.setFont(YAZI, punto)
    c.drawCentredString(mx, my - punto * 0.35, ad)

    # Kenar notu: hangi cap, hangi yukseklige karsilik geliyor
    c.setFillColorRGB(0.45, 0.45, 0.45)
    c.setFont("Helvetica", 8)  # kenar notu ASCII
    c.drawString(
        14 * mm,
        10 * mm,
        f"{ad.replace(chr(304), chr(73))} · basili cap {cap_mm:.0f} mm · gercegi {GERCEK_CAP_M} m · "
        f"1 m mesafeden cekim ≈ {GERCEK_CAP_M / (cap_mm / 1000):.0f} m irtifa",
    )
    c.showPage()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/baski/uap_uai_isaretleri.pdf")
    ap.add_argument("--rapor", action="store_true", help="olcek tablosunu yazdir")
    args = ap.parse_args()

    cikti = ROOT / args.out
    cikti.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(cikti), pagesize=A4)
    for ad, renk in (UAP, UAI):
        for cap in CAPLAR_MM:
            _sayfa(c, ad, renk, cap)
    c.save()
    print(f"{len(CAPLAR_MM) * 2} sayfa -> {cikti}")

    if args.rapor:
        print("\nbasili cap -> kac metre mesafeden cekersen hangi irtifaya denk gelir")
        print(f"{'cap':>6}  " + "  ".join(f"{m:>5.1f}m" for m in (0.5, 1.0, 1.5, 2.0)))
        for cap in CAPLAR_MM:
            oran = GERCEK_CAP_M / (cap / 1000)
            print(f"{cap:>4}mm  " + "  ".join(f"{oran * m:>5.0f}m" for m in (0.5, 1.0, 1.5, 2.0)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
