"""SPD-Conv: stride'li indirgeme yerine uzayi kanala tasiyan blok.

NEDEN. Sunkara ve Luo (ECML PKDD 2022) stride'li konvolusyonun ve havuzlamanin
ince ayrintiyi geri donulmez bicimde attigini, bu kaybin en cok KUCUK nesnede
acittigini gosterdi. Onerileri: indirgemeyi ogrenilen bir adimla degil,
bilgiyi koruyan bir yeniden duzenlemeyle yap -- 2x2 komsulugu dort ayri
kanala dagit (space-to-depth), sonra stride'siz konvolusyonla kanali indir.

BIZE NEDEN UYGUN. Kendi olctugumuz en guclu bulgu "parayi kapasiteye degil
girdi cozunurlugune harca" idi (bkz. docs/ablasyon_veri_model.md). SPD-Conv
ayni seyi ic taraftan vaat ediyor: dusuk cozunurlukte yuksek cozunurluk
etkisi. Sorumuz bu yuzden literaturdekinden farkli: SPD-Conv sabit
cozunurlukte ne kadar kazandiriyor degil, **es-gecikme altinda cozunurluk
artisinin ucuz ikamesi mi?**

MALIYET. Girdi kanali dortlendigi icin konvolusyon agirligi dort katina
cikar: Conv(c1,c2,3,s=2) = 9*c1*c2, SPDConv = 9*4*c1*c2. Bu yuzden butun
stride'li katmanlari degil yalniz ERKEN olanlari degistiriyoruz; kucuk nesne
P3 basliginda tespit ediliyor ve oraya giden yol ilk uc indirgemeden geciyor.
Gec katmanlar buyuk nesne icindir, pahalidir ve bizim darbogazimiz degildir.
"""

from __future__ import annotations

import torch
from torch import nn


class SPDConv(nn.Module):
    """Stride-2 Conv'un yerine gecer: cikti sekli birebir aynidir.

    Ayni sekli vermesi onemli -- modeldeki bir katmani yerinde degistirip
    geri kalan onceden egitilmis agirliklari oldugu gibi koruyabiliyoruz.
    """

    def __init__(self, ozgun_conv: nn.Module, c1: int, c2: int, k: int = 3) -> None:
        super().__init__()
        from ultralytics.nn.modules.conv import Conv

        self.conv = Conv(c1 * 4, c2, k, 1)
        self.c1, self.c2 = c1, c2
        # Ultralytics her katmana bu dort niteligi takar; degistirilen katman
        # bunlari tasimazsa model kurulumu sessizce bozulur.
        for ad in ("i", "f", "type", "np"):
            if hasattr(ozgun_conv, ad):
                setattr(self, ad, getattr(ozgun_conv, ad))

    @staticmethod
    def uzayi_kanala(x: torch.Tensor) -> torch.Tensor:
        # Tek sayili kenarda ::2 ile 1::2 farkli uzunluk verir ve cat patlar.
        # Ultralytics 32'nin katini kullanir ama rect/mozaik kenar durumlarina
        # karsi yine de tamamliyoruz.
        if x.shape[-1] % 2 or x.shape[-2] % 2:
            x = nn.functional.pad(x, (0, x.shape[-1] % 2, 0, x.shape[-2] % 2))
        return torch.cat(
            (x[..., ::2, ::2], x[..., 1::2, ::2], x[..., ::2, 1::2], x[..., 1::2, 1::2]),
            dim=1,
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.conv(self.uzayi_kanala(x))


def spd_ile_degistir(model: nn.Module, indeksler: tuple[int, ...]) -> list[int]:
    """Verilen indekslerdeki stride-2 Conv'lari SPDConv ile degistirir.

    Degistirilenlerin indeks listesini dondurur. Liste bekledigimizden kisaysa
    cagiran taraf hata vermeli: sessizce duz model egitmek, sonucu "SPD-Conv
    sonucu" diye raporlamak demektir.
    """
    from ultralytics.nn.modules.conv import Conv

    degisen = []
    katmanlar = model.model
    for i in indeksler:
        k = katmanlar[i]
        if not isinstance(k, Conv):
            continue
        if k.conv.stride != (2, 2):
            continue
        c1 = k.conv.in_channels
        c2 = k.conv.out_channels
        kb = k.conv.kernel_size[0]
        katmanlar[i] = SPDConv(k, c1, c2, kb)
        degisen.append(i)
    return degisen
