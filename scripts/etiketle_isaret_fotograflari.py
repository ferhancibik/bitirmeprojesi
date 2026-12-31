"""D2: UAP/UAI fotograflarini otomatik etiketler (renk + sekil ile).

Elle 50+ kare etiketlemek saatler alir ve en sikici istir. Isaretler
SARTNAMEDE TANIMLI DUZ RENKLERDIR (UAP acik mavi, UAI kirmizi), bu yuzden
renk esiklemesi + dairesellik kontrolu ile guvenle bulunabilirler.

Betik ASLA sessizce etiket uydurmaz: her fotograf icin ne buldugunu yazar,
bulamadiklarini ayrica listeler ve bir KONTROL SAYFASI uretir. Kutular
goz ile dogrulanmadan kullanilmamalidir - otomatik etiketin yanlis olmasi,
elle etiketlemekten daha tehlikelidir cunku fark edilmez.

Kullanim:
    py scripts/etiketle_isaret_fotograflari.py --kaynak data/raw/uap_uai_cekim
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

UAP_CLS, UAI_CLS = 2, 3

# HSV araliklari. Kirmizi HSV'de 0'in iki yanina dustugu icin iki parca.
ARALIKLAR = {
    UAP_CLS: [((85, 60, 120), (110, 255, 255))],          # acik mavi
    UAI_CLS: [((0, 110, 70), (10, 255, 255)),             # kirmizi alt
              ((170, 110, 70), (180, 255, 255))],          # kirmizi ust
}
ADLAR = {UAP_CLS: "UAP", UAI_CLS: "UAI"}

EN_KUCUK_ALAN_ORANI = 0.0004   # karenin %0,04'unden kucuk lekeler elenir
EN_AZ_DAIRESELLIK = 0.55       # 4*pi*alan / cevre^2 ; daire 1,0
EN_AZ_YAZI_ORANI = 0.02        # bkz. _yazi_var

# Renk + dairesellik tek basina yetmiyor: kirmizi bir otomobilin tavani da
# yuvarlakca kirmizi bir lekedir ve sahnede onlarca tane olur. Isareti
# ayiran sey ORTASINDAKI BEYAZ YAZIDIR ("UAP" / "UAI"). Lekenin icinde
# beyaza yakin piksel orani araniyor; arabada bu oran ~0 cikar.


def _yazi_var(hsv_kesit: np.ndarray, maske_kesit: np.ndarray) -> float:
    """Lekenin ICINDE kalan beyaza yakin piksellerin orani."""
    icerisi = maske_kesit > 0
    if not icerisi.any():
        return 0.0
    beyaz = (hsv_kesit[:, :, 1] < 60) & (hsv_kesit[:, :, 2] > 160)
    # Yazi, renkli dairenin icinde "delik" biraktigi icin maskenin disinda
    # kalir; bu yuzden kutunun tamamina bakiliyor, maskenin icine degil.
    return float(beyaz.sum()) / float(beyaz.size)


def _bul(bgr: np.ndarray) -> list[tuple[int, int, int, int, int, float]]:
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h, w = bgr.shape[:2]
    en_kucuk = h * w * EN_KUCUK_ALAN_ORANI
    bulunan = []
    for cls, araliklar in ARALIKLAR.items():
        maske = np.zeros((h, w), np.uint8)
        for alt, ust in araliklar:
            maske |= cv2.inRange(hsv, np.array(alt), np.array(ust))
        maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        for c in cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
            alan = cv2.contourArea(c)
            cevre = cv2.arcLength(c, True)
            if alan < en_kucuk or cevre <= 0:
                continue
            dairesellik = 4 * np.pi * alan / (cevre * cevre)
            if dairesellik < EN_AZ_DAIRESELLIK:
                continue
            x, y, bw, bh = cv2.boundingRect(c)
            yazi = _yazi_var(hsv[y:y + bh, x:x + bw], maske[y:y + bh, x:x + bw])
            if yazi < EN_AZ_YAZI_ORANI:
                continue
            bulunan.append((cls, x, y, bw, bh, dairesellik))
    return bulunan


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kaynak", required=True, help="fotograflarin oldugu klasor")
    ap.add_argument("--out", default=None, help="varsayilan: <kaynak>/../uap_uai_etiketli")
    args = ap.parse_args()

    kaynak = Path(args.kaynak)
    if not kaynak.is_dir():
        raise SystemExit(f"klasor yok: {kaynak}")
    cikti = Path(args.out) if args.out else kaynak.parent / "uap_uai_etiketli"
    (cikti / "images").mkdir(parents=True, exist_ok=True)
    (cikti / "labels").mkdir(parents=True, exist_ok=True)

    fotograflar = sorted(p for p in kaynak.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if not fotograflar:
        raise SystemExit(f"fotograf bulunamadi: {kaynak}")

    bulunamayan, sayim, kontrol = [], {UAP_CLS: 0, UAI_CLS: 0}, []
    for p in fotograflar:
        im = cv2.imread(str(p))
        if im is None:
            bulunamayan.append((p.name, "okunamadi"))
            continue
        h, w = im.shape[:2]
        kutular = _bul(im)
        if not kutular:
            bulunamayan.append((p.name, "isaret bulunamadi"))
            continue

        satirlar = []
        goster = im.copy()
        for cls, x, y, bw, bh, d in kutular:
            satirlar.append(f"{cls} {(x + bw / 2) / w:.6f} {(y + bh / 2) / h:.6f} {bw / w:.6f} {bh / h:.6f}")
            sayim[cls] += 1
            cv2.rectangle(goster, (x, y), (x + bw, y + bh), (0, 255, 0), 2)
            cv2.putText(goster, f"{ADLAR[cls]} {d:.2f}", (x, max(14, y - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        cv2.imwrite(str(cikti / "images" / p.name), im)
        (cikti / "labels" / f"{p.stem}.txt").write_text("\n".join(satirlar) + "\n", encoding="utf-8")
        kontrol.append(cv2.resize(goster, (320, int(320 * h / w))))
        print(f"{p.name}: {len(kutular)} isaret -> " + ", ".join(ADLAR[k[0]] for k in kutular))

    if kontrol:
        satir_uzunlugu = 4
        en_yuksek = max(k.shape[0] for k in kontrol)
        kutucuklar = [cv2.copyMakeBorder(k, 0, en_yuksek - k.shape[0], 0, 0, cv2.BORDER_CONSTANT) for k in kontrol]
        while len(kutucuklar) % satir_uzunlugu:
            kutucuklar.append(np.zeros_like(kutucuklar[0]))
        sayfa = np.vstack([np.hstack(kutucuklar[i:i + satir_uzunlugu])
                           for i in range(0, len(kutucuklar), satir_uzunlugu)])
        cv2.imwrite(str(cikti / "KONTROL_SAYFASI.jpg"), sayfa)

    print(f"\n{len(fotograflar) - len(bulunamayan)}/{len(fotograflar)} fotograf etiketlendi")
    print(f"UAP: {sayim[UAP_CLS]}   UAI: {sayim[UAI_CLS]}")
    if bulunamayan:
        print(f"\nBULUNAMAYAN {len(bulunamayan)} (elle bakilmali):")
        for ad, neden in bulunamayan:
            print(f"  {ad}: {neden}")
    print(f"\nKUTULARI GOZ ILE DOGRULA: {cikti / 'KONTROL_SAYFASI.jpg'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
