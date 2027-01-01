"""Bitirme raporu sablonunu docs/rapor/*.md iceriginden doldurur.

Sablon tek sutunlu bir tablodur; her satirin ilk paragrafi bolum basligidir.
Bu betik o baslisin ALTINA icerigi ekler, sablonun bicimini bozmadan.

Kullanim:
    py -I scripts/rapor_docx_uret.py <sablon.docx> <cikti.docx>
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

ICERIK_KLASORU = Path("docs/rapor")
SEKIL_KLASORU = Path("docs/sekiller")

# Sablon satiri -> icerikteki bolum numarasi
SATIR_BOLUM = {
    0: "1",
    1: "2",
    2: "3",
    3: "4",
    4: "5",
    5: "6",
    6: "7",
    7: "8",
    8: "9",
    9: "10",
}


def bolumleri_oku() -> dict[str, list[str]]:
    """Butun md dosyalarini okuyup '# N.' basliklarina gore boler."""
    satirlar: list[str] = []
    # 07_sunum.md sunum betiginin girdisidir, rapora girmez
    for yol in sorted(ICERIK_KLASORU.glob("0[1-6]_*.md")):
        satirlar.extend(yol.read_text(encoding="utf-8").splitlines())
        satirlar.append("")

    bolumler: dict[str, list[str]] = {}
    simdiki: str | None = None
    for s in satirlar:
        esles = re.match(r"^# (\d+)\.", s)
        if esles:
            simdiki = esles.group(1)
            bolumler[simdiki] = []
            continue
        if s.strip() == "---":
            continue
        if simdiki is not None:
            bolumler[simdiki].append(s)
    return bolumler


def kalin_yaz(p, metin: str) -> None:
    """**...** isaretlerini gercek kalin yaziya cevirir."""
    for i, parca in enumerate(re.split(r"\*\*(.+?)\*\*", metin)):
        if not parca:
            continue
        r = p.add_run(parca)
        r.bold = i % 2 == 1


def tablo_ekle(hucre, satirlar: list[str]) -> None:
    """Markdown tablosunu gercek Word tablosuna cevirir."""
    veriler = []
    for s in satirlar:
        if re.match(r"^\|[\s:|-]+\|$", s):  # ayirici satir
            continue
        hucreler = [h.strip() for h in s.strip().strip("|").split("|")]
        veriler.append(hucreler)
    if not veriler:
        return

    t = hucre.add_table(rows=len(veriler), cols=len(veriler[0]))
    t.style = "Table Grid"
    for ri, satir in enumerate(veriler):
        for ci, deger in enumerate(satir):
            if ci >= len(t.rows[ri].cells):
                continue
            h = t.rows[ri].cells[ci]
            p = h.paragraphs[0]
            kalin_yaz(p, deger if deger != "—" else "\u2014")
            for r in p.runs:
                r.font.size = Pt(9)
                if ri == 0:
                    r.bold = True


def sekil_ekle(hucre, metin: str) -> bool:
    """`Sekil N: baslik` atfini gercek gorsele cevirir."""
    esles = re.match(r"^Şekil (\d+)\s*[:.]\s*(.*)$", metin)
    if not esles:
        return False
    no, baslik = esles.group(1), esles.group(2)
    adaylar = sorted(SEKIL_KLASORU.glob(f"sekil{no}_*.png"))
    if not adaylar:
        print(f'  UYARI: sekil {no} dosyasi yok, atif metin olarak birakildi')
        return False
    p = hucre.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(adaylar[0]), width=Cm(14.5))
    pa = hucre.add_paragraph()
    pa.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = pa.add_run(f"Şekil {no}. {baslik}")
    r.italic = True
    r.font.size = Pt(9)
    return True


def bolumu_yaz(hucre, satirlar: list[str]) -> None:
    i = 0
    n = len(satirlar)
    while i < n:
        s = satirlar[i]

        if not s.strip():
            i += 1
            continue

        # tablo blogu
        if s.lstrip().startswith("|"):
            blok = []
            while i < n and satirlar[i].lstrip().startswith("|"):
                blok.append(satirlar[i])
                i += 1
            tablo_ekle(hucre, blok)
            hucre.add_paragraph()
            continue

        # alt baslik
        esles = re.match(r"^#{2,4}\s+(.*)$", s)
        if esles:
            p = hucre.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            r = p.add_run(esles.group(1))
            r.bold = True
            r.font.size = Pt(11)
            i += 1
            continue

        # sekil atfi / alinti
        if s.lstrip().startswith(">"):
            metin = s.lstrip().lstrip(">").strip().strip("*")
            if sekil_ekle(hucre, metin):
                i += 1
                continue
            p = hucre.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(metin)
            r.italic = True
            r.font.size = Pt(9)
            i += 1
            continue

        # madde / numarali kaynak: kendi paragrafi, devam satirlari birlesir
        madde = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", s)
        if madde:
            govde = madde.group(3)
            i += 1
            while i < n and satirlar[i].startswith("   ") and satirlar[i].strip():
                govde += " " + satirlar[i].strip()
                i += 1
            p = hucre.add_paragraph()
            p.paragraph_format.left_indent = Pt(18)
            p.paragraph_format.space_after = Pt(4)
            # numarali maddede numara KORUNUR: kaynakca numaralari metindeki
            # koseli parantez atiflarinin karsiligidir, dusurulemez.
            isaret = (
                madde.group(2) + " "
                if madde.group(2)[0].isdigit()
                else "\u2022 "
            )
            kalin_yaz(p, isaret + govde)
            continue

        # duz paragraf: bos satira kadar birlestir
        govde = [s.strip()]
        i += 1
        while i < n and satirlar[i].strip() and not re.match(
            r"^(\||#{2,4}\s|>|\s*([-*]|\d+\.)\s)", satirlar[i]
        ):
            govde.append(satirlar[i].strip())
            i += 1
        p = hucre.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        kalin_yaz(p, " ".join(govde))


def main() -> int:
    sablon, cikti = sys.argv[1], sys.argv[2]
    bolumler = bolumleri_oku()
    eksik = [b for b in SATIR_BOLUM.values() if b not in bolumler]
    if eksik:
        print("EKSIK BOLUM:", eksik)
        return 1

    d = docx.Document(sablon)
    t = d.tables[1]
    for ri, bno in SATIR_BOLUM.items():
        bolumu_yaz(t.rows[ri].cells[0], bolumler[bno])

    # 8. bolum: sablonun kendi aylik plan ve Gantt tablolari
    is_zaman_tablolarini_doldur(t.rows[7].cells[0])

    # kapak tablosu: tez adi
    kapak = d.tables[0]
    for r in kapak.rows:
        for h in r.cells:
            if h.text.strip().startswith("2. Öğrencinin"):
                p = h.add_paragraph()
                r = p.add_run("(Tez tek öğrenci tarafından yürütülmüştür.)")
                r.italic = True
                r.font.size = Pt(9)
                continue
            if h.text.strip().startswith("TEZİN ADI"):
                p = h.add_paragraph()
                kalin_yaz(
                    p,
                    "Hava Aracı Görüntülerinden Çok Görevli Algılama ve "
                    "Konum Kestirimi",
                )
                break

    d.save(cikti)
    print("yazildi:", cikti)
    print("bolum sayisi:", len(bolumler))
    return 0




# --- sablonun kendi is-zaman tablolari -------------------------------------
# Sablon, 8. bolumde iki hazir tablo tasiyor: aylik plan (11x4) ve Gantt
# (14x11). Bunlari metinle degil, oldugu gibi dolduruyoruz.

AYLIK_PLAN = {
    "EKİM": ("Literatür taraması, veri kümelerinin incelenmesi ve lisans "
             "envanteri, sistem mimarisinin tasarlanması", "Tez öğrencisi"),
    "KASIM": ("Boru hattı iskeleti, veri hazırlama ve dizi düzeyinde bölme, "
              "ilk dedektör eğitimi, değerlendirme altyapısı", "Tez öğrencisi"),
    "ARALIK": ("Takip ve hareket telafisi, görsel odometri, referans eşleme; "
               "hipotez sınamaları ve eş-gecikme ölçümünün kurulması",
               "Tez öğrencisi"),
    "OCAK": ("Ablasyon kolları, sert negatif madenciliği, güvenilirlik "
             "katmanı, raporlama ve sunum", "Tez öğrencisi"),
}

GANTT = [
    ("Literatür taraması ve problem tanımı", ["EKİM"]),
    ("Veri kümelerinin temini ve lisans envanteri", ["EKİM", "KASIM"]),
    ("Sistem mimarisi ve boru hattı iskeleti", ["EKİM", "KASIM"]),
    ("Veri hazırlama ve bölme disiplini", ["KASIM"]),
    ("Dedektör eğitimi ve değerlendirme altyapısı", ["KASIM", "ARALIK"]),
    ("Takip ve kamera hareketi telafisi", ["ARALIK"]),
    ("Görsel odometri", ["ARALIK"]),
    ("Referans görüntü eşleme", ["ARALIK"]),
    ("Hipotez sınamaları (H1–H4)", ["ARALIK", "OCAK"]),
    ("Eş-gecikme ölçümü ve ablasyon kolları", ["ARALIK", "OCAK"]),
    ("Güvenilirlik katmanı (konformal risk kontrolü)", ["OCAK"]),
    ("Raporlama ve sunum", ["OCAK"]),
]


def hucreye_yaz(h, metin: str, punto: int = 9, kalin: bool = False) -> None:
    p = h.paragraphs[0]
    for r in list(p.runs):
        r.text = ""
    r = p.add_run(metin)
    r.font.size = Pt(punto)
    r.bold = kalin


def is_zaman_tablolarini_doldur(hucre) -> None:
    tablolar = hucre.tables
    if len(tablolar) < 2:
        print("UYARI: sablonun is-zaman tablolari bulunamadi")
        return

    # 1) aylik plan
    aylik = tablolar[0]
    for r in aylik.rows:
        ay = r.cells[0].text.strip()
        if ay in AYLIK_PLAN:
            isler, sorumlu = AYLIK_PLAN[ay]
            hucreye_yaz(r.cells[1], isler)
            hucreye_yaz(r.cells[2], sorumlu)

    # 2) Gantt
    g = tablolar[1]
    basliklar = [c.text.strip() for c in g.rows[0].cells]
    for i, (ad, aylar) in enumerate(GANTT, start=1):
        if i >= len(g.rows):
            break
        satir = g.rows[i]
        hucreye_yaz(satir.cells[1], ad, punto=8)
        for ci, b in enumerate(basliklar):
            if ci < 2 or ci >= len(satir.cells):
                continue
            if b in aylar:
                hucreye_yaz(satir.cells[ci], "X", punto=9, kalin=True)


if __name__ == "__main__":
    raise SystemExit(main())
