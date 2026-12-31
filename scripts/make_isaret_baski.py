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

    # KALIBRASYON CETVELI. Kirtasiyeler cogu zaman "sayfaya sigdir" ile basar ve
    # olcek %4-5 kayar. Olceklenmesi sorun degil; SORUN olcegi bilmemektir, cunku
    # irtifa karsiligi tamamen gercek capa baglidir. Bu cetvel sayesinde basili
    # sayfadan olcek dogrudan okunur ve karsilik yeniden hesaplanabilir.
    cet_y = 22 * mm
    cet_x = (genislik - 100 * mm) / 2
    c.setStrokeColorRGB(0.2, 0.2, 0.2)
    c.setLineWidth(0.8)
    c.line(cet_x, cet_y, cet_x + 100 * mm, cet_y)
    for i in range(11):  # her santimde cizgi, her 5 cm'de uzun
        x = cet_x + i * 10 * mm
        uzun = 3.5 * mm if i % 5 == 0 else 2 * mm
        c.line(x, cet_y, x, cet_y + uzun)
    c.setFillColorRGB(0.2, 0.2, 0.2)
    c.setFont("Helvetica", 7)
    c.drawCentredString(genislik / 2, cet_y - 4 * mm,
                        "BU CIZGI TAM 100 mm OLMALI - cetvelle olcun")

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


def _png(klasor: Path, ad: str, renk: Color, kenar: int = 1400) -> Path:
    """Yazici yoksa: ekranda tam ekran acilip fotograflanacak surum.

    Kagit kadar iyi degil - ekran kendi isigini uretir, gercek golge ve
    malzeme dokusu olusmaz - ama masrafsizdir ve gercek kamera/objektif
    yine devrededir. Fark veri kumesinde KAYITLI tutulmali (kaynak alani).
    """
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (kenar, kenar), (255, 255, 255))
    d = ImageDraw.Draw(img)
    r = int(kenar * 0.46)
    m = kenar // 2
    d.ellipse([m - r, m - r, m + r, m + r], fill=tuple(int(k * 255) for k in (renk.red, renk.green, renk.blue)))
    punto = int(r * 0.64)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", punto)
    except OSError:
        font = ImageFont.load_default()
    kutu = d.textbbox((0, 0), ad, font=font)
    d.text((m - (kutu[2] - kutu[0]) / 2 - kutu[0], m - (kutu[3] - kutu[1]) / 2 - kutu[1]),
           ad, fill=(255, 255, 255), font=font)
    yol = klasor / f"ekran_{ad.replace(chr(304), chr(73)).lower()}.png"
    img.save(yol)
    return yol


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/baski/uap_uai_isaretleri.pdf")
    ap.add_argument("--rapor", action="store_true", help="olcek tablosunu yazdir")
    ap.add_argument("--png", action="store_true", help="ekrandan cekim icin PNG de uret")
    args = ap.parse_args()

    cikti = ROOT / args.out
    cikti.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(cikti), pagesize=A4)
    for ad, renk in (UAP, UAI):
        for cap in CAPLAR_MM:
            _sayfa(c, ad, renk, cap)
    c.save()
    print(f"{len(CAPLAR_MM) * 2} sayfa -> {cikti}")

    if args.png:
        for ad, renk in (UAP, UAI):
            print(f"ekran surumu -> {_png(cikti.parent, ad, renk)}")

    if args.rapor:
        print("\nbasili cap -> kac metre mesafeden cekersen hangi irtifaya denk gelir")
        print(f"{'cap':>6}  " + "  ".join(f"{m:>5.1f}m" for m in (0.5, 1.0, 1.5, 2.0)))
        for cap in CAPLAR_MM:
            oran = GERCEK_CAP_M / (cap / 1000)
            print(f"{cap:>4}mm  " + "  ".join(f"{oran * m:>5.0f}m" for m in (0.5, 1.0, 1.5, 2.0)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
