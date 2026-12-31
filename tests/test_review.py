"""FR_021 inceleme arayuzunun kabul kriterleri.

Uc sart test ediliyor:
  1. Arayuz kapaliyken cekirdek isleme surer -> inceleme katmani isleme hattina
     BAGLI OLMAMALI. Bu, calisma zamaninda degil YAPIYLA dogrulaniyor: review
     paketi pipeline'i import etmemeli.
  2. Kararlar metinle de gosterilir (NFR_008) -> okuyucu her karar icin *_text
     alani dondurmeli.
  3. Bir ornek oturum bastan sona incelenebilir -> oturum/kare/ayrinti zinciri
     calismali.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from uav_perception.db import Eslesme, Gozlem, KanitVektoru, Kare, Konum, Oturum, Referans, get_session_factory
from uav_perception.review import (
    SessionNotFound,
    frame_detail,
    session_frames,
    session_overview,
    sessions,
)

REVIEW_DIR = Path(__file__).resolve().parents[1] / "src" / "uav_perception" / "review"


@pytest.fixture()
def dolu_db(tmp_path):
    """Bir kareli kucuk bir oturum: her tabloda en az bir satir."""
    db_path = tmp_path / "s.sqlite3"
    factory = get_session_factory(str(db_path))
    with factory() as s:
        s.add(Oturum(session_id="t1", kaynak="local"))
        s.flush()
        ref = Referans(
            session_id="t1",
            reference_url="local://r.jpg",
            image_path=str(tmp_path / "r.jpg"),
            frame_start_image_url="local://1",
            frame_end_image_url="local://9",
        )
        s.add(ref)
        s.flush()
        kare = Kare(
            session_id="t1",
            sira_no=1,
            frame_url="local://1",
            image_path=str(tmp_path / "f.jpg"),
            image_width=640,
            image_height=480,
            is_blurry=True,
        )
        kare.gozlemler = [
            Gozlem(
                source="model",
                cls=0,
                track_id=7,
                confidence=0.9,
                top_left_x=1,
                top_left_y=2,
                bottom_right_x=30,
                bottom_right_y=40,
                moving_status=1,
                landing_status=-1,
            )
        ]
        kare.konum = Konum(health_status=0, pred_x=1.0, pred_y=2.0, pred_z=3.0, track_lost=True, is_last_valid_fallback=True)
        kare.eslesmeler = [
            Eslesme(reference_id=ref.reference_id, found=False, inlier_count=0, support_ratio=0.0, rejection_reason="yetersiz_eslesme(2)")
        ]
        kare.kanit = KanitVektoru(
            netlik=0.1,
            isik_kontrast_sapmasi=0.2,
            tespit_guveni=0.3,
            eslesme_sayisi=4,
            eslesme_orani=0.5,
            izdusum_hatasi_px=1.0,
            hizalama_hatasi=0.1,
            nokta_dagilimi=0.2,
            hedef_destegi=1.0,
            iz_yasi=2,
            kimlik_degisimi_orani=0.0,
            odometri_sagligi=0.1,
            olcek_kaymasi=0.17,
            eksik_json='["olcek_kaymasi"]',
            goruntu_puani=0.8,
            geometri_puani=0.1,
            takip_puani=0.0,
            derece="ZAYIF",
            cekinme_sayisi=1,
        )
        s.add(kare)
        s.commit()
    return db_path


# --------------------------------------------------- 1) arayuzden bagimsizlik
def test_inceleme_katmani_isleme_hattini_import_etmez():
    """Arayuz kapaliyken cekirdek isleme surmeli; bunun yapisal karsiligi,
    inceleme kodunun isleme hattina bagli OLMAMASIDIR. Bagimlilik ters yonde
    kurulursa (inceleme -> pipeline) arayuz, isleme hattinin yan etkilerini
    tetikleyebilir hale gelir."""
    yasak = {"uav_perception.pipeline", "uav_perception.detection", "uav_perception.tracking"}
    for yol in REVIEW_DIR.glob("*.py"):
        agac = ast.parse(yol.read_text(encoding="utf-8"))
        for dugum in ast.walk(agac):
            adlar: list[str] = []
            if isinstance(dugum, ast.Import):
                adlar = [a.name for a in dugum.names]
            elif isinstance(dugum, ast.ImportFrom) and dugum.module:
                adlar = [dugum.module]
            for ad in adlar:
                assert not any(ad == y or ad.startswith(y + ".") for y in yasak), (
                    f"{yol.name} isleme hattina bagimli: {ad}"
                )


def test_inceleme_katmani_veritabanina_yazmaz():
    """Okuma-only sart: review kodunda commit/add/delete cagrisi olmamali."""
    yasak_cagri = {"commit", "add", "delete", "flush"}
    for yol in REVIEW_DIR.glob("*.py"):
        agac = ast.parse(yol.read_text(encoding="utf-8"))
        for dugum in ast.walk(agac):
            if isinstance(dugum, ast.Call) and isinstance(dugum.func, ast.Attribute):
                assert dugum.func.attr not in yasak_cagri, f"{yol.name}: db.{dugum.func.attr}() cagrisi"


# ------------------------------------------------- 2) kararlar metinle (NFR_008)
def test_kararlar_metinle_de_donuyor(dolu_db):
    kare = session_frames(dolu_db, "t1")[0]
    d = frame_detail(dolu_db, kare["frame_id"])

    g = d["gozlemler"][0]
    assert g["cls_text"] == "Taşıt"
    assert g["moving_status_text"] == "hareketli"
    assert g["landing_status_text"] == "iniş alanı değil"

    # FR_014: son gecerli konuma donme bir karardir, metinle gorunmeli.
    assert "son geçerli konum" in d["konum"]["durum_text"]
    assert d["konum"]["health_status_text"] == "konum verisi yok (kesinti)"

    # FR_017 + NFR_008: ret gerekcesi harfi harfine tasinmali.
    e = d["eslesmeler"][0]
    assert e["found"] is False
    assert "yetersiz_eslesme(2)" in e["sonuc_text"]
    assert e["rejection_reason"] == "yetersiz_eslesme(2)"

    # Olculemeyen gosterge gizlenmemeli.
    assert d["kanit"]["eksik"] == ["olcek_kaymasi"]
    assert "olcek_kaymasi" in d["kanit"]["eksik_text"]
    assert d["kanit"]["derece_text"]

    # Kalite bayraklari da metin.
    assert "bulanık" in d["uyarilar"]


def test_bilinmeyen_kod_gizlenmez(dolu_db):
    """Tanimsiz bir karar kodu sessizce bos donmemeli; arayuzde 'karar yok'
    gibi gorunmesi, yanlis kodu fark etmemize engel olur."""
    factory = get_session_factory(str(dolu_db))
    with factory() as s:
        g = s.query(Gozlem).first()
        g.moving_status = 42
        s.commit()
    kare = session_frames(dolu_db, "t1")[0]
    d = frame_detail(dolu_db, kare["frame_id"])
    assert "42" in d["gozlemler"][0]["moving_status_text"]


# ------------------------------------- 3) ornek oturum bastan sona incelenebilir
def test_oturum_zinciri(dolu_db):
    liste = sessions(dolu_db)
    assert [o["session_id"] for o in liste] == ["t1"]
    assert liste[0]["kare_sayisi"] == 1

    ozet = session_overview(dolu_db, "t1")
    assert ozet["gozlem_sayisi"] == 1
    assert ozet["cekinme_toplami"] == 1
    assert len(ozet["referanslar"]) == 1

    kareler = session_frames(dolu_db, "t1")
    assert kareler[0]["reddedilen_referans"] == 1
    assert kareler[0]["bulunan_referans"] == 0

    assert frame_detail(dolu_db, kareler[0]["frame_id"])["sira_no"] == 1


def test_olmayan_oturum_ve_kare(dolu_db):
    with pytest.raises(SessionNotFound):
        session_overview(dolu_db, "yok")
    with pytest.raises(SessionNotFound):
        frame_detail(dolu_db, 9999)
    with pytest.raises(SessionNotFound):
        sessions(dolu_db.parent / "olmayan.sqlite3")
