"""H2: inis uygunlugu -- yanlis uygun orani ve alani bulma orani.

Vize raporunun H2 hipotezi: *inis alaninin uygunlugu, yalniz insan/tasit
tespitine bakmaktan daha guvenilir belirlenir.* Ana olcut **yanlis uygun
orani**, yaninda **alani bulma orani**; karsilastirma tabani raporun kendi
tanimiyla "yalniz insan/tasit tespiti".

Iki kol da kodda zaten var:
  taban : landing.suitability.baseline_detection_only_suitability
  tam   : landing.suitability.LandingAreaSuitabilityEvaluator

GERCEK ETIKET FIZIKSEL, KURALIN KENDISI DEGIL

Alan "uzerinde engel varsa" guvensizdir. Bu, o engelin o karede GORUNUP
gorunmemesinden bagimsizdir. Boyle tanimlanmasi onemli: sistemin kendi
"kismi gorunur alana inilemez" kuralini yine kendi kuraliyla sinamak
dairesel olurdu. Burada engellerin bir bolumu bilerek alanin karenin
disinda kalan yarisina konuyor; o alana "inilebilir" demek, kuralin degil
fiziginin olculdugu gercek bir yanlis kabuldur.

Dort alan turu (hepsi kurulus geregi kesin etiketli):
  bos            : uzerinde hicbir sey yok            -> INILEBILIR
  bilinen_engel  : uzerinde insan/tasit                -> INILEMEZ (taban yakalar)
  bilinmeyen_engel: uzerinde sinifsiz cisim            -> INILEMEZ (taban KACIRIR)
  gizli_engel    : engel alanin kare disi bolumunde    -> INILEMEZ (taban KACIRIR)

Tespit edici kullanilmiyor: insan/tasit kutulari kurulus geregi biliniyor.
Deneyin degiskeni uygunluk mantigidir, tespit basarisi degil.

Kullanim:
    py -I scripts/experiment_h2.py --out runs/experiments/h2/sonuc.json
"""
from __future__ import annotations

import argparse
import json
import sys
import zlib
from pathlib import Path

import cv2
import numpy as np

KOK = Path(__file__).resolve().parent.parent
for yol in (str(KOK / "src"), str(KOK / "scripts")):
    if yol not in sys.path:
        sys.path.insert(0, yol)

from experiment_h1 import izdusum, ucus_oku  # noqa: E402

from uav_perception.landing.suitability import (  # noqa: E402
    LandingAreaSuitabilityEvaluator,
    LandingSuitabilityConfig,
    baseline_detection_only_suitability,
)
from uav_perception.landing.unknown_obstacle import heuristic_unknown_obstacle_score  # noqa: E402
from uav_perception.schema import BoundingBox, LandingStatus, ObjectClass  # noqa: E402

ALAN_M = 4.0            # inis alaninin kenar uzunlugu (metre)
TURLER = ("bos", "bilinen_engel", "bilinmeyen_engel", "gizli_engel")


def _kutu(m, yari_px) -> BoundingBox:
    return BoundingBox(top_left_x=m[0] - yari_px, top_left_y=m[1] - yari_px,
                       bottom_right_x=m[0] + yari_px, bottom_right_y=m[1] + yari_px)


def _alan_ciz(kare: np.ndarray, m, yari: float) -> None:
    """Duz boyali inis alani: gercek bir UAP gibi az dokulu."""
    x0, y0 = int(m[0] - yari), int(m[1] - yari)
    x1, y1 = int(m[0] + yari), int(m[1] + yari)
    gx0, gy0 = max(0, x0), max(0, y0)
    gx1, gy1 = min(kare.shape[1], x1), min(kare.shape[0], y1)
    if gx1 <= gx0 or gy1 <= gy0:
        return
    kare[gy0:gy1, gx0:gx1] = 150
    cv2.rectangle(kare, (x0, y0), (x1 - 1, y1 - 1), 90, 3)


def _engel_ciz(kare: np.ndarray, m, tur: str, yari: float) -> None:
    u, v = int(m[0]), int(m[1])
    r = max(6, int(yari * 0.30))
    if tur == "bilinen_engel":                       # tasit benzeri dikdortgen
        cv2.rectangle(kare, (u - r, v - r // 2), (u + r, v + r // 2), 60, -1)
        cv2.rectangle(kare, (u - r // 2, v - r // 3), (u + r // 2, v + r // 3), 200, -1)
    else:                                            # sinifsiz cisim: dokulu yigin
        rng = np.random.default_rng(abs(u * 7919 + v))
        for _ in range(14):
            c = (u + int(rng.integers(-r, r)), v + int(rng.integers(-r, r)))
            cv2.circle(kare, c, int(rng.integers(3, max(4, r // 2))), int(rng.integers(40, 220)), -1)


def alanlari_kur(ucus: dict, alan_basina: int, tohum: int) -> list[dict]:
    rng = np.random.default_rng(tohum)
    alanlar, kimlik = [], 0
    for tur in TURLER:
        for _ in range(alan_basina):
            k = int(rng.integers(len(ucus["konum"]) // 5, 4 * len(ucus["konum"]) // 5))
            taban = ucus["konum"][k][:2] + rng.uniform(-4.0, 4.0, 2)
            # gizli_engel: engel alanin merkezinden ALAN_M/3 kadar disa kayik,
            # alanin karenin disinda kalan tarafina denk gelmesi icin
            kayma = np.array([0.0, 0.0])
            if tur == "gizli_engel":
                aci = float(rng.uniform(0, 2 * np.pi))
                kayma = np.array([np.cos(aci), np.sin(aci)]) * (ALAN_M / 3.0)
            alanlar.append({"id": kimlik, "tur": tur, "merkez": taban,
                            "engel_merkez": taban + kayma,
                            "guvenli": tur == "bos"})
            kimlik += 1
    return alanlar


def ucusu_kos(ucus: dict, alanlar: list[dict], cfg: LandingSuitabilityConfig) -> dict:
    kam = ucus["kamera"]
    degerlendirici = LandingAreaSuitabilityEvaluator(cfg)
    kayit = {"taban": [], "tam": [], "guvenli": [], "tur": []}
    skorlar = {"bos": [], "bilinmeyen_engel": []}

    for i in range(len(ucus["kareler"])):
        gri = cv2.imread(str(ucus["kareler"][i]), cv2.IMREAD_GRAYSCALE)
        if gri is None:
            continue
        H, W = gri.shape
        h = float(ucus["konum"][i][2])
        yari = ALAN_M * kam["fx"] / h / 2.0
        yaw = float(ucus["yaw"][i])

        yerlesik = []
        for a in alanlar:
            m = izdusum(a["merkez"], ucus["konum"][i], yaw, kam)
            # Alan goruntuyle hic kesismiyorsa bu karede yok
            if m[0] < -yari or m[1] < -yari or m[0] > W + yari or m[1] > H + yari:
                continue
            _alan_ciz(gri, m, yari)
            yerlesik.append((a, m))

        # Engeller alanlarin uzerine ciziliyor (gorunurse)
        for a, _ in yerlesik:
            if a["tur"] == "bos":
                continue
            me = izdusum(a["engel_merkez"], ucus["konum"][i], yaw, kam)
            if 0 <= me[0] < W and 0 <= me[1] < H:
                _engel_ciz(gri, me, a["tur"], yari)

        for a, m in yerlesik:
            alan_kutu = _kutu(m, yari)
            # Bilinen engel kutusu: YALNIZ insan/tasit, yalniz goruntu icindeyse
            bilinenler = []
            if a["tur"] == "bilinen_engel":
                me = izdusum(a["engel_merkez"], ucus["konum"][i], yaw, kam)
                if 0 <= me[0] < W and 0 <= me[1] < H:
                    bilinenler.append((_kutu(me, max(6.0, yari * 0.30)), ObjectClass.TASIT))

            x0, y0 = max(0, int(alan_kutu.top_left_x)), max(0, int(alan_kutu.top_left_y))
            x1, y1 = min(W, int(alan_kutu.bottom_right_x)), min(H, int(alan_kutu.bottom_right_y))
            kirp = gri[y0:y1, x0:x1]
            skor = heuristic_unknown_obstacle_score(kirp) if kirp.size else None
            if a["tur"] in skorlar and skor is not None:
                skorlar[a["tur"]].append(skor)

            taban = baseline_detection_only_suitability(bilinenler, alan_kutu)
            tam = degerlendirici.evaluate(a["id"], alan_kutu, W, H, bilinenler, skor)
            kayit["taban"].append(taban)
            kayit["tam"].append(tam.status)
            kayit["guvenli"].append(a["guvenli"])
            kayit["tur"].append(a["tur"])
    return {"kayit": kayit, "skorlar": skorlar}


def oranlar(kayit: dict, kol: str) -> dict:
    kararlar, guvenli = kayit[kol], kayit["guvenli"]
    guvensiz_n = sum(1 for g in guvenli if not g)
    guvenli_n = sum(1 for g in guvenli if g)
    yanlis_uygun = sum(1 for k, g in zip(kararlar, guvenli)
                       if not g and k == LandingStatus.INILEBILIR)
    bulunan = sum(1 for k, g in zip(kararlar, guvenli)
                  if g and k == LandingStatus.INILEBILIR)
    return {
        "yanlis_uygun_orani": round(yanlis_uygun / guvensiz_n, 4) if guvensiz_n else None,
        "alani_bulma_orani": round(bulunan / guvenli_n, 4) if guvenli_n else None,
        "guvensiz_karar": guvensiz_n, "guvenli_karar": guvenli_n,
    }


def tur_kirilimi(kayit: dict, kol: str) -> dict:
    out = {}
    for t in TURLER:
        if t == "bos":
            continue
        idx = [i for i, x in enumerate(kayit["tur"]) if x == t]
        if not idx:
            continue
        yanlis = sum(1 for i in idx if kayit[kol][i] == LandingStatus.INILEBILIR)
        out[t] = {"yanlis_uygun_orani": round(yanlis / len(idx), 4), "karar": len(idx)}
    return out


def _kararli_tohum(taban: int, ad: str) -> int:
    """Ucus adindan KARARLI tohum.

    Burada once hash(ad) kullanilmisti ve bu bir kusurdu: Python'da dize
    hash'i surec basina rastgelelestirilir (PYTHONHASHSEED), yani ayni komut
    her kosuda FARKLI yerlesim uretiyordu ve belgelerdeki sayilar yeniden
    uretilemiyordu. crc32 surecten bagimsizdir.
    """
    return taban + zlib.crc32(ad.encode("utf-8")) % 1000


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ucuslar", default="sim/ucuslar")
    ap.add_argument("--out", required=True)
    ap.add_argument("--alan-basina", type=int, default=2, help="her turden kac alan")
    ap.add_argument("--engel-esigi", type=float, default=0.5)
    ap.add_argument("--dogrulama-karesi", type=int, default=10)
    ap.add_argument("--tohum", type=int, default=42)
    args = ap.parse_args()

    cfg = LandingSuitabilityConfig(unknown_obstacle_score_threshold=args.engel_esigi,
                                   temporal_confirmation_frames=args.dogrulama_karesi)
    dizinler = [d for d in sorted(Path(args.ucuslar).iterdir())
                if d.is_dir() and (d / "gercek_konum.csv").exists()]
    toplam = {"taban": [], "tam": [], "guvenli": [], "tur": []}
    skor_top = {"bos": [], "bilinmeyen_engel": []}

    for d in dizinler:
        u = ucus_oku(d)
        alanlar = alanlari_kur(u, args.alan_basina, _kararli_tohum(args.tohum, d.name))
        r = ucusu_kos(u, alanlar, cfg)
        for k in toplam:
            toplam[k].extend(r["kayit"][k])
        for k in skor_top:
            skor_top[k].extend(r["skorlar"][k])
        print(f"  {u['ad']}: {len(r['kayit']['taban'])} karar", flush=True)

    if not toplam["taban"]:
        print("karar uretilemedi")
        return 1

    sonuc = {
        "ayar": {"alan_m": ALAN_M, "alan_basina": args.alan_basina,
                 "engel_esigi": args.engel_esigi,
                 "dogrulama_karesi": args.dogrulama_karesi, "ucus": len(dizinler),
                 "tohum": args.tohum},
        "toplam_karar": len(toplam["taban"]),
        "taban": oranlar(toplam, "taban"),
        "tam": oranlar(toplam, "tam"),
        "tur_kirilimi": {"taban": tur_kirilimi(toplam, "taban"),
                         "tam": tur_kirilimi(toplam, "tam")},
        "bilinmeyen_engel_skoru": {
            k: {"ortanca": round(float(np.median(v)), 3),
                "ortalama": round(float(np.mean(v)), 3),
                "y10": round(float(np.percentile(v, 10)), 3),
                "y90": round(float(np.percentile(v, 90)), 3),
                "esigi_asan_oran": round(float(np.mean(np.array(v) >= args.engel_esigi)), 3),
                "orneklem": len(v)}
            for k, v in skor_top.items() if v},
    }
    # Sezgiselin ayirt ediciligi: esikten bagimsiz olarak olculur. AUC = rastgele
    # bir "engelli" alanin skorunun rastgele bir "bos" alaninkinden yuksek olma
    # olasiligi (0,5 = yazi tura). En iyi esik de taranarak bulunuyor; boylece
    # "esik yanlis secilmisti" itirazi pesinen karsilaniyor.
    bos, eng = skor_top.get("bos", []), skor_top.get("bilinmeyen_engel", [])
    if bos and eng:
        b, e = np.asarray(bos), np.asarray(eng)
        auc = float((np.sum(e[:, None] > b[None, :]) + 0.5 * np.sum(e[:, None] == b[None, :]))
                    / (len(b) * len(e)))
        en_iyi = max(
            ((float(t), float(np.mean(e >= t) - np.mean(b >= t)))
             for t in np.linspace(0.0, 1.0, 101)), key=lambda x: x[1])
        sonuc["sezgiselin_ayirt_ediciligi"] = {
            "auc": round(auc, 4),
            "en_iyi_esik": round(en_iyi[0], 2),
            "en_iyi_esikte_youden_j": round(en_iyi[1], 4),
            "aciklama": "AUC 0,5 = ayirt etmiyor; J = dogru yakalama - yanlis alarm",
        }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(sonuc, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")

    print(f"\nyanlis uygun orani   taban: {sonuc['taban']['yanlis_uygun_orani']}  "
          f"tam: {sonuc['tam']['yanlis_uygun_orani']}")
    print(f"alani bulma orani    taban: {sonuc['taban']['alani_bulma_orani']}  "
          f"tam: {sonuc['tam']['alani_bulma_orani']}")
    if "sezgiselin_ayirt_ediciligi" in sonuc:
        a = sonuc["sezgiselin_ayirt_ediciligi"]
        print(f"sezgiselin ayirt ediciligi: AUC {a['auc']}, en iyi esik {a['en_iyi_esik']} "
              f"(J={a['en_iyi_esikte_youden_j']})")
    for k, v in sonuc["bilinmeyen_engel_skoru"].items():
        print(f"sezgisel skor [{k}]: ortanca {v['ortanca']}, esigi asan %{100*v['esigi_asan_oran']:.0f}")
    print("->", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
