# KİŞİ B — Sistem ve Güvenilirlik: Güncel Durum
## Görev görev: öncesi, yapılan, sonrası, kalan

**Rapor tarihi:** 30 Aralık 2026 · **Karşılaştırma:** 20 Aralık 2026 görev dosyası

**Rol:** projenin özgün katkısı (Y1 + Y2), deney altyapısı, odometri

> ■ yapıldı · □ yapılmadı.
> Orijinal görev dosyası (`03_KISI_B_Sistem_ve_Guvenilirlik.pdf`) değiştirilmedi; bu belge onun karnesidir.

---

# 1. ÖZET

| Görev | 20 Aralık | 30 Aralık | Durum |
|---|---|---|---|
| **B1** Süre ölçümü | yok | Her aşama ölçülüyor, yük %0,05 | ✅ Tamam |
| **B2** Kanıt vektörü (Y1) | yok | 13 gösterge, 3 grup, veritabanında | ✅ Tamam |
| **B3** Konformal kontrol (Y2) | yok | Hedef 0,10, gerçekleşen 0,073 | ✅ Tamam |
| **B4** Uçuş simülasyonu | yok | yok, karar da yazılmadı | ❌ Başlanmadı |
| **B5** Hipotezler H1–H4 | 0 / 4 | 4'ü koşuldu; H3 yalnız araç verisinde | 🟡 Kısmen |
| **B6** Odometri v2 | 16,66 m | 1,70 m (KITTI); İHA'da ölçüm yok | 🟡 Kısmen |
| **B7** Beş ablasyon | 0 / 5 | 3 tam, 2 kısmi | 🟡 Kısmen |
| **B8** İzlenebilirlik | kısmi | Karardan modele, ayara ve koda gidiliyor | ✅ Tamam |

**8 görevin 4'ü tamam, 3'ü kısmi, 1'i başlamadı.** Kısmi olanların hepsi dışarıdan veri bekliyor.

---

# 2. GÖREVLER

---

## ✅ B1 · Süre Ölçümü

### Öncesi
Yalnız deneyin toplam süresi tutuluyordu. Sunumdaki iki gösterge (karar gecikmesi, kare süresi) ölçülmüyordu.

### Yapılan
`timing.py` yazıldı, hattın her aşaması sarıldı, `kare_sure` tablosu ve `timing_report.py` eklendi.

### Sonrası — demo oturumu, 30 kare, işlemci, **dedektör kapalı** (30 Aralık ölçümü)

| Aşama | p50 (ms) | p95 (ms) |
|---|---|---|
| Kamera telafisi | 15,21 | 18,34 |
| Kalite | 4,78 | 7,22 |
| Odometri | 4,21 | 14,96 |
| Kanıt vektörü | 3,43 | 5,72 |
| **Toplam** | **27,50** | **42,98** |

> ⚠️ Tespit süresi bu tabloda **yoktur.** YOLO11n 1600 pikselde işlemcide 278 ms, GPU'da 33 ms ekler
> (A4 ölçümü). İlk kare, kütüphanelerin yüklenmesi yüzünden yaklaşık 2,3 saniye sürer.

### Kabul kriterleri
- [x] 30 karelik demoda bütün aşamalar ölçülüyor
- [x] Veritabanına yazılıp okunuyor, tablo üretiliyor
- [x] Ölçüm yükü < %2 (ölçülen: **%0,05**)
- [x] `tests/test_timing.py`

---

## ✅ B2 · Y1 — Kanıt Vektörü

### Öncesi
Göstergelerin bir kısmı modüllerde dağınık hesaplanıyordu; toplayan ve kaydeden katman yoktu.

### Sonrası
`reliability/evidence.py`: her karede 13 gösterge → 3 grup → not. Grubun puanı en kötü göstergesidir.

| Grup | Göstergeler |
|---|---|
| **Görüntü** | netlik, ışık/kontrast sapması, tespit güveni |
| **Geometri** | eşleşme sayısı, eşleşme oranı, izdüşüm hatası, hizalama hatası, nokta dağılımı, hedef desteği |
| **Takip** | iz yaşı, kimlik değişimi oranı, odometri sağlığı, ölçek kayması |

> Liste plandaki öneriden biraz farklıdır; sunumdaki 13'lük listeye uyar.

### Ayarın etkisi (görüntü grubu, ayarda kullanılmayan görüntülerde)

| | Başlangıç sınırları | Ayarlı sınırlar |
|---|---|---|
| Temiz karede yanlış uyarı | %31 | **%15** |
| Temiz kareyi "bulanık" sayma | %38 | **%10** |
| 1. seviye odak bulanıklığını yakalama | %100 | %85 |

Temiz karede yanlış uyarı yarıya indi; karşılığında hafif bozulmalar daha sık kaçıyor.

### Kabul kriterleri
- [x] 13 gösterge her karede kayıtlı; ölçülemeyenler nedeniyle birlikte yazılıyor
- [x] Eksik gösterge politikası belgeli
- [x] Demo oturumunda 30 kare için üretildi
- [x] `docs/kanit_vektoru.md`, `tests/test_evidence.py`

### Açık kalan
Geometri, takip ve tespit güveni sınırları hâlâ **başlangıç değeridir**; ayarlamak için video gerekir.

---

## ✅ B3 · Y2 — Konformal Risk Kontrolü

### Öncesi
Yoktu. Güven eşiği elle seçiliyordu.

### Yapılan
`reliability/conformal.py`: (n+1) düzeltmesi, Mondrian gruplama, çekim dizisi düzeyinde hesap.
Önce sentetik veride 1.000 tekrarla doğrulandı, sonra gerçek veride ölçüldü.

### Sonrası — sentetik doğrulama (hedef 0,10, 1.000 tekrar)

| Yöntem | Ortalama risk | Hedefi tutuyor mu |
|---|---|---|
| Ayarlanmış eşik (n = 30) | 0,1314 | ❌ hayır |
| **Konformal (n = 30)** | **0,0991** | ✅ evet |
| Kareleri bağımsız sayarsak | 0,1493 | ❌ hayır |
| **Uçuş düzeyinde hesap** | **0,0756** | ✅ evet |

![1.000 tekrarda gerçekleşen risk](../../konformal_dogrulama.png)

### Sonrası — gerçek veri (calib 30 dizi → test 31 dizi)

| Hedef risk | Test'te gerçekleşen | %95 aralık | Çekinme |
|---|---|---|---|
| 0,06 | 0,033 | 0,024–0,043 | %51 |
| **0,10** | **0,073** | 0,060–0,088 | %38 |
| 0,20 | 0,182 | 0,161–0,204 | %17 |

Eşiksiz risk 0,304 idi.

### Kabul kriterleri
- [x] Sentetik doğrulama: 1.000 tekrar
- [x] Gerçek kalibrasyon kümesinde eşik türetildi (0,480)
- [x] Test riski ≤ hedef (hedef 0,24'e kadar; 0,26–0,30'da en çok 0,004 aşıyor)
- [x] Risk–çekinme eğrisi
- [ ] **Mondrian'ın ZAYIF grupta tuttuğu gerçek veride gösterilemedi:** 6 dizi var, en az 9 gerekir
- [x] `docs/konformal_dogrulama.md`, `docs/konformal_gercek.md`, `tests/test_conformal.py`

### Sınırlar
- Garanti **ortalama** içindir, her uçuş için değil.
- Bozuk görüntüye taşınmaz: 4. ve 5. seviye hareket bulanıklığında risk 0,149 ve 0,173 oldu.
- Eşik yalnız **tespit** içindir. Gerçek iniş verisi olmadığı için iniş kararı eşiği yoktur.

---

## ❌ B4 · Uçuş Simülasyonu (Gazebo + PX4)

### Öncesi ve bugün
Yoktu, **hâlâ yok.** Kuruluma başlanmadı. Planın istediği GİT / GİTME kararı da yazılmadı.

### Yokluğunun bedeli

| Etkilenen | Nasıl |
|---|---|
| B5 / H3 | İHA uçuşunda sınanamadı, yalnız araç verisi var |
| B6 | İHA'da odometri ölçümü yok |
| B7 / AB-16 | IMU kolu koşulamadı |

### Seçenekler — ekip karar vermeli

| Seçenek | Kazanç | Bedel |
|---|---|---|
| **GİTME + Mid-Air** (önerilen) | Hazır İHA uçuşları, gerçek konum, IMU | Okul e-postasıyla başvuru ve şartların kabulü |
| GİT: Gazebo + PX4 | Kendi senaryomuz, kapalı döngü test | Planda 1,5–2 hafta, kurulum riski yüksek |
| İkisi de yok | Ek iş yok | H3 ve B6 yalnız araç verisiyle savunulur |

### Kabul kriterleri
- [ ] Kameralı araç uçuyor, görüntü alınıyor
- [ ] 3 senaryo ve kayıtları
- [ ] Kararın gerekçesi `docs/simulasyon_karari.md` dosyasında

---

## 🟡 B5 · Hipotezler H1–H4

### Öncesi
Hiçbiri koşulmamıştı; deney betiği yoktu.

### Yapılan
`run_experiment.py`, `experiment_h3.py` ve `plot_hypotheses.py` yazıldı. Kabul ölçütleri **koşudan önce**
ayar dosyasına yazıldı ve sonra değiştirilmedi.

### Sonrası

| Hipotez | Karar | Kanıt |
|---|---|---|
| **H1** Bozulma arttıkça mAP düşer, çekinme artar | 🟡 Kısmen | mAP 6/6 türde düştü, çekinme ölçütü 4/6 türde geçti |
| **H2** Tür fark eder | ✅ Doğrulandı | 5,1 kat fark (ölçüt 2 kat) |
| **H3** Kesinti süresi hatayı artırır | 🟡 Araç verisinde doğrulandı | 1,5 m → 17,5 m |
| **H4** Kalibrasyon riski tutturur | ✅ Doğrulandı | 0,304 → 0,073 |

#### H1 — temiz görüntüden en ağır bozulmaya

| Tür | mAP50, seviye 0 → 5 | Sonuç |
|---|---|---|
| Hareket bulanıklığı | 0,616 → 0,043 | geçti |
| JPEG | 0,616 → 0,185 | geçti |
| Sis | 0,616 → 0,385 | geçti |
| Düşük ışık | 0,616 → 0,416 | geçti |
| Odak bulanıklığı | 0,616 → 0,047 | geçmedi: çekinme 2. seviyede %100'e doydu |
| Gürültü | 0,616 → 0,021 | geçmedi: **hafif gürültü fark edilmiyor** |

![H1: bozulma seviyesi, başarı ve çekinme](../../hipotez_h1.png)

#### H3 — kesinti süresi (KITTI, 7 farklı başlangıç, ortanca hata)

| Süre | 1 sn | 2 sn | 3 sn | 4 sn | 5 sn | 6 sn |
|---|---|---|---|---|---|---|
| Taban | 1,5 m | 2,8 m | 4,0 m | 8,4 m | 13,5 m | 17,5 m |
| Yükseklikten ölçek | 0,6 m | 0,9 m | 1,3 m | 1,8 m | 2,2 m | **3,1 m** |

#### H4 — hedef ve gerçekleşen risk

| Yöntem | Hedef 0,05 | Hedef 0,10 | Hedef 0,20 |
|---|---|---|---|
| Kalibrasyonsuz | 0,304 ❌ aştı | 0,304 ❌ aştı | 0,304 ❌ aştı |
| Sabit 0,5 | 0,064 ❌ aştı | 0,064 ✅ tuttu | 0,064 ✅ tuttu |
| Doğrulamada ayarlı | 0,083 ❌ aştı | 0,139 ❌ aştı | 0,250 ❌ aştı |
| **Konformal** | **0,025** ✅ tuttu | **0,073** ✅ tuttu | **0,182** ✅ tuttu |

### Kabul kriterleri
- [x] Dört hipotez de koşuldu, sonuç dosyaları ve grafikler var
- [x] `docs/hipotez_sonuclari.md`, reddedilen kısımlar yazılı
- [x] Tekrarlanabilirlik: H3 ve 12 görüntülük H1/H2/H4 koşusu ikişer kez, birebir aynı (99 dakikalık tam koşu yinelenmedi)
- [ ] H3'ün İHA uçuşunda sınanması

> 🔴 **Sunumdaki H1–H4 bunlardan farklıdır.** Hangi listenin geçerli olduğuna ekip karar vermelidir.

---

## 🟡 B6 · Odometri v2

### Öncesi
GPS kesintisinde 16,66 m hata. Kök neden: tek kamera adımın yönünü verir, uzunluğunu vermez.

### Yapılan
1. Poz biriktirmedeki kod hatası düzeltildi: 16,66 → 15,14 m.
2. Bilinen kamera yüksekliği ve zemin düzleminden adım uzunluğu hesaplandı.
3. Zemin noktaları ayrı arandı. İlk denemede 150 adımın 143'ünde zemin bulunamamıştı ve 9,96 m'lik
   sonuç geçersiz sayıldı; düzeltmeden sonra başarısız adım 2'ye indi.

### Sonrası (KITTI, 90 kare GPS'li, 61 kare kesinti)

| Yöntem | GPS varken | Kesintide |
|---|---|---|
| 20 Aralık raporu | 0,70 m | 16,66 m |
| Hata düzeltmesinden sonra | 0,63 m | 15,14 m |
| **Yükseklikten ölçek** | **0,33 m** | **1,70 m** |

![Gerçek yol ve kestirim](../../vo_kitti_sample_trajectory_olcekli.png)

Kesinti 60, 75, 105 ve 120. karede başlatılınca hata 1,69–3,14 m arasında kaldı (taban 12–14 m).

### Kabul kriterleri
- [ ] Mid-Air ya da Gazebo üzerinde ölçüm
- [x] En az bir ölçek kurtarma yöntemi
- [x] Önce / sonra tablosu
- [x] `docs/odometri_v2.md`

### Kalan
İHA uçuşu ve IMU için **Mid-Air** gerekir. ORB-SLAM3 WSL2'de denenmedi. İHA'da yükseklik her karede
ölçülmeli ve zemin düz olmayabilir; %10 yükseklik hatası yolda yaklaşık %10 hata demektir.

---

## 🟡 B7 · Güvenilirlik Ablasyonları

| Deney | Soru | Sonuç | Durum |
|---|---|---|---|
| AB-12 | Neden konformal? | Hedef 0,10: val ayarlı 0,139, konformal 0,073 | ✅ Tamam |
| AB-13 | Mondrian gerekli mi? | Gerçek veride yararı gösterilemedi | ✅ Negatif |
| AB-14 | Neden Laplacian? | Temizde en iyi, gürültüde en kötü | ✅ Tamam |
| AB-15 | Kanıt vektörü bilgi taşıyor mu? | 13 göstergenin 3'üyle: ek bilgi yok | 🟡 Video gerekir |
| AB-16 | Ölçek kurtarma? | 15,14 m → 1,70 m | 🟡 IMU kolu yok |

### AB-12 · Neden konformal?

| Hedef 0,10 | Test riski | Çekinme | 200 bölmede hedefi aşan |
|---|---|---|---|
| Sabit 0,5 | 0,064 | %40 | %0 |
| Doğrulamada ayarlı | **0,139** | %24 | ölçülmedi |
| Calib'de ayarlı, düzeltmesiz | **0,103** | %31 | **%52** |
| **Konformal** | 0,073 | %38 | %2,5 |

"Sabit 0,5 tutturamaz" beklentisi bu hedefte **doğrulanmadı**, hedef 0,05'te doğrulandı. MC-dropout kolu
koşulmadı: YOLO11 algılama ağında dropout katmanı yoktur.

### AB-14 · Bulanıklık ölçütü (AUC, 1,0 kusursuz)

| Durum | Laplacian | Tenengrad | Brenner | FFT |
|---|---|---|---|---|
| Hafif odak bulanıklığı | **0,957** | 0,797 | 0,820 | 0,829 |
| Hafif hareket bulanıklığı | **0,947** | 0,837 | 0,852 | 0,868 |
| Odak + hafif gürültü | 0,854 | 0,932 | 0,915 | **0,944** |

"Üstelik en ucuz" iddiası doğrulanmadı: Brenner daha hızlı ölçüldü (11 ms'ye karşı 26 ms).

### AB-15 · Kanıt vektörü (AUC)

| Girdi | Tespit yanlış mı? | Kare kötü mü? |
|---|---|---|
| Yalnız model güveni | **0,865** | **0,796** |
| Güven + görüntü göstergeleri | 0,853 | 0,767 |
| Güven + tek görüntü puanı | 0,863 | 0,756 |

> **Raporda "kanıt vektörü hatayı daha iyi kestirir" denemez.** Kalan 10 gösterge sınanmadı.

### Kabul kriterleri
- [ ] 5 ablasyonun hepsi eksiksiz (AB-15 ve AB-16 kısmi)
- [x] `docs/ablasyon_guvenilirlik.md`, tablo ve yorum
- [x] Negatif sonuçlar yazıldı

---

## ✅ B8 · İzlenebilirlik

### Öncesi
Karardan modele ve ayara giden bağ eksikti.

### Sonrası
Her oturuma model özeti, ayar özeti, git sürümü, tohum ve ortam yazılıyor. Bir karardan geriye gitmek için
`trace_decision.py` yeterli: gözlem → kare → oturum → koşu. Demo iki kez koşuldu, çıktı birebir aynı çıktı.

### Kabul kriterleri
- [x] Herhangi bir karardan model, ayar ve kod sürümü bulunuyor
- [x] `tests/test_traceability.py`

> Değişiklik yapılmış ama commit'lenmemiş kodla üretilen sonuçta yalnız **değişiklik olduğu** görünür.
> Rapora girecek sonuçlar temiz koddan üretilmelidir.

---

# 3. KALAN İŞLER

| Sıra | İş | Neyi açar | Kimde |
|---|---|---|---|
| 1 | **B4 kararı** | B4 kapanır, Mid-Air yolu netleşir | ekip |
| 2 | **Mid-Air** başvurusu ve indirme | B5, B6, AB-16 | ekip başvurur |
| 3 | İHA'da odometri ve H3 | B5 ve B6 kapanır | Mid-Air gelince |
| 4 | IMU tümleştirme | AB-16 kapanır | Mid-Air gelince |
| 5 | **Etiketli video** | AB-15, geometri ve takip sınırları | ekip |
| 6 | H1–H4 listesinin seçimi | rapor ve sunum | ekip |
| 7 | Dalın GitHub'a gönderilmesi | yedek ve sürekli entegrasyon | ekip izni |

---

# 4. KONTROL LİSTESİ

- [x] B1 — Süre ölçümü, yük %0,05
- [x] B2 — 13 gösterge toplanıyor, 3 gruba iniyor
- [x] B3 — Konformal çalışıyor, garanti sınandı
- [ ] B4 — Simülasyon yok, karar yazılmadı
- [ ] B5 — H1, H2, H4 tamam; H3 yalnız araç verisinde
- [ ] B6 — KITTI'de ölçüldü, İHA'da ölçülmedi
- [ ] B7 — 3 tam, 2 kısmi
- [x] B8 — İzlenebilirlik
- [x] Bütün testler geçiyor (205)
- [ ] Dal `master` ile birleşti

---

**Son not:** 20 Aralık'ta bu dosya "iki modül olmadan proje çalışan bir YOLO uygulaması olarak kalır"
diyordu. İkisi de yazıldı ve gerçek veride ölçüldü. Kalan eksik kod değil, **uçuş verisidir.**
