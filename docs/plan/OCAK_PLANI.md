# OCAK PLANI — Teslim Sonrası Durum ve Kalan İş

**Tarih:** 31 Aralık 2026
**Girdi:** `Desktop/bitirmesonuç/` — 4 PDF + `bitirme.bundle` (33 yeni commit) + `yolo11n_visdrone_v3.pt`
**Bu belge:** gelen teslimin bağımsız doğrulaması, ekibin göremediği bulgular ve kalan işin sırası.

---

# 0. BİR BAKIŞTA

| | |
|---|---|
| Gelen iş | **33 commit, 138 dosya, 57.717 satır** |
| 16 görevin durumu | 10 tamam · 5 kısmi · 1 başlanmadı |
| Testler | **205/205 geçiyor** (temiz klonda kendim koşturdum) |
| Birleşme riski | **Yok** — temiz ileri sarma, çakışma imkânsız |
| En kritik açık | Sunumun H1 ve H4'ü **hiç ölçülmedi** — ikisi de Ferhan'ın görevinde |
| En acil risk | 33 commit **tek bilgisayarda**, yedeği yok |

> **Özet yargı:** arkadaşların işi iddia ettiklerinden daha iyi. Rapor dürüst, sayılar tutuyor,
> kod çalışıyor. Kalan boşlukların çoğu **Ferhan'ın masasında** — karar ve dört deney.

---

# 1. GELEN TESLİM — NE GELDİ

## 1.1 Paket içeriği

| Dosya | Boyut | Ne |
|---|---|---|
| `bitirme.bundle` | 13,9 MB | `sistem/guvenilirlik-katmani` dalı, **tam geçmiş** |
| `yolo11n_visdrone_v3.pt` | 5,5 MB | Yeniden eğitilmiş model, **4 sınıf** |
| `01_PROJE_DURUM_RAPORU_GUNCEL.pdf` | 442 KB | Güncel durum |
| `02_KISI_A_Veri_ve_Model_GUNCEL.pdf` | 1,0 MB | A'nın görev görev raporu |
| `03_KISI_B_Sistem_ve_Guvenilirlik_GUNCEL.pdf` | 384 KB | B'nin görev görev raporu |
| `04_KURULUM_REHBERI.pdf` | 149 KB | Kurulum |

## 1.2 Kodda ne oluştu

| Alan | 20 Aralık | 31 Aralık |
|---|---|---|
| Kaynak modül | 19 modül / 2.480 satır | **29 modül / 3.815 satır** |
| Birim testi | 70 | **205** |
| Ayrı test kümesi | **yok** | 1.037 görüntü / 31 dizi |
| Y1 kanıt vektörü | **yok** | `reliability/evidence.py` — 13 gösterge |
| Y2 konformal | **yok** | `reliability/conformal.py` — ölçüldü |
| Süre ölçümü | yok | `timing.py` — yük %0,05 |
| İzlenebilirlik | kısmi | `provenance.py` — karar → model + ayar + kod |
| Bozulma üretici | yok | `degradation.py` — 6 tür × 6 seviye |
| Parçalı çıkarım | yok | `detection/tiling.py` (FR_006) |
| Ölçek kurtarma | yok | `odometry/ground_scale.py` |
| Sürekli entegrasyon | yok | `.github/workflows/test.yml` (Ubuntu + Windows) |

## 1.3 Ölçülen ana sayılar

| Ölçü | Değer | Not |
|---|---|---|
| Test mAP50 — Taşıt | **0,838** | 28.504 kutu |
| Test mAP50 — İnsan | **0,398** | 20.999 kutu, hedef 0,55 tutmadı |
| Sentetik test — UAP / UAİ | 0,895 / 0,962 | **yalnız sentetik** |
| Konformal, hedef 0,10 | gerçekleşen **0,073** | çekinme %38 |
| GPS kesintisi (KITTI) | 16,66 m → **1,70 m** | aynı dizi, araç verisi |
| Model | 960 px eğitim, 1600 px çıkarım | 20 epoch, 27 Aralık |

---

# 2. BAĞIMSIZ DOĞRULAMA — KENDİM NEYİ ÖLÇTÜM

Raporu olduğu gibi kabul etmedim. Şunları ayrıca koşturdum:

| # | Ne denetledim | Sonuç |
|---|---|---|
| 1 | Bundle bütünlüğü (`git bundle verify`) | ✅ Sağlam, tam geçmiş |
| 2 | **205 test, boş bir klonda** | ✅ 205/205 geçti, 21 sn — veri gerektirmiyor |
| 3 | **Konformal formülü** `conformal.py` | ✅ `(n·R̂ + B)/(n+1) ≤ α` — sonlu örneklem garantisi **doğru** |
| 4 | Konformal'ın dizi düzeyinde ağırlıklandırması | ✅ `_unit_weights` dizi başına 1/sayı — değişilebilirlik korunuyor |
| 5 | **calib/test dizi kesişimi** (NFR_006) | ✅ **Sıfır** — kendim hesapladım |
| 6 | Dosya düzeyinde kesişim (SHA-256) | ✅ Sıfır |
| 7 | Model dosyası sınıfları | ✅ `Tasit, Insan, UAP, UAI` |
| 8 | `imgsz` ayarı bağlanmış mı | ✅ `config` 1600 veriyor, dedektör açıktan geçiriyor |
| 9 | Birleşme çakışması | ✅ Yok — `master`'ın fazlası 0 commit |
| 10 | Rapor sayıları ↔ JSON sonuçları | ✅ Tutuyor (0,838 / 0,398 / 0,073) |

> **Sonuç:** raporun iddia ettiği hiçbir sayı şişirilmemiş. Özellikle konformal
> uygulaması teknik olarak doğru — bu, projenin bilimsel iddiasının gerçekten
> ayakta olduğu anlamına geliyor.

---

# 3. YENİ BULGULAR — EKİBİN GÖREMEDİĞİ

## 🔴 B-1 · Sergi demosu bayat sayı gösteriyor

`Desktop/algin-demo/index.html` hâlâ şunları yazıyor:

| Demoda yazan | Doğrusu |
|---|---|
| mAP50 **0,589** (iki yerde) | artık karşılaştırılamaz — eski etiket + val |
| Taşıt **0,766** | **0,838** |
| İnsan **0,412** | **0,398** |
| **70/70** test | **205/205** |

Demo depo dışında (`Desktop/algin-demo`), bu yüzden arkadaşların bunu göremezdi.
**Sergide jüri raporla demoyu yan yana görür.** Çelişki en kötü yerde ortaya çıkar.

→ **Ferhan'ın işi. Yarım saat.** Yayındaki artifact de aynı sayıları taşıyor, o da güncellenmeli.

## 🔴 B-2 · Test kümesinin yarısı tek çekim dizisi

| Alt küme | Görüntü | Taşıt mAP50 | İnsan mAP50 |
|---|---|---|---|
| `9999938` (tek dizi) | 516 (%49,8) | 0,892 | **0,231** |
| Kalan 30 dizi | 521 | 0,787 | **0,694** |
| Birleşik (raporlanan) | 1.037 | 0,838 | 0,398 |

İnsan sonucu neredeyse tamamen **tek bir zor dizinin** ürünü. Arkadaşlar bunu
dürüstçe ayrı ayrı verdi — ama rapora ve sunuma **tek sayı** yazılırsa yanıltıcı olur.

→ **Kural:** İnsan mAP'ı her yerde *"0,398 (birleşik) · 0,231 ile 0,694 arası, dizi ağırlıklı"*
biçiminde yazılacak. Tek sayı yazılmayacak.

## ⚠️ B-3 · `train` ve `val` 24 dizi paylaşıyor

Kendi hesabım: resmî VisDrone train ve val **24 çekim dizisini ortak kullanıyor**.
Arkadaşlar bunu `train_val_shared_sequences: 24` olarak kaydetmiş ve belgelemiş.

Etkisi: **val sonucu iyimser.** İnsan için val 0,633, test 0,398 — aradaki uçurumun
bir kısmı bundan. Model seçimi val'de yapıldığı için seçim de hafif iyimser.

→ Rapora yazılacak: *"model seçimi val'de yapıldı, val train ile 24 dizi paylaşıyor,
bu yüzden nihai sayı yalnız test'ten verildi."* Düzeltmeye gerek yok, **beyan etmeye** var.

## ⚠️ B-4 · Ferhan'ın bilgisayarı eğitim yapamaz

```
torch 2.15.0+cpu   ·   cuda False
```

Eğitim ve ağır çıkarım **yalnız arkadaşının RTX 3050 Ti'sinde** mümkün.

→ Kalan 4 eğitim işi (AB-2 / AB-3 / AB-5 / AB-7) **Ferhan'a verilemez.**
Ferhan'ın payına ölçüm, analiz, arayüz ve yazım düşer.

## ⚠️ B-5 · CI'da ruff ve mypy yok

`.github/workflows/test.yml` pytest + uçtan uca demo koşuyor — iyi. Ama F5 ruff + mypy
de istiyordu, onlar yok. Küçük iş, Ferhan'da.

## ⚠️ B-6 · AB-13 hiç görünmüyor

`runs/ablation/` altında ab1, ab2, ab4, ab6, ab7, ab12, ab14, ab15, ab16 var — **ab13 yok**,
belgelerde de geçmiyor. Ya planda tanımlanmadı ya atlandı. Netleşmeli.

---

# 4. 🔴 EN KRİTİK: SUNUM–KOD HİPOTEZ ÇAKIŞMASI

Arkadaşlar şunu yazmış: *"sunumdaki H1–H4 bunlardan farklıdır, rapor ve sunum düzeltilmelidir."*

**Ama slaytlar değiştirilemiyor.** Yani düzeltme tek yönlü: kod ve rapor slayta uyacak.

İşin asıl can alıcı yanı şu — **slaytın H1 ve H4'ü, Ferhan'ın koşmadığı iki ablasyonun ta kendisi:**

| Slayt (değişemez) | Ölçülen gösterge | Karşılığı | Durum |
|---|---|---|---|
| **H1** Kamera hareketi telafisi, taşıt hareketi hatasını azaltır | Makro F1 | **AB-11** (homografi telafisi) | 🔴 **Koşulmadı** |
| **H2** Kalite bilgisi, yanlış "inişe uygun" kararını azaltır | Yanlış uygun oranı | *kimsede yok* | 🔴 **Koşulmadı** |
| **H3** Kalite izlemeli odometri, kesintide konum hatasını azaltır | Konum hatası [m] | B6 / KITTI | 🟡 **Araç verisinde var** |
| **H4** Geometrik doğrulama, nesne yokken yanlış eşleşmeyi azaltır | Yanlış kabul oranı | **AB-10** (RANSAC) + AB-9 (SIFT) | 🔴 **Koşulmadı** |

B'nin koştuğu H1–H4 (bozulma / bozulma türü / kesinti süresi / kalibrasyon) **başka şeyler.**
Değerli deneyler ama slayttaki dört iddiadan yalnız H3'e dokunuyorlar.

## Çözüm — tek makul yol

1. **Slayttaki H1–H4 "resmî hipotezler" olur.** Rapor bunları kullanır.
2. B'nin koştukları **"ek doğrulama deneyleri" (D1–D4)** diye yeniden adlandırılır.
   İş çöpe gitmez, hipotez olmaktan çıkar, kanıt olur.
3. Ferhan **AB-11 → H1** ve **AB-10 + AB-9 → H4** deneylerini koşar. Bunlar artık
   "ekstra ablasyon" değil, **sunumun söz verdiği ölçüm.**
4. **H2 için küçük bir deney gerekir** — kalite bilgisi açık/kapalı, yanlış "uygun" oranı.
   Kod zaten var (`landing/` + kanıt + çekinme), yalnız ölçülmemiş. → **B'ye, yarım gün.**
5. H3 "araç verisinde doğrulandı, İHA'da ölçülmedi" diye **sınırıyla** yazılır.

> Bu madde çözülmeden rapor yazılamaz. **Ferhan'ın 1 numaralı işi budur.**

---

# 5. FERHAN'IN VERMESİ GEREKEN KARARLAR

Arkadaşların ikisi de bu kararları bekliyor. Hepsi birkaç dakikalık, hiçbiri araştırma istemiyor.

| # | Karar | Seçenekler | Önerim |
|---|---|---|---|
| K1 | **Hipotez listesi** | slayt / kod | **Slayt** — slayt değişemez (Bölüm 4) |
| K2 | **Dal birleşsin mi, GitHub'a gidilsin mi** | evet / hayır | **Evet, bugün** — 33 commit yedeksiz |
| K3 | **A4 model onayı** | n v3 @1600 / s modeli bekle | **n v3 onayla**, s sonra eklenir |
| K4 | **B4 simülasyon** | Gazebo / Mid-Air / ikisi de yok | **Mid-Air** — Gazebo'ya 1,5–2 hafta yok |
| K5 | **Mid-Air başvurusu** | okul e-postası, şartlar kabul | **Bugün başvur** — gelmesi gün alır |
| K6 | **UAP/UAİ gerçek çekim** | çek / gerekçe yaz | **50 kare çek** — telefon + A4 çıktı yeter |
| K7 | **Etiketli video** | çek / vazgeç | **1 dakika çek** — takip ölçümünü açar |
| K8 | **Depo lisansı** | AGPL-3.0 / özel | **AGPL-3.0** — ultralytics zaten bulaştırıyor |

> K2 ve K5 bugün verilmezse plan kayar. K5'in gelmesi dış tarafa bağlı; en erken başlatılmalı.

---

# 6. KALAN İŞLER — KİŞİ KİŞİ

## 6.1 FERHAN

| # | İş | Süre | Neden sende |
|---|---|---|---|
| **F0** | **Kararlar K1–K8** | 1 saat | Kimse senin yerine veremez |
| **F0b** | Dalı birleştir + GitHub'a gönder | 15 dk | Yedek riski |
| **F1** | **AB-11 → slayt H1** · homografi telafisi açık/kapalı, Makro F1 | 1 gün | Sunumun sözü |
| **F2** | **AB-10 + AB-9 → slayt H4** · RANSAC ve SIFT/ORB, yanlış kabul oranı | 1,5 gün | Sunumun sözü |
| **F3** | **AB-8** · ByteTrack vs SORT, bozulma seviyesine göre kimlik değişimi | 1 gün | Anlatının merkezi |
| **F4** | **Demoyu güncelle** — 4 sayı + yayındaki artifact | 30 dk | Sergi çelişkisi (B-1) |
| **F5** | `docs/ablasyon_yontem.md` — F1–F3'ün tablosu ve grafikleri | yarım gün | |
| **F6** | **FR_021 inceleme arayüzü** | 1,5 gün | Gereksinimde var, depoda yok |
| **F7** | CI'ya ruff + mypy ekle | 1 saat | B-5 |
| **F8** | **Rapor** | 3–4 gün | Senin işin |
| **F9** | **Sunum provası** + savunma notlarını yeni sayılarla güncelle | 1 gün | Senin işin |

**Ferhan toplam ≈ 10–11 iş günü.** Eğitim işi yok (B-4: bilgisayarın CPU).

## 6.2 KİŞİ A — Veri ve Model

| # | İş | Süre | Engel |
|---|---|---|---|
| A-a | AB-7 kalan 3 eğitim | 30 dk | yok |
| A-b | AB-2 / AB-3: **YOLO11s**, aynı ayar | 3 saat | yok |
| A-c | AB-5: **HERIDAL ile eğitim**, iki testte ölçüm | 2,5 saat | yok |
| A-d | AB-3: YOLO11m | 8–10 saat | gece koşsun |
| A-e | **UAP/UAİ gerçek çekim** — en az 50 kare, sonra ince ayar | 1 gün | **K6** |
| A-f | İnsan mAP'ı **dizi ağırlıklı** yeniden raporla (B-2) | 2 saat | yok |
| A-g | Veri kartına train/val 24 dizi ortaklığını işle (B-3) | 1 saat | yok |

**A toplam ≈ 3 iş günü + 15 saat makine zamanı.**

## 6.3 KİŞİ B — Sistem ve Güvenilirlik

| # | İş | Süre | Engel |
|---|---|---|---|
| B-a | **Slayt H2 deneyi** — kalite açık/kapalı, yanlış "uygun" oranı | yarım gün | yok ⭐ |
| B-b | Koştuğu H1–H4'ü **D1–D4** diye yeniden adlandır (Bölüm 4) | 2 saat | **K1** |
| B-c | `docs/simulasyon_karari.md` — B4 kararının gerekçesi | 1 saat | **K4** |
| B-d | Mid-Air gelince: İHA odometrisi + H3 | 2 gün | **K5** |
| B-e | Mid-Air gelince: IMU tümleştirme (AB-16) | 1,5 gün | **K5** |
| B-f | Etiketli video gelince: **takip ölçümü (MOTA/IDF1)** — 7 numaralı eski kusur | 1 gün | **K7** |
| B-g | AB-15'i etiketli videoyla tamamla | yarım gün | **K7** |
| B-h | AB-13'ün ne olduğunu netleştir ya da plandan çıkar (B-6) | 1 saat | yok |

**B toplam ≈ 7 iş günü**, çoğu dış veriye bağlı.

---

# 7. SIRA — KRİTİK YOL

```
BUGÜN          F0 kararlar  →  F0b birleştir+gönder  →  K5 Mid-Air başvurusu
                    │                                        │
1. HAFTA       ┌────┴────┬──────────────┐                    │ (bekliyor)
               F1 (H1)   F2 (H4)      B-a (H2)               │
               F4 demo    A-a/b/c       B-b yeniden adlandır │
                    │         │            │                 │
2. HAFTA       F3 AB-8   A-d YOLO11m   B-c karar belgesi     │
               F5 belge   A-e çekim                     B-d/B-e İHA ölçümü
               F6 arayüz  A-f/A-g                       B-f takip ölçümü
                    │         │                              │
3. HAFTA       └─────────┴──────────────┬───────────────────┘
                                   F8 RAPOR
                                        │
                                   F9 SUNUM PROVASI
```

**Darboğazlar:**
1. **F0 kararları** — verilmezse A ve B'nin yarısı duruyor
2. **Mid-Air** — dış taraf; bugün başvurulmazsa 2. hafta boşa gider
3. **F8 rapor** — F1/F2/F3 ve B-a bitmeden yazılamaz (hipotez sonuçları gerekiyor)

---

# 8. RİSK TABLOSU

| Risk | Olasılık | Etki | Ne yapılacak |
|---|---|---|---|
| 33 commit tek bilgisayarda | **yüksek** | **felaket** | **Bugün gönder** (F0b) |
| Sunumun H1/H4'ü ölçülmemiş kalır | yüksek | **savunma çöker** | F1 + F2 (Bölüm 4) |
| Sergide demo raporla çelişir | **kesin** | yüksek | F4, yarım saat |
| Mid-Air gelmez | orta | H3/B6 İHA'sız kalır | K4 "ikisi de yok" kolu hazır; sınır beyan edilir |
| UAP/UAİ gerçek örnek sıfır kalır | orta | iddia zayıflar | K6 — 50 kare yeter |
| Takip hiç ölçülmemiş kalır | orta | eski 7 numaralı kusur sürer | K7 — 1 dk video |
| İnsan mAP tek sayı yazılır | orta | yanıltıcı sayı | B-2 kuralı |
| YOLO11m sığmaz | düşük | AB-3 eksik kalır | n ve s yeterli, m "denenmedi" yazılır |

---

# 9. "BİTTİ" NE DEMEK

- [ ] Dal `master` ile birleşti, GitHub'da
- [ ] Slaytın **H1, H2, H3, H4'ünün dördü de** ölçüldü ve raporda sayıyla var
- [ ] B'nin deneyleri D1–D4 olarak, hipotez değil kanıt diye yazıldı
- [ ] Demo ve yayındaki artifact yeni sayıları gösteriyor
- [ ] İnsan mAP her yerde dizi aralığıyla birlikte veriliyor
- [ ] FR_021 inceleme arayüzü çalışıyor
- [ ] Takip nicel ölçüldü **ya da** neden ölçülmediği yazılı
- [ ] UAP/UAİ'de gerçek örnek var **ya da** yokluğunun gerekçesi yazılı
- [ ] `docs/simulasyon_karari.md` yazıldı
- [ ] CI yeşil (pytest + ruff + mypy)
- [ ] Depo lisansı belirlendi
- [ ] Rapor yazıldı, sunum prova edildi

---

# 10. SON SÖZ

20 Aralık'ta bu projenin **özgün katkısı kodda yoktu.** Bugün çalışıyor, gerçek veride
ölçüldü ve sonucu dürüstçe yazıldı — olumsuz bulgular dahil. Arkadaşların işi iyi.

Kalan boşluk kod değil, **iki şey:** uçuş verisi ve senin dört deneyin. İkincisi
tamamen senin elinde ve sunumun söz verdiği şey o.
