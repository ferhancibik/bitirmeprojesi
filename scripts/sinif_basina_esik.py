"""UAP/UAI icin sinif basina guven esigi sec (FR_009: esik YALNIZ dogrulamadan).

SORUN, OLCULDU. Sistem modeli VisDrone test-dev'de, kumede hic UAP/UAI
kutusu olmamasina ragmen, 0,25 esiginde 1037 goruntunun 25'inde 26 iniz
pisti "buluyor"; en yuksegi 0,904 guvenle. Sebep README'de zaten yazili:
UAP/UAI yalnizca sentetik veriyle egitildi. Bu bir sim-to-real genelleme
basarisizligi ve canli gosterimde en utandirici hata tipi.

NEDEN YENIDEN EGITIM DEGIL. Zor-negatif madenciligi + yeniden egitim
2,3 GPU saati ve belirsiz getiri. Sinif basina esik ise saniyeler surer,
projenin kendi ilkesine uyar (FR_009) ve etkisi dogrudan olculur.

PROTOKOL. Esik DOGRULAMA verisinden secilir, test'e dokunulmaz:
  - recall: synth3_val (UAP/UAI yer gercegi var)
  - yanlis pozitif: VisDrone dogrulama goruntuleri (UAP/UAI yok, dolayisiyla
    her UAP/UAI tespiti tanimi geregi yanlis)
Secilen esik sonra test'te BIR KEZ raporlanir.

Kullanim:
    py scripts/sinif_basina_esik.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
SENTETIK = KOK / "data/processed/synth3_val/images/val"
# ASIL dogrulama bolmesi (548 goruntu). Once 109 goruntuluk smoketest
# kullanilmisti ve YANILTTI: orada UAI hic yanlis pozitif vermedi, oysa
# test kumesinde UAI'nin yanlis pozitifi UAP'ninkinden COK. Kucuk ornek
# bir ariza kipini tamamen gizleyebiliyor.
GERCEK = KOK / "data/processed/yolo/visdrone_4sinif/images/val"
SENTETIK_ET = KOK / "data/processed/synth3_val/labels/val"
HEDEF = (2, 3)                      # 0-tabanli: 2 = UAP, 3 = UAI
AD = {2: "UAP", 3: "UAI"}
TARAMA = [0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.90]


def gercek_sayisi() -> dict[int, int]:
    n = dict.fromkeys(HEDEF, 0)
    for f in SENTETIK_ET.glob("*.txt"):
        for s in f.read_text(encoding="utf-8").splitlines():
            p = s.split()
            if len(p) >= 5 and int(p[0]) in n:
                n[int(p[0])] += 1
    return n


def topla(model, kok: Path, imgsz: int, device: str, sinir: int | None = None):
    """Hedef siniflarin guven degerlerini toplar."""
    yollar = sorted(str(p) for p in kok.iterdir()
                    if p.suffix.lower() in (".jpg", ".png"))
    if sinir:
        yollar = yollar[:sinir]
    guven: dict[int, list[float]] = {c: [] for c in HEDEF}
    for i in range(0, len(yollar), 8):
        for r in model.predict(yollar[i:i + 8], imgsz=imgsz, conf=0.20,
                               device=device, verbose=False):
            for c, s in zip(r.boxes.cls.tolist(), r.boxes.conf.tolist(), strict=True):
                if int(c) in guven:
                    guven[int(c)].append(float(s))
    return guven, len(yollar)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--model", default=str(KOK / "models/yolo11n_visdrone_v3.pt"))
    a.add_argument("--imgsz", type=int, default=1600)
    a.add_argument("--device", default="cpu")
    a.add_argument("--sinir", type=int, default=None, help="goruntu sayisini kisitla")
    a.add_argument("--cikti", type=Path,
                   default=KOK / "runs/degerlendirme/sinif_basina_esik.json")
    ns = a.parse_args()

    from ultralytics import YOLO
    m = YOLO(ns.model)

    gercek = gercek_sayisi()
    print("synth3_val yer gercegi: " +
          ", ".join(f"{AD[c]}={gercek[c]}" for c in HEDEF))

    print("sentetik dogrulama (recall icin)...")
    s_guven, s_n = topla(m, SENTETIK, ns.imgsz, ns.device, ns.sinir)
    print("gercek dogrulama (yanlis pozitif icin)...")
    g_guven, g_n = topla(m, GERCEK, ns.imgsz, ns.device, ns.sinir)
    print(f"{s_n} sentetik, {g_n} gercek goruntu")

    satir = []
    print()
    print(f"{'esik':>6s} | " + " | ".join(
        f"{AD[c]} bulunan / YP (gercek 1000 karede)" for c in HEDEF))
    print("-" * 78)
    for e in TARAMA:
        kayit = {"esik": e}
        parca = []
        for c in HEDEF:
            bulunan = sum(1 for v in s_guven[c] if v >= e)
            yp = sum(1 for v in g_guven[c] if v >= e)
            yp_kare = yp / max(g_n, 1) * 1000
            kayit[f"{AD[c]}_bulunan"] = bulunan
            kayit[f"{AD[c]}_yp"] = yp
            kayit[f"{AD[c]}_yp_bin_kare"] = round(yp_kare, 1)
            parca.append(f"{bulunan:5d} / {yp_kare:6.1f}")
        satir.append(kayit)
        print(f"{e:6.2f} | " + " | ".join(parca))

    ns.cikti.parent.mkdir(parents=True, exist_ok=True)
    ns.cikti.write_text(json.dumps({
        "model": Path(ns.model).name, "imgsz": ns.imgsz,
        "sentetik_goruntu": s_n, "gercek_goruntu": g_n,
        "yer_gercegi": {AD[c]: gercek[c] for c in HEDEF},
        "tarama": satir,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nyazildi: {ns.cikti}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
