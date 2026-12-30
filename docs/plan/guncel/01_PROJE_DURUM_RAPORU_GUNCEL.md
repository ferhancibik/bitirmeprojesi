# PROJE DURUM RAPORU — GÜNCEL
## Hava Aracı Görüntülerinden Çok Görevli Algılama ve Konum Kestirimi

**Rapor tarihi:** 30 Aralık 2026

**Önceki rapor:** 20 Aralık 2026 (`9f87b58`)

**Dal:** `sistem/guvenilirlik-katmani` (yalnız yerelde; GitHub'a gönderilmedi, `master` ile birleşmedi)

**Amaç:** 20 Aralık'tan bu yana ne yapıldı, ne yapılmadı, sayılar nasıl değişti

> Bu belgedeki ölçümler depodaki sonuç dosyalarından alınmıştır.
> "Kaba tahmin" yazan yüzdeler ölçüm değil, değerlendirmedir.

---

# 1. YÖNETİCİ ÖZETİ

## Tek paragrafta
20 Aralık'ta mimari hazırdı ama özgün katkı yazılmamıştı, test seti yoktu ve model eksik etiketle
eğitilmişti. Bugün **güvenilirlik katmanı çalışıyor ve gerçek veride ölçüldü**, ayrı bir test kümesi var,
model düzeltilmiş etiketle yeniden eğitildi ve GPS kesintisindeki konum hatası araç verisinde
15,14 metreden 1,70 metreye indi. **Kalan boşluklar:** İHA uçuşunda ölçüm yok, gerçek UAP/UAİ görüntüsü
yok, uçuş simülasyonuna başlanmadı ve dört eğitim deneyi tamamlanmadı.

## 16 görevin durumu

| Durum | Sayı | Görevler |
|---|---|---|
| ✅ Tamamlandı | **10** | A1, A2, A3, A4, A5, A7, B1, B2, B3, B8 |
| 🟡 Kısmen | **5** | A6, A8, B5, B6, B7 |
| ❌ Başlanmadı | **1** | B4 |

> "Tamamlandı" görevin işinin bittiğini söyler, her hedefin tuttuğunu değil. A3'te İnsan mAP50 hedefi
> (0,55) **tutmadı**; plan bu durumda yazılı analizi kabul ediyordu ve analiz yazıldı. A4'ün önerisi
> Ferhan'ın onayını bekliyor.

## Öncesi ve sonrası — ana sayılar

| Konu | 20 Aralık | 30 Aralık |
|---|---|---|
| Kaynak kod | 19 modül, 2.480 satır | **29 modül, 3.815 satır** |
| Birim testi | 70 | **205**, hepsi geçiyor |
| Ayrı test kümesi | yok | **1.037 görüntü, 31 çekim dizisi** |
| Model etiketi | Taşıt'ın yaklaşık %20'si eksik | düzeltilmiş (val 38.759 kutu) |
| Test mAP50, Taşıt / İnsan | ölçülemiyordu | **0,838 / 0,398** |
| Y1 kanıt vektörü | yok | 13 gösterge, her karede kayıtlı |
| Y2 konformal kontrol | yok | hedef risk 0,10, **gerçekleşen 0,073** |
| GPS kesintisi hatası (KITTI) | 16,66 m | **1,70 m** (aynı dizi, araç verisi) |
| Hipotezler H1–H4 | hiçbiri koşulmamış | dördü de koşuldu; H3 yalnız araç verisinde |
| Ablasyonlar (A8 ve B7) | 0 / 12 | 6 tam, 5 kısmi, 1 eğitilmedi |
| Süre ölçümü | yok | kare başına her aşama |
| İzlenebilirlik | kısmi | karar → model, ayar, kod sürümü |

> ⚠️ Eski rapordaki **0,589 mAP50 ile yeni sayılar yan yana konamaz.** O sayı doğrulama kümesinde ve eski,
> eksik etiketlerle ölçülmüştü. Etiket düzeltmesinin gerçek etkisi ayrı bir deneyle ölçüldü (Bölüm 5.2).

## Olgunluk tablosu (kaba tahmin)

| Alan | 20 Aralık | 30 Aralık | Gerekçe |
|---|---|---|---|
| Mimari ve modüler yapı | %85 | %90 | 10 yeni modül, hat bağlantıları tamam |
| Birim testleri | %80 | %90 | 70 → 205 test |
| Veri hattı | %60 | %85 | Bölme, veri kartı ve özetler var; ek veri eğitimde değil |
| Tespit modeli | %55 | %80 | v3 modeli; İnsan hedefi tutmadı |
| Takip | %70 | %70 | Hâlâ **nicel ölçülmedi** |
| İniş kararı | %70 | %75 | Kod hatası düzeltildi; gerçek veri yok |
| Odometri | %40 | %70 | Ölçek kurtarma çalışıyor; İHA'da ölçülmedi |
| Referans eşleştirme | %70 | %70 | Değişmedi |
| **Güvenilirlik (Y1+Y2)** | **%0** | **%85** | Çalışıyor ve ölçüldü; bazı eşikler video bekliyor |
| Deney altyapısı | %20 | %85 | H1–H4 koşuldu |
| Simülasyon (uçuş) | %0 | %0 | Başlanmadı |
| Belgeleme | %80 | %90 | Her deneyin kendi belgesi var |

---

# 2. SİSTEM NE YAPIYOR?

| # | Görev | Modül | 20 Aralık'tan beri değişen |
|---|---|---|---|
| 1 | **Nesne tespiti** — Taşıt, İnsan | `detection/` | Yeni model, 1600 piksel, isteğe bağlı parçalı çıkarım |
| 2 | **Hareket analizi** | `tracking/` | Kanıt göstergeleri eklendi |
| 3 | **İniş alanı** — UAP / UAİ | `landing/` | İzleme hatası düzeltildi, yetersiz kanıtta çekinme |
| 4 | **Konum kestirimi** — GPS yokken | `odometry/` | İki hata düzeltildi, bilinen yükseklikten ölçek |
| 5 | **Referans eşleştirme** | `reference_matching/` | Kanıt göstergesi eklendi |

## Özgün bilimsel iddia — artık kodda

> Sistem sadece cevap vermiyor; **cevabına ne kadar güvenilebileceğini de ölçüyor**
> ve güvenemediğinde **karar vermekten çekiniyor.**

- **Y1 — kanıt vektörü:** her kareden 13 gösterge → 3 grup (görüntü, geometri, takip) → İYİ / ORTA / ZAYIF
- **Y2 — konformal risk kontrolü:** istenen hata oranından eşik türetir, kanıt yetmezse çekinir

---

# 3. KOD TABANI

## 3.1 Yeni modüller

| Modül | Satır | Ne yapıyor | Görev |
|---|---|---|---|
| `reliability/evidence.py` | 238 | 13 göstergeli kanıt vektörü | B2 |
| `reliability/conformal.py` | 156 | Konformal eşik, Mondrian gruplama | B3 |
| `pipeline/persistence.py` | 133 | Kare sonuçlarını veritabanına yazma | B1, B2 |
| `data_splits.py` | 99 | Çekim dizisi düzeyinde bölme | A2 |
| `provenance.py` | 90 | Koşu kimliği: model, ayar, kod özeti | B8 |
| `odometry/ground_scale.py` | 70 | Zemin düzleminden ölçek | B6 |
| `degradation.py` | 67 | 6 tür × 6 seviye bozulma üretimi | A5 |
| `reliability/detection_risk.py` | 59 | Tespit riskinin hesabı | B3 |
| `timing.py` | 48 | Aşama süreleri | B1 |
| `detection/tiling.py` | 37 | Parçalı çıkarım | A3 |

Büyüyen mevcut modüller: `session_runner.py` 246 → 382, `db.py` 177 → 243,
`visual_odometry.py` 158 → 225, `detector.py` 127 → 152 satır.

## 3.2 Veritabanı: 7 → 10 tablo

| Yeni tablo | İçerik |
|---|---|
| `kare_sure` | Kare başına aşama süreleri (ms) |
| `kanit_vektoru` | 13 gösterge, grup puanları, not, eksik nedeni |
| `kosu_kimligi` | Model ve ayar özeti, git sürümü, tohum, ortam |

## 3.3 Testler

| | 20 Aralık | 30 Aralık |
|---|---|---|
| Test dosyası | 14 | **30** |
| Test sayısı | 70 | **205** |
| Test kodu | 924 satır | 1.938 satır |
| Sürekli entegrasyon | yok | iş akışı yazıldı (Ubuntu + Windows) |

> ⚠️ Sürekli entegrasyon dosyası hazır ama dal GitHub'a gönderilmediği için **orada hiç çalışmadı.**
> `teknofest_client.py` gerçek yarışma sunucusuyla hâlâ sınanmadı.

## 3.4 Çalışırken bulunan ve düzeltilen hatalar

| Hata | Etkisi | Durum |
|---|---|---|
| Odometride poz biriktirme ve kesinti sonrası hizalama | KITTI kesinti hatası 16,66 m çıkıyordu | ✅ Düzeltince 15,14 m |
| İniş alanı izleme ilişkilendirmesi | Kutu birkaç piksel oynayınca alanın kimliği kayboluyor, "inilebilir" onayı gelmiyordu | ✅ Düzeltildi, testi var |
| Bulanıklık eşiği (0,01) çok sıkıydı | Temiz karelerin %38'i "bulanık" sayılıyordu | ✅ 0,0038 ile %10 |
| Gürültü ve JPEG izi netlik sanılıyordu | Bozuk kare iyi puan alıyordu | ✅ Düzeltme çarpanı eklendi |
| 300 kutu sınırı kalabalıkta doluyordu | İnsanlar kesiliyordu | ✅ 1.000'e çıkarıldı |

---

# 4. VERİ ENVANTERİ

## 4.1 Bölünme — öncesi ve sonrası

| Küme | 20 Aralık | 30 Aralık | Kullanım |
|---|---|---|---|
| train | 6.471 (diskten silinmişti) | 6.471 görüntü, 208 dizi | eğitim |
| val | 548 | 548 görüntü, 76 dizi | model ve ayar seçimi |
| calib | ❌ yok | **573 görüntü, 30 dizi** | yalnız konformal eşik |
| test | ❌ yok | **1.037 görüntü, 31 dizi** | yalnız son ölçüm |

Calib ve test, birbirleriyle ya da eğitimle hiçbir çekim dizisi veya birebir aynı görüntü paylaşmaz.

> ⚠️ **İki dengesizlik raporda yazılmalı.** Test'in %49,8'i tek dizidir (`9999938`), calib'in %60,2'si
> tek gece dizisidir. Resmî train ve val de 24 dizi paylaşır, bu yüzden val sayıları iyimser olabilir.

## 4.2 Etiketler

| Bölüm | Eski kural | Düzeltilmiş | Eklenen |
|---|---|---|---|
| train | 295.020 kutu | **343.205** | 48.185 |
| val | 31.009 kutu | **38.759** | 7.750 |

## 4.3 UAP / UAİ — hâlâ en kırılgan nokta

| | 20 Aralık | 30 Aralık |
|---|---|---|
| Sentetik görüntü | 400 (v2) | **2.500** (v3: 2.000 / 200 / 300) |
| Çeşitlilik | düz yapıştırma | perspektif, gölge, örtülme, hava koşulu |
| Ayrı test | yok | 300 görüntü, arka planı yalnız test dizilerinden |
| **Gerçek görüntü** | **0** | **0** |

> 🔴 Bu sınıflar için hiçbir sayı "saha başarısı" olarak sunulamaz.

## 4.4 HERIDAL — hazır, eğitimde kullanılmadı

8,3 GB'lik arşiv indirildi, MD5 özeti doğrulandı. **Veri kümesinde ciddi bir sızıntı bulundu:**
101 test görüntüsünün **75'inin** eğitim kümesinde neredeyse aynısı var. Testi koruduk, benzeyen 168 eğitim
görüntüsünü attık; geriye 1.378 görüntü (2.865 parça, 2.522 insan kutusu) kaldı.

---

# 5. MODEL DURUMU

## 5.1 Sistemdeki model

| | 20 Aralık | 30 Aralık |
|---|---|---|
| Dosya | `yolov10n.pt` (adı yanıltıcı) | `yolo11n_visdrone_v3.pt` |
| Mimari | YOLO11n | YOLO11n |
| Etiket | eksik | düzeltilmiş |
| Sınıf | Taşıt, İnsan | Taşıt, İnsan, UAP, UAİ |
| Çıkarım boyutu | 640 | **1600** |
| Eğitim yeri | Colab T4 | yerel RTX 3050 Ti |

### Test sonucu (1.037 görüntü, IoU 0,5)

| mAP50 | v2 model, 640 piksel | v3 model, 1600 piksel |
|---|---|---|
| Taşıt | 0,722 | **0,838** |
| İnsan | 0,214 | **0,398** |
| İnsan, `9999938` dizisi | 0,074 | 0,231 |
| İnsan, kalan 30 dizi | 0,381 | **0,601** |

**İnsan hedefi (0,55) bütün testte tutmadı.** Test'in yarısı olan `9999938` dizisinde yayaların ortanca
boyutu 1600 pikselde bile yaklaşık 9 pikseldir, modelin en ince ızgarası ise 8 pikseldir. Kalan 30 dizide
0,601 ile hedef aşılır. Raporda iki sayı **birlikte** verilmelidir.

## 5.2 Etiket düzeltmesinin gerçek etkisi

Eski model dosyası elde olmadığı için aynı model iki etiketle yeniden eğitildi (50 tur, 640 piksel, tohum 42)
ve ikisi de düzeltilmiş etiketlerle ölçüldü.

| Test mAP50 | Eski etiketle eğitim | Düzeltilmiş etiketle eğitim | Fark |
|---|---|---|---|
| Taşıt | 0,650 | **0,705** | **+0,055** |
| İnsan | **0,218** | 0,198 | −0,019 |
| Ortalama | 0,434 | **0,452** | +0,018 |

> **Rapora girecek bulgu:** etiket şemasında hata bulundu, şartnameden doğrulandı, düzeltildi ve etkisi
> ölçüldü. İnsan'daki küçük düşüş de yazılmalı; nedeni sınanmadı. Tek tohumdur.

## 5.3 Hız

| Ayar | İşlemci (i7-12700H) | GPU (RTX 3050 Ti) | Test mAP50 |
|---|---|---|---|
| n, 640 | 75 ms | 27 ms | 0,465 |
| n, 960 | 120 ms | 29 ms | 0,552 |
| n, 1600 | 278 ms | 33 ms | 0,594 |
| s, 1600 | 645 ms | 50 ms | 0,625 |

**İşlemcide hiçbir ayar 33 ms bütçesine sığmaz.** Gerçek zamanlı kullanım GPU ister. Süreler düşük güven
tabanıyla ölçüldü, göreli okunmalıdır.

![Doğruluk ve süre dengesi](../../ablasyon_pareto.png)

---

# 6. GÜVENİLİRLİK KATMANI (Y1 + Y2)

## 6.1 Konformal kontrolün sonucu

Hedef: "En fazla %10 hatalı karar kabul ederim."

| Eşik nasıl seçildi | Test riski | Çekinme | Hedef 0,10 |
|---|---|---|---|
| Eşiksiz (güven > 0,25) | 0,304 | %0 | ❌ aştı |
| Doğrulama kümesinde ayarlı | 0,139 | %24 | ❌ aştı |
| Sabit 0,5 | 0,064 | %40 | ✅ tuttu |
| **Konformal** | **0,073** | %38 | ✅ tuttu |

> Sabit 0,5 burada şans eseri uygundur: hedef 0,05 olunca aşar (0,064). Konformal, denenen üç hedefi de
> (0,05 / 0,10 / 0,20) tutan tek yöntemdir. **Bedeli çekinmedir.**

![Risk ve çekinme eğrisi](../../risk_cekinme.png)

## 6.2 Kanıtlanamayanlar — dürüstçe

- **Kanıt vektörü hatayı daha iyi kestirmedi.** Fotoğrafta ölçülebilen 3 gösterge, yalnız model güvenine
  göre AUC'yi artırmadı (0,865'e karşı 0,853). Kalan 10 gösterge etiketli video ister.
- **Mondrian gruplamanın yararı gerçek veride gösterilemedi.** ORTA ve ZAYIF gruplarında 5 ve 6 dizi var,
  en az 9 gerekir; sistem bu gruplarda hep çekinir. Yarar yalnız sentetik deneyde görüldü.
- Risk yalnız **yanlış tespiti** sayar, kaçırılan nesneyi saymaz.

---

# 7. HİPOTEZLER

| Hipotez (iş planındaki) | Karar | Sayı |
|---|---|---|
| **H1** Bozulma arttıkça mAP düşer, çekinme artar | 🟡 Kısmen doğrulandı | mAP 6/6 türde, çekinme 4/6 türde |
| **H2** Bozulmanın türü fark eder | ✅ Doğrulandı | en zararlı tür en zararsızın 5,1 katı |
| **H3** Kesinti uzadıkça konum hatası artar | 🟡 Araç verisinde doğrulandı | 1 sn'de 1,5 m, 6 sn'de 17,5 m |
| **H4** Kalibrasyon hedef riski tutturur | ✅ Doğrulandı | 0,304 → 0,073 |

> 🔴 **Ekip kararı gerekiyor:** sunumdaki H1–H4 bunlardan farklıdır. Buradaki sonuçlar sunumdaki H1, H2 ve
> H4'ü sınamaz. Hangi liste geçerliyse rapor ve sunum ona göre düzeltilmelidir.

---

# 8. ODOMETRİ

| Yöntem (KITTI, 151 kare) | GPS varken | GPS kesintisinde |
|---|---|---|
| 20 Aralık raporu | 0,70 m | 16,66 m |
| Kod hatası düzeltildikten sonra | 0,63 m | 15,14 m |
| **Bilinen yükseklikten ölçek** | **0,33 m** | **1,70 m** |

![Kesinti süresi ve hata](../../hipotez_h3.png)

**Sınır:** tek ve kısa bir **araç** dizisidir. İHA uçuşunda ölçüm yapılmadı; IMU ve ORB-SLAM3 denenmedi.

---

# 9. ESKİ RAPORDAKİ KUSURLAR NE OLDU?

| Kusur (20 Aralık) | Bugün | Açıklama |
|---|---|---|
| 1 · Model eksik etiketle eğitilmiş | ✅ Çözüldü | Yeniden eğitildi, etkisi ölçüldü |
| 2 · `visdrone_val_smoketest` bayat | ✅ Çözüldü | Kullanımdan kalktı; yerine düzeltilmiş `visdrone_real` |
| 3 · Test seti yok | ✅ Çözüldü | 1.037 görüntü, dizi düzeyinde ayrık |
| 4 · Y1 + Y2 kodda yok | ✅ Çözüldü | Yazıldı, test edildi, gerçek veride ölçüldü |
| 5 · Süre ölçümü yok | ✅ Çözüldü | Ölçüm yükü %0,05 |
| 6 · Bozulma üretimi yok | ✅ Çözüldü | 6 tür × 6 seviye |
| 7 · Takip nicel ölçülmemiş | ❌ **Duruyor** | MOTA / IDF1 için etiketli video gerekir |
| 8 · FR_021 inceleme arayüzü | ❌ **Duruyor** | Depoda yok |
| 8 · NFR_006 veri ayrımı | ✅ Çözüldü | A2 |
| 8 · NFR_007 izlenebilirlik | ✅ Çözüldü | B8 |
| 8 · NFR_010 lisans envanteri | 🟡 Kısmi | Envanter var; VisDrone'un yazılı lisansı bulunamadı |

**11 maddenin 8'i çözüldü, 1'i kısmi, 2'si duruyor.**

---

# 10. NE KALDI?

## 10.1 Eğitim işleri (veri hazır, bilgisayar zamanı gerekiyor)

| İş | Nerede kaldı | Tahmini süre |
|---|---|---|
| AB-7 sentetik çeşitlilik | 6 eğitimin 3'ü bitti | ~30 dk |
| AB-2 / AB-3 YOLO11s (aynı ayar) | başlamadı | ~3 saat |
| AB-5 HERIDAL eğitimi | veri hazır | ~2,5 saat |
| AB-3 YOLO11m | başlamadı | kabaca 8–10 saat, denenmedi |

Eğitim 30 Aralık'ta kullanıcı isteğiyle durduruldu.

## 10.2 Ekipten beklenenler

| Ne | Hangi görevi açar |
|---|---|
| **Mid-Air** verisi (okul e-postasıyla istenir, şartları ekip kabul eder) | B5 (H3), B6, B7 (AB-16 IMU) |
| **Etiketli video** | B7 (AB-15), takip ölçümü |
| **UAP/UAİ fotoğrafı** (en az 50 kare) ya da çekilmeyeceğinin gerekçesi | A6 |
| **B4 kararı:** simülasyon yapılacak mı? | B4 |
| **A4 onayı** (Ferhan) | model seçimi kesinleşir |
| **H1–H4 seçimi** | rapor ve sunum tutarlılığı |
| **Deponun lisansı** (Ultralytics AGPL-3.0) | NFR_010 |
| **GitHub'a gönderme ve birleştirme izni** | bütün işler şu an tek bilgisayarda |

> 🔴 **En acil risk:** 30 Aralık'a kadarki bütün çalışma yalnız bir bilgisayarda duruyor. Bilgisayar
> bozulursa kaybolur. Dalın GitHub'a gönderilmesi bu riski kapatır.

---

# 11. RİSK DEĞERLENDİRMESİ

| Risk | 20 Aralık | Bugün |
|---|---|---|
| GPU bulunamaması | Orta | ✅ Kapandı: yerel RTX 3050 Ti ile eğitiliyor |
| Konformal garantinin tutmaması | Düşük | ✅ Ölçüldü, temiz testte tuttu |
| Alan kayması | Orta | Açık: HERIDAL eğitimi yapılmadı |
| İnsan mAP hedefi | Orta | Gerçekleşti: tutmadı, nedeni ölçüldü |
| UAP/UAİ gerçek veri | Yüksek | 🔴 Hâlâ açık |
| Simülasyonun uzaması | Yüksek | 🔴 Başlanmadı; karar bekliyor |
| Çalışmanın yedeksiz olması | yazılmamıştı | 🔴 **Yeni:** dal gönderilmedi |

---

# 12. SAVUNMADA SÖYLENECEKLER

| Deme | De |
|---|---|
| "mAP'ı 0,589'dan yükselttim" | "O sayı eski etiketle ve val'deydi. Aynı koşulda ölçtüm: Taşıt +0,055" |
| "YOLO11 daha doğru olduğu için seçtim" | "YOLOv8n ile fark 0,003; seçim bakım ve güncellik gerekçeli" |
| "33 ms'ye yalnız nano sığıyor" | "İşlemcide hiçbiri sığmıyor, GPU gerekiyor" |
| "freeze ve replay unutmayı önlüyor" | "Ölçtüm, bu veride gerek çıkmadı" |
| "Konformal her uçuşta %10'u garanti eder" | "**Ortalama** risk en çok %10; test'te 0,073 ölçtüm" |
| "Odometriyi İHA'da düzelttim" | "Araç verisinde 15,14 m'den 1,70 m'ye indi; İHA'da ölçmedim" |
| "UAP'ta başarı %90" | "Yalnız sentetik; gerçek örneğim sıfır" |

**S: "Test setin nerede?"**
> *"1.037 görüntü, 31 çekim dizisi. Eğitimle hiçbir dizi paylaşmıyor. Ayarı doğrulama kümesinde seçtim,
> testi yalnız raporlamak için kullandım. Yarısı tek diziden geldiği için iki sonucu ayrı veriyorum."*

**S: "Kanıt vektörün gerçekten işe yarıyor mu?"**
> *"Fotoğrafta ölçebildiğim üç gösterge model güvenine ek bilgi katmadı, bunu yazdım. Geometri ve takip
> göstergeleri için etiketli video gerekiyor."*

---

# 13. SONUÇ

> **20 Aralık:** sağlam bir mühendislik iskeleti var, bilimsel katkı henüz eklenmemiş.
> **30 Aralık:** bilimsel katkı çalışıyor ve ölçüldü; eksik olan gerçek uçuş verisi ve ekip kararları.

Ayrıntılar: `02_KISI_A_Veri_ve_Model_GUNCEL.pdf` ve `03_KISI_B_Sistem_ve_Guvenilirlik_GUNCEL.pdf`.
