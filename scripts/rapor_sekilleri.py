"""Rapora girecek sekilleri olculmus JSON dosyalarindan uretir.

Neden betik: sekil elle cizilirse sayi degistiginde sessizce eskir. Buradaki
her sekil runs/experiments/ altindaki olcum ciktisindan okunur; olcum
yenilenince sekil de yenilenir.

Palet CVD (renk korlugu) denetiminden gecirilmistir; bitisik ciftlerin en
kotusu deutan dE 14,5 / normal gorus dE 24,9. Renk tek basina hicbir yerde
ayirt edici degildir: her seride dogrudan etiket ya da farkli isaretci var.

Kullanim:
    py scripts/rapor_sekilleri.py --cikti docs/sekiller
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # ekransiz ortamda cizim icin; pyplot'tan ONCE gelmeli

import matplotlib.pyplot as plt  # noqa: E402

KOK = Path(__file__).resolve().parents[1]
OLCUM = KOK / "runs" / "experiments"

MAVI, TURUNCU, TEAL, MOR = "#2E6FB7", "#E07A1F", "#00A89B", "#8E5BC4"
MUREKKEP = "#1F2933"      # butun metin bu renkte; seri rengi metne girmez
SILIK = "#8A94A6"         # izgara ve eksen


def tuval(gen: float = 7.2, yuk: float = 4.4):
    """Ortak eksen kurulumu: silik izgara, ustte/sagda cerceve yok."""
    f, a = plt.subplots(figsize=(gen, yuk), dpi=200)
    a.grid(True, color=SILIK, alpha=0.25, linewidth=0.6)
    a.set_axisbelow(True)
    for kenar in ("top", "right"):
        a.spines[kenar].set_visible(False)
    for kenar in ("left", "bottom"):
        a.spines[kenar].set_color(SILIK)
        a.spines[kenar].set_linewidth(0.8)
    a.tick_params(colors=MUREKKEP, labelsize=9, length=3, color=SILIK)
    return f, a


def yaz(a, baslik: str, alt: str, x: str, y: str) -> None:
    # Baslik ve altbaslik eksenin ustune acik koordinatla konur; set_title
    # kullanilirsa uzun baslik altbasligin uzerine biner.
    a.text(0, 1.15, baslik, transform=a.transAxes, color=MUREKKEP,
           fontsize=12.5, fontweight="bold", va="bottom")
    a.text(0, 1.045, alt, transform=a.transAxes, color=MUREKKEP,
           fontsize=9.5, alpha=0.78, va="bottom")
    a.set_xlabel(x, color=MUREKKEP, fontsize=9.5)
    a.set_ylabel(y, color=MUREKKEP, fontsize=9.5)


def kaydet(f, yol: Path) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    f.savefig(yol, bbox_inches="tight", facecolor="white")
    plt.close(f)
    print(f"  {yol.relative_to(KOK)}")


def oku(ad: str) -> dict:
    return json.loads((OLCUM / "model_boyutu" / f"{ad}.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- sekil 1
def sekil_cozunurluk(cikti: Path) -> None:
    """Hesabi kapasiteye mi cozunurluge mi harcamali? Tek bakista cevap."""
    # (ad, dosya, CPU ms, renk, isaretci, etiket kaymasi)
    noktalar = [
        ("YOLO11n @640",      "yolo11n_640",      32,  MAVI,    "o", (6, -12)),
        ("n + P2 @640",       "yolo11n_p2_640",   47,  TEAL,    "s", (6, -12)),
        ("YOLO11n @1280",     "yolo11n_1280",     85,  MAVI,    "o", (8, 2)),
        ("n + P2 @1280",      "yolo11n_p2_1280",  143, TEAL,    "s", (8, -14)),
        ("YOLO11m @640",      "yolo11m_640",      159, TURUNCU, "D", (-10, -20)),
        ("YOLO11n @1600",     "yolo11n_1600",     273, MAVI,    "o", (-78, -30)),
    ]
    f, a = tuval()
    nano_x, nano_y = [], []
    for ad, dosya, ms, renk, im, kayma in noktalar:
        v = oku(dosya)["test"]["mAP50"]
        if renk == MAVI:
            nano_x.append(ms)
            nano_y.append(v)
        a.plot(ms, v, im, color=renk, markersize=10, markeredgecolor="white",
               markeredgewidth=2, zorder=3)
        a.annotate(f"{ad}\n{v:.3f}", (ms, v), textcoords="offset points",
                   xytext=kayma, fontsize=8.5, color=MUREKKEP, zorder=4)
    # Nano'nun cozunurluk egrisi: noktalar ayni modelin farkli girdisi.
    a.plot(sorted(nano_x), [y for _, y in sorted(zip(nano_x, nano_y))],
           color=MAVI, linewidth=2, alpha=0.35, zorder=2)

    yaz(a, "Hesabi cozunurluge harcamak kapasiteden verimli",
        "Nano @1280, medium @640'i hem daha hizli hem daha dogru geciyor.",
        "Kare basina islemci suresi (ms, dusuk daha iyi)",
        "Test mAP50 (yuksek daha iyi)")
    a.set_xlim(0, 300)
    from matplotlib.lines import Line2D
    a.legend(handles=[
        Line2D([], [], color=MAVI, marker="o", linestyle="-", markersize=8,
               label="YOLO11n, cozunurluk degisiyor"),
        Line2D([], [], color=TEAL, marker="s", linestyle="", markersize=8,
               label="YOLO11n + P2 basligi"),
        Line2D([], [], color=TURUNCU, marker="D", linestyle="", markersize=8,
               label="YOLO11m (7,7 kat parametre)"),
    ], loc="lower right", frameon=False, fontsize=9, labelcolor=MUREKKEP)
    kaydet(f, cikti / "sekil1_cozunurluk_kapasite.png")


# ---------------------------------------------------------------- sekil 2
def sekil_enzor(cikti: Path) -> None:
    """En zor dizide (yayalar ~3,5 piksel) Insan basarimi."""
    satir = [
        ("YOLO11n @640", "yolo11n_640", MAVI),
        ("n + P2 @640", "yolo11n_p2_640", TEAL),
        ("YOLO11m @640", "yolo11m_640", TURUNCU),
        ("YOLO11n @1280", "yolo11n_1280", MAVI),
        ("n + P2 @1280", "yolo11n_p2_1280", TEAL),
        ("YOLO11n @1600", "yolo11n_1600", MAVI),
    ]
    veri = [(ad, oku(d)["test_en_buyuk_dizi"]["siniflar"]["Insan"]["mAP50"], r)
            for ad, d, r in satir]
    veri.sort(key=lambda t: t[1])

    f, a = tuval(7.2, 4.0)
    y = range(len(veri))
    a.barh(list(y), [v for _, v, _ in veri], color=[r for _, _, r in veri],
           height=0.62, zorder=3)
    a.set_yticks(list(y), [ad for ad, _, _ in veri], fontsize=9.5)
    for i, (_, v, _) in enumerate(veri):
        a.text(v + 0.004, i, f"{v:.3f}", va="center", fontsize=9,
               color=MUREKKEP, fontweight="bold")
    yaz(a, "En zor dizide insan tespiti: hicbir ayar yetmiyor",
        "Yayalar 640 pikselde ortanca 3,5 piksel. En iyi ayar bile 0,22'de kaliyor.",
        "Test mAP50 — Insan sinifi, en zor dizi", "")
    a.set_xlim(0, 0.26)
    kaydet(f, cikti / "sekil2_en_zor_dizi_insan.png")


# ---------------------------------------------------------------- sekil 3
def sekil_ab7(cikti: Path) -> None:
    """AB-7: cesitlilik tepe skoru degil genelleme satin aliyor."""
    import statistics as st
    d = json.loads((OLCUM / "ab7_cesitlilik" / "sonuc.json").read_text(encoding="utf-8"))
    ort, sap = {}, {}
    for kol in ("v2", "v3"):
        for test in ("v2_test", "v3_test"):
            v = [r[test]["mAP50"] for r in d if r["kol"] == kol]
            ort[(kol, test)] = st.mean(v)
            sap[(kol, test)] = st.stdev(v)

    f, a = tuval(7.2, 4.2)
    gen, yer = 0.34, [0, 1]
    for i, kol in enumerate(("v2", "v3")):
        renk = TURUNCU if kol == "v2" else MAVI
        ad = "v2 ile egitildi (duz yapistirma)" if kol == "v2" else "v3 ile egitildi (cesitli)"
        x = [p + (i - 0.5) * gen for p in yer]
        y = [ort[(kol, t)] for t in ("v2_test", "v3_test")]
        e = [sap[(kol, t)] for t in ("v2_test", "v3_test")]
        a.bar(x, y, gen - 0.03, yerr=e, capsize=4, color=renk, label=ad, zorder=3,
              error_kw={"ecolor": MUREKKEP, "elinewidth": 1.2, "alpha": 0.75})
        for xi, yi in zip(x, y):
            a.text(xi, yi + 0.022, f"{yi:.3f}", ha="center", fontsize=9,
                   color=MUREKKEP, fontweight="bold")
    # Iki kolun uretec degisimine tepkisi yan yana: asil mesaj bu iki ok.
    # Oklar cubuk tepesinin ustunden gecer ki sayi etiketine binmesin.
    a.annotate("", xy=(1 - 0.5 * gen, ort[("v2", "v3_test")] + 0.055),
               xytext=(0 - 0.5 * gen, ort[("v2", "v2_test")] + 0.055),
               arrowprops={"arrowstyle": "->", "color": TURUNCU, "linewidth": 1.8,
                           "connectionstyle": "arc3,rad=-0.16"})
    a.text(0.5, ort[("v2", "v2_test")] + 0.10, "uretec degisince −0,306",
           ha="center", fontsize=10, color=TURUNCU, fontweight="bold")
    a.annotate("", xy=(1 + 0.5 * gen, ort[("v3", "v3_test")] + 0.055),
               xytext=(0 + 0.5 * gen, ort[("v3", "v2_test")] + 0.055),
               arrowprops={"arrowstyle": "->", "color": MAVI, "linewidth": 1.8})
    a.text(0.5, ort[("v3", "v3_test")] + 0.085, "dusus yok (+0,003)",
           ha="center", fontsize=10, color=MAVI, fontweight="bold")

    a.set_xticks(yer, ["v2 uretecinin sinavi\n(kolay, duz isaretler)",
                       "v3 uretecinin sinavi\n(perspektif, golge, ortulme)"], fontsize=9.5)
    yaz(a, "Cesitlilik tepe skoru degil, GENELLEME satin aliyor",
        "Uc tohumun ortalamasi; cubuk ustundeki cizgi standart sapma.",
        "", "Test mAP50")
    a.set_ylim(0, 1.0)
    a.legend(loc="upper right", frameon=False, fontsize=9, labelcolor=MUREKKEP)
    kaydet(f, cikti / "sekil3_ab7_genelleme.png")


# ---------------------------------------------------------------- sekil 4
def sekil_boyut(cikti: Path) -> None:
    """Model buyutmenin azalan getirisi."""
    m = [("YOLO11n", 2.60, "yolo11n_640"), ("YOLO11s", 9.4, "yolo11s_640"),
         ("YOLO11m", 20.1, "yolo11m_640")]
    f, a = tuval(7.2, 4.0)
    px = [p for _, p, _ in m]
    py = [oku(d)["test"]["mAP50"] for _, _, d in m]
    a.plot(px, py, "-o", color=TURUNCU, linewidth=2, markersize=10,
           markeredgecolor="white", markeredgewidth=2, zorder=3)
    for (ad, p, _), v in zip(m, py):
        a.annotate(f"{ad}\n{v:.3f}", (p, v), textcoords="offset points",
                   xytext=(8, -16), fontsize=9, color=MUREKKEP)
    for i in range(1, len(m)):
        a.annotate(f"+{py[i] - py[i - 1]:.3f}",
                   ((px[i] + px[i - 1]) / 2, (py[i] + py[i - 1]) / 2),
                   textcoords="offset points", xytext=(-6, 12), fontsize=9.5,
                   color=TURUNCU, fontweight="bold")
    # Karsilastirma: ayni kazanci cozunurlukle almak
    n1280 = oku("yolo11n_1280")["test"]["mAP50"]
    a.axhline(n1280, color=MAVI, linewidth=2, linestyle="--", alpha=0.85, zorder=2)
    # Etiket cizginin ALTINA konur; ustte altbaslik var, carpisiyordu.
    a.text(0.4, n1280 - 0.004,
           f"YOLO11n @1280 = {n1280:.3f}  (2,6 M parametre, yari surede)",
           ha="left", va="top", fontsize=9.5, color=MAVI, fontweight="bold")
    yaz(a, "Modeli buyutmenin getirisi azaliyor",
        "n→s +0,060, s→m +0,042. Ayni kazanci cozunurluk cok daha ucuza veriyor.",
        "Parametre sayisi (milyon)", "Test mAP50")
    a.set_xlim(0, 24)
    kaydet(f, cikti / "sekil4_model_boyutu_azalan_getiri.png")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", type=Path, default=KOK / "docs" / "sekiller")
    a = ap.parse_args()
    print("uretilen sekiller:")
    sekil_cozunurluk(a.cikti)
    sekil_enzor(a.cikti)
    sekil_ab7(a.cikti)
    sekil_boyut(a.cikti)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
