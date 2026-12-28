# Model karşılaştırma matrisi (A4)

**Öneri: YOLO11n v3, 1600 piksel, parçalama yok** (sistemdeki mevcut ayar). Ferhan'ın onayı bekleniyor.

Seçim **doğrulama kümesine** (548 görüntü) göre yapıldı. Test (1.037 görüntü) yalnızca raporlandı. Bütün
doğruluk sayıları aynı araçla ölçüldü (`scripts/evaluate_inference.py`, en çok 1.000 tespit).

## Aynı eğitimle n ve s

İki model de aynı veri, 640 piksel, en çok 100 tur ve sabır 20 ile eğitildi. YOLO11s 64. turda erken
durdu, en iyi tur 44'tür.

| Model | Ayar | Val mAP50 | Val mAP50-95 | Test mAP50 | Test mAP50-95 | Test Taşıt | Test İnsan | CPU ms | GPU ms |
|---|---|---|---|---|---|---|---|---|---|
| n | 640 | 0,543 | 0,287 | 0,465 | 0,256 | 0,723 | 0,207 | **75** | 27 |
| n | 960 | 0,642 | 0,350 | 0,552 | 0,311 | 0,796 | 0,309 | 120 | 29 |
| n | 640, 2×2 parça | 0,670 | 0,358 | 0,570 | 0,316 | 0,806 | 0,335 | 351 | 134 |
| n | 1600 | 0,676 | 0,370 | 0,594 | 0,330 | 0,816 | 0,371 | 278 | 33 |
| s | 640 | 0,593 | 0,324 | 0,506 | 0,285 | 0,762 | 0,250 | 129 | 28 |
| s | 960 | 0,686 | 0,382 | 0,587 | 0,332 | 0,825 | 0,349 | 249 | 28 |
| s | 640, 2×2 parça | 0,715 | 0,393 | 0,605 | 0,338 | 0,836 | 0,375 | 662 | 136 |
| s | 1600 | 0,720 | 0,401 | **0,625** | **0,347** | **0,843** | **0,408** | 645 | 50 |

## Sistemdeki model

| Model | Ayar | Val mAP50 | Val mAP50-95 | Test mAP50 | Test mAP50-95 | Test Taşıt | Test İnsan | CPU ms | GPU ms |
|---|---|---|---|---|---|---|---|---|---|
| **n v3** | 1600 | **0,725** | **0,409** | 0,616 | 0,346 | 0,835 | 0,397 | 278* | 33* |

\* Mimari ve ayar "n, 1600" ile aynıdır, süre oradan alındı. v3'ün eğitimi farklıdır (960 piksel ve yeni
sentetik veriyle devam eğitimi); bu satır n ile s'nin **mimari** karşılaştırması değildir.

| | Dosya | Parametre |
|---|---|---|
| YOLO11n | 5,5 MB | 2,6 milyon |
| YOLO11s | 19,2 MB | 9,4 milyon |

## Seçim gerekçesi

1. **Doğrulamada en iyi n v3'tür** (0,725; s ile 1600'de 0,720) ve işlemcide s'nin 2,3 katı hızlıdır.
2. **Aynı eğitimle s daha doğrudur.** Her ayarda val mAP50'yi 0,04–0,05 artırır. 960 pikselde eğitilmiş
   bir YOLO11s muhtemelen n v3'ü geçer; bu denenmedi.
3. **Testte s çok az öndedir** (0,625'e karşı 0,616). Karar teste göre değiştirilmedi; fark küçüktür ve
   güven aralığı hesaplanmadı.
4. **Çözünürlük, model boyutundan daha çok kazandırır.** n'yi 640'tan 960'a çıkarmak +0,10, n yerine s
   kullanmak +0,05 getirir.
5. **Parçalama elendi.** 1600 pikselden hem daha yavaş hem de val mAP50'de daha düşüktür (n ve s'de).

**Hızın önemli olduğu durum:** Yalnız işlemci varsa n, 960 piksel daha dengelidir (120 ms). Hiçbir ayar
bu işlemcide saniyede 25 kareye ulaşmaz.

## Süre ölçümü

Intel i7-12700H (8 iş parçacığı, 15 görüntü) ve RTX 3050 Ti Laptop (30 görüntü); medyan, ayarlar
dönüşümlü ölçüldü. Ham veri `docs/model_sureleri.json`.

- Süreler **göreli** okunmalıdır. mAP ölçümüyle aynı düşük güven tabanı (0,001) kullanıldı; bu, eleme
  adımını uzatır. Sistem 0,25 kullanır; önceki ölçümde n 1600 pikselde CPU'da 182 ms, GPU'da 24 ms idi.
- GPU'da 640 ile 960 arasında fark görünmemesi, tek kare işlenirken sabit masrafların baskın olmasındandır.
- `timing.py` hattın bütün aşamalarını ölçer; burada yalnızca tespit adımı karşılaştırıldı.

## Yeniden üretim

`docs/model_matrisi.json` iki model ve iki veri için şu komutların birleşimidir:

```powershell
.venv\Scripts\python scripts/evaluate_inference.py --model models/yolo11s_visdrone.pt --device 0 --max-det 1000 --data data/processed/yolo/visdrone_test/dataset.yaml --configs 640 960 640:2x2 1600 --out-json docs/model_matrisi.json
.venv\Scripts\python scripts/measure_speed.py --models models/yolo11n_visdrone_v2.pt models/yolo11s_visdrone.pt --configs 640 960 640:2x2 1600 --device cpu --images 15 --out-json docs/model_sureleri.json
```
