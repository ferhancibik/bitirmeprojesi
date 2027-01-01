"""VO hatasinin KAYNAGINI ayirir: olcek mi, yon mu, yoksa hic calismiyor mu?

Neden gerekli: toplam hata tek basina yaniltir. 5,38 m hata, olcek iki kat
sismis ama yonu dogru bir VO'dan da gelebilir, yonu tamamen rastgele bir
VO'dan da. Ilkini olcekle duzeltebilirsiniz, ikincisini duzeltemezsiniz --
once hangisi oldugunu bilmek gerekir.

Olcut, ardisik kareler arasi YER DEGISTIRME vektorudur:
  - uzunluk orani  = |tahmin adimi| / |gercek adim|   (1,0 = olcek dogru)
  - yon hatasi     = iki vektor arasindaki aci        (0 = yon dogru)
Yon hatasinin ortancasi 90 dereceye yaklasiyorsa tahmin gercekle
ILISKISIZDIR; o VO calismiyor demektir, kotu calisiyor degil.

Kullanim:
    py scripts/vo_teshis.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent.parent
KAYIT = KOK / "runs" / "degerlendirme"


def adim_istatistigi(gercek: np.ndarray, tahmin: np.ndarray) -> dict:
    dg, dt = np.diff(gercek, axis=0), np.diff(tahmin, axis=0)
    ng, nt = np.linalg.norm(dg, axis=1), np.linalg.norm(dt, axis=1)
    gecerli = (ng > 1e-4) & (nt > 1e-4)          # duran kareler aci tanimsiz birakir
    if gecerli.sum() < 10:
        return {"adim": int(gecerli.sum()), "yetersiz": True}
    kos = np.sum(dg[gecerli] * dt[gecerli], axis=1) / (ng[gecerli] * nt[gecerli])
    aci = np.degrees(np.arccos(np.clip(kos, -1.0, 1.0)))
    return {
        "adim": int(gecerli.sum()),
        "yon_ortanca_derece": round(float(np.median(aci)), 1),
        "yon_90_uzeri_yuzde": round(float(100 * (aci > 90).mean()), 1),
        "uzunluk_orani_ortanca": round(float(np.median(nt[gecerli] / ng[gecerli])), 3),
        "gercek_adim_cm_ortanca": round(float(np.median(ng) * 100), 2),
    }


def kume(ad: str, on_ek: str) -> dict | None:
    try:
        g = np.load(KAYIT / f"{on_ek}.gercek.npy")
        t = np.load(KAYIT / f"{on_ek}.tahmin.npy")
    except FileNotFoundError:
        print(f"  {ad}: dizi yok, once degerlendirme betigini kosun")
        return None
    if (KAYIT / f"{on_ek}.sinir.npy").exists():
        s = int(np.load(KAYIT / f"{on_ek}.sinir.npy")[0])
    else:
        s = json.loads((KAYIT / f"{on_ek}.json").read_text(encoding="utf-8"))["saglikli_kare"]
    return {"kume": ad, "saglikli": adim_istatistigi(g[:s], t[:s]),
            "kesinti": adim_istatistigi(g[s:], t[s:])}


def main() -> int:
    sonuc = [x for x in (kume("KITTI (otomobil, 10 Hz)", "vo_kitti"),
                         kume("EuRoC (quadrotor, 20 Hz)", "vo_euroc")) if x]
    for r in sonuc:
        print(f"\n{r['kume']}")
        for bolum in ("saglikli", "kesinti"):
            d = r[bolum]
            if d.get("yetersiz"):
                print(f"  {bolum:9s} yetersiz adim")
                continue
            karar = ("YON RASTGELE" if d["yon_ortanca_derece"] > 75
                     else "yon anlamli")
            print(f"  {bolum:9s} yon ortanca {d['yon_ortanca_derece']:5.1f}d "
                  f"(90d ustu %{d['yon_90_uzeri_yuzde']:4.1f})  "
                  f"uzunluk orani {d['uzunluk_orani_ortanca']:5.2f}  "
                  f"gercek adim {d['gercek_adim_cm_ortanca']:5.1f} cm  -> {karar}")
    (KAYIT / "vo_teshis.json").write_text(
        json.dumps(sonuc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nyazildi: {KAYIT / 'vo_teshis.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
