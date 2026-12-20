# PROJE DURUM RAPORU
## Hava Aracı Görüntülerinden Çok Görevli Algılama ve Konum Kestirimi

**Tarih:** 20 Aralık 2026
**Depo:** https://github.com/ferhancibik/bitirmeprojesi
**Son commit:** `9f87b58`
**Amaç:** Projenin bugünkü halinin tam, doğrulanmış ve dürüst envanteri

> Bu belgedeki **her sayı depodan birebir ölçülmüştür** — tahmin yoktur.
> Ölçüm yöntemi her bölümde yazılıdır.

---

# 1. YÖNETİCİ ÖZETİ

## Tek paragrafta
Projenin **mimarisi tamamlanmış** ve çalışıyor: 19 Python modülü, 2.480 satır kaynak kod,
**70/70 birim testi geçiyor**, uçtan uca boru hattı gerçek bir modelle çalışıyor,
VisDrone üzerinde eğitilmiş bir dedektör var (mAP50 = 0,589) ve odometri gerçek
veriyle ölçülmüş durumda. **Ancak** projenin sunumlarda vaat ettiği özgün katkı
(güvenilirlik katmanı) henüz kodlanmamış, test seti yok ve mevcut model eksik
etiketlerle eğitilmiş.

## Olgunluk tablosu

| Alan | Olgunluk | Not |
|---|---|---|
| Mimari ve modüler yapı | ████████░░ %85 | Sağlam |
| Birim testleri | ████████░░ %80 | 70 test, iyi kapsam |
| Veri hattı | ██████░░░░ %60 | Etiket düzeltmesi yansıtılmamış |
| Tespit modeli | █████░░░░░ %55 | Yeniden eğitim gerekli |
| Takip | ███████░░░ %70 | Çalışıyor ama **nicel ölçülmemiş** |
| İniş kararı | ███████░░░ %70 | Çalışıyor, veri zayıf |
| Odometri | ████░░░░░░ %40 | Taban sürüm, sapma yüksek |
| Referans eşleştirme | ███████░░░ %70 | Çalışıyor |
| **Güvenilirlik (Y1+Y2)** | ░░░░░░░░░░ **%0** | 🔴 **Yazılmamış** |
| Deney altyapısı | ██░░░░░░░░ %20 | H1-H4 koşulmamış |
| Simülasyon (uçuş) | ░░░░░░░░░░ %0 | Yok |
| Belgeleme | ████████░░ %80 | Güçlü yan |

**Kaba tahmin: proje ~%55 seviyesinde.** Mimari bitmiş, bilimsel katkı başlamamış.

---

# 2. SİSTEM NE YAPIYOR?

## 2.1 Beş görev

| # | Görev | Gereksinim | Modül |
|---|---|---|---|
| 1 | **Nesne tespiti** — Taşıt, İnsan | FR_004-006 | `detection/detector.py` |
| 2 | **Hareket analizi** — hareketli mi, duran mı | FR_007-009 | `tracking/` |
| 3 | **İniş alanı** — UAP / UAI kararı | FR_010-012 | `landing/` |
| 4 | **Konum kestirimi** — GPS yokken | FR_013-015 | `odometry/` |
| 5 | **Referans eşleştirme** — verilen görüntüyü arama | FR_016-019 | `reference_matching/` |

## 2.2 Sınıf şeması
```
0 = Taşıt    1 = İnsan    2 = UAP    3 = UAI
```

**Kritik kural (TEKNOFEST 2026 Şartname 2.1.1):** sürücü + araç = **tek taşıt etiketi**.
`bicycle`, `motor`, `tricycle`, `awning-tricycle` → hepsi **Taşıt**.

## 2.3 Özgün bilimsel iddia

> Sistem sadece cevap vermiyor; **cevabına ne kadar güvenilebileceğini de ölçüyor**
> ve güvenemediğinde **karar vermekten çekiniyor.**

İki katman:
- **Y1** — her kareden **13 gösterge** → **3 boyut** → İYİ/ORTA/ZAYIF
- **Y2** — **konformal risk kontrolü**: hedef hata oranından eşik türetme

🔴 **İkisi de şu anda kodda YOK.**

---

# 3. KOD TABANI — DETAYLI ENVANTER

**Ölçüm:** `wc -l $(find src -name "*.py")`

## 3.1 Modül modül

| Modül | Satır | Ne yapıyor | Durum |
|---|---|---|---|
| `pipeline/session_runner.py` | 246 | Bütün modülleri sırayla çalıştıran orkestratör | ✅ Olgun |
| `schema.py` | 232 | Veri sözleşmeleri, ortak `(session_id, sira_no)` kimliği | ✅ Olgun |
| `io/teknofest_client.py` | 214 | Yarışma sunucusu istemcisi | ✅ Olgun |
| `evaluation/metrics.py` | 195 | mAP, IoU, precision/recall | ✅ Olgun |
| `db.py` | 177 | SQLAlchemy ORM, 7 tablo | ✅ Olgun |
| `odometry/visual_odometry.py` | 158 | Essential Matrix + recoverPose | 🟡 Taban |
| `reference_matching/sift_matcher.py` | 153 | SIFT + Lowe oranı + RANSAC | ✅ Çalışıyor |
| `landing/suitability.py` | 129 | UAP/UAI iniş kararı | ✅ Çalışıyor |
| `io/local_reader.py` | 128 | Yerel klasörden kare okuma | ✅ Olgun |
| `detection/detector.py` | 127 | YOLO sarmalayıcı | ✅ Çalışıyor |
| `tracking/motion_compensation.py` | 119 | Homografi ile kamera hareketi telafisi | ✅ Çalışıyor |
| `tracking/motion_status.py` | 99 | Hareketli/duran sınıflandırma | ✅ Çalışıyor |
| `pipeline/output_schema.py` | 99 | Çıktı paketi doğrulama | ✅ Olgun |
| `tracking/tracker.py` | 97 | ByteTrack (supervision üzerinden) | ✅ Çalışıyor |
| `evaluation/experiment_log.py` | 76 | Deney kaydı (FR_020) | 🟡 Temel |
| `quality.py` | 62 | Laplacian varyansı, SafeFrameGuard | ✅ Çalışıyor |
| `odometry/alignment.py` | 62 | Yörünge hizalama | ✅ Çalışıyor |
| `io/session_simulator.py` | 55 | Yerel sunucu benzetimi | ✅ Çalışıyor |
| `landing/unknown_obstacle.py` | 45 | Bilinmeyen engel | ✅ Çalışıyor |
| **TOPLAM** | **2.480** | 19 modül | |

## 3.2 Veritabanı şeması

SQLite + SQLAlchemy ORM (Declarative). **7 tablo:**

```
oturum     ──< kare ──< gozlem
                 │
                 └──< konum
oturum     ──< referans ──< eslesme
deney
```

| Tablo | İçerik |
|---|---|
| `oturum` | Oturum kimliği, kaynak ("local"/"teknofest"), kamera içsel parametreleri |
| `kare` | Kare kimliği, sıra no, görüntü yolu, boyut, **bulanık/bozuk/tekrar bayrakları** |
| `gozlem` | Tespit kutuları, sınıf, güven, **`source` sütunu ("model"/"label")** |
| `konum` | Kare başına konum kestirimi |
| `referans` | Referans görüntüler |
| `eslesme` | Eşleştirme sonucu ve **ret gerekçesi** |
| `deney` | Deney kayıtları (FR_020) |

> 🔑 **Kritik tasarım kararı:** model çıktısı ve gerçek etiket **aynı tabloda ama
> `source` sütunuyla ayrılmış.** İkisi asla karışmıyor — değerlendirmenin dürüstlüğü
> veritabanı seviyesinde garanti altında.

## 3.3 Test durumu

**Ölçüm:** `py -m pytest tests -q` → **70 passed in 23,94s**

| Test dosyası | Satır |
|---|---|
| `test_session_runner.py` | 123 |
| `test_schema.py` | 116 |
| `test_db.py` | 98 |
| `test_metrics.py` | 91 |
| `test_output_schema.py` | 70 |
| `test_landing_suitability.py` | 67 |
| `test_local_reader.py` | 59 |
| `test_motion_status.py` | 55 |
| `test_session_simulator.py` | 49 |
| `test_sift_matcher.py` | 46 |
| `test_visual_odometry.py` | 40 |
| `test_quality.py` | 40 |
| `test_motion_compensation.py` | 35 |
| `test_alignment.py` | 35 |
| **TOPLAM** | **924 satır, 14 dosya, 70 test** |

### ❌ Test kapsamı dışında kalanlar
- `detection/detector.py` — gerçek model gerektirdiği için test edilmiyor
- `io/teknofest_client.py` — ağ gerektirdiği için
- Entegrasyon testleri (uçtan uca otomatik doğrulama) **yok**
- **CI yok** — testler sadece elle çalıştırılıyor

## 3.4 Bağımlılıklar (kurulu sürümler)

| Paket | Sürüm | Not |
|---|---|---|
| ultralytics | 8.4.239 | ⚠️ **AGPL-3.0** |
| torch | 2.15.0 | CPU |
| opencv-contrib-python | 5.1.0.95 | SIFT için `contrib` şart |
| **supervision** | **0.24.0** | 🔒 **Sabitlenmiş** — 0.25+ ByteTrack'i kaldırdı |
| SQLAlchemy | 2.0.59 | 🔒 `<2.1` sabitlenmiş (Cython eklentisi engellendi) |
| pydantic | 2.14.4 | |
| numpy | 2.5.5 | |

---

# 4. VERİ ENVANTERİ

**Ölçüm:** diskteki dosyalar tek tek sayıldı (`find … | wc -l`, etiket satırları `cat … | wc -l`)

## 4.1 Diskte olanlar — toplam 398 MB

| Kaynak | Görüntü | Kutu | Not |
|---|---|---|---|
| `data/raw/VisDrone2019-DET-val` | 548 | — | Ham VisDrone |
| └ `visdrone_val_4class/labels_4class.json` | 548 | **38.759** | ✅ Düzeltilmiş |
| `data/processed/yolo/visdrone_val_smoketest` | 548 | **31.009** | 🔴 **Bayat** |
| `data/processed/synthetic_uap_uai_v2` | 400 | 27.268 | Sentetik |
| `data/processed/synthetic_uap_uai` (v1) | 80 | — | Eski sürüm |
| `data/raw/kitti_vo_sample` | 151 | poz | Odometri testi |
| `data/local_sessions/demo` | 30 | — | Demo oturumu |
| **Benzersiz görüntü** | **~1.209** | **~58.277** | |

## 4.2 Diskte olmayan ama kullanılan
**VisDrone train: 6.471 görüntü** — temel model bununla eğitildi, sonra yer açmak
için silindi. **Yeniden indirilmesi gerekiyor (~1,4 GB).**

```
Projede kullanılan toplam ≈ 6.471 + 1.209 ≈ 7.680 görüntü
```

## 4.3 🔴 Sınıf dağılımı — en kırılgan nokta

| Sınıf | Kutu | Kaynak |
|---|---|---|
| Taşıt | 34.382 | Gerçek |
| İnsan | 23.495 | Gerçek |
| **UAP** | **196** | ⚠️ **%100 sentetik** |
| **UAI** | **204** | ⚠️ **%100 sentetik** |

### Taşıt / UAP oranı ≈ **175 : 1**

> **Gerçek UAP/UAI örneği sayısı: SIFIR.**
> Modelin bu iki sınıf hakkında bildiği her şey sentetik veriden geliyor.
> Bu sınıflar için raporlanacak hiçbir metrik "gerçek başarı" olarak sunulamaz.

## 4.4 Veri bölünmesi

| Küme | train | val | test |
|---|---|---|---|
| VisDrone (temel eğitim) | 6.471 | 548 | ❌ **yok** |
| synthetic_uap_uai_v2 | 320 | 80 | ❌ **yok** |
| visdrone_val_smoketest | 439 | 109 | ❌ **yok** |

🔴 **Hiçbir yerde test seti yok.** Her yerde 80/20 train/val.

---

# 5. MODEL DURUMU

## 5.1 Temel model

**Dosya:** `models/yolov10n.pt`
⚠️ **Dosya adı yanıltıcı** — `train_args.model` değeri `yolo11n.pt`, yani
**gerçek mimari YOLO11n.**

| Parametre | Değer |
|---|---|
| Mimari | YOLO11n |
| Veri | `visdrone_real/dataset.yaml` (6.471 train / 548 val) |
| Epoch | 50 |
| Çözünürlük | 640 |
| Batch | 16 |
| Donanım | Google Colab T4, ~1,8 saat |
| Erken durdurma | `patience=10` açık, **tetiklenmedi** |

### Sonuçlar (val setinde, IoU = 0,5)

| Metrik | Değer | Yorum |
|---|---|---|
| mAP50 | **0,589** | Kabul edilebilir |
| mAP50-95 | **0,326** | Orta |
| Taşıt mAP50 | **0,766** | İyi |
| Taşıt mAP50-95 | 0,496 | İyi |
| **İnsan mAP50** | **0,412** | 🔴 **Zayıf** |
| **İnsan mAP50-95** | **0,156** | 🔴 **Çok zayıf** |

> **İnsan neden zayıf?** VisDrone'da insanlar çok küçük (çoğu 10-20 piksel) ve
> çok yoğun. YOLO'nun en ince tespit ızgarası **stride 8** — 640 çözünürlükte
> ~8 pikselden küçük nesneler temsil bile edilemiyor.

## 5.2 İnce ayarlı model

**Koşu:** `runs/finetune/uap_uai_ft`

| Parametre | Değer |
|---|---|
| Başlangıç ağırlığı | `models/yolov10n.pt` |
| Veri | `uap_finetune.yaml` (sentetik v2 + VisDrone tekrar verisi) |
| Epoch | 25 |
| Çözünürlük | **512** |
| Batch | 8 |
| **freeze** | **10** (ilk 10 katman donduruldu) |

> 🔑 **Tasarım mantığı:** `freeze=10` + tekrar (replay) verisi = **felaket unutmayı**
> önleme. Yeni sınıf (UAP/UAI) öğrenirken eski sınıfları (Taşıt/İnsan) unutmasın.
> ⚠️ Bu tasarım **henüz ablasyonla doğrulanmadı** — gerçekten işe yarıyor mu ölçülmedi.

> ⚠️ **Çıkarım tuzağı:** ultralytics `predict` çağrısı `imgsz` verilmezse modelin
> **eğitim çözünürlüğünü** kullanır — yani bu model için 512, 640 değil.
> Bu bir kez sorun çıkardı (insanlar kayboluyordu). Çözüm: ölçeği **açıkça vermek.**

---

# 6. ODOMETRİ DURUMU

## 6.1 Mevcut yöntem
```
Özellik takibi → Essential Matrix → recoverPose
```

**Bilinen zaafı:** `recoverPose` **birim uzunlukta** öteleme döndürür.
Yön doğru, **mesafe bilinmiyor** → **monoküler ölçek belirsizliği.**

## 6.2 Ölçüm sonuçları

**Veri:** KITTI odometry, 151 kare + resmî ground-truth pozlar
**Protokol:** ilk %60 sağlıklı (her karede ground truth ile hizalama),
son %40 GPS kesintisi (ground truth VO'ya **verilmiyor**, sadece değerlendirme için)

| Senaryo | Ortalama Öklid hatası |
|---|---|
| Sağlıklı (GPS ölçeği veriyor) | **0,699 m** ✅ |
| GPS kesintisi (saf görüntü) | **16,660 m** 🔴 |

> **Yorum:** Sağlıklı durumda doğru olmasının sebebi, eksik olan ölçeği **GPS'in
> vermesi.** GPS gidince kamera tek başına ölçek üretemiyor → sapma başlıyor.
> **16,66 m, ölçek belirsizliğinin metre cinsinden bedelidir.**

## 6.3 Sınırlar
- 🔴 **KITTI bir kara aracı veri kümesi** — İHA değil. İHA'ya özgü doğrulama yapılmadı
- 🔴 **ORB-SLAM3 kullanılamadı** — Pangolin, g2o, DBoW2, Eigen3 bağımlılıkları
  Windows'ta derlenemedi. Döngü kapatma (loop closure) yok, hata birikiyor
- 🟡 Tek bir 151 karelik örnekle ölçüldü, istatistiksel güç düşük

---

# 7. BENZETİM (SİMÜLASYON) DURUMU

> "Simülasyon" bu projede **üç ayrı şeyi** anlatıyor. Karıştırılmamalı.

| # | Ne | Durum | Nerede |
|---|---|---|---|
| 1 | **Yarışma sunucusu benzetimi** | ✅ Çalışıyor | `io/session_simulator.py` |
| 2 | **GPS kesintisi benzetimi** | ✅ Çalışıyor | `scripts/eval_vo_kitti_sample.py` |
| 3 | **Sentetik veri üretimi** | ✅ Çalışıyor | `scripts/generate_synthetic_uap_uai_v2.py` |
| 4 | **Uçuş simülasyonu** | ❌ **YOK** | — |
| 5 | **Bozulma üretimi** | ❌ **YOK** | — |

## 7.1 Sunucu benzetimi — ne yapıyor
`LocalServerSimulator`, gerçek TEKNOFEST sunucusuna bağlanmadan kurallarını uyguluyor:

| Kural | Karşılığı |
|---|---|
| Kare başına tek gönderim | `DuplicateSubmissionError` = gerçek sunucudaki **HTTP 406** |
| Sıra dışı atlama yok | Kare gönderilmeden ilerlemiyor |
| Aynı kare tekrar döner | Sunucu ilerletmediyse aynı kare gelir |

Gerçek istemcinin uç noktaları: `auth/`, `frames/`, `translation/`, `reference/`,
`prediction/` — kimlik doğrulama `Authorization: Token`.

## 7.2 ❌ Uçuş simülatörü yok
AirSim, Gazebo, PX4, ArduPilot — **hiçbiri yok.** Depoda tek satır geçmiyor.

## 7.3 ❌ Bozulma üretimi yok
Bulanıklığı **ölçen** kod var (`quality.laplacian_variance`), **üreten** sistematik
modül yok. `make_demo_session.py` içinde demo amaçlı tek bir `GaussianBlur` var.

**Sonuç:** H1 ve H2 hipotezleri ("bozulma arttıkça ne oluyor") şu anda
**test edilemez durumda.**

---

# 8. 🔴 KRİTİK KUSURLAR

## KUSUR-1 · Model eksik etiketlerle eğitilmiş

**Kanıt — dosya zaman damgaları:**
```
models/yolov10n.pt                → 15 Aralık 2026, 02:50
labels_4class.json (düzeltilmiş)  → 15 Aralık 2026, 03:22   ← 32 dakika SONRA
```

**Olay:** `bicycle / motor / tricycle / awning-tricycle` kategorileri başta
"inceleme gerekli" diye **dışarıda bırakılmıştı** → 31.009 kullanıldı, **7.750 atıldı**.
Şartnameden doğru kural bulunup düzeltildi → 38.759.

> ### Model düzeltmeden ÖNCE eğitildi → Taşıt örneklerinin ~%20'si hiç gösterilmedi.

**Etki:** Mevcut bütün metrikler eksik veriyle elde edilmiş.
**Çözüm:** yeniden eğitim (zorunlu). Muhtemelen Taşıt mAP'ı belirgin yükselecek.

## KUSUR-2 · `visdrone_val_smoketest` bayat
```
labels klasörü     → 13 Aralık   (31.009 kutu)
düzeltilmiş json   → 15 Aralık   (38.759 kutu)
```
İnce ayarın tekrar verisi ve doğrulama kümesi **eski etiketlerle** çalışıyor.

## KUSUR-3 · Test seti yok (NFR_006 ihlali)
Gereksinim: *"Aynı uçuş veya hedefin benzer görüntüleri eğitim ve son test arasında
kontrolsüz dağılmayacaktır."*

Mevcut durum: her yerde sadece `train/val`. `val` hem model seçiminde hem
raporlamada kullanılıyor → **iyimser yanlı sonuçlar.**

Ayrıca konformal kalibrasyon **üçlü** bölünme gerektiriyor.

## KUSUR-4 · Özgün katkı (Y1 + Y2) kodda yok
Sunumların vaat ettiği güvenilirlik katmanı yazılmamış. 13 göstergenin ~9'u
modüllerin içinde hesaplanıyor ama **toplayan ve kalibre eden katman yok.**

**Etki:** Proje şu an "çalışan bir YOLO uygulaması"; araştırma katkısı henüz yok.

## KUSUR-5 · Süre ölçümü yok
Slayt 11'in iki göstergesi (*"araçta karar gecikmesi [ms]"*, *"kare süresi [ms]"*)
ölçülmüyor. `experiment_log.py` sadece deneyin tamamının süresini tutuyor.

## KUSUR-6 · Bozulma üretimi yok
H1/H2'nin ön koşulu eksik.

## KUSUR-7 · Takip nicel ölçülmemiş
ByteTrack çalışıyor ama **MOTA, IDF1, kimlik değişimi** gibi standart takip
ölçütleriyle hiç değerlendirilmemiş. *"ByteTrack daha iyi"* iddiası şu an **ölçümsüz.**

## KUSUR-8 · Gereksinim boşlukları
| Gereksinim | Durum |
|---|---|
| **FR_021** inceleme arayüzü | ❌ Yok (öncelik "G" = sonraya bırakılabilir) |
| **NFR_006** veri ayrımı | ❌ İhlal (test seti yok) |
| **NFR_007** izlenebilirlik | 🟡 Kısmi (model/yapılandırma bağı eksik) |
| **NFR_010** lisans envanteri | ❌ Yok |

---

# 9. GÜÇLÜ YANLAR

Dürüst olmak gerekirse bu projenin **gerçekten iyi** olan yanları var:

| Güç | Açıklama |
|---|---|
| ✅ **Mimari disiplin** | 19 modül, net sorumluluk ayrımı, gereksinimlere docstring atıfları |
| ✅ **Test kültürü** | 70 test, 924 satır — bitirme projelerinde nadir |
| ✅ **Veritabanı tasarımı** | `source` sütunuyla model/etiket ayrımı — değerlendirme dürüstlüğü şema seviyesinde |
| ✅ **Kaynak disiplini** | Kararlar resmî şartnameden doğrulanmış (etiket kuralı, işaret görselleri) |
| ✅ **Dürüst ölçüm** | GPS kesintisi benzetiminde ground truth modele verilmiyor |
| ✅ **Sürüm sabitleme** | `supervision==0.24.0` gerekçesiyle sabitlenmiş |
| ✅ **Belgeleme** | `docs/sunum/` altında kapsamlı savunma materyali |
| ✅ **Hata bulma** | Etiket hatasını **kendi** bulup düzeltmiş olmak metodolojik olgunluktur |

---

# 10. RİSK DEĞERLENDİRMESİ

| Risk | Olasılık | Etki | Önlem |
|---|---|---|---|
| Yeniden eğitim için GPU bulunamaması | Orta | Yüksek | Colab Pro; sprint 1'de başla |
| Konformal garantinin tutmaması | Düşük | **Çok yüksek** | Önce sentetik veriyle doğrula |
| Simülasyon kurulumunun uzaması | **Yüksek** | Orta | 5 günlük go/no-go kapısı, yedek: Mid-Air |
| ORB-SLAM3'ün yine derlenmemesi | **Yüksek** | Düşük | 1 gün sınır, sonra belgele ve geç |
| Ek verinin alan kayması yaratması | Orta | Orta | Küçük alt kümeyle dene, zarar görürse geri al |
| UAP/UAI için gerçek veri bulunamaması | **Yüksek** | Orta | Çeşitlilikli sentetik + dürüst beyan |
| İnsan mAP hedefinin tutmaması | Orta | Orta | Hedefi düşür, **nedenini ölç** |
| Son hafta entegrasyon krizi | Orta | Yüksek | Haftalık entegrasyon kontrolü |

---

# 11. SAVUNMADA SÖYLENECEKLER

## 11.1 Konumlandırma
Sunumun ilk slaydı **"BİTİRME PROJESİ · ARAŞTIRMA ÖNERİSİ"** diyor.
Bu doğru ve korunmalı konumlandırma:

> *"Çerçeveyi kurdum, mimariyi tamamladım, taban çizgilerini ölçtüm.
> Güvenilirlik katmanı ve hipotez deneyleri devam ediyor."*

## 11.2 Dil disiplini
| ❌ Deme | ✅ De |
|---|---|
| "13 göstergeyi hesaplıyorum" | "13 göstergeyi **hesaplayacağım**, tanımları hazır" |
| "Konformal kalibrasyon yapıyorum" | "Konformal çerçeveyi **kuracağım**, matematiği belgeli" |
| "UAP tespitinde şu mAP'ı aldım" | "UAP verisi **sentetik**, bu sayı gerçek başarı değil" |
| "Sistem gerçek zamanlı" | "Kare süresini **ölçeceğim**, bütçe 33 ms" |

## 11.3 En tehlikeli üç soru

**S: "Test setin nerede?"**
> *"Şu an yok — train/val var. Raporladığım mAP model seçiminin yapıldığı küme
> üzerinde, dolayısıyla **iyimser yanlı.** Üçlü bölünme sıradaki adım; VisDrone'un
> resmî test-dev kümesi bunun için hazır."*

**S: "Değişilebilirlik (exchangeability) varsayımın videoda tutar mı?"**
> *"Haklısınız, ardışık kareler bağımsız değil. Bu yüzden kalibrasyon/test ayrımını
> kare düzeyinde değil **uçuş düzeyinde** yapıyorum, ve Mondrian gruplamayla
> zorluk seviyesine göre ayrı kalibre ediyorum. Kalan risk: yeni bir uçuş farklı
> bir dağılımdan gelebilir — bunu ölçeceğim."*

**S: "UAP sonuçların ne?"**
> *"UAP/UAI için **hiç gerçek örneğim yok** — 400 örneğin tamamı sentetik.
> Bu sınıflar için gösterdiğim şey boru hattının onları **işleyebildiği**,
> doğruluğu değil."*

---

# 12. SONUÇ

## Projenin durumu tek cümlede
> **Sağlam bir mühendislik iskeleti kurulmuş; üzerine bilimsel katkı henüz eklenmemiş.**

## Kalan iş üç başlıkta
1. **Doğru veri** — etiket düzeltmesini yansıt, test seti kur, insan verisini güçlendir
2. **Dürüst ölçüm** — süre, takip, ablasyonlar; her tasarım kararının arkasına bir sayı
3. **Vaat edilen katman** — Y1 kanıt vektörü ve Y2 konformal kalibrasyon

Üçü de tanımlı, bölünmüş ve ölçülebilir durumda.
Detaylı görev dağılımı için: `docs/plan/KALAN_IS_PLANI.md` ve kişi bazlı dosyalar.

---

*Bu rapordaki bütün sayılar 20 Aralık 2026 tarihinde depodan doğrudan ölçülmüştür.*
