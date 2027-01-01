"""Juri demosu icin: oturum ciktisindaki kutulari karelere cizer.

Canli kosu sayi uretir (JSONL); juri kutu gormek ister. Bu betik
run_local_session.py'nin ciktisini alip her kareye tespit kutularini
cizer, ayrica tek bakista gosterilecek bir izgara montaj uretir.

Renkler proje paletinden: Tasit mavi, Insan turuncu. Hareketli tasitlar
(moving_status=1) kalin cerceveyle isaretlenir -- TEKNOFEST semasinda
insanlar icin hareket durumu uygulanmaz (-1), o yuzden onlarda yok.

Kullanim:
    py scripts/kutulu_kare_uret.py
    py scripts/kutulu_kare_uret.py --montaj-kareler 1,8,15,22,29,35
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

KOK = Path(__file__).resolve().parents[1]

# BGR (cv2 tersten okur). Proje paleti: MAVI #2E6FB7, TURUNCU #E07A1F.
RENK = {"1": (183, 111, 46), "2": (31, 122, 224)}
AD = {"1": "Tasit", "2": "Insan"}


def kutulari_ciz(kare: np.ndarray, nesneler: list[dict]) -> np.ndarray:
    g = kare.copy()
    for o in nesneler:
        c = str(o["cls"]).rstrip("/").rsplit("/", 1)[-1]
        renk = RENK.get(c, (150, 150, 150))
        x1, y1 = int(float(o["top_left_x"])), int(float(o["top_left_y"]))
        x2, y2 = int(float(o["bottom_right_x"])), int(float(o["bottom_right_y"]))
        hareketli = str(o.get("moving_status")) == "1"
        cv2.rectangle(g, (x1, y1), (x2, y2), renk, 2 if hareketli else 1)
        if hareketli:
            cv2.circle(g, (x2, y1), 3, (255, 255, 255), -1)
    return g


def bilgi_seridi(g: np.ndarray, kare_no: str, nesneler: list[dict]) -> np.ndarray:
    h, w = g.shape[:2]
    sayim = {"1": 0, "2": 0}
    hareketli = 0
    for o in nesneler:
        c = str(o["cls"]).rstrip("/").rsplit("/", 1)[-1]
        if c in sayim:
            sayim[c] += 1
        if str(o.get("moving_status")) == "1":
            hareketli += 1
    serit = np.full((34, w, 3), 25, dtype=np.uint8)
    yazi = (f"kare {kare_no}   Tasit {sayim['1']}   Insan {sayim['2']}   "
            f"hareketli {hareketli}   toplam {len(nesneler)}")
    cv2.putText(serit, yazi, (10, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                (235, 235, 235), 1, cv2.LINE_AA)
    for i, (c, ad) in enumerate(AD.items()):
        x = w - 200 + i * 95
        cv2.rectangle(serit, (x, 11), (x + 14, 23), RENK[c], -1)
        cv2.putText(serit, ad, (x + 20, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                    (235, 235, 235), 1, cv2.LINE_AA)
    return np.vstack([serit, g])


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--oturum", default="visdrone_0000289")
    a.add_argument("--montaj-kareler", default="1,8,15,22,29,35")
    ns = a.parse_args()

    jsonl = KOK / f"logs/session_{ns.oturum}.jsonl"
    kare_dizin = KOK / f"data/local_sessions/{ns.oturum}"
    cikti = KOK / "runs/degerlendirme/kutulu_kareler"
    cikti.mkdir(parents=True, exist_ok=True)

    satirlar = [json.loads(s) for s in jsonl.read_text(encoding="utf-8").splitlines() if s.strip()]
    if not satirlar:
        print("JSONL bos")
        return 2

    bos_kare = sum(1 for s in satirlar if not s.get("detected_objects"))
    if bos_kare == len(satirlar):
        print("HICBIR KAREDE TESPIT YOK -- bu oturum sahte dedektorle kosulmus "
              "olabilir (--detector none). Juriye gosterilecek dosya bu degil.")
        return 2

    yazilan, montaj_havuzu = 0, {}
    for s in satirlar:
        ad = str(s["frame"]).rsplit("/", 1)[-1]
        yol = kare_dizin / ad
        if not yol.exists():
            continue
        kare = cv2.imread(str(yol))
        if kare is None:
            continue
        nesneler = s.get("detected_objects", [])
        g = bilgi_seridi(kutulari_ciz(kare, nesneler), Path(ad).stem, nesneler)
        cv2.imwrite(str(cikti / ad), g, [cv2.IMWRITE_JPEG_QUALITY, 92])
        montaj_havuzu[int(Path(ad).stem)] = g
        yazilan += 1

    if yazilan == 0:
        print("HIC KARE YAZILMADI -- kare dizini eslesmedi: " + str(kare_dizin))
        return 2

    istenen = [int(p) for p in ns.montaj_kareler.split(",") if p.strip()]
    secili = [montaj_havuzu[i] for i in istenen if i in montaj_havuzu]
    if len(secili) >= 6:
        kucuk = [cv2.resize(g, (g.shape[1] // 2, g.shape[0] // 2)) for g in secili[:6]]
        montaj = np.vstack([np.hstack(kucuk[0:2]), np.hstack(kucuk[2:4]),
                            np.hstack(kucuk[4:6])])
        cv2.imwrite(str(cikti / "montaj.jpg"), montaj,
                    [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(f"montaj: {cikti / 'montaj.jpg'} ({montaj.shape[1]}x{montaj.shape[0]})")

    toplam = sum(len(s.get("detected_objects", [])) for s in satirlar)
    print(f"{yazilan} kare cizildi -> {cikti}")
    print(f"toplam {toplam} kutu, kare basina {toplam / yazilan:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
