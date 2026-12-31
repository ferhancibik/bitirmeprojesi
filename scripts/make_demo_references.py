"""FR_021 / FR_016-018: ornek oturum icin iki referans nesnesi uretir.

Inceleme arayuzunun (FR_021) kabul kriteri, kaydedilmis bir oturumda
**referans ret gerekcesinin** de gorulebilmesini istiyor. Bunun icin oturumda
hem BULUNAN hem REDDEDILEN bir referans bulunmasi gerekiyor; tek bir referansla
ret yolu hic calismaz ve arayuz o alani bos gosterir.

Uretilen iki referans:

  ref_var.jpg  Oturumun kendi karesinden kesilmis bir yama. Ayni sahnede
               oldugu icin komsu karelerde BULUNMALI.
  ref_yok.jpg  Tamamen baska bir diziden kesilmis yama. Sahnede olmadigi icin
               REDDEDILMELI; arayuz ret gerekcesini bundan gosterir.

Kirpim yeri rastgele secilmez: SIFT anahtar nokta yogunlugu en yuksek pencere
secilir. Nedeni H4 deneyinde olculdu - dokusuz bir yama (duz asfalt, arac
yuzeyi) SIFT icin yetersiz kaliyor ve referans "sahnede var" olmasina ragmen
bulunamiyor; o zaman olculen sey hipotez degil, kirpimin kalitesi oluyor.

Kullanim:
    py -I scripts/make_demo_references.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

# Yama boyu: 160 piksel. Daha kucugunde SIFT yeterli nokta bulamiyor, daha
# buyugunde yama karenin buyuk kismini kaplayip "sahnenin tamami" haline
# geliyor ve referans esleme sorusu anlamsizlasiyor.
YAMA = 160


def _en_dokulu_yama(gri: np.ndarray, yama: int, adim: int = 40) -> tuple[int, int, int]:
    """SIFT anahtar nokta sayisi en yuksek (x, y) penceresini dondurur."""
    sift = cv2.SIFT_create()
    noktalar = sift.detect(gri, None)
    if not noktalar:
        raise SystemExit("goruntude hic SIFT noktasi yok")
    xs = np.array([k.pt[0] for k in noktalar])
    ys = np.array([k.pt[1] for k in noktalar])
    h, w = gri.shape[:2]
    en_iyi = (0, 0, -1)
    for y in range(0, max(1, h - yama), adim):
        for x in range(0, max(1, w - yama), adim):
            n = int(np.sum((xs >= x) & (xs < x + yama) & (ys >= y) & (ys < y + yama)))
            if n > en_iyi[2]:
                en_iyi = (x, y, n)
    return en_iyi


def _kes(yol: Path, hedef: Path, yama: int) -> dict:
    img = cv2.imread(str(yol))
    if img is None:
        raise SystemExit(f"okunamadi: {yol}")
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    x, y, n = _en_dokulu_yama(gri, yama)
    hedef.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(hedef), img[y : y + yama, x : x + yama])
    return {"kaynak": yol.name, "x": x, "y": y, "yama": yama, "sift_nokta": n}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--session-dir", default="data/local_sessions/demo")
    ap.add_argument("--var-frame", default="000013.jpg", help="referansin kesilecegi kare")
    ap.add_argument("--yok-kaynak", default=None, help="baska bir diziden goruntu; verilmezse otomatik secilir")
    ap.add_argument("--baslangic", default="local://000006.jpg")
    ap.add_argument("--bitis", default="local://000020.jpg")
    args = ap.parse_args()

    oturum = ROOT / args.session_dir
    cikti = oturum / "references"

    # "Var" referansi: araligin ORTASINDAKI kareden kesiliyor. Bastan kesilirse
    # arac ilerledikce yama goruntuden cikiyor ve aralik sonunda bulunamiyor.
    var_bilgi = _kes(oturum / args.var_frame, cikti / "ref_var.jpg", YAMA)

    # "Yok" referansi: baska bir VisDrone dizisinden. Ayni kameradan ve ayni
    # cozunurlukten gelmesi onemli - farkli bir kaynaktan alinirsa ret karari
    # sahneye degil goruntu kalitesine dayanabilir.
    yok_kaynak = args.yok_kaynak
    if yok_kaynak is None:
        aday_dizin = ROOT / "data/processed/yolo/visdrone_test/images/test"
        adaylar = sorted(aday_dizin.glob("*.jpg"))
        if not adaylar:
            raise SystemExit(f"baska dizi bulunamadi: {aday_dizin}")
        # Oturumun kendi dizisinden olmadigindan emin ol
        kendi = {p.stem.split("_")[0] for p in oturum.glob("*.jpg")}
        yok_kaynak = next((p for p in adaylar if p.stem.split("_")[0] not in kendi), adaylar[0])
    yok_bilgi = _kes(Path(yok_kaynak), cikti / "ref_yok.jpg", YAMA)

    # Kunye dogrudan ReferenceItem alanlariyla yaziliyor: oturum klasorunu
    # okuyan taraf (run_local_session.py) ek bir cevrim yapmadan kullanabilsin.
    # Boylece referanslar yapilandirmada sabit yol olarak degil, ait olduklari
    # oturumun yaninda durur.
    kunye = {
        "referanslar": [
            {
                "reference_url": "local://ref_var.jpg",
                "reference_image_path": str((cikti / "ref_var.jpg").relative_to(ROOT).as_posix()),
                "frame_start_image_url": args.baslangic,
                "frame_end_image_url": args.bitis,
                "beklenen": "sahnede var",
            },
            {
                "reference_url": "local://ref_yok.jpg",
                "reference_image_path": str((cikti / "ref_yok.jpg").relative_to(ROOT).as_posix()),
                "frame_start_image_url": args.baslangic,
                "frame_end_image_url": args.bitis,
                "beklenen": "sahnede yok - reddedilmeli",
            },
        ],
        "uretim": {"ref_var.jpg": var_bilgi, "ref_yok.jpg": yok_bilgi},
    }
    (cikti / "kunye.json").write_text(json.dumps(kunye, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"ref_var.jpg  <- {var_bilgi['kaynak']} ({var_bilgi['x']},{var_bilgi['y']}) SIFT={var_bilgi['sift_nokta']}")
    print(f"ref_yok.jpg  <- {yok_bilgi['kaynak']} ({yok_bilgi['x']},{yok_bilgi['y']}) SIFT={yok_bilgi['sift_nokta']}")
    print(f"kunye -> {cikti / 'kunye.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
