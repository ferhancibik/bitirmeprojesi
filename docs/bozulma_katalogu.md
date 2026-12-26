# Bozulma kataloğu

Kod: `src/uav_perception/degradation.py`, `degrade(goruntu, tur, siddet, tohum)`.
Şiddet 0 görüntüyü değiştirmez. Aynı tohum aynı çıktıyı verir. Geometri korunduğu için
etiket kutuları geçerli kalır.

| Tür | Parametre | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| `blur` | Gauss sigma (px) | 0,8 | 1,5 | 2,5 | 4 | 6 |
| `motion` | iz uzunluğu (px) | 5 | 9 | 15 | 23 | 33 |
| `noise` | gürültü std (0-255) | 5 | 12 | 22 | 35 | 50 |
| `lowlight` | parlaklık çarpanı | 0,7 | 0,5 | 0,35 | 0,22 | 0,12 |
| `jpeg` | JPEG kalitesi | 60 | 35 | 20 | 10 | 5 |
| `fog` | sis oranı | 0,15 | 0,3 | 0,45 | 0,6 | 0,75 |

![Bozulma örnekleri](bozulma_katalogu.jpg)

Satırlar tür, sütunlar şiddettir (0-5).

## Görüntü grubu puanının tepkisi (tek örnek görüntü)

| Tür | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| blur | 1,00 | 0,31 | 0,04 | 0,01 | 0,00 | 0,00 |
| motion | 1,00 | 0,31 | 0,17 | 0,10 | 0,06 | 0,04 |
| noise | 1,00 | 1,00 | 0,76 | 0,40 | 0,00 | 0,00 |
| lowlight | 1,00 | 0,98 | 0,70 | 0,44 | 0,25 | 0,16 |
| jpeg | 1,00 | 1,00 | 1,00 | 0,82 | 0,38 | 0,00 |
| fog | 1,00 | 1,00 | 1,00 | 0,78 | 0,41 | 0,16 |

Puanlar koddaki başlangıç sınırlarıyla hesaplandı. Ayarlı sınırların 100 görüntüdeki sonucu
`kanit_vektoru.md` içindedir.

Sınırlar: sis derinliğe bağlı değil, homojendir. Bulanıklık ve hareket izi piksel cinsindendir;
farklı çözünürlükte aynı seviye farklı etki yapar.
