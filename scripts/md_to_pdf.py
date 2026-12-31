"""Markdown -> PDF donusturucu (Turkce destekli).

Kullanim:
    py scripts/md_to_pdf.py <girdi.md> <cikti.pdf> "Belge Basligi" "Alt baslik"

Neden kendi donusturucumuz var: pandoc/LaTeX kurulumu gerektirmeden, Windows'ta
hazir bulunan Arial fontuyla Turkce karakterleri (i, g, s, c, o, u) dogru basar.
Emoji glifleri Arial'de olmadigi icin renkli isaretlere donusturulur.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)

# ---------------------------------------------------------------- fontlar
FONT_DIR = Path(r"C:\Windows\Fonts")
_FACES = {"Ana": "arial.ttf", "Ana-B": "arialbd.ttf",
          "Ana-I": "ariali.ttf", "Ana-BI": "arialbi.ttf"}


def _fontlari_yukle() -> None:
    for ad, dosya in _FACES.items():
        pdfmetrics.registerFont(TTFont(ad, str(FONT_DIR / dosya)))
    pdfmetrics.registerFontFamily("Ana", normal="Ana", bold="Ana-B",
                                  italic="Ana-I", boldItalic="Ana-BI")


# ------------------------------------------------- emoji -> guvenli glif
KIRMIZI, YESIL, TURUNCU, MAVI, GRI = "#c0392b", "#1e8449", "#d68910", "#1f4e79", "#666666"


def _nokta(renk: str) -> str:
    return f'<font color="{renk}">\u25cf</font>'


EMOJI = {
    "\u2705": _nokta(YESIL), "\U0001f7e2": _nokta(YESIL),
    "\u274c": _nokta(KIRMIZI), "\U0001f534": _nokta(KIRMIZI),
    "\U0001f7e1": _nokta(TURUNCU), "\U0001f7e0": _nokta(TURUNCU),
    "\U0001f535": _nokta(MAVI),
    "\u26a0\ufe0f": f'<font color="{TURUNCU}">\u25b2</font>',
    "\u26a0": f'<font color="{TURUNCU}">\u25b2</font>',
    "\u2b50": f'<font color="{TURUNCU}">\u25c6</font>',
    "\U0001f511": f'<font color="{MAVI}">\u25ba</font>',
    "\U0001f6a9": f'<font color="{KIRMIZI}">\u25ba</font>',
    "\U0001f449": "\u2192", "\U0001f50d": "\u25ba", "\U0001f52c": "\u25ba",
    "\U0001f464": "", "\U0001f4ca": "", "\U0001f3af": "", "\U0001f4a1": "\u25ba",
    "\U0001f4dd": "", "\U0001f4c1": "", "\u2611": "\u25a0", "\u2610": "\u25a1",
    "\u2713": "\u2713", "\ufe0f": "",
}
_EMOJI_RE = re.compile("|".join(sorted((re.escape(k) for k in EMOJI), key=len, reverse=True)))
# Arial'de olmayan diger sembolleri at
_KALAN = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF]")


def _temizle(s: str) -> str:
    s = _EMOJI_RE.sub(lambda m: EMOJI[m.group(0)], s)
    return _KALAN.sub("", s)


def _kacis(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _satir_ici(s: str) -> str:
    """Markdown satir ici bicimlendirmeyi reportlab etiketlerine cevirir."""
    s = _kacis(s)
    s = re.sub(r"`([^`]+)`",
               r'<font face="Courier" color="#8e44ad" size="8.5">\1</font>', s)
    s = re.sub(r"\*\*\*(.+?)\*\*\*", r"<b><i>\1</i></b>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+?)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"~~(.+?)~~", r'<strike>\1</strike>', s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<link href="\2" color="#1f4e79">\1</link>', s)
    return _temizle(s)


# ---------------------------------------------------------------- stiller
def _stiller() -> dict[str, ParagraphStyle]:
    t = getSampleStyleSheet()["Normal"]
    ortak = dict(fontName="Ana", textColor=colors.HexColor("#1a1a1a"))
    return {
        "h1": ParagraphStyle("h1", t, fontName="Ana-B", fontSize=19, leading=24,
                             textColor=colors.HexColor("#14365c"),
                             spaceBefore=16, spaceAfter=9),
        "h2": ParagraphStyle("h2", t, fontName="Ana-B", fontSize=14.5, leading=19,
                             textColor=colors.HexColor("#1f4e79"),
                             spaceBefore=13, spaceAfter=6),
        "h3": ParagraphStyle("h3", t, fontName="Ana-B", fontSize=11.8, leading=16,
                             textColor=colors.HexColor("#2b6ca3"),
                             spaceBefore=10, spaceAfter=4),
        "h4": ParagraphStyle("h4", t, fontName="Ana-B", fontSize=10.3, leading=14,
                             textColor=colors.HexColor("#444444"),
                             spaceBefore=8, spaceAfter=3),
        "p": ParagraphStyle("p", t, fontSize=9.6, leading=14.2, alignment=TA_LEFT,
                            spaceAfter=5, **ortak),
        "li": ParagraphStyle("li", t, fontSize=9.6, leading=14.2, leftIndent=12,
                             bulletIndent=3, spaceAfter=2.5, bulletFontName="Ana", **ortak),
        "quote": ParagraphStyle("quote", t, fontSize=9.4, leading=14,
                                leftIndent=11, rightIndent=6,
                                spaceBefore=5, spaceAfter=6,
                                fontName="Ana-I",
                                textColor=colors.HexColor("#333333"),
                                borderColor=colors.HexColor("#b9c9da"),
                                borderWidth=0, backColor=colors.HexColor("#f2f6fa")),
        "code": ParagraphStyle("code", t, fontName="Courier", fontSize=8,
                               leading=10.4, leftIndent=7,
                               textColor=colors.HexColor("#1a1a1a"),
                               backColor=colors.HexColor("#f4f4f6"),
                               borderPadding=5, spaceBefore=4, spaceAfter=7),
        "hucre": ParagraphStyle("hucre", t, fontSize=8.2, leading=11, **ortak),
        "hucreb": ParagraphStyle("hucreb", t, fontName="Ana-B", fontSize=8.2,
                                 leading=11, textColor=colors.white),
        "kapakb": ParagraphStyle("kapakb", t, fontName="Ana-B", fontSize=25,
                                 leading=31, textColor=colors.HexColor("#14365c"),
                                 spaceAfter=10),
        "kapakalt": ParagraphStyle("kapakalt", t, fontName="Ana", fontSize=12.5, leading=18,
                                   textColor=colors.HexColor("#4a5a6a")),
    }


# ---------------------------------------------------------------- tablo
def _tablo(satirlar: list[str], st: dict, genislik: float):
    def hucreler(ln: str) -> list[str]:
        return [c.strip() for c in ln.strip().strip("|").split("|")]

    basliklar = hucreler(satirlar[0])
    govde = [hucreler(satir) for satir in satirlar[2:] if satir.strip()]
    n = len(basliklar)
    govde = [(r + [""] * n)[:n] for r in govde]

    veri = [[Paragraph(_satir_ici(c), st["hucreb"]) for c in basliklar]]
    veri += [[Paragraph(_satir_ici(c), st["hucre"]) for c in r] for r in govde]

    # sutun genisligi en uzun hucreye gore, asiri uclar kirpilarak
    uzun = [min(38, max(7, max(len(re.sub(r"[*`]", "", r[k])) for r in [basliklar] + govde)))
            for k in range(n)]
    w = [genislik * u / sum(uzun) for u in uzun]

    t = Table(veri, colWidths=w, repeatRows=1, hAlign="LEFT", spaceBefore=3)
    stil = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f4e79")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c8d4df")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]
    if len(veri) <= 10:  # kisa tablo sayfa ortasinda bolunmesin
        stil.append(("NOSPLIT", (0, 0), (-1, -1)))
    for i in range(1, len(veri)):
        if i % 2 == 0:
            stil.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f5f8fb")))
    t.setStyle(TableStyle(stil))
    return t


# ---------------------------------------------------------------- ayristirici
def olustur(md_yolu: Path, pdf_yolu: Path, baslik: str, altbaslik: str) -> None:
    _fontlari_yukle()
    st = _stiller()
    ham = md_yolu.read_text(encoding="utf-8").split("\n")

    sayfa_g, kenar = A4[0], 17 * mm
    icerik_g = sayfa_g - 2 * kenar

    akis = []
    # --- kapak
    akis += [Spacer(1, 52 * mm),
             Paragraph(_temizle(_kacis(baslik)), st["kapakb"]),
             HRFlowable(width="100%", thickness=2.2,
                        color=colors.HexColor("#1f4e79"), spaceAfter=11),
             Paragraph(_temizle(_kacis(altbaslik)), st["kapakalt"]),
             Spacer(1, 16 * mm),
             Paragraph('<font color="#666666">Hava Aracı Görüntülerinden Çok Görevli '
                       'Algılama ve Konum Kestirimi</font>', st["p"]),
             Paragraph('<link href="https://github.com/ferhancibik/bitirmeprojesi" '
                       'color="#1f4e79">github.com/ferhancibik/bitirmeprojesi</link>',
                       st["p"]),
             PageBreak()]

    i, n = 0, len(ham)
    while i < n:
        ln = ham[i]
        s = ln.strip()

        if not s:
            i += 1
            continue

        # kod blogu
        if s.startswith("```"):
            i += 1
            buf = []
            while i < n and not ham[i].strip().startswith("```"):
                buf.append(ham[i])
                i += 1
            i += 1
            if buf:
                metin = "\n".join(buf)
                metin = _KALAN.sub("", metin)
                akis.append(Preformatted(metin, st["code"]))
            continue

        # tablo
        if s.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|?$", ham[i + 1].strip()):
            blok = []
            while i < n and ham[i].strip().startswith("|"):
                blok.append(ham[i])
                i += 1
            if len(blok) >= 2:
                akis += [_tablo(blok, st, icerik_g - 12), Spacer(1, 7)]
            continue

        # gorsel (yol, md dosyasina goredir)
        m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if m:
            gorsel = Image(str(md_yolu.parent / m.group(2)))
            oran = min(icerik_g / gorsel.drawWidth, 95 * mm / gorsel.drawHeight)
            gorsel.drawWidth, gorsel.drawHeight = gorsel.drawWidth * oran, gorsel.drawHeight * oran
            akis.append(KeepTogether([gorsel, Paragraph(_satir_ici(m.group(1)), st["p"])]))
            i += 1
            continue

        # yatay cizgi
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", s):
            akis.append(HRFlowable(width="100%", thickness=0.7,
                                   color=colors.HexColor("#ccd6e0"),
                                   spaceBefore=7, spaceAfter=7))
            i += 1
            continue

        # baslik
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            dzy = min(len(m.group(1)), 4)
            p = Paragraph(_satir_ici(m.group(2)), st[f"h{dzy}"])
            p.keepWithNext = True  # baslik sayfa sonunda yalniz kalmasin
            akis.append(p)
            if dzy == 1:
                cizgi = HRFlowable(width="100%", thickness=1.1,
                                   color=colors.HexColor("#1f4e79"), spaceAfter=7)
                cizgi.keepWithNext = True
                akis.append(cizgi)
            i += 1
            continue

        # alinti
        if s.startswith(">"):
            buf = []
            while i < n and ham[i].strip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", ham[i]))
                i += 1
            akis.append(Paragraph(_satir_ici(" ".join(x.strip() for x in buf if x.strip())),
                                  st["quote"]))
            continue

        # liste
        m = re.match(r"^([-*+]|\d+\.)\s+(.*)$", s)
        if m:
            govde = m.group(2)
            while i + 1 < n and re.match(r"^\s{2,}[^\s\-*+|>#]", ham[i + 1]):  # devam satiri
                i += 1
                govde += " " + ham[i].strip()
            im = re.match(r"^\[([ xX])\]\s*(.*)$", govde)
            if im:
                isaret = "\u25a0" if im.group(1).lower() == "x" else "\u25a1"
                govde = im.group(2)
            else:
                isaret = "\u2022" if not m.group(1)[0].isdigit() else m.group(1)
            akis.append(Paragraph(_satir_ici(govde), st["li"], bulletText=isaret))
            i += 1
            continue

        # paragraf
        buf = []
        while i < n and ham[i].strip() and not re.match(
                r"^\s*(#{1,6}\s|[-*+]\s|\d+\.\s|>|\||```|-{3,}$)", ham[i]):
            buf.append(ham[i].strip())
            i += 1
        if buf:
            akis.append(Paragraph(_satir_ici(" ".join(buf)), st["p"]))

    # --- sayfa sablonu
    def dekor(kanvas, belge):
        kanvas.saveState()
        kanvas.setFont("Ana", 7.5)
        kanvas.setFillColor(colors.HexColor("#8a8a8a"))
        if belge.page > 1:
            kanvas.drawString(kenar, 11 * mm, _temizle(baslik))
            kanvas.drawRightString(sayfa_g - kenar, 11 * mm, str(belge.page - 1))
            kanvas.setStrokeColor(colors.HexColor("#dde4ea"))
            kanvas.setLineWidth(0.4)
            kanvas.line(kenar, 14 * mm, sayfa_g - kenar, 14 * mm)
        kanvas.restoreState()

    cerceve = Frame(kenar, 18 * mm, icerik_g, A4[1] - 18 * mm - kenar, id="ana")
    belge = BaseDocTemplate(str(pdf_yolu), pagesize=A4,
                            title=baslik, author="Ferhan Cibik",
                            leftMargin=kenar, rightMargin=kenar,
                            topMargin=kenar, bottomMargin=18 * mm)
    belge.addPageTemplates([PageTemplate(id="std", frames=[cerceve], onPage=dekor)])
    belge.build(akis)


if __name__ == "__main__":
    if len(sys.argv) < 5:
        print(__doc__)
        raise SystemExit(2)
    olustur(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4])
    print("yazildi:", sys.argv[2])
