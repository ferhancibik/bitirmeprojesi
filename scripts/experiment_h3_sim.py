"""H3 (simulasyon, IHA): GPS kesintisi uzadikca konum hatasi nasil artar?

Mevcut experiment_h3.py tek bir ARAC dizisinde (KITTI) kosuyor ve kendi
basliginda "IHA ucusu yerine gecmez" diyor. Bu kosu K4'un 12 bagimsiz IHA
ucusunu kullaniyor, yani vize raporunun esli bootstrap protokolunun istedigi
bagimsiz gozlem sarti karsilaniyor.

Iki kol karsilastiriliyor:
  taban              - olcek kurtarma kapali (VO olcegi bilmiyor)
  yukseklikten_olcek - kesintinin basladigi andaki yukseklik veriliyor

Kullanim:
    py -I scripts/experiment_h3_sim.py --config config/experiments/h3_sim.yaml \
        --out runs/experiments/h3_sim/sonuc.json --plot docs/hipotez_h3_sim.png
    py -I scripts/experiment_h3_sim.py --config ... --out ... --hizli   # sinama
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml

KOK = Path(__file__).resolve().parent.parent
if str(KOK / "src") not in sys.path:
    sys.path.insert(0, str(KOK / "src"))

from uav_perception.odometry.planar_odometry import (  # noqa: E402
    PlanarOdometryConfig,
    PlanarVisualOdometry,
)
from uav_perception.odometry.visual_odometry import (  # noqa: E402
    BaselineVisualOdometry,
    CameraIntrinsics,
    VisualOdometryConfig,
)
from uav_perception.schema import HealthStatus  # noqa: E402


def spearman(a, b) -> float:
    """Sira korelasyonu; dogrusal olmayan ama tek yonlu artisi yakalar."""
    ra = np.argsort(np.argsort(np.asarray(a, float)))
    rb = np.argsort(np.argsort(np.asarray(b, float)))
    return float(np.corrcoef(ra, rb)[0, 1])


def ucusu_yukle(d: Path) -> dict | None:
    """Bir ucusun karelerini, kesin konumunu ve kamera parametresini okur."""
    csv_yol, kam_yol = d / "gercek_konum.csv", d / "kamera.json"
    if not (csv_yol.exists() and kam_yol.exists()):
        return None
    with csv_yol.open(encoding="utf-8") as f:
        satir = list(csv.DictReader(f))
    if len(satir) < 60:
        return None
    kareler = [d / "kareler" / r["dosya"] for r in satir]
    if not kareler[0].exists():
        return None
    return {
        "ad": d.name,
        "kareler": kareler,
        "konum": np.array([[float(r["x"]), float(r["y"]), float(r["z"])] for r in satir]),
        "kamera": json.loads(kam_yol.read_text(encoding="utf-8")),
    }


KOLLAR = {
    # ad                   olcek  duzlemsel
    "taban":               (False, False),
    "yukseklikten_olcek":  (True,  False),
    "duzlemsel_homografi": (True,  True),
}


def kesinti_hatalari(ucus: dict, start: int, kare_sayisi: int, kol: str) -> list[float]:
    """Kesinti boyunca kare basina konum hatasi (m).

    Yukseklik kesintinin BASLADIGI andaki degerden aliniyor: gercek sistemde de
    VO, kesinti aninda bilinen son yukseklikle calisir, sonrasini goremez.
    """
    k = ucus["kamera"]
    olcek, duzlemsel = KOLLAR[kol]
    yukseklik = float(ucus["konum"][start][2]) if olcek else None
    ic = CameraIntrinsics(fx=k["fx"], fy=k["fy"], cx=k["cx"], cy=k["cy"])
    vo = (PlanarVisualOdometry(ic, PlanarOdometryConfig(camera_height_m=yukseklik))
          if duzlemsel else
          BaselineVisualOdometry(ic, VisualOdometryConfig(camera_height_m=yukseklik,
                                                          ground_normal=(0.0, 0.0, 1.0))))
    gercek = ucus["konum"]
    hatalar: list[float] = []
    for i in range(start + kare_sayisi):
        gri = cv2.imread(str(ucus["kareler"][i]), cv2.IMREAD_GRAYSCALE)
        if gri is None:
            return []
        saglikli = i < start
        tah = vo.process_frame(
            gri,
            health_status=HealthStatus.SAGLIKLI if saglikli else HealthStatus.SAGLIKSIZ,
            gt_translation=tuple(gercek[i]) if saglikli else None,
        )
        if not saglikli:
            hatalar.append(float(np.linalg.norm(np.array([tah.x, tah.y, tah.z]) - gercek[i])))
    return hatalar


def esli_bootstrap(fark: np.ndarray, tekrar: int, guven: float, tohum: int) -> dict:
    """Ucuslar uzerinden esli bootstrap: ortalama farkin guven araligi.

    Esli, cunku iki kol AYNI ucusta olculuyor; ucuslar arasi degiskenlik
    boylece farkin uzerine binmiyor.
    """
    rng = np.random.default_rng(tohum)
    n = len(fark)
    ort = rng.choice(fark, size=(tekrar, n), replace=True).mean(axis=1)
    alt, ust = (1 - guven) / 2 * 100, (1 + guven) / 2 * 100
    a, u = float(np.percentile(ort, alt)), float(np.percentile(ort, ust))
    return {
        "ortalama_fark_m": round(float(fark.mean()), 3),
        "alt": round(a, 3), "ust": round(u, 3),
        "anlamli": bool(a > 0 or u < 0),   # aralik sifiri icermiyorsa
    }


def ciz(sonuc: dict, yol: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sureler = sonuc["ayar"]["sureler_sn"]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for kol, etiket, renk in (("taban", "Taban (Essential)", "#eb6834"),
                              ("yukseklikten_olcek", "Yükseklikten ölçek", "#2a78d6"),
                              ("duzlemsel_homografi", "Düzlemsel (homografi)", "#1f9d55")):
        d = sonuc["kollar"][kol]
        for satir in d["ucus_basina_m"].values():
            ax.plot(sureler, satir, color=renk, alpha=0.18, linewidth=1)
        ax.plot(sureler, d["ortanca_m"], color=renk, linewidth=2, marker="o",
                label=f"{etiket} (ortanca)")
        ax.annotate(f"{d['ortanca_m'][-1]:.1f} m".replace(".", ","),
                    (sureler[-1], d["ortanca_m"][-1]), xytext=(8, 0),
                    textcoords="offset points", va="center")
    n = sonuc["ayar"]["ucus_sayisi"]
    ax.set(xlabel="GPS kesintisinin süresi (sn)", ylabel="Konum hatası (m)", ylim=(0, None),
           title=f"H3: kesinti uzadıkça konum hatası ({n} bağımsız İHA uçuşu, simülasyon)")
    ax.set_xlim(sureler[0] - 0.2, sureler[-1] + 0.7)
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(yol, dpi=150)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--plot", type=Path)
    ap.add_argument("--hizli", action="store_true", help="2 ucus, 2 sure: sinama kosusu")
    args = ap.parse_args()

    ayar = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    fps = ayar["kare_hizi"]
    sureler = ayar["sureler_sn"]
    baslangiclar = ayar["baslangic_kareleri"]

    ucuslar = [u for u in (ucusu_yukle(d) for d in sorted(Path(ayar["ucuslar"]).iterdir())
                           if d.is_dir()) if u]
    if args.hizli:
        ucuslar, sureler, baslangiclar = ucuslar[:2], sureler[:2], baslangiclar[:2]
    if len(ucuslar) < 2:
        print("ucus bulunamadi")
        return 1

    en_uzun = max(sureler) * fps
    sonuc = {"ayar": {**ayar, "sureler_sn": sureler, "baslangic_kareleri": baslangiclar,
                      "ucus_sayisi": len(ucuslar),
                      "ucuslar": [u["ad"] for u in ucuslar]},
             "kollar": {}}

    kol_tablo: dict[str, np.ndarray] = {}
    for kol in KOLLAR:
        # ucus x sure tablosu: her hucre, o ucustaki kesintilerin ortancasi
        tablo = np.full((len(ucuslar), len(sureler)), np.nan)
        for iu, u in enumerate(ucuslar):
            per_start = []
            for s in baslangiclar:
                if s + en_uzun > len(u["kareler"]):
                    continue
                h = kesinti_hatalari(u, s, en_uzun, kol)
                if len(h) >= en_uzun:
                    per_start.append([h[d * fps - 1] for d in sureler])
            if per_start:
                tablo[iu] = np.median(np.array(per_start), axis=0)
        kol_tablo[kol] = tablo
        ortanca = np.nanmedian(tablo, axis=0)
        sonuc["kollar"][kol] = {
            "ucus_basina_m": {u["ad"]: [round(float(v), 2) for v in tablo[i]]
                              for i, u in enumerate(ucuslar)},
            "ortanca_m": [round(float(v), 2) for v in ortanca],
            "rmse_m": [round(float(np.sqrt(np.nanmean(tablo[:, j] ** 2))), 2)
                       for j in range(len(sureler))],
            "spearman": round(spearman(sureler, ortanca), 3),
        }
        print(kol, "ortanca:", sonuc["kollar"][kol]["ortanca_m"],
              "spearman:", sonuc["kollar"][kol]["spearman"], flush=True)

    # Esli bootstrap: taban - yukseklikten_olcek, her sure icin ayri
    sonuc["esli_bootstrap"] = {"guven": ayar["guven"], "tekrar": ayar["bootstrap_tekrar"],
                               "karsilastirmalar": {}}
    for a, b in (("taban", "yukseklikten_olcek"), ("yukseklikten_olcek", "duzlemsel_homografi"),
                 ("taban", "duzlemsel_homografi")):
        gecerli = ~np.isnan(kol_tablo[a]).any(axis=1) & ~np.isnan(kol_tablo[b]).any(axis=1)
        fark = kol_tablo[a][gecerli] - kol_tablo[b][gecerli]   # pozitif = b daha iyi
        sonuc["esli_bootstrap"]["karsilastirmalar"][f"{a} - {b}"] = {
            "kullanilan_ucus": int(gecerli.sum()),
            "sureye_gore": {str(d): esli_bootstrap(fark[:, j], ayar["bootstrap_tekrar"],
                                                   ayar["guven"], ayar["bootstrap_tohum"])
                            for j, d in enumerate(sureler)},
        }

    sonuc["karar"] = ("dogrulandi"
                      if sonuc["kollar"]["taban"]["spearman"] >= ayar["spearman_en_az"]
                      else "dogrulanmadi")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(sonuc, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    for ad, d in sonuc["esli_bootstrap"]["karsilastirmalar"].items():
        son = d["sureye_gore"][str(sureler[-1])]
        print(f"  {ad}: {sureler[-1]} sn'de fark {son['ortalama_fark_m']} m "
              f"[{son['alt']}, {son['ust']}] anlamli={son['anlamli']} (n={d['kullanilan_ucus']})")
    print("karar:", sonuc["karar"], "| ->", out)
    if args.plot:
        ciz(sonuc, args.plot)
        print("grafik:", args.plot)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
