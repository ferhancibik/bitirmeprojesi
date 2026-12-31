"""FR_002-003 + FR_021: gercek bir VisDrone dizisinden yerel oturum kurar.

Depodaki `data/local_sessions/demo` bir BIRIM TEST duzenegidir: kareleri
rastgele gurultu, konum verileri elle yazilmis. Isleme hattini sinamak icin
dogru, ama inceleme arayuzunu (FR_021) onun uzerinde gostermek anlamsiz -
ekranda gurultu goruntusu ve gurultu uzerinde uretilmis tespitler cikar.

Bu betik ayni bicimde ama GERCEK goruntulerle bir oturum kurar.

Konum sagligi (health_status) hakkinda durustluk notu: VisDrone bir tespit veri
kumesidir, GPS/konum verisi icermez. Gercek yarismada bu alani sunucu verir.
Burada bir senaryo olarak uretiliyor ve --kesinti ile hangi karelerde konum
verisinin kesildigi belirleniyor; amac FR_014'u (iz kaybinda son gecerli konuma
donme karari) arayuzde gorunur kilmak. Uretilen meta.jsonl'in basina bu bilgi
bir yorum satiri olarak yazilir. Bu alan OLCULMUS veri degildir ve hicbir
sonucta oyle sunulmamalidir.

Kullanim:
    py scripts/make_local_session.py --sequence 0000289 --out visdrone_0000289
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kaynak", default="data/raw/VisDrone2019-DET-val/images")
    ap.add_argument("--sequence", default="0000289")
    ap.add_argument("--out", default="visdrone_0000289")
    ap.add_argument("--limit", type=int, default=0, help="0 = dizinin tamami")
    ap.add_argument(
        "--kesinti",
        default="12-19",
        help="konum verisinin kesildigi kare araligi (1 tabanli, 'a-b'); bos birakilirsa kesinti yok",
    )
    args = ap.parse_args()

    kaynak = ROOT / args.kaynak
    kareler = sorted(kaynak.glob(f"{args.sequence}_*.jpg"))
    if not kareler:
        raise SystemExit(f"dizi bulunamadi: {args.sequence} ({kaynak})")
    if args.limit:
        kareler = kareler[: args.limit]

    kesik: set[int] = set()
    if args.kesinti:
        bas, _, son = args.kesinti.partition("-")
        kesik = set(range(int(bas), int(son) + 1))

    hedef = ROOT / "data/local_sessions" / args.out
    if hedef.exists():
        shutil.rmtree(hedef)
    hedef.mkdir(parents=True)

    satirlar = [
        "# health_status SENARYODUR, olculmus veri degildir: VisDrone konum "
        "verisi icermez. Uretim: scripts/make_local_session.py"
    ]
    for i, p in enumerate(kareler, start=1):
        shutil.copy2(p, hedef / f"{i:06d}.jpg")
        satirlar.append(
            json.dumps(
                {
                    "sira_no": i,
                    "health_status": 0 if i in kesik else 1,
                    "kaynak_dosya": p.name,
                },
                ensure_ascii=False,
            )
        )
    (hedef / "meta.jsonl").write_text("\n".join(satirlar) + "\n", encoding="utf-8")

    print(f"{len(kareler)} kare -> {hedef}")
    print(f"konum kesintisi (senaryo): {sorted(kesik) if kesik else 'yok'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
