# Veri ve model ablasyonları (A8)

**Durum: 7 deneyin 1'i tam, 3'ü kısmen koşuldu.** Ölçüm VisDrone test kümesinde (1.037 görüntü),
yalnız AB-7 sentetik testtedir. Bütün sayılar tek eğitimdendir; tekrar ve güven aralığı yoktur.

| Deney | Soru | Sonuç | Durum |
|---|---|---|---|
| AB-1 | Neden VisDrone? | COCO modeli 0,136, VisDrone modeli 0,465 mAP50 | Tamam |
| AB-2 | Neden YOLO11? | | YOLOv8n ağırlığı indirilmeli |
| AB-3 | Neden nano? | s, 0,03–0,04 daha doğru, işlemcide 1,7–2,3 kat yavaş | Kısmi: m yok |
| AB-4 | Neden bu çözünürlük? | 640 → 1600, İnsan'ı 0,207'den 0,371'e çıkarır | Kısmi: yalnız çıkarım boyutu |
| AB-5 | Ek veri işe yarıyor mu? | | TinyPerson ve HERIDAL indirilmeli |
| AB-6 | freeze + replay unutmayı önlüyor mu? | | Temel model eğitiliyor |
| AB-7 | Sentetik çeşitlilik işe yarıyor mu? | Yeni testte UAP 0,36 → 0,89 | Kısmi: tek değişken değil |

## AB-1: Neden VisDrone?

Mimari aynıdır (YOLO11n). COCO'nun insan ve taşıt sınıfları bizimkilere eşlendi, diğer sınıflardaki
tespitleri atıldı; bu seçim COCO kolunun **lehinedir**. Komut: `scripts/ablation_domain.py`.

| Eğitim | Boyut | mAP50 | Taşıt | İnsan |
|---|---|---|---|---|
| COCO, ince ayar yok | 640 | 0,136 | 0,203 | 0,070 |
| VisDrone ince ayarlı (v2) | 640 | **0,465** | 0,723 | 0,207 |
| COCO, ince ayar yok | 1600 | 0,298 | 0,385 | 0,212 |
| VisDrone ince ayarlı (v2) | 1600 | **0,594** | 0,816 | 0,371 |

**İddia doğrulandı:** VisDrone eğitimi 640 pikselde sonucu 3,4 katına çıkarır. Farkın bir kısmı nesnelerin
küçüklüğündendir: büyük girdiyle COCO modeli de iki katına çıkar, ama ince ayarlı modele yetişemez.
v2 ayrıca 400 kadar sentetik UAP/UAİ görüntüsü gördü; bunun Taşıt/İnsan'a etkisi ölçülmedi.

## AB-3: Neden nano?

![Doğruluk ve süre](ablasyon_pareto.png)

- Aynı eğitim ve ayarda s testte 0,03–0,04 daha doğrudur, işlemcide 1,7–2,3 kat yavaştır.
- **"33 ms bütçeye yalnız n sığıyor" denemez:** işlemcide hiçbiri sığmaz (en hızlısı 75 ms).
- Aynı süreye iki yoldan ulaşılır: n 1600 pikselde (278 ms, 0,594) ve s 960 pikselde (249 ms, 0,587).
  Yani n'yi büyük girdiyle kullanmak, s'ye geçmekle yaklaşık aynı değerdedir.
- Karar tablosundaki "donanım kısıtı" gerekçesi hâlâ dürüst olandır; bu tablo bedelini sayıyla gösterir.
- YOLO11m eğitilmedi. Tam tablo: [model_matrisi.md](model_matrisi.md).

## AB-4: Neden bu çözünürlük?

YOLO11n v2 (640 pikselde eğitildi), yalnızca **çıkarım** boyutu değişti:

| Boyut | Taşıt | İnsan | İşlemci süresi |
|---|---|---|---|
| 640 | 0,723 | 0,207 | 75 ms |
| 960 | 0,796 | 0,309 | 120 ms |
| 1600 | 0,816 | 0,371 | 278 ms |

İnsan sınıfı %79, Taşıt %13 kazanır; küçük nesne çözünürlüğe daha duyarlıdır. Plandaki 512 ölçülmedi.
Eğitim boyutunun etkisi ayrı değişkendir: [insan_tespiti_deneyleri.md](insan_tespiti_deneyleri.md).

## AB-7: Sentetik veri çeşitliliği

Daha gerçekçi sentetik testte (v3) UAP/UAİ mAP50: eski veriyle eğitilen model 0,36 / 0,38, yeni veriyle
eğitilen 0,89 / 0,96. **Bu tek değişkenli bir deney değildir:** iki modelin eğitim boyutu, tur sayısı ve
çıkarım boyutu da farklıdır. Sonuç sentetiktir, saha başarısı sayılmaz.
Ayrıntı: [uap_uai_veri_karti.md](uap_uai_veri_karti.md).
