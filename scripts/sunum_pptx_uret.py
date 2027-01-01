"""Bitirme sunumu sablonunu docs/rapor/07_sunum.md icerigiyle doldurur.

Sablonun bicimine, duzenine ve alt bilgilerine dokunmaz; yalnizca icerik
yer tutucularinin metnini degistirir ve istenen slayda sekil ekler.

Kullanim:
    py -I scripts/sunum_pptx_uret.py <sablon.pptx> <cikti.pptx>
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Cm, Pt

ICERIK = Path("docs/rapor/07_sunum.md")
SEKIL_KLASORU = Path("docs/sekiller")


def bloklari_oku() -> dict[int, dict]:
    """'## <no>. <baslik>' bloklarini slayt numarasina gore dondurur."""
    bloklar: dict[int, dict] = {}
    simdiki: int | None = None
    for satir in ICERIK.read_text(encoding="utf-8").splitlines():
        esles = re.match(r"^## (\d+)\.\s+(.*)$", satir)
        if esles:
            simdiki = int(esles.group(1))
            bloklar[simdiki] = {"baslik": esles.group(2), "satirlar": [], "sekil": None}
            continue
        if simdiki is None:
            continue
        sek = re.match(r"^@sekil:(\d+)$", satir.strip())
        if sek:
            bloklar[simdiki]["sekil"] = sek.group(1)
            continue
        bloklar[simdiki]["satirlar"].append(satir)
    return bloklar


def kalin_yaz(p, metin: str, punto: int) -> None:
    for i, parca in enumerate(re.split(r"\*\*(.+?)\*\*", metin)):
        if not parca:
            continue
        r = p.add_run()
        r.text = parca
        r.font.size = Pt(punto)
        r.font.bold = i % 2 == 1


def metni_yaz(yer_tutucu, satirlar: list[str], punto: int) -> None:
    cerceve = yer_tutucu.text_frame
    cerceve.clear()
    ilk = True
    for s in satirlar:
        if not s.strip():
            continue
        madde = re.match(r"^[-*]\s+(.*)$", s.strip())
        govde = madde.group(1) if madde else s.strip()
        p = cerceve.paragraphs[0] if ilk else cerceve.add_paragraph()
        ilk = False
        p.level = 0 if madde else 0
        if not madde:
            # duz paragraf: madde isareti olmayan aciklama satiri
            p.space_before = Pt(8)
        kalin_yaz(p, ("• " if madde else "") + govde, punto)


def sekil_ekle(slayt, no: str, yer_tutucu) -> None:
    adaylar = sorted(SEKIL_KLASORU.glob(f"sekil{no}_*.png"))
    if not adaylar:
        print(f"  UYARI: sekil {no} bulunamadi")
        return
    # yer tutucuyu kisalt, sekli altina ortala
    ust = yer_tutucu.top
    yuk = yer_tutucu.height
    yeni_yuk = int(yuk * 0.52)
    yer_tutucu.height = yeni_yuk
    gen = Cm(17)
    slayt.shapes.add_picture(
        str(adaylar[0]),
        left=int((slayt.part.package.presentation_part.presentation.slide_width - gen) / 2),
        top=ust + yeni_yuk + Cm(0.2),
        width=gen,
    )


# --- sablonun kendi slaytlari: baslik, calisma plani, kaynakca -------------

TEZ_ADI = "Hava Aracı Görüntülerinden Çok Görevli Algılama ve Konum Kestirimi"

CALISMA_PLANI = [
    ("Literatür taraması ve sistem tasarımı", "1 ay (Ekim)"),
    ("Veri temini, lisans envanteri, bölme disiplini", "2 ay (Ekim–Kasım)"),
    ("Boru hattı iskeleti ve modül geliştirme", "2 ay (Ekim–Kasım)"),
    ("Dedektör eğitimi ve değerlendirme altyapısı", "2 ay (Kasım–Aralık)"),
    ("Takip, görsel odometri, referans eşleme", "1 ay (Aralık)"),
    ("Hipotez sınamaları (H1–H4)", "2 ay (Aralık–Ocak)"),
    ("Eş-gecikme ölçümü ve ablasyon kolları", "2 ay (Aralık–Ocak)"),
    ("Güvenilirlik katmanı (konformal risk kontrolü)", "1 ay (Ocak)"),
    ("Raporlama ve sunum", "1 ay (Ocak)"),
]

KAYNAKCA_SLAYT = [
    "[1] Akyon, F. C., Altinuc, S. O. ve Temizel, A. 2022. Slicing Aided "
    "Hyper Inference and Fine-tuning for Small Object Detection. ICIP, "
    "966–970.",
    "[2] Angelopoulos, A. N., Bates, S., Fisch, A., Lei, L. ve Schuster, T. "
    "2024. Conformal Risk Control. ICLR.",
    "[3] Bodla, N., Singh, B., Chellappa, R. ve Davis, L. S. 2017. Soft-NMS — "
    "Improving Object Detection With One Line of Code. ICCV, 5562–5570.",
    "[4] Božić-Štulić, D., Marušić, Ž. ve Gotovac, S. 2019. Deep Learning "
    "Approach in Aerial Imagery for Supporting Land Search and Rescue "
    "Missions. IJCV, 127, 1256–1278.",
    "[17] Sunkara, R. ve Luo, T. 2022. No More Strided Convolutions or "
    "Pooling: A New CNN Building Block for Low-Resolution Images and Small "
    "Objects. ECML PKDD.",
    "[21] Wang, J., Xu, C., Yang, W. ve Yu, L. 2021. A Normalized Gaussian "
    "Wasserstein Distance for Tiny Object Detection. arXiv:2110.13389.",
    "[22] Xu, C., Wang, J., Yang, W., Yu, H., Yu, L. ve Xia, G.-S. 2022. "
    "RFLA: Gaussian Receptive Field based Label Assignment for Tiny Object "
    "Detection. ECCV, 526–543.",
    "[24] Zhang, H. ve Zhang, S. 2023. Shape-IoU: More Accurate Metric "
    "considering Bounding Box Shape and Scale. arXiv:2312.17663.",
    "[27] Zhu, P., Wen, L., Du, D., Bian, X., Fan, H., Hu, Q. ve Ling, H. "
    "2021. Detection and Tracking Meet Drones Challenge. IEEE TPAMI, 44(11), "
    "7380–7399.",
    "(Numaralar final raporunun Kaynaklar bölümüyle aynıdır; tam liste "
    "27 kaynaktan oluşmaktadır.)",
]


def baslik_slaydini_doldur(slayt, genislik, yukseklik) -> None:
    """Sablonun bos baslik slaydina tez adi ve kunye kutusu koyar."""
    if len(slayt.shapes) > 0:
        return  # sablon kendi yer tutucularini tasiyorsa dokunma
    kutu = slayt.shapes.add_textbox(
        Cm(2.5), int(yukseklik * 0.28), genislik - Cm(5), Cm(6)
    )
    cf = kutu.text_frame
    cf.word_wrap = True
    p = cf.paragraphs[0]
    r = p.add_run()
    r.text = TEZ_ADI
    r.font.size = Pt(30)
    r.font.bold = True

    for metin, punto in (
        ("BİTİRME TEZİ — FİNAL SUNUMU", 15),
        ("", 10),
        ("Danışman Öğretim Üyesi: ………………………………", 13),
        ("Öğrenciler: ………………………………", 13),
        ("Isparta Uygulamalı Bilimler Üniversitesi", 13),
    ):
        pp = cf.add_paragraph()
        rr = pp.add_run()
        rr.text = metin
        rr.font.size = Pt(punto)
        if punto == 15:
            pp.space_before = Pt(14)


def calisma_planini_doldur(slayt) -> None:
    for sh in slayt.shapes:
        if not sh.has_table:
            continue
        t = sh.table
        for i, (ad, sure) in enumerate(CALISMA_PLANI):
            ri = i + 2  # 0: baslik, 1: sutun adlari
            if ri >= len(t.rows):
                break
            for ci, deger in ((1, ad), (2, sure)):
                h = t.rows[ri].cells[ci]
                h.text_frame.clear()
                r = h.text_frame.paragraphs[0].add_run()
                r.text = deger
                r.font.size = Pt(11)
        return


def kaynakcayi_doldur(slayt) -> None:
    for sh in slayt.shapes:
        if sh.name.startswith("İçerik Yer Tutucusu") and sh.has_text_frame:
            cf = sh.text_frame
            cf.clear()
            for i, k in enumerate(KAYNAKCA_SLAYT):
                p = cf.paragraphs[0] if i == 0 else cf.add_paragraph()
                r = p.add_run()
                r.text = k
                r.font.size = Pt(10)
            return


def main() -> int:
    sablon, cikti = sys.argv[1], sys.argv[2]
    bloklar = bloklari_oku()
    p = Presentation(sablon)

    yazilan = 0
    for i, slayt in enumerate(p.slides, start=1):
        blok = bloklar.get(i)
        if blok is None:
            continue
        hedef = None
        for sh in slayt.shapes:
            if sh.name.startswith("İçerik Yer Tutucusu") and sh.has_text_frame:
                hedef = sh
                break
        if hedef is None:
            print(f"  UYARI: slayt {i} icerik yer tutucusu yok")
            continue
        punto = 13 if blok["sekil"] else 15
        metni_yaz(hedef, blok["satirlar"], punto)
        if blok["sekil"]:
            sekil_ekle(slayt, blok["sekil"], hedef)
        yazilan += 1

    sl = list(p.slides)
    baslik_slaydini_doldur(sl[0], p.slide_width, p.slide_height)
    calisma_planini_doldur(sl[11])
    kaynakcayi_doldur(sl[12])

    p.save(cikti)
    print("yazildi:", cikti)
    print("doldurulan slayt:", yazilan, "/", len(bloklar))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
