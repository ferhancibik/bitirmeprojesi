# KİŞİ A — Veri ve Model: Güncel Durum
## Görev görev: öncesi, yapılan, sonrası, kalan

**Rapor tarihi:** 30 Aralık 2026 · **Karşılaştırma:** 20 Aralık 2026 görev dosyası

**Rol:** veri hattı ve tespit modeli

> ■ yapıldı · □ yapılmadı.
> Orijinal görev dosyası (`02_KISI_A_Veri_ve_Model.pdf`) değiştirilmedi; bu belge onun karnesidir.

---

# 1. ÖZET

| Görev | 20 Aralık | 30 Aralık | Durum |
|---|---|---|---|
| **A1** Etiket düzeltmesi ve yeniden eğitim | Taşıt'ın ~%20'si eksik | Düzeltildi, etkisi ölçüldü: Taşıt +0,055 | ✅ Tamam |
| **A2** Eğitim / kalibrasyon / test | test yok | 573 calib + 1.037 test | ✅ Tamam |
| **A3** İnsan tespiti | val 0,412 | test 0,398, val 0,629 | ✅ Tamam, **hedef tutmadı** |
| **A4** Model matrisi | yok | 8 ayar + sistem modeli | ✅ Tamam, onay bekliyor |
| **A5** Bozulma modülü | yok | 6 tür × 6 seviye | ✅ Tamam |
| **A6** UAP/UAİ verisi | 400 sentetik | 2.500 sentetik, **0 gerçek** | 🟡 Kısmen |
| **A7** Veri kartı | yok | Yazıldı, VisDrone lisansı belirsiz | ✅ Tamam |
| **A8** Yedi ablasyon | 0 / 7 | 3 tam, 3 kısmi, 1 eğitilmedi | 🟡 Kısmen |

**8 görevin 6'sı tamam, 2'si kısmi.**

---

# 2. GÖREVLER

---

## ✅ A1 · Etiket Düzeltmesi ve Yeniden Eğitim

### Öncesi
- Bisiklet, motosiklet ve üç tekerlekliler eğitimde yoktu; val'de 7.750 kutu eksikti.
- Model, etiket düzeltilmeden 32 dakika önce eğitilmişti.
- Dosya adı `yolov10n.pt` idi, içindeki mimari ise YOLO11n.

### Yapılan
1. VisDrone train yeniden indirildi (6.471 görüntü) ve düzeltilmiş kuralla dönüştürüldü.
2. Model yerel ekran kartında yeniden eğitildi (100 tur) ve doğru adla kaydedildi.
3. Eski ağırlık bulunamadığı için etiketin etkisi **ayrı bir deneyle** ölçüldü: aynı model, aynı 50 tur,
   aynı tohum (42), yalnız etiketler farklı.

### Sonrası

| Kutu sayısı | Eski kural | Düzeltilmiş |
|---|---|---|
| train | 295.020 | **343.205** |
| val | 31.009 | **38.759** |

| Test mAP50 | Eski etiketle | Düzeltilmiş etiketle | Fark |
|---|---|---|---|
| **Taşıt** | 0,650 | **0,705** | **+0,055** |
| İnsan | **0,218** | 0,198 | −0,019 |
| Ortalama | 0,434 | **0,452** | +0,018 |
| Taşıt, büyük dizi dışındaki 30 dizi | 0,546 | **0,643** | +0,097 |

- **Beklenti doğrulandı:** Taşıt başarısı arttı.
- **İnsan biraz düştü.** Nedeni sınanmadı; tek tohumla bu fark kesin değildir.
- Eski rapordaki 0,589 ile bu tablo karşılaştırılamaz: o sayı val'de ve eksik etiketleydi.

### Kabul kriterleri
- [x] Etiket sayısı 38.759
- [x] `models/yolo11n_visdrone_v2.pt` doğru adla var
- [x] `docs/model_karsilastirma.md` yazıldı, sınıf bazında
- [x] Testler geçiyor (205)
- [ ] Yeni sayıların rapora girmesi (Ferhan)

---

## ✅ A2 · Üçlü Bölünme

### Öncesi
Hiçbir yerde test kümesi yoktu. `val` hem model seçiminde hem raporda kullanılıyordu (NFR_006 ihlali).

### Yapılan
Resmî test-dev indirildi (1.610 görüntü) ve **çekim dizisi düzeyinde** ikiye ayrıldı. Kod:
`scripts/make_splits.py`, çıktı: `data/splits/visdrone.json`, her dosyanın SHA-256 özetiyle.

### Sonrası

| Küme | Görüntü | Dizi | En büyük dizinin payı |
|---|---|---|---|
| train | 6.471 | 208 | %6,7 |
| val | 548 | 76 | %6,4 |
| **calib** | **573** | **30** | %60,2 |
| **test** | **1.037** | **31** | %49,8 |

> ⚠️ Plan 70/15/15 oranı öneriyordu. Resmî train ve val korunup test-dev bölündüğü için oran farklıdır.
> Resmî train ve val 24 dizi paylaşır; val sayıları iyimser olabilir.

### Kabul kriterleri
- [x] Bölme dosyası var, özetler yazılı
- [x] `tests/test_splits.py` geçiyor, dizi kesişimi boş
- [x] `docs/veri_bolunmesi.md`
- [x] Kalibrasyon seti B görevlerinde kullanıldı

---

## ✅ A3 · İnsan Tespiti (hedef tutmadı, nedeni ölçüldü)

### Öncesi
İnsan mAP50 val'de 0,412 idi. Hedef: **0,55**.

### Yapılan
Doğrulama kümesinde **21 yapılandırma** denendi: çözünürlük, parçalı çıkarım, kutu sınırı, 960 pikselde
eğitim. En iyisi seçilip test kümesinde ölçüldü.

| Adım (val, İnsan mAP50) | Sonuç |
|---|---|
| v2, 640 piksel | 0,392 |
| v2, 1600 piksel | 0,549 |
| v2, 1600 piksel, 1.000 kutu sınırı | 0,564 |
| 960 pikselde eğitim, 1600 piksel çıkarım | 0,612 |
| **v3, 1600 piksel (seçilen)** | **0,629** |

### Sonrası — test kümesi

| İnsan mAP50 | v2, 640 | v3, 1600 | Hedef |
|---|---|---|---|
| Bütün test | 0,214 | **0,398** | 0,55 ❌ |
| `9999938` dizisi | 0,074 | 0,231 | |
| Kalan 30 dizi | 0,381 | **0,601** | 0,55 ✅ |

Taşıt da 0,722'den **0,838**'e çıktı.

**Neden tutmadı?** Test'in yarısı olan dizide yayaların ortanca boyutu 640 ölçeğinde 3,5 pikseldir,
%95'i 8 pikselin altındadır. Modelin en ince ızgarası 8 pikseldir.

### Kabul kriterleri
- [x] `docs/insan_tespiti_deneyleri.md`, her deneme ayrı satır
- [x] En iyi ayar test kümesinde ölçüldü
- [ ] İnsan mAP50 ≥ 0,55
- [x] Neden ulaşılmadığı yazılı analizle açıklandı
- [x] HERIDAL lisansı veri kartına yazıldı (CC BY 3.0)

### Denenmeyenler
P2 başlığı, copy-paste artırma, sınıf ağırlıklı kayıp, TinyPerson, SeaDronesSee.

---

## ✅ A4 · Model Karşılaştırma Matrisi (Ferhan'ın onayı bekleniyor)

### Öncesi
Tek model vardı, seçimin ölçülmüş gerekçesi yoktu.

### Sonrası

| Model | Ayar | Val mAP50 | Test mAP50 | Test İnsan | İşlemci | GPU |
|---|---|---|---|---|---|---|
| n | 640 | 0,543 | 0,465 | 0,207 | **75 ms** | 27 ms |
| n | 960 | 0,642 | 0,552 | 0,309 | 120 ms | 29 ms |
| n | 640, 2×2 parça | 0,670 | 0,570 | 0,335 | 351 ms | 134 ms |
| n | 1600 | 0,676 | 0,594 | 0,371 | 278 ms | 33 ms |
| s | 640 | 0,593 | 0,506 | 0,250 | 129 ms | 28 ms |
| s | 960 | 0,686 | 0,587 | 0,349 | 249 ms | 28 ms |
| s | 640, 2×2 parça | 0,715 | 0,605 | 0,375 | 662 ms | 136 ms |
| s | 1600 | 0,720 | **0,625** | **0,408** | 645 ms | 50 ms |
| **n v3 (öneri)** | 1600 | **0,725** | 0,616 | 0,397 | 278 ms | 33 ms |

**Öneri: YOLO11n v3, 1600 piksel.** Doğrulamada en iyisidir ve işlemcide s'nin 2,3 katı hızlıdır.
Testte s çok az öndedir; karar teste bakılarak değiştirilmedi.

### Kabul kriterleri
- [x] En az 6 yapılandırma (8 ölçüldü), aynı test kümesinde
- [x] `docs/model_matrisi.md`, seçim gerekçesi yazılı
- [ ] **Ferhan'ın onayı**

---

## ✅ A5 · Bozulma Üretme Modülü

### Öncesi
Bulanıklığı ölçen kod vardı, **üreten yoktu**. H1 ve H2 sınanamıyordu.

### Sonrası
`src/uav_perception/degradation.py`: odak bulanıklığı, hareket bulanıklığı, gürültü, düşük ışık, JPEG, sis.

![Bozulma örnekleri: satırlar tür, sütunlar şiddet](../../bozulma_katalogu.jpg)

### Kabul kriterleri
- [x] 6 tür × 6 seviye = 36 kombinasyon
- [x] Aynı tohum aynı çıktı, seviye 0 görüntüyü değiştirmez, bulanıklık monoton (`tests/test_degradation.py`)
- [x] `docs/bozulma_katalogu.md`, örnek görsel ızgara
- [x] H1 ve H2 deneylerinde kullanıldı

---

## 🟡 A6 · UAP/UAİ Verisi

### Öncesi
400 sentetik görüntü, düz yapıştırma. Gerçek örnek **sıfır**, ayrı test yok.

### Yapılan
Yeni üreteç (`generate_synthetic_uap_uai_v3.py`): perspektif, gölge, örtülme, hava koşulu ve gerçekçi boyut.

| | Önce (v2) | Sonra (v3) |
|---|---|---|
| Görüntü | 400 | **2.500** (2.000 / 200 / 300) |
| İşaret boyutu | karedeki araçlardan çoğu kez kat kat büyük | çoğunlukla karedeki otomobil boyuna göre |
| Ayrı test | yok | **300 görüntü** |
| Gerçek çekim | 0 | **0** |

![Yeni sentetik örnekler](../../ornek_sentetik_v3.jpg)

### Sonrası (yalnız sentetik test, mAP50)

| Model | Kolay test (v2) UAP / UAİ | Zor test (v3) UAP / UAİ |
|---|---|---|
| Eski veri (v2), 640 | 0,970 / 0,990 | **0,361 / 0,377** |
| Yeni veri (v3), 1600 | ölçülmedi | **0,895 / 0,962** |

> **Bulgu:** eski modelin neredeyse kusursuz görünen başarısı, daha gerçekçi işaretlerde çöktü.
> 🔴 İki satır da sentetiktir, saha başarısı değildir. Aralarında çözünürlük de değişti.

### Kabul kriterleri
- [x] ≥ 2.000 sentetik örnek, çeşitlilik belgeli
- [ ] **Gerçek çekim denenmedi**
- [x] `docs/uap_uai_veri_karti.md`, sentetik uyarısı en üstte
- [x] Ayrı test seti

### Kalan — ekip kararı
**Ya** A0 boyutunda iki işaret bastırıp yüksek bir yerden en az 50 kare çekin, **ya da** neden
çekilmediğini rapora yazın. İkisi de görevi kapatır; birincisi projeyi çok daha güçlü yapar.

---

## ✅ A7 · Veri Kartı ve Lisanslar

### Öncesi
Yoktu.

### Sonrası — `docs/veri_karti.md`

| Kaynak | Lisans | Durum |
|---|---|---|
| VisDrone | **yazılı lisans bulunamadı** | ⚠️ Görüntüler yeniden dağıtılmamalı |
| KITTI | CC BY-NC-SA 3.0 | Ticarî kullanıma kapalı |
| HERIDAL | CC BY 3.0 | Kaynak gösterilerek kullanılabilir |
| COCO etiketleri (dolaylı) | CC BY 4.0 | Ön eğitimli ağırlık üzerinden |
| Ultralytics (kod ve model) | **AGPL-3.0** | ⚠️ Dağıtımda koşulları değerlendirilmeli |

### Kabul kriterleri
- [x] Kullanılan her veri kümesi listede
- [x] Lisanslar kaynağından okundu; bulunamayan açıkça yazıldı
- [ ] Deponun kendi lisansı (ekip kararı)

---

## 🟡 A8 · Gerekçe Deneyleri (Ablasyon)

**7 deneyin 3'ü tam, 3'ü kısmi, 1'inin eğitimi yapılmadı.** Ölçümler test kümesinde, tek tohumdur.

| Deney | Soru | Sonuç | Durum |
|---|---|---|---|
| AB-1 | Neden VisDrone? | COCO 0,136 → VisDrone 0,465 | ✅ Tamam |
| AB-2 | Neden YOLO11? | 0,452'ye karşı 0,449: fark yok | 🟡 YOLO11s kolu eksik |
| AB-3 | Neden nano? | s, 0,03–0,04 daha doğru, 1,7–2,3 kat yavaş | 🟡 YOLO11m yok |
| AB-4 | Neden bu çözünürlük? | İnsan 0,156 (512) → 0,371 (1600) | ✅ Tamam |
| AB-5 | Ek veri işe yarıyor mu? | Veri hazır, sızıntı bulundu | ❌ Eğitilmedi |
| AB-6 | freeze + replay gerekli mi? | Hayır, kayıp yalnız 0,006 | ✅ Tamam |
| AB-7 | Sentetik çeşitlilik? | İlk tohumda UAP 0,35 → 0,51 | 🟡 6 eğitimin 3'ü |

### AB-1 · Neden VisDrone?

| Eğitim | 640 piksel | 1600 piksel |
|---|---|---|
| COCO, ince ayar yok | 0,136 | 0,298 |
| VisDrone ile ince ayarlı | **0,465** | **0,594** |

✅ İddia doğrulandı: VisDrone eğitimi 640 pikselde sonucu 3,4 katına çıkarır.

### AB-2 · Neden YOLO11?

| Model (50 tur, 640, tohum 42) | Test mAP50 | Taşıt | İnsan | Val mAP50 |
|---|---|---|---|---|
| YOLOv8n | 0,449 | 0,703 | 0,195 | **0,525** |
| YOLO11n | **0,452** | **0,705** | **0,198** | 0,524 |

❌ "YOLO11 daha doğru" iddiası **doğrulanmadı.** Seçim bakım ve güncellikle savunulmalı.

### AB-4 · Çözünürlük (n modeli, yalnız çıkarım boyutu değişti)

| Boyut | Taşıt | İnsan | İşlemci süresi |
|---|---|---|---|
| 512 | 0,659 | 0,156 | 47 ms |
| 640 | 0,723 | 0,207 | 75 ms |
| 960 | 0,796 | 0,309 | 120 ms |
| 1600 | **0,816** | **0,371** | 278 ms |

✅ 640'tan 1600'e çıkmak İnsan'a %79, Taşıt'a %13 kazandırır. (512'nin süresi ayrı oturumda ölçüldü.)

### AB-5 · HERIDAL — eğitimden önce bulunan sorun

| | Görüntü |
|---|---|
| Arşivdeki eğitim + doğrulama | 1.546 |
| Arşivdeki test | 101 |
| **Eğitimde neredeyse aynısı olan test görüntüsü** | **75** (65'i bayt bayt aynı) |
| Attığımız eğitim görüntüsü | 168 |
| Kalan eğitim görüntüsü | **1.378** |

> Ayıklamadan eğitseydik HERIDAL sonucu olduğundan yüksek çıkacaktı. **Eğitim yapılmadı**, bu yüzden
> "ek veri işe yaradı" ya da "yaramadı" denemez. TinyPerson kolu, kullanım şartları belirsiz olduğu
> için açılmadı.

### AB-6 · freeze + replay unutmayı önlüyor mu?

| Kol | freeze | replay | VisDrone testi | UAP | UAİ |
|---|---|---|---|---|---|
| İnce ayardan önce | | | 0,450 | 0 | 0 |
| A | yok | yok | 0,444 | **0,711** | **0,868** |
| B | 10 | yok | 0,446 | 0,585 | 0,753 |
| C | yok | var | 0,444 | 0,572 | 0,738 |
| D (planın önerisi) | 10 | var | 0,446 | 0,395 | 0,574 |

❌ "Replay'siz Taşıt ve İnsan çöker" beklentisi **doğrulanmadı.** Sebep: sentetik görüntülerin arka planı
zaten VisDrone'dur ve taşıtlarla insanlar etiketlidir. D, yeni sınıfları en kötü öğrenen koldur; bunun bir
kısmı replay kollarının yarı sayıda sentetik görüntü görmesindendir.

### AB-7 · Sentetik çeşitlilik (yarım)

| Eğitim verisi | Tohum | Kolay test UAP / UAİ | Zor test UAP / UAİ |
|---|---|---|---|
| v2, düz yapıştırma | 42 | 0,947 / 0,978 | 0,352 / 0,416 |
| v2, düz yapıştırma | 43 | 0,950 / 0,979 | 0,353 / 0,414 |
| v3, çeşitli | 42 | 0,548 / 0,543 | **0,508 / 0,740** |

Çeşitli veri zor testte daha iyi, kolay testte daha kötü. Üç eğitim daha bitmeden kesin sonuç yazılmamalı.
Planın v1 kolu (80 örnek) koşulmadı.

### Kabul kriterleri
- [ ] 7 ablasyonun hepsi koşuldu
- [x] `docs/ablasyon_veri_model.md`, birleşik tablo ve yorum
- [x] Tek değişkenli olmayan karşılaştırmalar açıkça işaretlendi
- [x] Tohum ve ayarlar kayıtlı
- [x] Negatif sonuçlar yazıldı (AB-2, AB-6)
- [ ] AB-5 ve AB-7 sonuçlarının karar tablosuna işlenmesi (AB-2 işlendi)

---

# 3. KALAN İŞLER

| Sıra | İş | Kimde | Tahmini süre |
|---|---|---|---|
| 1 | AB-7: kalan 3 eğitim | bilgisayar | ~30 dk |
| 2 | AB-2: YOLO11s, aynı ayar | bilgisayar | ~3 saat |
| 3 | AB-5: HERIDAL ile eğitim ve iki testte ölçüm | bilgisayar | ~2,5 saat |
| 4 | AB-3: YOLO11m | bilgisayar | kabaca 8–10 saat |
| 5 | A6: gerçek çekim ya da gerekçesi | **ekip** | bir gün |
| 6 | A4: model onayı | **Ferhan** | |
| 7 | Dalın GitHub'a gönderilmesi ve birleştirilmesi | **ekip** | |

---

# 4. KONTROL LİSTESİ

- [x] A1 — Etiketler düzeltildi, model yeniden eğitildi, etkisi ölçüldü
- [x] A2 — Üçlü bölünme var, dizi kesişimi yok
- [x] A3 — İnsan mAP ölçüldü ve belgelendi (hedef tutmadı)
- [x] A4 — 8 yapılandırma karşılaştırıldı, seçim gerekçeli
- [x] A5 — Bozulma modülü hazır
- [ ] A6 — 2.500 sentetik var, gerçek çekim denenmedi
- [x] A7 — Veri kartı hazır
- [ ] A8 — 3 tam, 3 kısmi, 1 eğitilmedi
- [x] Bütün testler geçiyor (205)
- [ ] Dal `master` ile birleşti
