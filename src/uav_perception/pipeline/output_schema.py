"""FR_019: cikti dogrulama.

Resmi protokole GONDERILMEDEN once son bir savunma katmani: sinif, durum,
kutu ve konum alanlari kontrol edilir. Ic durumlar (ornegin is_uncertain,
track_lost gibi bu projeye ozgu alanlar) protokole YENI DEGER olarak
EKLENMEZ - yalnizca resmi alan adlari gonderilir.

schema.FramePrediction.to_protocol_payload() zaten dogru alanlari secer;
bu modul, gonderilecek NIHAI dict'i (ag uzerinden gitmeden once) resmi
semaya gore ayrica dogrulayarak gecersiz paketleri reddeder (gereksinim
raporu kabul senaryosu: "Gecersiz sinif, durum, kutu ve eksik alan icin
ornek paketler reddedilecektir").
"""

from __future__ import annotations

ALLOWED_MOVING_STATUS = {"-1", "0", "1"}
ALLOWED_LANDING_STATUS = {"-1", "0", "1"}

REQUIRED_OBJECT_FIELDS = {
    "cls",
    "landing_status",
    "moving_status",
    "top_left_x",
    "top_left_y",
    "bottom_right_x",
    "bottom_right_y",
}
REQUIRED_TRANSLATION_FIELDS = {"x", "y", "z"}
REQUIRED_REFERENCE_FIELDS = {"reference", "frame", "top_left_x", "top_left_y", "bottom_right_x", "bottom_right_y"}


class OutputSchemaError(ValueError):
    pass


def _check_numeric_str(value: object, field_name: str) -> None:
    if not isinstance(value, str):
        raise OutputSchemaError(f"{field_name} str olmalidir (resmi protokol tum koordinatlari str bekler)")
    try:
        float(value)
    except ValueError as exc:
        raise OutputSchemaError(f"{field_name} sayisal bir str degil: {value!r}") from exc


def validate_detected_object(obj: dict) -> None:
    extra = set(obj.keys()) - REQUIRED_OBJECT_FIELDS
    missing = REQUIRED_OBJECT_FIELDS - set(obj.keys())
    if missing:
        raise OutputSchemaError(f"detected_object eksik alan: {missing}")
    if extra:
        raise OutputSchemaError(f"detected_object'te protokole ait OLMAYAN alan: {extra}")
    if not isinstance(obj["cls"], str) or "classes/" not in obj["cls"]:
        raise OutputSchemaError(f"gecersiz cls degeri: {obj['cls']!r}")
    if obj["moving_status"] not in ALLOWED_MOVING_STATUS:
        raise OutputSchemaError(f"gecersiz moving_status: {obj['moving_status']!r}")
    if obj["landing_status"] not in ALLOWED_LANDING_STATUS:
        raise OutputSchemaError(f"gecersiz landing_status: {obj['landing_status']!r}")
    for field_name in ("top_left_x", "top_left_y", "bottom_right_x", "bottom_right_y"):
        _check_numeric_str(obj[field_name], field_name)
    if float(obj["bottom_right_x"]) <= float(obj["top_left_x"]):
        raise OutputSchemaError("bottom_right_x, top_left_x'ten buyuk olmalidir")
    if float(obj["bottom_right_y"]) <= float(obj["top_left_y"]):
        raise OutputSchemaError("bottom_right_y, top_left_y'den buyuk olmalidir")


def validate_detected_translation(t: dict) -> None:
    extra = set(t.keys()) - REQUIRED_TRANSLATION_FIELDS
    missing = REQUIRED_TRANSLATION_FIELDS - set(t.keys())
    if missing:
        raise OutputSchemaError(f"detected_translation eksik alan: {missing}")
    if extra:
        raise OutputSchemaError(f"detected_translation'da protokole ait OLMAYAN alan: {extra}")
    for field_name in ("x", "y", "z"):
        _check_numeric_str(t[field_name], field_name)


def validate_reference_prediction(r: dict) -> None:
    extra = set(r.keys()) - REQUIRED_REFERENCE_FIELDS
    missing = REQUIRED_REFERENCE_FIELDS - set(r.keys())
    if missing:
        raise OutputSchemaError(f"reference_prediction eksik alan: {missing}")
    if extra:
        raise OutputSchemaError(f"reference_prediction'da protokole ait OLMAYAN alan: {extra}")
    for field_name in ("top_left_x", "top_left_y", "bottom_right_x", "bottom_right_y"):
        _check_numeric_str(r[field_name], field_name)


def validate_payload(payload: dict) -> None:
    """Tam POST /prediction/ govdesini dogrular; herhangi bir hata
    OutputSchemaError olarak yukseltilir (gonderim DURDURULUR)."""
    if "frame" not in payload or not isinstance(payload["frame"], str):
        raise OutputSchemaError("payload 'frame' (str) icermelidir")
    for obj in payload.get("detected_objects", []):
        validate_detected_object(obj)
    for t in payload.get("detected_translations", []):
        validate_detected_translation(t)
    for r in payload.get("reference_predictions", []):
        validate_reference_prediction(r)
