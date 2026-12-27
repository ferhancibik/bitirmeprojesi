# Model karşılaştırması: eski ve yeni temel model

Yeni model: `models/yolo11n_visdrone_v2.pt` (SHA-256 `4096034f41fb…`, git'te yok).
Ölçüm: `scripts/measure_model.py`, 640 piksel, IoU 0,5. Ham sayılar: `docs/model_olcum.json`.

> **Güncel model artık v3'tür**: [insan_tespiti_deneyleri.md](insan_tespiti_deneyleri.md). Bu belge v2'yi anlatır.

## Ne değişti

| | Eski | Yeni |
|---|---|---|
| Mimari | YOLO11n | YOLO11n |
| Etiketler | bisiklet, motosiklet ve üç tekerlekliler dışarıda (val: 31.009 kutu) | hepsi Taşıt (val: 38.759 kutu) |
| UAP/UAİ | yok | 800 sentetik eğitim görüntüsü |
| Tur, toplu iş | 50, 16 (Colab T4) | 100, 8 (RTX 3050, 2 sa 57 dk) |
| Ayrı test kümesi | yok | 1.037 görüntü, 31 dizi |

## Doğrulama kümesi (548 görüntü)

| | Eski mAP50 | Yeni mAP50 | Eski mAP50-95 | Yeni mAP50-95 |
|---|---|---|---|---|
| Taşıt | 0,766 | 0,688 | 0,496 | 0,422 |
| İnsan | 0,412 | 0,402 | 0,156 | 0,155 |
| Ortalama | 0,589 | 0,545 | 0,326 | 0,288 |

**Sayı düştü, ama bu iki sütun aynı sınavın sonucu değil.** Eski model, zor nesneleri içermeyen eski
etiketlerle ölçülmüştü. Yeni etiketlerde Taşıt sınıfına 7.750 küçük ve zor kutu eklendi. Yeni modelin
doğrulama kümesinde türlere göre yakalama oranı (güven 0,25):

| Tür | Kutu | Yakalama | Ortanca boyut (640'ta) |
|---|---|---|---|
| Otomobil | 14.064 | 0,774 | 15,6 piksel |
| Minibüs/van | 1.975 | 0,744 | 16,3 piksel |
| Motosiklet | 4.886 | 0,414 | 9,9 piksel |
| Bisiklet | 1.287 | 0,251 | 10,0 piksel |

Eski ağırlık bu bilgisayarda olmadığı için iki model aynı etiketlerle ölçülemedi. Bu yüzden
**"yeni model daha iyi" ya da "daha kötü" denemez.** Plandaki "Taşıt mAP'ı yükselir" beklentisi
doğrulanmadı. Eski dosya bulunursa `scripts/measure_model.py --model models/eski/yolov10n.pt`
kesin cevabı verir.

## Test kümesi (rapora yazılacak sonuç)

| | mAP50 | mAP50-95 | Kesinlik | Duyarlılık |
|---|---|---|---|---|
| Taşıt | 0,722 | 0,435 | 0,746 | 0,684 |
| İnsan | **0,214** | 0,078 | 0,540 | 0,200 |
| Ortalama | 0,468 | 0,257 | | |

Test görüntülerinin yarısı tek diziden (`9999938`) gelir, bu yüzden ayrı da verilir:

| | Taşıt mAP50 | İnsan mAP50 |
|---|---|---|
| `9999938` (516 görüntü) | 0,797 | **0,074** |
| Kalan 30 dizi (521 görüntü) | 0,658 | 0,381 |

**İnsan neden bu kadar düşük?** `9999938` dizisindeki yayaların ortanca boyutu 640 çözünürlükte
3,5 pikseldir, %95'i 8 pikselin altındadır. Modelin en ince ızgarası 8 pikseldir. Kalan dizilerde
ortanca 8,7 pikseldir. Düşüş nesne boyutuyla uyumludur; daha yüksek çözünürlük ya da parçalı çıkarım
A3 kapsamında **doğrulama kümesinde** denenmelidir. Test kümesine bakarak ayar yapılmamalıdır.

## UAP/UAİ (yalnızca sentetik)

200 sentetik test görüntüsünde mAP50 UAP 0,980, UAİ 0,999. İşaretler eğitimdekiyle aynı üreteçten
çıktığı için bu sayı **gerçek sahadaki başarıyı göstermez** ve gerçek veri sonuçlarıyla
ortalanmamalıdır. Eğitim günlüğündeki 0,77 toplam mAP50, bu iki kolay sınıf yüzünden yüksektir.

## Ölçümün sınırları

- VisDrone'un "yok sayılan bölge" alanları burada maskelenmedi; oradaki doğru tespitler hata sayılır.
  VisDrone'un resmî puanlarıyla doğrudan karşılaştırılamaz.
- Resmî train ve val 24 dizi paylaşır, val sayıları iyimser olabilir.
- Tek eğitim koşusu vardır (tohum 0). Koşular arası oynama ölçülmedi.
