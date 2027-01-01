"""CI'yi yerelde taklit et: agir paketler yokmus gibi testleri kosar.

**Neden bu betik var.** `.github/workflows/test.yml` torch, torchvision ve
ultralytics'i BILEREK kurmuyor (agir paketler, CI'yi dakikalarca bekletir).
Geliştirme makinesinde ise ucu de kurulu. Sonuc: bir test dosyasinin basina
`from ultralytics... import ...` yazmak yerelde sorunsuz calisir ama CI'da
TOPLAMA HATASI verir ve butun koşuyu dusurur. Hata gonderimden sonra gorulur.

Bu betik o farki gonderimden ONCE gosterir: ice aktarmayi engelleyen bir
meta_path bulucu takip testleri kosar.

    py -I scripts/ci_taklidi.py

Beklenen: hata yok. Agir paket isteyen testler `pytest.importorskip` ile
atlanir. Atlanmak sorun degil, TOPLAMA HATASI sorundur.

Projenin deseni: agir ice aktarmalar fonksiyon icinde yapilir
(`detection/detector.py` YOLO'yu boyle aliyor), testlerde ise
`pytest.importorskip` kullanilir.
"""

from __future__ import annotations

import sys
from pathlib import Path

ENGEL = ("ultralytics", "torch", "torchvision")


class Engelleyici:
    """Verilen paketleri 'kurulu degil' gosterir.

    `ModuleNotFoundError` atmak sart: pytest 8, duz `ImportError`i "modul var
    ama patladi" sayip atlamak yerine hata veriyor.
    """

    def find_spec(self, ad, yol=None, hedef=None):
        if ad.split(".")[0] in ENGEL:
            raise ModuleNotFoundError(f"CI taklidi: {ad} kurulu degil", name=ad)
        return None


def main() -> int:
    for ad in list(sys.modules):
        if ad.split(".")[0] in ENGEL:
            del sys.modules[ad]
    sys.meta_path.insert(0, Engelleyici())

    import pytest

    kok = Path(__file__).resolve().parents[1]
    print(f"CI taklidi: {', '.join(ENGEL)} ice aktarilamaz kilindi\n")
    return pytest.main(["-q", "--no-header", str(kok / "tests")])


if __name__ == "__main__":
    raise SystemExit(main())
