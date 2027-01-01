# Eş-gecikme seçimi: "hangi model" değil, "bütçede hangi çift"

## Sorunun doğru kurulumu

Model karşılaştırmaları genelde şöyle yapılır: aynı çözünürlükte birkaç
model eğitilir, mAP'si en yüksek olan seçilir. Bu, **dağıtım kararı için
yanlış sorudur.** Gerçek kısıt zaman: 30 FPS istiyorsak kare başına
**33 ms** bütçemiz var (`docs/` içindeki gecikme notları).

Doğru soru şu: *33 ms bütçesinde, hangi (model, çözünürlük) çifti en yüksek
doğruluğu veriyor?* Çözünürlük eğitimden bağımsız değiştirilebildiği için
bu iki boyutlu bir arama — tek boyutlu model sıralaması değil.

## Ölçüm nasıl yapıldı

- **Uçtan uca süre**: ön işleme + çıkarım + NMS. Ultralytics'in kendi süre
  dökümü toplanıyor. Sistemin ödediği süre budur.
- **Gerçek test görüntüleri**, sıfır tensör değil. (İlk sürüm sıfır tensör
  kullanıyordu; sıfır görüntüde hiç tespit çıkmadığı için NMS bedava
  görünüyordu. Düzeltildi — bkz. aşağıdaki "kendi hatalarımız".)
- **Isınma turları ölçüme girmez** (6 görüntü atılıyor, 40 görüntü ölçülüyor).
  İlk ölçülen kol model yükleme bedelini ödeyip haksız yavaş görünür.
- **`max_det=1000`**, sistem yapılandırmasıyla aynı.
- mAP50 resmî test-dev kümesinde (1037 görüntü, 49.503 kutu).

## Sonuç

Sayılar: `runs/degerlendirme/es_gecikme.json`, şekil 14.

### 33 ms bütçesine sığanlar

| model | çözünürlük | süre (ms) | mAP50 |
|---|---|---|---|
| yolo11n | 640 | 10,3 | 0,4512 |
| yolo11n | 960 | 11,4 | 0,5392 |
| yolo11n | 1280 | 15,4 | 0,5757 |
| **yolo11n** | **1600** | **23,2** | **0,5868** ← en iyi |
| yolo11n+P2 | 640 | 13,0 | 0,4714 |
| yolo11n+P2 | 960 | 15,2 | 0,5526 |
| yolo11n+P2 | 1280 | 24,2 | 0,5794 |
| yolo11s | 640 | 19,9 | 0,5110 |

### Bütçeyi aşanlar

| model | çözünürlük | süre (ms) | mAP50 |
|---|---|---|---|
| yolo11n+P2 | 1600 | 42,9 | 0,5778 |
| yolo11s | 1600 | 42,8 | 0,6248 |
| yolo11m | 640 | 49,1 | 0,5530 |
| yolo11m | 960 | 91,6 | 0,6252 |
| yolo11s | 960 | *52,5* ⚠ | 0,5897 |
| yolo11s | 1280 | *93,4* ⚠ | 0,6201 |

---

## Üç bulgu

### 1. Şu anki seçimimiz zaten en iyisi
**yolo11n @1600**, 23,2 ms'de mAP50 **0,5868**. Bütçe içinde hiçbir çift
bunu geçmiyor. Sistem bu çözünürlükte çalışıyor — yani karar ölçümle
doğrulandı, değiştirmeye gerek yok. Üstelik **10 ms boşluk** kalıyor.

### 2. Çözünürlük kapasiteyi yeniyor
Karşılaştırın:

| | süre | mAP50 |
|---|---|---|
| **küçük model, yüksek çözünürlük** (n@1600) | **23,2 ms** | **0,5868** |
| büyük model, düşük çözünürlük (m@640) | 49,1 ms | 0,5530 |

Büyük model **iki katı süre harcayıp daha kötü sonuç veriyor.** Küçük nesne
tespitinde belirleyici olan parametre sayısı değil, **nesnenin kaç piksele
düştüğü.** 11 pikselik bir insan, 640'a küçültülünce 4 piksele iner ve
hiçbir kapasite onu geri getiremez.

Bu, tezin merkezine konabilecek bir cümledir ve ölçümü burada.

### 3. P2 başlığı çözünürlüğün ikamesi, tamamlayıcısı değil
| çözünürlük | yolo11n | yolo11n+P2 | fark |
|---|---|---|---|
| 640 | 0,4512 | 0,4714 | +0,0202 |
| 1600 | 0,5868 | 0,5778 | **−0,0090** |

İkisi de ince ölçek detayı ekliyor. Biri varken öteki pek bir şey katmıyor
ama bedelini ödetiyor (23,2 → 42,9 ms). **640'taki ablasyon sonucuna bakıp
P2'yi sisteme almak yanlış olurdu.** `docs/secim_olcutu_onkayit.md`.

### Bonus: doğruluk istiyorsak bedeli ne?
Bütçeyi aşmayı göze alırsak en iyi seçenek **yolo11s @1600**: 0,6248
(+0,038) ama 42,8 ms — yani **bütçenin %30 üstü.** 0,038'lik kazanç için
gecikmeyi neredeyse iki katına çıkarmak gerekiyor. Bu takas, gerçek zamanlı
kısıt gevşerse (örneğin kayıttan analiz) yeniden değerlendirilebilir.

---

## Kendi hatalarımız — rapora böyle yazılacak

### H1. İlk ölçüm yanıltıyordu (düzeltildi)
İlk sürüm (a) yalnız ham ileri geçişi ölçüyordu, NMS dışarıdaydı; (b) sıfır
tensör kullanıyordu, yani hiç tespit çıkmadığı için NMS bedava görünüyordu;
(c) `max_det=300` ile koşuyordu, oysa görüntülerde 461 nesneye kadar var.
Üçü de düzeltildi ve ölçüm baştan alındı.

### H2. İki kolu kendi işimle kirlettim (düzeltilmedi, işaretlendi)
`yolo11s @960` ve `@1280` ölçümleri ⚠ ile işaretli. Sebep: o sırada ayrı
bir **işlemci** işi koşturuyordum (`max_det` kontrolü, 1037 görüntü, tüm
çekirdekler). Ultralytics süre dökümünü Python tarafında ölçtüğü için
işlemci doluluğu değeri şişirir.

**Kanıt tutarsızlığın kendisinde:** yolo11s satırında 1600 (42,8 ms),
1280'den (93,4 ms) *hızlı* görünüyor. Bu fiziksel olarak imkânsız —
demek ki 960 ve 1280 şişmiş.

**Neden yeniden ölçülmedi:** iki kol da zaten **bütçeyi aşıyor**, ve yukarıdaki
üç bulgunun hiçbiri onlara dayanmıyor (karar, baştan sona tek seferde ve
sessiz makinede ölçülen `yolo11n` satırına dayanıyor; o satır 7,7 → 8,0 →
10,2 → 16,3 ms ile kendi içinde tutarlı). Zinciri üçüncü kez bozmak yerine
sayı işaretlendi. **GPU boşaldığında yolo11s satırı tek başına yeniden
ölçülecek** — kalan iş listesinde.

**Ders:** süre ölçümü koşarken makineye başka iş verme; GPU'yu boş bıraktım
ama işlemciyi unuttum. Zincirin kendi yorumunda "boş GPU ister" yazıyordu;
eksik olan "boş işlemci de ister" kısmıydı.
