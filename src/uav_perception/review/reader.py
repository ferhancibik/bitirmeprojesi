"""FR_021: oturum kayitlarini inceleme icin okunabilir sozluklere cevirir.

Tasarim kurali: bu modul **yalnizca okur**. Isleme hattini cagirmaz, veritabanina
yazmaz. Gereksinimin "arayuz kapaliyken cekirdek isleme surer" sarti ancak bu
ayrimla saglanabiliyor - arayuz, isleme hattinin yanina degil, onun biraktigi
kaydin uzerine kuruluyor.

NFR_008 geregi her karar burada **metin** karsiligiyla birlikte donuyor
(`*_text` alanlari). Arayuz rengi yalnizca destek olarak kullanir; rengi
goremeyen biri de karari okuyabilmelidir.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from uav_perception.db import Kare, Oturum, get_session_factory
from uav_perception.schema import HealthStatus, LandingStatus, MovingStatus, ObjectClass


class SessionNotFound(LookupError):
    """Istenen oturum veya kare veritabaninda yok."""


# NFR_008: sayisal kodlarin insan tarafindan okunabilir karsiliklari. Arayuzde
# karar METINLE gosterilecek; renk tek basina tasiyici olmayacak.
SINIF_METNI = {
    int(ObjectClass.TASIT): "Taşıt",
    int(ObjectClass.INSAN): "İnsan",
    int(ObjectClass.UAP): "UAP (inilebilir alan işareti)",
    int(ObjectClass.UAI): "UAİ (inilemez alan işareti)",
}

HAREKET_METNI = {
    int(MovingStatus.TASIT_DEGIL): "taşıt değil — hareket durumu sorulmaz",
    int(MovingStatus.SABIT): "sabit",
    int(MovingStatus.HAREKETLI): "hareketli",
}

INIS_METNI = {
    int(LandingStatus.INIS_ALANI_DEGIL): "iniş alanı değil",
    int(LandingStatus.INILEMEZ): "inilemez",
    int(LandingStatus.INILEBILIR): "inilebilir",
}

SAGLIK_METNI = {
    int(HealthStatus.SAGLIKSIZ): "konum verisi yok (kesinti)",
    int(HealthStatus.SAGLIKLI): "konum verisi var",
}

# KanitVektoru.derece -> aciklama. Dereceler reliability/evidence.py'de uretilir.
DERECE_METNI = {
    "IYI": "kanıt güçlü",
    "ORTA": "kanıt orta",
    "ZAYIF": "kanıt zayıf — çekinme beklenir",
}


def _metin(tablo: dict[int, str], kod: int | None) -> str | None:
    if kod is None:
        return None
    return tablo.get(int(kod), f"bilinmeyen kod ({kod})")


def _fabrika(db_path: str | Path):
    yol = Path(db_path)
    if not yol.exists():
        raise SessionNotFound(f"veritabani yok: {yol}")
    return get_session_factory(str(yol))


def sessions(db_path: str | Path) -> list[dict[str, Any]]:
    """Veritabanindaki oturumlar, kare sayilariyla."""
    with _fabrika(db_path)() as db:
        satirlar = db.scalars(select(Oturum).options(selectinload(Oturum.kareler))).all()
        return [
            {
                "session_id": o.session_id,
                "kaynak": o.kaynak,
                "created_at": o.created_at.isoformat() if o.created_at else None,
                "kare_sayisi": len(o.kareler),
            }
            for o in satirlar
        ]


def session_overview(db_path: str | Path, session_id: str) -> dict[str, Any]:
    """Oturumun ozeti: kosu kimligi (NFR_007), referanslar ve sayimlar."""
    with _fabrika(db_path)() as db:
        oturum = db.get(Oturum, session_id)
        if oturum is None:
            raise SessionNotFound(f"oturum yok: {session_id}")
        kosu = oturum.kosu
        kareler = oturum.kareler
        gozlem_sayisi = sum(len(k.gozlemler) for k in kareler)
        cekinme = sum((k.kanit.cekinme_sayisi or 0) for k in kareler if k.kanit is not None)
        return {
            "session_id": oturum.session_id,
            "kaynak": oturum.kaynak,
            "created_at": oturum.created_at.isoformat() if oturum.created_at else None,
            "kare_sayisi": len(kareler),
            "gozlem_sayisi": gozlem_sayisi,
            "cekinme_toplami": cekinme,
            # NFR_007 izlenebilirlik: hangi kod, hangi ayar, hangi model.
            "kosu": (
                {
                    "git_commit": kosu.git_commit,
                    # git_diff_sha256 dolu ise kod o kosuda KAYDEDILMEMIS
                    # degisiklik iceriyordu; izlenebilirlik icin bu onemli,
                    # cunku commit tek basina kodu belirlemiyor.
                    "git_diff_sha256": kosu.git_diff_sha256,
                    "calisma_agaci_temiz": kosu.git_diff_sha256 is None,
                    "config_sha256": kosu.config_sha256,
                    "model_path": kosu.model_path,
                    "model_sha256": kosu.model_sha256,
                    "seed": kosu.seed,
                }
                if kosu is not None
                else None
            ),
            "referanslar": [
                {
                    "reference_id": r.reference_id,
                    "reference_url": r.reference_url,
                    "image_path": r.image_path,
                    "modality": r.modality,
                    "frame_start_image_url": r.frame_start_image_url,
                    "frame_end_image_url": r.frame_end_image_url,
                }
                for r in oturum.referanslar
            ],
        }


def session_frames(db_path: str | Path, session_id: str) -> list[dict[str, Any]]:
    """Kare listesi: gezinme seridi icin kisa ozet."""
    with _fabrika(db_path)() as db:
        oturum = db.get(Oturum, session_id)
        if oturum is None:
            raise SessionNotFound(f"oturum yok: {session_id}")
        satirlar = db.scalars(
            select(Kare)
            .where(Kare.session_id == session_id)
            .order_by(Kare.sira_no)
            .options(
                selectinload(Kare.gozlemler),
                selectinload(Kare.eslesmeler),
                selectinload(Kare.kanit),
            )
        ).all()
        return [
            {
                "frame_id": k.frame_id,
                "sira_no": k.sira_no,
                "frame_url": k.frame_url,
                "gozlem_sayisi": len(k.gozlemler),
                "bulunan_referans": sum(1 for e in k.eslesmeler if e.found),
                "reddedilen_referans": sum(1 for e in k.eslesmeler if not e.found),
                "derece": k.kanit.derece if k.kanit is not None else None,
                # Kalite bayraklari metinle de taşınıyor (NFR_008).
                "uyarilar": [
                    ad
                    for ad, acik in (
                        ("bulanık", k.is_blurry),
                        ("bozuk", k.is_corrupt),
                        ("tekrar", k.is_duplicate),
                    )
                    if acik
                ],
            }
            for k in satirlar
        ]


def frame_detail(db_path: str | Path, frame_id: int) -> dict[str, Any]:
    """Tek karenin tam dokumu: kutular, kararlar, konum, eslesmeler, kanit."""
    with _fabrika(db_path)() as db:
        kare = db.get(Kare, frame_id)
        if kare is None:
            raise SessionNotFound(f"kare yok: {frame_id}")

        gozlemler = [
            {
                "observation_id": g.observation_id,
                "source": g.source,
                "cls": g.cls,
                "cls_text": _metin(SINIF_METNI, g.cls),
                "track_id": g.track_id,
                "confidence": g.confidence,
                "box": [g.top_left_x, g.top_left_y, g.bottom_right_x, g.bottom_right_y],
                "moving_status": g.moving_status,
                "moving_status_text": _metin(HAREKET_METNI, g.moving_status),
                "landing_status": g.landing_status,
                "landing_status_text": _metin(INIS_METNI, g.landing_status),
            }
            for g in kare.gozlemler
        ]

        konum = kare.konum
        konum_sozluk = (
            {
                "health_status": konum.health_status,
                "health_status_text": _metin(SAGLIK_METNI, konum.health_status),
                "pred": [konum.pred_x, konum.pred_y, konum.pred_z],
                "gt": [konum.gt_x, konum.gt_y, konum.gt_z],
                "track_lost": konum.track_lost,
                "is_last_valid_fallback": konum.is_last_valid_fallback,
                # FR_014: iz kaybinda son gecerli konuma donmek bir KARARDIR,
                # sessiz bir yedek degil; arayuzde metinle gorunmeli.
                "durum_text": (
                    "iz kayboldu — son geçerli konum kullanıldı"
                    if konum.is_last_valid_fallback
                    else ("iz kayboldu" if konum.track_lost else "iz sürüyor")
                ),
            }
            if konum is not None
            else None
        )

        eslesmeler = [
            {
                "match_id": e.match_id,
                "reference_url": e.referans.reference_url,
                "found": e.found,
                # FR_017 + NFR_008: ret gerekcesi metinle.
                "sonuc_text": ("bulundu" if e.found else f"reddedildi — {e.rejection_reason or 'gerekçe yok'}"),
                "inlier_count": e.inlier_count,
                "support_ratio": e.support_ratio,
                "box": (
                    [e.top_left_x, e.top_left_y, e.bottom_right_x, e.bottom_right_y] if e.top_left_x is not None else None
                ),
                "rejection_reason": e.rejection_reason,
            }
            for e in kare.eslesmeler
        ]

        kanit = kare.kanit
        kanit_sozluk = None
        if kanit is not None:
            eksik = json.loads(kanit.eksik_json) if kanit.eksik_json else []
            kanit_sozluk = {
                "derece": kanit.derece,
                "derece_text": DERECE_METNI.get(kanit.derece or "", kanit.derece),
                "cekinme_sayisi": kanit.cekinme_sayisi,
                "goruntu_puani": kanit.goruntu_puani,
                "geometri_puani": kanit.geometri_puani,
                "takip_puani": kanit.takip_puani,
                "eksik": eksik,
                # Eksik olcumler gizlenmiyor: hangi kanit bilesenin olculemedigi
                # arayuzde acikca yaziliyor, yoksa zayif kanit guclu gorunur.
                "eksik_text": ("eksik ölçüm yok" if not eksik else "ölçülemeyen: " + ", ".join(eksik)),
                "ham": {
                    ad: getattr(kanit, ad)
                    for ad in (
                        "netlik",
                        "isik_kontrast_sapmasi",
                        "tespit_guveni",
                        "eslesme_sayisi",
                        "eslesme_orani",
                        "izdusum_hatasi_px",
                        "hizalama_hatasi",
                        "nokta_dagilimi",
                        "hedef_destegi",
                        "iz_yasi",
                        "kimlik_degisimi_orani",
                        "odometri_sagligi",
                        "olcek_kaymasi",
                    )
                },
            }

        return {
            "frame_id": kare.frame_id,
            "session_id": kare.session_id,
            "sira_no": kare.sira_no,
            "frame_url": kare.frame_url,
            "image_path": kare.image_path,
            "image_width": kare.image_width,
            "image_height": kare.image_height,
            "uyarilar": [
                ad
                for ad, acik in (
                    ("bulanık", kare.is_blurry),
                    ("bozuk", kare.is_corrupt),
                    ("tekrar", kare.is_duplicate),
                )
                if acik
            ],
            "processed_at": kare.processed_at.isoformat() if kare.processed_at else None,
            "gozlemler": gozlemler,
            "konum": konum_sozluk,
            "eslesmeler": eslesmeler,
            "kanit": kanit_sozluk,
            "sureler_ms": {s.asama: s.sure_ms for s in kare.sureler},
        }
