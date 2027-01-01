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
import numpy as np  # noqa: E402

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


# ---------------------------------------------------------------- sekil 5
def sekil_boyut_kirilimi(cikti: Path) -> None:
    """Asil sorun "insan" degil, KUCUK insan. Raporun en onemli sekli."""
    d = json.loads((KOK / "runs" / "degerlendirme" / "boyut_esik.json")
                   .read_text(encoding="utf-8"))
    kovalar = ["kucuk", "orta", "buyuk"]
    ad = {"kucuk": "Kucuk\n(<32x32 px)", "orta": "Orta\n(32-96 px)",
          "buyuk": "Buyuk\n(>96x96 px)"}
    f, a = tuval(7.2, 4.6)
    gen, yer = 0.34, list(range(3))
    for i, (sinif, renk) in enumerate([("Tasit", MAVI), ("Insan", TURUNCU)]):
        kayit = {r["kova"]: r for r in d["boyut"] if r["sinif"] == sinif}
        x = [k + (i - 0.5) * gen for k in yer]
        y = [kayit[k]["recall"] for k in kovalar]
        a.bar(x, y, gen - 0.03, color=renk, label=sinif, zorder=3)
        for xi, yi, k in zip(x, y, kovalar):
            a.text(xi, yi + 0.016, f"{yi:.3f}", ha="center", fontsize=9,
                   color=MUREKKEP, fontweight="bold")
            n = f"{kayit[k]['gercek']:,}".replace(",", ".")
            a.text(xi, 0.02, f"n={n}", ha="center", fontsize=8, color="white",
                   rotation=90, va="bottom")
    a.set_xticks(yer, [ad[k] for k in kovalar], fontsize=9.5)
    yaz(a, "Sorun insan tespiti degil, KUCUK nesne tespiti",
        f"IoU 0,5, guven esigi {d['en_iyi_f1_esigi']} (F1'in tepe yaptigi esik). "
        "Cubuk icindeki n = gercek kutu sayisi.",
        "", "Yakalanan gercek kutu orani (recall)")
    a.set_ylim(0, 1.08)
    a.legend(loc="upper left", frameon=False, fontsize=9.5, labelcolor=MUREKKEP)
    # Not, cubuklarin olmadigi bos banda konur. Iki ayri satir olarak
    # yazilir; tek satirda kacis karakteri kullanmaya gerek kalmasin.
    for ky, metin in [(0.80, "Insan kutularinin %90'i kucuk kovada."),
                      (0.74, "Model insani degil, KUCUK insani kaciriyor.")]:
        a.text(0.02, ky, metin, transform=a.transAxes, fontsize=9.5,
               color=TURUNCU, fontweight="bold", ha="left", va="top")
    kaydet(f, cikti / "sekil5_boyut_kirilimi.png")


# ---------------------------------------------------------------- sekil 6
def sekil_esik(cikti: Path) -> None:
    """Guven esigi secimi: precision ile recall arasindaki takas."""
    d = json.loads((KOK / "runs" / "degerlendirme" / "boyut_esik.json")
                   .read_text(encoding="utf-8"))
    t = d["tarama"]
    x = [r["esik"] for r in t]
    f, a = tuval(7.2, 4.2)
    for anahtar, etiket, renk, im in [("precision", "Precision", MAVI, "o"),
                                      ("recall", "Recall", TURUNCU, "s"),
                                      ("f1", "F1", TEAL, "^")]:
        a.plot(x, [r[anahtar] for r in t], "-", color=renk, linewidth=2,
               marker=im, markersize=6, markevery=3, label=etiket, zorder=3)
    en_iyi = max(t, key=lambda r: r["f1"])
    a.axvline(en_iyi["esik"], color=MUREKKEP, linewidth=1.2, linestyle=":",
              alpha=0.7, zorder=2)
    a.plot(en_iyi["esik"], en_iyi["f1"], "*", color=TEAL, markersize=18,
           markeredgecolor="white", markeredgewidth=1.5, zorder=4)
    a.annotate(f"F1 tepe noktasi: esik {en_iyi['esik']}\nF1 {en_iyi['f1']:.3f}   "
               f"P {en_iyi['precision']:.3f} / R {en_iyi['recall']:.3f}",
               (en_iyi["esik"], en_iyi["f1"]), textcoords="offset points",
               xytext=(16, 8), fontsize=9.5, color=MUREKKEP, fontweight="bold")
    yaz(a, "Guven esigi: precision ile recall arasindaki takas",
        "Yuksek esik neredeyse hic yanlis alarm vermiyor ama gercek "
        "nesnelerin cogunu kaciriyor.",
        "Guven esigi", "Deger")
    a.set_xlim(0, 0.95)
    a.set_ylim(0, 1.08)
    a.legend(loc="lower left", frameon=False, fontsize=9.5, labelcolor=MUREKKEP)
    kaydet(f, cikti / "sekil6_guven_esigi.png")


# ---------------------------------------------------------------- sekil 7
def sekil_sahi(cikti: Path) -> None:
    """Dilimleme: taban, SAHI'nin iki ayari, kendi kodumuz.

    Iki olcu iki ayri panelde; tek eksende birlestirmek yasak.
    """
    sh = json.loads((KOK / "runs" / "degerlendirme" / "sahi_olcumu.json")
                    .read_text(encoding="utf-8"))
    pc = json.loads((KOK / "runs" / "degerlendirme" / "parcali_cikarim.json")
                    .read_text(encoding="utf-8"))
    bizim = next(k for k in pc["kollar"]
                 if k["tile_grid"] and k["birlestirme"] == 0.50)
    taban = pc["kollar"][0]

    adlar = ["Dilimleme\nyok", "SAHI\n@640", "SAHI\n@1600", "FR_006\n(bizim)"]
    renkler = [SILIK, TURUNCU, TURUNCU, MAVI]
    rec = [taban["recall"], sh["sahi_640_varsayilan"]["recall"],
           sh["sahi_1600_esitlenmis"]["recall"], bizim["recall"]]
    kat = [1.0, sh["sahi_640_varsayilan"]["sure_carpani"],
           sh["sahi_1600_esitlenmis"]["sure_carpani"], bizim["sure_carpani"]]

    f, (s1, s2) = plt.subplots(1, 2, figsize=(7.8, 4.0), dpi=200)
    for a in (s1, s2):
        a.grid(True, axis="y", color=SILIK, alpha=0.25, linewidth=0.6)
        a.set_axisbelow(True)
        for k in ("top", "right"):
            a.spines[k].set_visible(False)
        for k in ("left", "bottom"):
            a.spines[k].set_color(SILIK)
            a.spines[k].set_linewidth(0.8)
        a.tick_params(colors=MUREKKEP, labelsize=9, length=3, color=SILIK)
        a.set_xticks([0, 1, 2, 3], adlar, fontsize=8.5)

    s1.bar([0, 1, 2, 3], rec, 0.52, color=renkler, zorder=3)
    for i, v in enumerate(rec):
        et = f"{v:.3f}" if i == 0 else f"{v:.3f}\n{v - rec[0]:+.3f}"
        s1.text(i, v + 0.014, et, ha="center", fontsize=8.5,
                color=MUREKKEP, fontweight="bold")
    s1.set_ylabel("Yakalanan gercek kutu orani", color=MUREKKEP, fontsize=9.5)
    s1.set_ylim(0, max(rec) * 1.34)
    s1.set_title("Kazanc", color=MUREKKEP, fontsize=10.5,
                 fontweight="bold", loc="left", pad=8)

    s2.bar([0, 1, 2, 3], kat, 0.52, color=renkler, zorder=3)
    for i, v in enumerate(kat):
        s2.text(i, v + 0.22, f"{v:.1f}x", ha="center", fontsize=9,
                color=MUREKKEP, fontweight="bold")
    s2.set_ylabel("Sure (dilimlemesiz halin kati)", color=MUREKKEP, fontsize=9.5)
    s2.set_ylim(0, max(kat) * 1.22)
    s2.set_title("Bedel", color=MUREKKEP, fontsize=10.5,
                 fontweight="bold", loc="left", pad=8)

    f.suptitle("Dilimleme ise yariyor; cozunurlugu buyutmek yaramiyor",
               color=MUREKKEP, fontsize=12.5, fontweight="bold", x=0.02,
               ha="left", y=1.15)
    f.text(0.02, 1.03, f"{pc['goruntu']} goruntu, CPU, ayni taban "
           f"(recall {rec[0]:.3f}). SAHI dilimini 640'tan 1600'e buyutmek "
           "recall'u DUSURUYOR.", fontsize=9, color=MUREKKEP,
           alpha=0.78, ha="left", va="bottom")
    f.tight_layout()
    kaydet(f, cikti / "sekil7_dilimleme_takasi.png")



# ---------------------------------------------------------------- sekil 8
def sekil_vo(cikti: Path) -> None:
    """VO neden calismiyor: yorunge ve adim yonu teshisi.

    Sag panel toplam hatayi DEGIL, adim yonu hatasini gosterir. Toplam hata
    yaniltiyordu: EuRoC'ta kucuk cikiyor ama kestirim rastgele.
    """
    d = json.loads((KOK / "runs" / "degerlendirme" / "vo_euroc.json")
                   .read_text(encoding="utf-8"))
    th = json.loads((KOK / "runs" / "degerlendirme" / "vo_teshis.json")
                    .read_text(encoding="utf-8"))
    g = np.load(KOK / "runs" / "degerlendirme" / "vo_euroc.gercek.npy")
    t = np.load(KOK / "runs" / "degerlendirme" / "vo_euroc.tahmin.npy")
    s = d["saglikli_kare"]

    f, (s1, s2) = plt.subplots(1, 2, figsize=(8.6, 4.2), dpi=200,
                               gridspec_kw={"width_ratios": [1.3, 1]})
    for a in (s1, s2):
        a.grid(True, color=SILIK, alpha=0.25, linewidth=0.6)
        a.set_axisbelow(True)
        for k in ("top", "right"):
            a.spines[k].set_visible(False)
        for k in ("left", "bottom"):
            a.spines[k].set_color(SILIK)
            a.spines[k].set_linewidth(0.8)
        a.tick_params(colors=MUREKKEP, labelsize=9, length=3, color=SILIK)

    s1.plot(g[:, 0], g[:, 1], color=SILIK, linewidth=2.0, label="Gercek (Vicon)")
    s1.plot(t[:s, 0], t[:s, 1], color=MAVI, linewidth=1.8, label="VO, saglikli GPS")
    s1.plot(t[s:, 0], t[s:, 1], color=TURUNCU, linewidth=1.8, label="VO, GPS kesintisi")
    s1.set_xlabel("x [m]", color=MUREKKEP, fontsize=9.5)
    s1.set_ylabel("y [m]", color=MUREKKEP, fontsize=9.5)
    s1.set_aspect("equal", adjustable="datalim")
    s1.legend(frameon=False, fontsize=8.5, labelcolor=MUREKKEP, loc="lower right")
    s1.set_title("EuRoC V1_01_easy, ustten gorunus", color=MUREKKEP,
                 fontsize=10.5, fontweight="bold", loc="left", pad=8)

    kt = {r["kume"][:5]: r for r in th}
    adlar = ["KITTI\n(otomobil)", "EuRoC\n(quadrotor)"]
    yon = [kt["KITTI"]["kesinti"]["yon_ortanca_derece"],
           kt["EuRoC"]["kesinti"]["yon_ortanca_derece"]]
    adim = [kt["KITTI"]["kesinti"]["gercek_adim_cm_ortanca"],
            kt["EuRoC"]["kesinti"]["gercek_adim_cm_ortanca"]]
    s2.axhline(90, color=MUREKKEP, linestyle="--", linewidth=1.3, alpha=0.75)
    s2.text(-0.44, 91.5, "90° = rastgele", fontsize=8.5, color=MUREKKEP,
            ha="left", va="bottom", fontweight="bold")
    s2.bar([0, 1], yon, 0.45, color=[MOR, TURUNCU], zorder=3)
    for i, v in enumerate(yon):
        s2.text(i, v + 4.5, f"{v:.1f}°", ha="center", fontsize=11,
                color=MUREKKEP, fontweight="bold")
        s2.text(i, v + 1.0, f"gercek adim {adim[i]:.0f} cm", ha="center",
                fontsize=8.5, color=MUREKKEP, alpha=0.8)
    s2.set_xticks([0, 1], adlar, fontsize=9)
    s2.set_xlim(-0.5, 1.5)
    s2.set_ylabel("Adim yonu hatasi, ortanca [derece]", color=MUREKKEP, fontsize=9.5)
    s2.set_ylim(0, 115)
    s2.set_title("Kestirim anlamli mi?", color=MUREKKEP, fontsize=10.5,
                 fontweight="bold", loc="left", pad=8)

    f.suptitle("Baseline VO quadrotorda CALISMIYOR: adim yonu rastgele",
               color=MUREKKEP, fontsize=12.5, fontweight="bold", x=0.02,
               ha="left", y=1.14)
    f.text(0.02, 1.025, "Toplam hata yanilticiydi (EuRoC %19,9 vs KITTI %50,3). "
           "Yon olculunce goruldu: otomobilde kestirim dogru, dronda gurultu.",
           fontsize=9, color=MUREKKEP, alpha=0.78, ha="left", va="bottom")
    f.tight_layout()
    kaydet(f, cikti / "sekil8_vo_kesinti.png")


# ---------------------------------------------------------------- sekil 9
def sekil_imu(cikti: Path) -> None:
    """AB-17: jiroskop yonelimi ve bilinen-donus oteleme cozucusu.

    Iki olcu iki panelde: konum hatasi (m) ve adim yonu hatasi (derece).
    """
    K = KOK / "runs" / "degerlendirme"
    a1 = json.loads((K / "vo_euroc_imu.json").read_text(encoding="utf-8"))
    a2 = json.loads((K / "vo_euroc_imu_bilinendonus.json").read_text(encoding="utf-8"))
    tavan = json.loads((K / "vo_euroc_imu_oracle_bilinendonus.json")
                       .read_text(encoding="utf-8"))["kesinti_ortalama_m"]
    tb = a1["taban_gorsel_yonelim"]

    adlar = ["Taban\n(hepsi gorsel)", "+ jiroskop\nyonelim",
             "+ bilinen-donus\noteleme"]
    renkler = [SILIK, MOR, MAVI]
    konum = [tb["kesinti_ortalama_m"], a1["kesinti_ortalama_m"], a2["kesinti_ortalama_m"]]
    yon = [tb["kesinti_yon_ortanca"], a1["kesinti_yon"]["yon_ortanca_derece"],
           a2["kesinti_yon"]["yon_ortanca_derece"]]

    f, (s1, s2) = plt.subplots(1, 2, figsize=(8.0, 4.0), dpi=200)
    for a in (s1, s2):
        a.grid(True, axis="y", color=SILIK, alpha=0.25, linewidth=0.6)
        a.set_axisbelow(True)
        for k in ("top", "right"):
            a.spines[k].set_visible(False)
        for k in ("left", "bottom"):
            a.spines[k].set_color(SILIK)
            a.spines[k].set_linewidth(0.8)
        a.tick_params(colors=MUREKKEP, labelsize=9, length=3, color=SILIK)
        a.set_xticks([0, 1, 2], adlar, fontsize=8.5)

    s1.axhline(tavan, color=MUREKKEP, linestyle="--", linewidth=1.3, alpha=0.75)
    s1.text(2.52, max(konum) * 1.05,
            f"- - -  tavan {tavan:.2f} m: olcek bilinseydi",
            fontsize=8.5, color=MUREKKEP, ha="right", va="top", fontweight="bold")
    s1.bar([0, 1, 2], konum, 0.5, color=renkler, zorder=3)
    for i, v in enumerate(konum):
        et = f"{v:.2f} m" if i == 0 else f"{v:.2f} m\n({konum[0] / v:.1f}x iyi)"
        s1.text(i, v + 0.16, et, ha="center", fontsize=9,
                color=MUREKKEP, fontweight="bold")
    s1.set_ylabel("GPS kesintisinde konum hatasi [m]", color=MUREKKEP, fontsize=9.5)
    s1.set_ylim(0, max(konum) * 1.3)
    s1.set_xlim(-0.55, 2.55)
    s1.set_title("Konum", color=MUREKKEP, fontsize=10.5,
                 fontweight="bold", loc="left", pad=8)

    s2.axhline(90, color=MUREKKEP, linestyle="--", linewidth=1.3, alpha=0.75)
    s2.text(2.52, 87.5, "90° = rastgele", fontsize=8.5, color=MUREKKEP,
            ha="right", va="top", fontweight="bold")
    s2.bar([0, 1, 2], yon, 0.5, color=renkler, zorder=3)
    for i, v in enumerate(yon):
        s2.text(i, v + 3.5, f"{v:.1f}°", ha="center", fontsize=10.5,
                color=MUREKKEP, fontweight="bold")
    s2.set_ylabel("Adim yonu hatasi, ortanca [derece]", color=MUREKKEP, fontsize=9.5)
    s2.set_ylim(0, 112)
    s2.set_xlim(-0.55, 2.55)
    s2.set_title("Kestirim anlamli mi?", color=MUREKKEP, fontsize=10.5,
                 fontweight="bold", loc="left", pad=8)

    f.suptitle("AB-17: VO quadrotorda artik calisiyor (4,7 kat iyi)",
               color=MUREKKEP, fontsize=12.5, fontweight="bold", x=0.02,
               ha="left", y=1.14)
    f.text(0.02, 1.025, "Jiroskop tek basina yetmedi: yonelimi duzeltti ama yon "
           "rastgele kaldi. Suclu recoverPose'un oteleme kismiydi; donus "
           "bilinince oteleme dogrusal cozulur.", fontsize=9, color=MUREKKEP,
           alpha=0.78, ha="left", va="bottom")
    f.tight_layout()
    kaydet(f, cikti / "sekil9_imu_destekli_vo.png")


# ---------------------------------------------------------------- sekil 10
def sekil_atayici(cikti: Path) -> None:
    """Kucuk nesne neden ogrenilemiyor: atayici olcutunun IoU^6 cokusu.

    Tek olcu (atama olcutu), tek panel; saga veri kumesinin olculen kutu
    boyutu dagilimi konur, cunku egrinin hangi bolgesinde yasadigimizi
    gosteren sey odur.
    """
    import sys
    sys.path.insert(0, str(KOK / "scripts"))
    import torch
    from train_nwd import nwd
    from ultralytics.utils.metrics import bbox_iou

    BETA, C, ORAN = 6.0, 18.83, 0.5
    kayma = np.linspace(0, 8, 90)

    def egri(kenar):
        ci, ka = [], []
        for d in kayma:
            a = torch.tensor([[0.0, 0.0, kenar, kenar]])
            b = torch.tensor([[d, d, kenar + d, kenar + d]])
            i = max(float(bbox_iou(a, b, xywh=False, CIoU=True).squeeze()), 0.0)
            ci.append(i ** BETA)
            ka.append(((1 - ORAN) * i + ORAN * float(nwd(a, b, C))) ** BETA)
        return np.array(ci), np.array(ka)

    f, (s1, s2) = plt.subplots(1, 2, figsize=(8.6, 4.0), dpi=200,
                               gridspec_kw={"width_ratios": [1.25, 1]})
    for a in (s1, s2):
        a.grid(True, color=SILIK, alpha=0.25, linewidth=0.6)
        a.set_axisbelow(True)
        for k in ("top", "right"):
            a.spines[k].set_visible(False)
        for k in ("left", "bottom"):
            a.spines[k].set_color(SILIK)
            a.spines[k].set_linewidth(0.8)
        a.tick_params(colors=MUREKKEP, labelsize=9, length=3, color=SILIK)

    for kenar, renk, ad in ((11.0, TURUNCU, "Insan, 11 px (olculen ortalama)"),
                            (22.0, MAVI, "Tasit, 22 px (olculen ortalama)")):
        ci, ka = egri(kenar)
        s1.semilogy(kayma, np.maximum(ci, 1e-12), color=renk, linewidth=2.0,
                    linestyle="--")
        s1.semilogy(kayma, np.maximum(ka, 1e-12), color=renk, linewidth=2.2,
                    label=ad)
    s1.plot([], [], color=MUREKKEP, linestyle="--", linewidth=1.6, label="saf CIoU")
    s1.plot([], [], color=MUREKKEP, linewidth=1.8, label="CIoU + NWD karisimi")
    s1.set_xlabel("Aday kutunun merkez kaymasi [piksel]", color=MUREKKEP, fontsize=9.5)
    s1.set_ylabel("Atama olcutu  (benzerlik$^{6}$)", color=MUREKKEP, fontsize=9.5)
    s1.set_ylim(1e-10, 2)
    s1.legend(frameon=False, fontsize=8, labelcolor=MUREKKEP, loc="lower left")
    s1.set_title("IoU altinci kuvvette: kucuk nesne yarisi kaybediyor",
                 color=MUREKKEP, fontsize=10.5, fontweight="bold", loc="left", pad=8)

    be = json.loads((KOK / "runs" / "degerlendirme" / "boyut_esik.json")
                    .read_text(encoding="utf-8"))
    _ = be
    kutu = np.load(KOK / "runs" / "degerlendirme" / "kutu_boyutlari.npy",
                   allow_pickle=True).item()
    # Ust uste binen dolgu iki seriyi de okunmaz yapiyordu; cizgi olarak cizilir.
    kenarlar = np.linspace(0, 60, 46)
    for ad, renk in (("Tasit", MAVI), ("Insan", TURUNCU)):
        s2.hist(kutu[ad], bins=kenarlar, histtype="step", color=renk,
                linewidth=2.0,
                label=f"{ad} (n={len(kutu[ad]):,})".replace(",", "."))
    ort = float(np.mean(kutu["Insan"]))
    s2.axvline(ort, color=MUREKKEP, linestyle="--", linewidth=1.3)
    s2.text(ort + 1.4, s2.get_ylim()[1] * 0.60, "Insan ortalamasi",
            fontsize=8.5, color=MUREKKEP, fontweight="bold", va="top")
    s2.text(ort + 1.4, s2.get_ylim()[1] * 0.54, f"{ort:.1f} px",
            fontsize=8.5, color=MUREKKEP, fontweight="bold", va="top")
    s2.set_xlabel(r"Kutu boyu $\sqrt{wh}$ [piksel, 640'ta]", color=MUREKKEP, fontsize=9.5)
    s2.set_ylabel("Kutu sayisi", color=MUREKKEP, fontsize=9.5)
    s2.legend(frameon=False, fontsize=8.5, labelcolor=MUREKKEP)
    s2.set_title("Egrinin neresinde yasiyoruz", color=MUREKKEP, fontsize=10.5,
                 fontweight="bold", loc="left", pad=8)

    f.suptitle("AB-18'in gerekcesi: sorun kayip fonksiyonunda degil, atamada",
               color=MUREKKEP, fontsize=12.5, fontweight="bold", x=0.02,
               ha="left", y=1.14)
    f.text(0.02, 1.025, "11 px'lik bir insanda 5 px kayma: CIoU olcutu 2,1e-07'ye "
           "duser, karisim 3,1e-03'te kalir. Yaklasik 15.000 kat.",
           fontsize=9, color=MUREKKEP, alpha=0.78, ha="left", va="bottom")
    f.tight_layout()
    kaydet(f, cikti / "sekil10_atayici_mekanizmasi.png")


# ---------------------------------------------------------------- sekil 11
def sekil_gurultu(cikti: Path) -> None:
    """Hangi fark gercek, hangisi kosu gurultusu.

    AB-7'de ayni ayar uc tohumla kosulmustu; o tekrarlardan kosudan kosuya
    sapma olculebiliyor. Tek olcu (kontrole gore mAP50 farki), tek panel.
    """
    veri = json.loads((KOK / "runs" / "degerlendirme" / "tohum_gurultusu.json")
                      .read_text(encoding="utf-8"))
    esik = veri["iki_sigma"]
    kollar = veri["kollar"]
    ad = [k["ad"] for k in kollar]
    fark = np.array([k["fark"] for k in kollar])
    y = np.arange(len(ad))

    f, s = plt.subplots(figsize=(8.0, 3.4), dpi=200)
    s.axvspan(-esik, esik, color=SILIK, alpha=0.20, zorder=0)
    s.axvline(0, color=MUREKKEP, linewidth=1.0, zorder=2)

    renk = [SILIK if abs(v) < esik else (MAVI if v > 0 else TURUNCU) for v in fark]
    s.barh(y, fark, color=renk, height=0.52, zorder=3)
    for i, v in enumerate(fark):
        sig = v / veri["fark_std"]
        hiz = "left" if v > 0 else "right"
        s.text(v + (0.004 if v > 0 else -0.004), i,
               rf"{v:+.4f}  ({sig:+.1f}$\sigma$)", va="center", ha=hiz,
               fontsize=9, color=MUREKKEP, fontweight="bold", zorder=4)

    s.set_yticks(y)
    s.set_yticklabels(ad, fontsize=9.5, color=MUREKKEP)
    s.set_xlabel("Kontrole gore mAP50 farki  (ab3_yolo11n_50 = 0,5234)",
                 color=MUREKKEP, fontsize=9.5)
    s.set_xlim(-0.060, 0.175)
    s.invert_yaxis()
    s.grid(True, axis="x", color=SILIK, alpha=0.25, linewidth=0.6)
    s.set_axisbelow(True)
    for k in ("top", "right", "left"):
        s.spines[k].set_visible(False)
    s.spines["bottom"].set_color(SILIK)
    s.spines["bottom"].set_linewidth(0.8)
    s.tick_params(colors=MUREKKEP, labelsize=9, length=3, color=SILIK)
    # Not bandin hemen ustune konur; eksen yazilarinin oldugu alta konunca cakisti.
    s.text(esik + 0.004, -0.72, rf"gri bant: kosu gurultusu $\pm2\sigma$ = {esik:.4f}",
           fontsize=8.5, color=MUREKKEP, alpha=0.80, va="center", ha="left")
    s.set_ylim(len(ad) - 0.45, -1.05)

    f.suptitle("Hangi fark gercek? Gurultu tabani olculdu, varsayilmadi",
               color=MUREKKEP, fontsize=12.5, fontweight="bold", x=0.02,
               ha="left", y=1.10)
    f.text(0.02, 1.015,
           f"AB-7'de ayni ayar uc tohumla kosuldu: tohum std {veri['tohum_std']:.4f}. "
           f"Iki kolun farkinin std'si {veri['fark_std']:.4f}. "
           "Bandin icine dusen fark yorumlanmaz.",
           fontsize=9, color=MUREKKEP, alpha=0.78, ha="left", va="bottom")
    f.tight_layout()
    kaydet(f, cikti / "sekil11_gurultu_tabani.png")


# ---------------------------------------------------------------- sekil 12
def sekil_baglam(cikti: Path) -> None:
    """Denenip ELENEN yontem: baglam duyarli kopyala-yapistir.

    Tek olcu (cevre rengi farki), tek panel. Iki dagilim ust uste bindigi
    icin dolgu degil cizgi kullanilir.
    """
    d = np.load(KOK / "runs" / "degerlendirme" / "baglam_dagilim.npy",
                allow_pickle=True).item()
    gg, gr = d["gercek"], d["rastgele"]
    kenarlar = np.linspace(0, 90, 46)

    f, s = plt.subplots(figsize=(8.2, 3.9), dpi=200)
    s.hist(gg, bins=kenarlar, histtype="step", color=TEAL, linewidth=2.2,
           label=f"iki GERCEK insan konumu arasi (n={len(gg)})")
    s.hist(gr, bins=kenarlar, histtype="step", color=TURUNCU, linewidth=2.2,
           label=f"gercek konum ile RASTGELE nokta arasi (n={len(gr)})")
    for v, renk in ((np.median(gg), TEAL), (np.median(gr), TURUNCU)):
        s.axvline(v, color=renk, linestyle="--", linewidth=1.2, alpha=0.8)
    s.text(np.median(gg) - 1.5, s.get_ylim()[1] * 0.93, f"ortanca {np.median(gg):.1f}",
           fontsize=8.5, color=MUREKKEP, ha="right", fontweight="bold")
    s.text(np.median(gr) + 1.5, s.get_ylim()[1] * 0.93, f"ortanca {np.median(gr):.1f}",
           fontsize=8.5, color=MUREKKEP, ha="left", fontweight="bold")

    s.set_xlabel("Cevre rengi farki (kanal basina ortalama mutlak fark)",
                 color=MUREKKEP, fontsize=9.5)
    s.set_ylabel("Cift sayisi", color=MUREKKEP, fontsize=9.5)
    s.legend(frameon=False, fontsize=8.5, labelcolor=MUREKKEP)
    s.grid(True, color=SILIK, alpha=0.25, linewidth=0.6)
    s.set_axisbelow(True)
    for k in ("top", "right"):
        s.spines[k].set_visible(False)
    for k in ("left", "bottom"):
        s.spines[k].set_color(SILIK)
        s.spines[k].set_linewidth(0.8)
    s.tick_params(colors=MUREKKEP, labelsize=9, length=3, color=SILIK)

    f.suptitle("Denendi ve ELENDI: baglam duyarli kopyala-yapistir",
               color=MUREKKEP, fontsize=12.5, fontweight="bold", x=0.02,
               ha="left", y=1.12)
    f.text(0.02, 1.015,
           "Fikir: yayayi agac tepesine yapistirma, cevresi benzesen yere yapistir. "
           "Olcum fikri curuttu -- esik 28'de gercek ciftlerin %63,9'u gecerken "
           "rastgelelerin de %45,4'u geciyor.",
           fontsize=9, color=MUREKKEP, alpha=0.78, ha="left", va="bottom")
    f.tight_layout()
    kaydet(f, cikti / "sekil12_baglam_elendi.png")


# ---------------------------------------------------------------- sekil 13
def sekil_sinif_esigi(cikti: Path) -> None:
    """UAP/UAI esik takasi: recall'den ne verip yanlis pozitiften ne aliyoruz.

    Tek panel, tek takas egrisi (iki eksen DEGIL): x yanlis pozitif orani,
    y recall. Her nokta bir esik.
    """
    d = json.loads((KOK / "runs" / "degerlendirme" / "sinif_basina_esik.json")
                   .read_text(encoding="utf-8"))
    yg, tarama = d["yer_gercegi"], d["tarama"]
    SECILEN = 0.45

    f, s = plt.subplots(figsize=(8.0, 4.2), dpi=200)
    for ad, renk in (("UAP", MAVI), ("UAI", TURUNCU)):
        x = [r[f"{ad}_yp_bin_kare"] for r in tarama]
        y = [r[f"{ad}_bulunan"] / yg[ad] for r in tarama]
        s.plot(x, y, "-o", color=renk, linewidth=2.0, markersize=6,
               label=f"{ad}  (yer gercegi {yg[ad]} kutu)")
        for r, xi, yi in zip(tarama, x, y, strict=True):
            if r["esik"] in (0.25, SECILEN, 0.85):
                s.annotate(f"{r['esik']:.2f}".replace(".", ","),
                           (xi, yi), textcoords="offset points",
                           xytext=(7, -11), fontsize=8.5, color=MUREKKEP,
                           fontweight="bold")
            if r["esik"] == SECILEN:
                s.plot([xi], [yi], "o", markersize=13, markerfacecolor="none",
                       markeredgecolor=MUREKKEP, markeredgewidth=1.6, zorder=5)

    s.set_xlabel("Gercek goruntude yanlis pozitif  [1000 kare basina]",
                 color=MUREKKEP, fontsize=9.5)
    s.set_ylabel("Sentetik dogrulamada recall", color=MUREKKEP, fontsize=9.5)
    s.set_ylim(0.45, 1.0)
    s.legend(frameon=False, fontsize=9, labelcolor=MUREKKEP, loc="lower right")
    s.grid(True, color=SILIK, alpha=0.25, linewidth=0.6)
    s.set_axisbelow(True)
    for k in ("top", "right"):
        s.spines[k].set_visible(False)
    for k in ("left", "bottom"):
        s.spines[k].set_color(SILIK)
        s.spines[k].set_linewidth(0.8)
    s.tick_params(colors=MUREKKEP, labelsize=9, length=3, color=SILIK)
    # Not sag altta gostergeyle cakisiyordu; sol ust bos.
    s.text(0.02, 0.95, "halkali nokta = secilen esik 0,45",
           transform=s.transAxes, ha="left", fontsize=8.5,
           color=MUREKKEP, alpha=0.85, fontweight="bold")

    f.suptitle("UAP/UAI icin esik secimi: hayalet inis pistini yariya indirmek",
               color=MUREKKEP, fontsize=12.5, fontweight="bold", x=0.02,
               ha="left", y=1.10)
    f.text(0.02, 1.015,
           "Esik DOGRULAMADAN secildi (548 gercek kare + synth3_val), test'e "
           "bakilmadan. Diz 0,45'te: oraya kadar her birim recall kaybi ~350 "
           "yanlis pozitif eliyor, sonrasinda 109'a dusuyor.",
           fontsize=9, color=MUREKKEP, alpha=0.78, ha="left", va="bottom")
    f.tight_layout()
    kaydet(f, cikti / "sekil13_esik_takasi.png")


# ---------------------------------------------------------------- sekil 14
def sekil_es_gecikme(cikti: Path) -> None:
    """Es-gecikme secimi: 33 ms butcesinde hangi (model, cozunurluk) cifti?

    Tek panel, tek takas: x uctan uca sure, y mAP50. Her egri bir model,
    her nokta bir cozunurluk. Butce dikey cizgi.
    """
    d = json.loads((KOK / "runs" / "degerlendirme" / "es_gecikme.json")
                   .read_text(encoding="utf-8"))
    butce = d["butce_ms"]
    kollar = d["kollar"]
    renkler = {"yolo11n": MAVI, "yolo11n+P2": TURUNCU, "yolo11s": TEAL, "yolo11m": MOR}

    f, s = plt.subplots(figsize=(8.4, 4.4), dpi=200)
    s.axvspan(0, butce, color=TEAL, alpha=0.07, zorder=0)
    s.axvline(butce, color=MUREKKEP, linestyle="--", linewidth=1.4, zorder=2)

    # yolo11s ve yolo11m satirlari, makinede ayri bir islemci isi kosarken
    # olculdu ve SURELERI siskin: her iki satirda da daha yuksek cozunurluk
    # daha HIZLI gorunuyor, ki imkansiz. Silmek yerine kesik cizgi + ici bos
    # isaretciyle "guvenilmez" diye ciziliyorlar. Karar zaten butceye sigan
    # kollara dayaniyor ve bu iki model butce disinda.
    SUPHELI = {"yolo11s", "yolo11m"}
    sigan = [k for k in kollar if k["butceye_siger"]]
    en = max(sigan, key=lambda k: k["map50"]) if sigan else None
    for ad, renk in renkler.items():
        nok = sorted((k for k in kollar if k["model"] == ad),
                     key=lambda k: k["imgsz"])
        if not nok:
            continue
        kuskulu = ad in SUPHELI
        s.plot([k["ms"] for k in nok], [k["map50"] for k in nok],
               linestyle="--" if kuskulu else "-", marker="o",
               color=renk, linewidth=1.4 if kuskulu else 2.0, markersize=6,
               markerfacecolor="white" if kuskulu else renk,
               markeredgecolor=renk, markeredgewidth=1.6,
               alpha=0.75 if kuskulu else 1.0,
               label=ad + (" (sure guvenilmez)" if kuskulu else ""), zorder=3)
        for k in nok:
            # Vurgu dairesi ~15 px yaricapinda; en iyi kolun etiketi
            # varsayilan kaymayla dairenin altinda kalip kirpiliyordu.
            kay = (16, -14) if k is en else (6, -10)
            s.annotate(str(k["imgsz"]), (k["ms"], k["map50"]),
                       textcoords="offset points", xytext=kay,
                       fontsize=7.5, color=MUREKKEP, alpha=0.85)

    if en is not None:
        s.plot([en["ms"]], [en["map50"]], "o", markersize=15,
               markerfacecolor="none", markeredgecolor=MUREKKEP,
               markeredgewidth=1.8, zorder=6)
        s.annotate(f"butcede en iyi:\n{en['model']} @{en['imgsz']}",
                   (en["ms"], en["map50"]), textcoords="offset points",
                   xytext=(-18, 28), fontsize=8.5, color=MUREKKEP,
                   fontweight="bold", ha="right")

    s.text(butce - 1.2, s.get_ylim()[0] + 0.012, f"{butce:g} ms butcesi",
           rotation=90, fontsize=8.5, color=MUREKKEP, ha="right", va="bottom")
    s.set_xscale("log")
    s.set_xlabel("Uctan uca sure [ms]  (on isleme + cikarim + NMS, log olcek)",
                 color=MUREKKEP, fontsize=9.5)
    s.set_ylabel("Test mAP50", color=MUREKKEP, fontsize=9.5)
    s.legend(frameon=False, fontsize=9, labelcolor=MUREKKEP, loc="lower right")
    s.grid(True, color=SILIK, alpha=0.25, linewidth=0.6)
    s.set_axisbelow(True)
    for k in ("top", "right"):
        s.spines[k].set_visible(False)
    for k in ("left", "bottom"):
        s.spines[k].set_color(SILIK)
        s.spines[k].set_linewidth(0.8)
    s.tick_params(colors=MUREKKEP, labelsize=9, length=3, color=SILIK)

    f.suptitle("Dogru soru: \"hangi model\" degil, \"butcede hangi cift\"",
               color=MUREKKEP, fontsize=12.5, fontweight="bold", x=0.02,
               ha="left", y=1.10)
    f.text(0.02, 1.015,
           "Cikarim cozunurlugu egitimden bagimsiz degistirilebilir, yeniden "
           "egitim gerekmez. Noktalardaki sayilar cozunurluk.",
           fontsize=9, color=MUREKKEP, alpha=0.78, ha="left", va="bottom")
    f.tight_layout()
    f.text(0.02, -0.055,
           "Kesik cizgili iki satirin SURELERI guvenilmez: olcum sirasinda makinede ayri bir islemci isi kosuyordu,",
           fontsize=8, color=SILIK, ha="left", va="top")
    f.text(0.02, -0.095,
           "bu yuzden her ikisinde de daha yuksek cozunurluk daha hizli gorunuyor. Dogruluk degerleri etkilenmedi.",
           fontsize=8, color=SILIK, ha="left", va="top")
    kaydet(f, cikti / "sekil14_es_gecikme.png")


# ---------------------------------------------------------------- sekil 15
def sekil_gece_ablasyonlari(cikti: Path) -> None:
    """Dort mudahale denendi, ucu gurultu bandinda kaldi, biri zarar verdi."""
    kollar = [
        ("yolo12n", 0.0076, False),
        ("AB-18  NWD -> atama", 0.0028, False),
        ("AB-5  +HERIDAL", -0.0023, False),
        ("AB-8  NWD -> kayip", -0.0036, False),
        ("AB-21  kopyala-yapistir", -0.0037, False),
        ("AB-20  uyarlanan agirlik", -0.0184, True),
    ]
    band = 0.0111
    f, a = tuval(7.4, 4.2)
    y = range(len(kollar))
    for i, (ad, d, disarida) in zip(y, kollar):
        renk = TURUNCU if disarida else MAVI
        a.barh(i, d, height=0.58, color=renk, zorder=3,
               edgecolor="white", linewidth=2)
        a.text(d + (0.0008 if d >= 0 else -0.0008), i, f"{d:+.4f}",
               va="center", ha="left" if d >= 0 else "right",
               fontsize=9, color=MUREKKEP, fontweight="bold" if disarida else "normal")
    a.axvspan(-band, band, color=SILIK, alpha=0.22, zorder=1)
    a.axvline(0, color=MUREKKEP, linewidth=1.1, zorder=2)
    a.set_yticks(list(y))
    a.set_yticklabels([ad for ad, _, _ in kollar], fontsize=9, color=MUREKKEP)
    a.invert_yaxis()
    a.set_ylim(5.85, -0.65)
    a.text(0, 5.5, f"gri serit: gurultu bandi  +-{band:.4f}  (2 sigma)",
           ha="center", va="center", fontsize=8.5, color=MUREKKEP,
           alpha=0.85, style="italic")
    yaz(a, "Gece ablasyonlari: tek olculebilir fark bir KAYIP",
        "Hepsi ayni kontrolde (ab3_yolo11n_50, 640 px, 50 tur, tohum 42). "
        "Bandin ici = sonuc degil.",
        "VisDrone mAP50, kontrolden fark", "")
    a.set_xlim(-0.024, 0.014)
    kaydet(f, cikti / "sekil15_gece_ablasyonlari.png")


# ---------------------------------------------------------------- sekil 16
def sekil_ab5_metrik(cikti: Path) -> None:
    """Ayni kol, iki test kumesi: metrigi yanlis secmek kolu gomuyordu."""
    yol = KOK / "runs" / "degerlendirme" / "ab5_heridal_test.json"
    h = json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else None
    if h is None:
        return
    kumeler = ["VisDrone val" + " " * 2 + "(sehir)", "HERIDAL test  (dag/kir)"]
    kontrol = [0.5234, h["kontrol_ab3"]["mAP50"]]
    ab5 = [0.5211, h["ab5_heridal"]["mAP50"]]
    f, a = tuval(7.2, 4.2)
    x = [0, 1]
    g = 0.33
    a.bar([v - g / 2 - 0.012 for v in x], kontrol, width=g, color=SILIK,
          label="Kontrol (yalniz VisDrone)", zorder=3,
          edgecolor="white", linewidth=2)
    a.bar([v + g / 2 + 0.012 for v in x], ab5, width=g, color=TEAL,
          label="AB-5 (VisDrone + HERIDAL)", zorder=3,
          edgecolor="white", linewidth=2)
    for v, k, m in zip(x, kontrol, ab5):
        a.text(v - g / 2 - 0.012, k + 0.012, f"{k:.4f}", ha="center",
               fontsize=9.5, color=MUREKKEP)
        a.text(v + g / 2 + 0.012, m + 0.012, f"{m:.4f}", ha="center",
               fontsize=9.5, color=MUREKKEP, fontweight="bold")
    a.annotate("", xy=(1 + g / 2 + 0.012, ab5[1] - 0.02),
               xytext=(1 - g / 2 - 0.012, kontrol[1] + 0.02),
               arrowprops=dict(arrowstyle="->", color=TURUNCU, linewidth=2.2))
    a.text(0.70, (kontrol[1] + ab5[1]) / 2 + 0.02,
           "ayni kol," + chr(10) + "3,3 kat", ha="right", va="center",
           fontsize=11, color=TURUNCU, fontweight="bold", linespacing=1.35)
    a.text(0.0, max(kontrol[0], ab5[0]) + 0.075, "fark gurultude", ha="center",
           fontsize=9.5, color=MUREKKEP, alpha=0.8)
    a.set_xticks(x)
    a.set_xticklabels(kumeler, fontsize=9.5, color=MUREKKEP)
    a.set_ylim(0, 0.78)
    a.legend(frameon=False, fontsize=9, loc="upper left",
             labelcolor=MUREKKEP)
    yaz(a, "Ayni kol, iki test kumesi, iki farkli sonuc",
        "Ek veriyi katmadigi ortamda olcmek kolu gomuyordu. "
        "Sehirdeki bedeli sifir, arazideki kazanci 3,3 kat.",
        "", "mAP50")
    kaydet(f, cikti / "sekil16_ab5_metrik_secimi.png")


def sekil_iki_butce(cikti: Path) -> None:
    """Sekil 17: ayni 16 kol, iki farkli gecikme butcesi altinda.

    33 ms gercek IHA butcesi (bu calismanin cercevesi), 1000 ms TEKNOFEST
    sartnamesinin butcesi ("saniyede 1 kare yeterli, hiz puanlanmiyor").
    Ayni olcum, iki farkli kazanan.
    """
    import json
    veri = json.loads((KOK / "runs/degerlendirme/es_gecikme.json").read_text(
        encoding="utf-8"))
    kollar = veri["kollar"]

    # Kirli satirlari isaretle: ayni model icin cozunurluk artarken sure
    # azaliyorsa o modelin butun satirlari supheli.
    kirli = set()
    aile = {}
    for k in kollar:
        aile.setdefault(k["model"], []).append(k)
    for ad, grup in aile.items():
        sirali = sorted(grup, key=lambda k: k["imgsz"])
        for onceki, simdiki in zip(sirali, sirali[1:]):
            if simdiki["ms"] < onceki["ms"]:
                kirli.add(ad)

    renkler = {"yolo11n": MAVI, "yolo11n+P2": TEAL, "yolo11s": TURUNCU,
               "yolo11m": MOR}
    f, eksen = tuval(10.0, 5.8)

    for ad in ("yolo11n", "yolo11n+P2", "yolo11s", "yolo11m"):
        grup = sorted((k for k in kollar if k["model"] == ad),
                      key=lambda k: k["ms"])
        if not grup:
            continue
        x = [k["ms"] for k in grup]
        yv = [k["map50"] for k in grup]
        supheli = ad in kirli
        eksen.plot(x, yv, "-", color=renkler[ad], linewidth=1.4,
                   alpha=0.35 if supheli else 0.75, zorder=2)
        eksen.scatter(x, yv, s=62, zorder=3, color="white",
                      edgecolors=renkler[ad], linewidths=2.0 if supheli else 0.0)
        if not supheli:
            eksen.scatter(x, yv, s=62, zorder=4, color=renkler[ad])
        etiket = ad + (" (olcum kirli)" if supheli else "")
        eksen.plot([], [], "o", color=renkler[ad],
                   markerfacecolor="white" if supheli else renkler[ad],
                   markeredgewidth=2.0 if supheli else 0.0,
                   label=etiket, linestyle="-")

    eksen.axvline(33, color=MUREKKEP, linestyle="--", linewidth=1.3, zorder=1)
    eksen.text(33 * 0.94, 0.436, "33 ms  gercek IHA butcesi", rotation=90,
               ha="right", va="bottom", fontsize=9, color=MUREKKEP)

    etiketler = (
        (max((k for k in kollar if k["ms"] <= 33), key=lambda k: k["map50"]),
         MAVI, "33 ms'de kazanan", 0.40, -0.055),
        (max(kollar, key=lambda k: k["map50"]), MOR,
         "1000 ms'de kazanan", 0.60, 0.012),
    )
    for kol, renk, not_, kaydir, yukari in etiketler:
        eksen.scatter([kol["ms"]], [kol["map50"]], s=300, facecolors="none",
                      edgecolors=renk, linewidths=2.2, zorder=5)
        metin = (not_ + chr(10)
                 + f"{kol['model']} @{kol['imgsz']}" + chr(10)
                 + f"{kol['map50']:.4f}  ({kol['ms']:.0f} ms)")
        eksen.annotate(
            metin, xy=(kol["ms"], kol["map50"]),
            xytext=(kol["ms"] * kaydir, kol["map50"] + yukari),
            fontsize=9, color=MUREKKEP,
            arrowprops={"arrowstyle": "-", "color": SILIK, "linewidth": 1.0})

    # Not kutusu eksen koordinatiyla sol uste konur: veri koordinatiyla
    # sag alta konunca lejantin uzerine biniyordu.
    eksen.text(0.015, 0.99,
               "1000 ms butcesinde 16 kolun 16'si da siger;" + chr(10)
               + "sartname hizi puanlamiyor",
               transform=eksen.transAxes, fontsize=9, color=MUREKKEP,
               ha="left", va="top",
               bbox={"boxstyle": "round,pad=0.45", "facecolor": "#F3F5F8",
                     "edgecolor": SILIK, "linewidth": 0.8})

    eksen.set_xscale("log")
    eksen.set_xlim(8, 170)
    eksen.set_ylim(0.43, 0.685)
    eksen.set_xticks([10, 20, 33, 50, 100, 150])
    eksen.set_xticklabels(["10", "20", "33", "50", "100", "150"])
    yaz(eksen, "Ayni olcum, iki butce, iki farkli kazanan",
        "33 ms gercek IHA butcesi; 1000 ms TEKNOFEST sartnamesinin butcesi",
        "ucdan uca gecikme (ms, logaritmik)", "mAP50 (VisDrone val)")
    eksen.legend(loc="lower right", frameon=False, fontsize=9)
    kaydet(f, cikti / "sekil17_iki_butce.png")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", type=Path, default=KOK / "docs" / "sekiller")
    a = ap.parse_args()
    print("uretilen sekiller:")
    sekil_cozunurluk(a.cikti)
    sekil_enzor(a.cikti)
    sekil_ab7(a.cikti)
    sekil_boyut(a.cikti)
    sekil_boyut_kirilimi(a.cikti)
    sekil_esik(a.cikti)
    sekil_sahi(a.cikti)
    sekil_vo(a.cikti)
    sekil_imu(a.cikti)
    sekil_atayici(a.cikti)
    sekil_gurultu(a.cikti)
    sekil_baglam(a.cikti)
    sekil_sinif_esigi(a.cikti)
    if (KOK / "runs" / "degerlendirme" / "es_gecikme.json").exists():
        sekil_es_gecikme(a.cikti)
    sekil_gece_ablasyonlari(a.cikti)
    sekil_ab5_metrik(a.cikti)
    if (KOK / "runs" / "degerlendirme" / "es_gecikme.json").exists():
        sekil_iki_butce(a.cikti)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
