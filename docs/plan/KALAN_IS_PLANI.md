# Bitirme Projesi — Durum Analizi ve Kalan İş Planı

**Tarih:** 2026-12-20 · **Ekip:** 3 kişi · **Hedef:** final teslimi

> Bu belge iki şey yapıyor:
> **(1)** Projenin bugünkü halini dürüstçe ölçüyor,
> **(2)** kalan işi üç kişiye, çakışmasız dosya sahipliğiyle bölüyor.
>
> Her görevin **kabul kriteri** var. Kriter sağlanmadan görev "bitti" sayılmaz.

---

# BÖLÜM 0 — Yönetici Özeti

## Bugün ne var?
Mimari **tamamlanmış** ve çalışıyor: 19 modül, 2.480 satır kaynak kod, **70/70 test geçiyor**,
uçtan uca boru hattı gerçek modelle çalışıyor, gerçek veriyle eğitilmiş bir dedektör var
(mAP50 = 0.589), odometri gerçek veriyle ölçülmüş.

## Ama üç ciddi sorun var
| # | Sorun | Etki |
|---|---|---|
| 🔴 1 | **Model yanlış/eksik etiketlerle eğitilmiş** | Taşıt örneklerinin **%20'si** eğitime hiç girmemiş |
| 🔴 2 | **Test seti yok** | Raporlanan bütün sayılar iyimser yanlı (NFR_006 ihlali) |
| 🔴 3 | **Projenin özgün katkısı (Y1+Y2) kodda yok** | Slaytların vaat ettiği güvenilirlik katmanı yazılmamış |

## Kalan iş nasıl bölündü?
| Kişi | Rol | Yük |
|---|---|---|
| **F — Ferhan** | Rapor, sunum, karar/onay, lisans envanteri | Hafif teknik (ağırlık yazıda) |
| **A — Kişi 2** | Veri & Model Mühendisi | Ağır |
| **B — Kişi 3** | Sistem & Güvenilirlik Mühendisi | Ağır |

---

# BÖLÜM 1 — Mevcut Durum Analizi

## 1.1 Kod tabanı

| Katman | Dosya | Satır | Durum |
|---|---|---|---|
| Şema | `schema.py` | 232 | ✅ Olgun |
| Veritabanı | `db.py` | 177 | ✅ Olgun (7 tablo, SQLAlchemy ORM) |
| Kalite | `quality.py` | 62 | ✅ Çalışıyor (Laplacian, SafeFrameGuard) |
| G/Ç | `io/` (3 dosya) | 397 | ✅ Olgun (TEKNOFEST istemcisi + yerel benzetim) |
| Tespit | `detection/detector.py` | 127 | ✅ Çalışıyor |
| Takip | `tracking/` (3 dosya) | 315 | ✅ Çalışıyor (ByteTrack + homografi telafisi) |
| İniş | `landing/` (2 dosya) | 174 | ✅ Çalışıyor |
| Odometri | `odometry/` (2 dosya) | 220 | 🟡 Taban sürüm, zayıf |
| Referans | `reference_matching/` | 153 | ✅ Çalışıyor (SIFT+RANSAC) |
| Boru hattı | `pipeline/` (2 dosya) | 345 | ✅ Olgun |
| Değerlendirme | `evaluation/` (2 dosya) | 271 | 🟡 Temel var |
| **Güvenilirlik (Y1+Y2)** | — | **0** | ❌ **YOK** |
| **Bozulma üretimi** | — | **0** | ❌ **YOK** |

**Test kapsamı:** 14 test dosyası, 924 satır, **70/70 geçiyor** (~24 sn).

## 1.2 Gereksinim kapsamı

Raporda **FR_001–021** + **NFR_001–010** tanımlı. Kodda atıf bulunanlar:

| Durum | Gereksinimler |
|---|---|
| ✅ Kodda var | FR_001–021, NFR_001–010 |

> **31 Aralık 2026 güncellemesi.** Bu satır daha önce FR_021, NFR_006, NFR_007
> ve NFR_010'u "kodda yok" diye gösteriyordu; dördü de kapandı:
> FR_021 → [inceleme_arayuzu.md](../inceleme_arayuzu.md);
> NFR_006 → `tests/test_veri_ayrimi.py` (9 test, künyedeki dizi kimliği ve sha256 denetleniyor);
> NFR_007 → [izlenebilirlik.md](../izlenebilirlik.md) + `tests/test_traceability.py` (5 test);
> NFR_010 → [veri_karti.md](../veri_karti.md).

## 1.3 Veri envanteri (birebir sayıldı)

| Kaynak | Görüntü | Kutu |
|---|---|---|
| VisDrone val (ham) | 548 | 38.759 *(düzeltilmiş json)* |
| visdrone_val_smoketest | 548 | **31.009** ⚠️ *(eski, bayat)* |
| Sentetik UAP/UAI v2 | 400 | 27.268 |
| KITTI odometri | 151 | poz |
| **Diskte toplam** | **~1.209** | ~58.000 |
| VisDrone train *(silinmiş)* | 6.471 | — |

### Sınıf dağılımı
| Sınıf | Kutu | Not |
|---|---|---|
| Taşıt | 34.382 | Gerçek |
| İnsan | 23.495 | Gerçek |
| UAP | **196** | ⚠️ %100 sentetik |
| UAI | **204** | ⚠️ %100 sentetik |

**Taşıt/UAP oranı ≈ 175:1.** Gerçek UAP/UAI örneği **sıfır**.

## 1.4 Model performansı

| Metrik | Değer | Yorum |
|---|---|---|
| mAP50 | 0.589 | Kabul edilebilir |
| mAP50-95 | 0.326 | Orta |
| **Taşıt** mAP50 | 0.766 | İyi |
| **İnsan** mAP50 | **0.412** | 🔴 **Zayıf — ana iyileştirme hedefi** |

---

# BÖLÜM 2 — 🔴 KRİTİK KUSURLAR (önce bunlar)

## KUSUR-1: Model eksik etiketlerle eğitilmiş

**Kanıt (dosya tarihleriyle doğrulandı):**
```
models/yolov10n.pt              → 2026-12-15 02:50   (eğitim)
labels_4class.json (düzeltilmiş) → 2026-12-15 03:22   (32 dk SONRA)
```

**Ne oldu:** `bicycle / motor / tricycle / awning-tricycle` kategorileri önce
"inceleme gerekli" diye **dışarıda bırakılmıştı** (31.009 kullanıldı, **7.750 atıldı**).
Sonra şartnameden "sürücü+araç = tek taşıt" kuralı bulunup düzeltildi → 38.759.

**Ama model düzeltmeden ÖNCE eğitildi.** Yani:
> Taşıt örneklerinin **~%20'si** modele hiç gösterilmedi.

**Sonuç:** Yeniden eğitim **mecburi** — ve muhtemelen Taşıt mAP'ı belirgin yükseltecek.
Bu rapora **güçlü bir bulgu** olarak girer: *"etiket şemasındaki bir hatayı bulduk,
düzelttik, ölçtük."*

## KUSUR-2: visdrone_val_smoketest bayat
```
labels klasörü → 2026-12-13   (31.009 kutu)
düzeltilmiş json → 2026-12-15 (38.759 kutu)
```
İnce ayarın "tekrar verisi" ve doğrulama kümesi **eski etiketleri** kullanıyor.
Yeniden üretilmeli.

## KUSUR-3: Test seti yok (NFR_006 ihlali)
Her yerde sadece `train/val`. `val` hem model seçiminde hem raporlamada kullanılıyor
→ **iyimser yanlı**. Ayrıca konformal kalibrasyon **üçlü** bölünme gerektiriyor.

## KUSUR-4: Projenin özgün katkısı kodda yok
Slaytların vaat ettiği **Y1 (13 göstergeli kanıt vektörü)** ve
**Y2 (konformal risk kontrolü)** katmanları yazılmamış. Göstergelerin çoğu
modüllerin içinde hesaplanıyor ama **toplayan ve kalibre eden katman yok**.

## KUSUR-5: Süre ölçümü yok
Slayt 11'deki *"araçta karar gecikmesi [ms]"* ve *"kare süresi [ms]"*
göstergeleri ölçülmüyor. `experiment_log.py` yalnızca deneyin **tamamının**
süresini tutuyor.

## KUSUR-6: Bozulma üretimi yok
H1/H2 *"bozulma arttıkça ne oluyor"* diyor ama bozulmayı **kademeli üreten**
modül yok. Sadece ölçen kod var.

---

# BÖLÜM 3 — Rol Dağılımı ve Dosya Sahipliği

> **Kural: iki kişi aynı dosyayı düzenlemez.** Çakışma çıkarsa sahibi karar verir.

| Alan | Sahibi |
|---|---|
| `data/`, `scripts/` (veri+eğitim), `src/.../detection/` | **A** |
| `src/.../reliability/` *(yeni)*, `evaluation/`, `pipeline/`, `odometry/` | **B** |
| `scripts/run_experiment.py`, `.github/` | **B** |
| `src/.../degradation.py` *(yeni)* | **A** yazar → **B** kullanır |
| `docs/`, `README.md`, demo sayfası, lisans envanteri | **F** |
| `src/.../schema.py`, `db.py` | **B** (A önce haber verir) |

## Dal (branch) politikası
```
master
 ├── veri/<görev>      → A
 ├── sistem/<görev>    → B
 └── dok/<görev>       → F
```
Her görev kendi dalında, **PR ile** master'a. PR şartı: **70+ test geçecek.**

---

# BÖLÜM 4 — DETAYLI GÖREV LİSTELERİ

---

# 👤 A — VERİ & MODEL MÜHENDİSİ

## A1 · Etiket düzeltmesini veriye ve modele yansıt 🔴 EN ÖNCELİKLİ
**Neden:** KUSUR-1 ve KUSUR-2. Bu bitmeden **hiçbir** model sayısı güvenilir değil.

### Adımlar
1. VisDrone **train** setini yeniden indir (`data/raw/VisDrone2019-DET-train`, ~1.4 GB) — silinmiş durumda
2. `scripts/convert_visdrone_labels.py` ile train + val'i **güncel kuralla** dönüştür
3. `visdrone_val_smoketest`'i yeniden üret → kutu sayısı **38.759** olmalı
4. Temel modeli yeniden eğit (Colab T4, YOLO11n, 50 epoch, imgsz 640)
5. **Önce/sonra karşılaştırma tablosu** üret

### Kabul kriteri
- [x] `find data/processed/yolo/.../labels -name '*.txt' | xargs cat | wc -l` → **38.759**
- [x] Yeni model `models/yolo11n_visdrone_v2.pt` olarak kaydedildi → **v3 ile asildi** (`models/yolo11n_visdrone_v3.pt`), sistem onu kullanir
- [x] `docs/model_karsilastirma.md`: eski vs yeni, sınıf bazında mAP50 + mAP50-95
- [x] 70/70 test hâlâ geçiyor → **225 test** gececek hale geldi

### ⚠️ Yan iş: dosya adı yanıltıcı
`models/yolov10n.pt` aslında **YOLO11n**. Yeni modeli doğru adla kaydet,
eskisini `models/eski/` altına taşı (silme).

---

## A2 · Üçlü bölünme: train / kalibrasyon / test 🔴
**Neden:** KUSUR-3, NFR_006. **B'nin konformal işi buna bağlı — geciktirme.**

### Adımlar
1. VisDrone **test-dev** setini indir (~1.610 görüntü, resmî bölünme — sayıyı indirince doğrula)
2. `scripts/make_splits.py` yaz:
   - Girdi: tüm görüntü listesi
   - Çıktı: `data/processed/splits.json` → `{train:[...], calib:[...], test:[...]}`
   - **Kural: aynı video/sekanstan kareler iki bölüme dağılmayacak** (VisDrone dosya adı `0000001_02999_d_...` → ilk alan sekans kimliği)
   - Her bölümün SHA256 özeti dosyaya yazılacak (tekrarlanabilirlik)
3. Oran önerisi: **train %70 / kalibrasyon %15 / test %15** (sekans düzeyinde)
4. `tests/test_splits.py`: bölümler arası **sekans kesişimi boş** olmalı

### Kabul kriteri
- [x] `splits.json` var, üç bölüm de dolu
- [x] Test: hiçbir sekans kimliği iki bölümde birden yok
- [x] `docs/veri_bolunmesi.md`: politika + sayılar + özetler
- [x] **Test seti eğitimde ASLA kullanılmadı** — bu bir namus meselesi

---

## A3 · İnsan tespitini iyileştir (0.412 → hedef ≥ 0.55)
**Neden:** En zayıf sayı bu. Raporun en görünür iyileştirmesi burada.

### Üç koldan saldır

**(a) Ek veri — küçük insan**
| Veri kümesi | Niye | Not |
|---|---|---|
| **TinyPerson** | Minik insan tespiti için özel tasarlanmış | En uygun eşleşme |
| **HERIDAL** | 40-65 m irtifadan arama-kurtarma, doğal arka plan | Boyut kaynaklarda tutarsız, indirince doğrula |
| **SeaDronesSee** | Denizde insan, WACV 2023-25 yarışma veri kümesi | Deniz arka planı — alan farkı var |
| **Okutama-Action** | İHA'dan insan hareketleri | İkincil |

> ⚠️ Her veri kümesinin **lisansını** indirmeden oku ve **F**'ye bildir (NFR_010).
> Sınıf eşlemesini belgele: bu kümelerin "person" sınıfı → senin "İnsan" sınıfın.

**(b) Küçük nesne teknikleri**
- `imgsz` 640 → **960** dene (en yüksek getirili tek değişiklik olabilir)
- **Döşeme (tiling/SAHI):** görüntüyü parçalara bölüp her parçada çıkarım, sonra birleştir
- **P2 başlığı:** YOLO'nun stride-4 seviyesini aç (küçük nesne için)

**(c) Dengesizlik**
- Copy-paste artırma: insan kırpıntılarını başka karelere yapıştır
- Sınıf ağırlıklı kayıp

### Kabul kriteri
- [x] `docs/insan_tespiti_deneyleri.md`: her denemenin **ayrı satır** olduğu tablo
- [x] En iyi yapılandırma **test setinde** (A2) ölçüldü
- [x] İnsan mAP50 ≥ **0.55** *(ulaşılmazsa neden ulaşılmadığı yazılacak — bu da sonuçtur)*

---

## A4 · Model karşılaştırma matrisi
Tek bir model değil, **gerekçeli seçim** sun.

| Değişken | Denenecekler |
|---|---|
| Model | YOLO11**n** / YOLO11**s** |
| Çözünürlük | 640 / 960 |
| Döşeme | var / yok |

### Kabul kriteri
- [x] En az **6 yapılandırma** ölçüldü
- [x] Tabloda: mAP50, mAP50-95, sınıf bazında, **kare süresi (ms, CPU)**, model boyutu
- [x] Seçim gerekçesi **yazılı** (doğruluk/hız dengesi)
- [x] Süre ölçümü için **B1**'i bekle (B'nin işi) → B1 bitti, sureler `model_matrisi.md`'de

---

## A5 · Bozulma üretme modülü 🔴 *(B'nin H1/H2 işi buna bağlı)*
**Dosya:** `src/uav_perception/degradation.py`

### İstenen arayüz
```python
def degrade(img: np.ndarray, kind: str, level: int, seed: int) -> np.ndarray:
    """kind: 'blur'|'noise'|'lowlight'|'jpeg'|'fog'|'motion'
       level: 0 (temiz) .. 5 (ağır)
       seed:  tekrarlanabilirlik için zorunlu
    """
```

### Şartlar
- **Deterministik:** aynı (img, kind, level, seed) → **bit düzeyinde aynı** çıktı
- Seviye 0 girdiyi **hiç değiştirmemeli**
- Seviyeler **monoton**: `laplacian_variance` level arttıkça düşmeli (blur için)

### Kabul kriteri
- [x] 6 bozulma türü × 6 seviye çalışıyor
- [x] `tests/test_degradation.py`: determinizm + monotonluk + seviye-0 kimlik testi
- [x] `docs/bozulma_katalogu.md`: her tür × seviye için örnek görsel ızgara
- [x] **B'ye teslim edildi** (B bunsuz H1/H2 yapamaz) → tek kisilik projede rol devri yok; bozulma modulu H1/H2'de kullanildi

---

## A6 · UAP/UAI verisini ciddiye al
**Neden:** 400 örnek ve hepsi sentetik. Bu, projenin en kırılgan yeri.

### Adımlar
1. **Sentetik üreteci geliştir** (`generate_synthetic_uap_uai_v3.py`):
   - Perspektif bozulması (İHA dik bakmıyor)
   - Gölge, güneş açısı
   - Farklı zemin: asfalt, toprak, çim, beton
   - Kısmi örtülme
   - Hedef: **≥ 2.000 örnek**
2. **Gerçek çekim dene** (en değerli iş): işareti şartname ölçüsünde (4,5 m) ya da
   ölçekli yazdır, yüksek bir yerden/dronla fotoğrafla. **50 gerçek kare bile**
   "hiç gerçek veri yok" durumunu bitirir.
3. **Ayrı UAP/UAI test seti** — sentetikten tamamen bağımsız

### Kabul kriteri
- [x] ≥ 2.000 sentetik örnek, çeşitlilik belgeli
- [ ] Gerçek çekim **denendi** (olmadıysa neden, yazılı) ⛔ **HENUZ YOK** — D2 kullanicida, araclar hazir ([cekim_listesi_yurt.md](../cekim_listesi_yurt.md))
- [x] `docs/uap_uai_veri_karti.md`: üretim yöntemi, sınırlar, **"sentetik" uyarısı büyük puntoyla**

---

## A7 · Veri kartı (data card)
**Dosya:** `docs/veri_karti.md`

İçerik: her veri kümesi için kaynak, lisans, görüntü/kutu sayısı, sınıf dağılımı,
bölünme, bilinen yanlılıklar, sentetik/gerçek ayrımı.

### Kabul kriteri
- [x] Kullanılan **her** veri kümesi listede
- [x] Her birinin lisansı yazılı → **F**'nin NFR_010 envanterine girdi

---

# 👤 B — SİSTEM & GÜVENİLİRLİK MÜHENDİSİ

## B1 · Süre ölçümü 🔴 İLK İŞ (A4 buna bağlı)
**Neden:** KUSUR-5. Slayt 11'in iki göstergesini gerçek yapar.

### Adımlar
1. `src/uav_perception/timing.py`:
```python
@contextmanager
def stage(name: str) -> Iterator[None]:
    """perf_counter ile aşama süresi ölçer, bağlam kaydına yazar."""
```
2. `session_runner.py`'de her aşamayı sar: `kalite / tespit / takip / iniş / odometri / referans / gönderim`
3. `db.py`'ye **`KareSure`** tablosu: `frame_id, asama, sure_ms`
4. Özet: p50 / p95 / maks, aşama başına ve toplam

### Kabul kriteri
- [x] 30 karelik demo oturumunda tüm aşamalar ölçülüyor
- [x] `scripts/timing_report.py` → tablo üretiyor
- [x] Ölçüm yükü toplam sürenin **< %2**'si (ölçümün kendisi yavaşlatmamalı)
- [x] `tests/test_timing.py`

---

## B2 · Y1 — Kanıt vektörü toplama katmanı 🔴 PROJENİN KATKISI
**Dosya:** `src/uav_perception/reliability/evidence.py`

### Yapılacak
1. **13 göstergeyi kesinleştir.** Mevcut modüllerden gelenler (~9 tanesi zaten hesaplanıyor):

| # | Gösterge | Kaynak |
|---|---|---|
| 1 | Laplacian varyansı (netlik) | `quality.py` |
| 2 | Parlaklık / kontrast | `quality.py` |
| 3 | Tespit sayısı | `detector.py` |
| 4 | Ortalama güven | `detector.py` |
| 5 | Güven dağılımının entropisi | *yeni* |
| 6 | Kutu boyutu dağılımı | `detector.py` |
| 7 | Takip kimliği kararlılığı | `tracker.py` |
| 8 | Takip kaybı sayısı | `tracker.py` |
| 9 | Homografi iç-nokta oranı | `motion_compensation.py` |
| 10 | SIFT eşleşme sayısı | `sift_matcher.py` |
| 11 | RANSAC iç-nokta oranı | `sift_matcher.py` |
| 12 | VO yeniden izdüşüm hatası | `visual_odometry.py` |
| 13 | Kareler arası tutarlılık | *yeni* |

2. `EvidenceVector` veri sınıfı + `collect(frame_ctx) -> EvidenceVector`
3. **DB tablosu** `KanitVektoru` (kare başına 13 sütun)
4. **3 boyuta indirgeme:** PCA ya da elle tanımlı 3 grup
   *(görüntü kalitesi / tespit güveni / geometrik tutarlılık)* — **elle tanımlı tercih edilsin, yorumlanabilir**
5. İYİ / ORTA / ZAYIF sınıflandırması

### Kabul kriteri
- [x] 13 göstergenin **hepsi** her karede hesaplanıyor (eksik olan → `None` değil, **gerekçeli varsayılan**)
- [x] DB'ye yazılıyor, geri okunabiliyor
- [x] Demo oturumunda 30 karenin 13×30 matrisi üretildi
- [x] `docs/kanit_vektoru.md`: her göstergenin tanımı, aralığı, **neden seçildiği**
- [x] `tests/test_evidence.py`

---

## B3 · Y2 — Konformal risk kontrolü 🔴 PROJENİN KATKISI
**Dosya:** `src/uav_perception/reliability/conformal.py`
**Bağımlılık:** A2 (kalibrasyon seti) + B2 (kanıt vektörü)

### Yapılacak
```python
def calibrate(scores, losses, alpha: float, groups=None) -> Threshold:
    """Hedef risk alpha için eşiği kalibrasyon kümesinden türetir.
       groups verilirse Mondrian (grup-koşullu) kalibrasyon yapar.
    """
def decide(score, threshold) -> Literal["karar", "cekin"]
```

### Şartlar
- **(n+1) paydası** doğru uygulanacak (sonlu örneklem düzeltmesi)
- **Mondrian gruplama:** İYİ/ORTA/ZAYIF grupları ayrı kalibre edilecek
- **Değişilebilirlik:** kalibrasyon ve test **uçuş/sekans düzeyinde** ayrılacak, kare düzeyinde DEĞİL
- Çekinme oranı raporlanacak

### Kabul kriteri
- [x] Sentetik veriyle **garanti doğrulaması**: 1.000 tekrarda ampirik risk ≤ α (±tolerans)
- [x] Gerçek kalibrasyon kümesinde eşik türetildi
- [x] Test setinde: **gerçekleşen risk ≤ α** gösterildi
- [x] Risk–çekinme eğrisi grafiği (α değiştikçe çekinme oranı)
- [x] `docs/konformal_dogrulama.md`
- [x] `tests/test_conformal.py`

> 🔑 **Bu görev bittiğinde projenin özgün katkısı artık iddia değil, kod.**

---

## B4 · H1–H4 deney altyapısı
**Dosya:** `scripts/run_experiment.py`
**Bağımlılık:** A5 (bozulma), B2, B3

### Yapılacak
- YAML yapılandırmasından deney koşumu
- Her koşu: yapılandırma + git özeti + tohum (seed) + sonuç → `runs/experiments/*.jsonl`
- Tekrarlanabilirlik: aynı tohum → aynı sonuç

### Dört hipotez
| Hipotez | Bağımsız değişken | Ölçülen |
|---|---|---|
| **H1** | Bozulma seviyesi 0→5 | mAP50, çekinme oranı |
| **H2** | Bozulma türü (6 tür) | Hangi tür en çok zarar veriyor |
| **H3** | GPS kesinti süresi | Konum hatası [m] — taban: **16,66 m** |
| **H4** | Kalibrasyon var/yok | Gerçekleşen risk vs hedef risk |

### Kabul kriteri
- [x] Dört hipotez de **koşturuldu**, sonuç dosyaları var
- [x] Her hipotez için grafik üretildi
- [x] `docs/hipotez_sonuclari.md`: her hipotez **doğrulandı / reddedildi**, sayıyla
- [x] **Reddedilen hipotez varsa dürüstçe yazılacak** — bu bir başarısızlık değil, bulgudur

---

## B5 · Odometri v2 (16,66 m'yi düşür)
**Bağımlılık:** Mid-Air indirilmesi

### Adımlar
1. **Mid-Air** veri kümesini entegre et
   (Fonder & Van Droogenbroeck, CVPR Workshops 2019 — midair.ulg.ac.be)
   - İHA uçuşu, ground-truth poz, simüle GPS+IMU
   - ⭐ **Aynı yörünge farklı hava koşullarında** → H1/H2 için kontrollü deney
2. **Ölçek kurtarma** dene (monoküler ölçek belirsizliğine çözüm):
   - (a) Bilinen kamera yüksekliği + düz zemin varsayımı
   - (b) IMU tümleştirme (Mid-Air'de simüle IMU var)
   - (c) Öğrenme tabanlı derinlikten ölçek
3. ORB-SLAM3 **tekrar dene** (WSL2 altında derlenebilir) — olmazsa **vazgeç ve belgele**

### Kabul kriteri
- [x] İHA uçuşunda taban VO ölçüldü ✅ **EuRoC ile YAPILDI** (1 Ocak 2027) — Mid-Air alınamadı, yerine EuRoC V1_01_easy kullanıldı (ETH Zurich, gerçek quadrotor, Vicon yer gerçeği, KITTI ile aynı protokol). Taban ÇALIŞMADI: adım yönü 91,8° yani rastgele. Sebep teşhis edildi (3 hipotez, 2'si çürütüldü) ve **AB-17 ile düzeltildi**: jiroskop yönelim + bilinen-dönüş öteleme → 1,15 m / 19,9°, yani 4,7 kat iyi. bkz. [hipotez_sonuclari.md](../hipotez_sonuclari.md)
- [x] Ölçek kaynağı (stereo ya da ivmeölçer) eklensin mi? — **KARAR: stereo EKLENMEYECEK.**
  Gerekçe ölçüme dayanıyor ve üçü birden: (1) İhtiyaç duyulan yetenek **zaten kodda**:
  `_metric_step`, `camera_height_m` verilince zemin düzlemini üçgenleyip ölçeği
  metrikleştiriyor. (2) **Zaten ölçüldü ve çalışıyor**: AB-16 kol B, KITTI kesinti
  hatasını 15,14 m → **1,70 m**'ye indirdi (8,9 kat). (3) Stereo ikinci kamera,
  yeni kalibrasyon ve yeni arıza kipi demek; sunuma bir hafta kala bunu almak
  kazancıyla orantısız. Gerçek İHA'da irtifa ölçer zaten var, ikinci kamera yok.
  **Dürüstlük notu:** yükseklikten ölçek nadir bakan bir İHA dizisinde yer
  gerçeğiyle sınanmadı (elimizde öyle bir dizi yok). EuRoC'ta denenmedi çünkü
  oradaki kamera ileri bakıyor ve ortam kapalı — zemin düzlemi varsayımı tutmaz.
  Kanıt KITTI'den geliyor; nadir kamera için varsayım KITTI'dekinden **daha**
  elverişli, ama bu bir çıkarım, ölçüm değil. Rapora böyle yazılacak.
- [x] En az **bir** ölçek kurtarma yöntemi denendi
- [x] Önce/sonra tablosu: kesinti hatası ne kadar düştü?
- [x] İyileşme olmadıysa **neden olmadığı** yazılı
- [x] `docs/odometri_v2.md`

> ⚠️ **Gerçekçi ol:** ORB-SLAM3 Windows'ta bir kez yenildi. WSL2'de 1 gün dene,
> olmuyorsa bırak. "Denedim, şu yüzden olmadı" geçerli bir sonuçtur.

---

## B6 · İnceleme arayüzü (FR_021)
**Dosya:** `src/uav_perception/review/` + basit web arayüzü

Kaydedilmiş oturumda gezinme: kare, kutular, hareket/iniş kararı, konum,
**referans ret gerekçesi**, kanıt vektörü, karar/çekinme.

### Kabul kriteri
- [x] Bir örnek oturum baştan sona incelenebiliyor
- [x] **Arayüz kapalıyken çekirdek işlem sürüyor** (gereksinimin açık şartı)
- [x] Kararlar **metinle** de gösteriliyor, yalnız renkle değil (NFR_008)

---

## B7 · CI ve kalite kapıları
**Dosya:** `.github/workflows/ci.yml`

```yaml
# pytest + ruff + mypy, her push'ta
```

### Kabul kriteri
- [x] GitHub Actions her PR'da çalışıyor
- [x] `ruff` temiz
- [ ] `mypy src/` — en az `schema.py`, `db.py`, `reliability/` için temiz ⛔ **BILEREK YOK** — gerekcesi `.github/workflows/test.yml` icinde
- [x] README'ye **rozet** eklendi
- [x] Testler kırmızıyken **PR birleştirilemiyor**

---

## B8 · İzlenebilirlik (NFR_007)
Her karar; kare + **model sürümü** + **yapılandırma özeti** + **git özeti** ile
veritabanına bağlanacak.

### Kabul kriteri
- [x] `Karar` kaydından geriye doğru: hangi model, hangi ayar, hangi kod sürümü — bulunabiliyor
- [x] `tests/test_traceability.py`

---

# 👤 F — FERHAN (rapor + sunum + onay)

> İşin ağırlığı **yazıda**. Teknik görevler bilinçli olarak hafif ve "karar verme" ağırlıklı.

## F1 · Rapor *(ana iş)*
Final raporu. A ve B'nin ürettiği her sonuç buraya işlenecek.

**Haftalık ritim:** A ve B'den çıkan her `docs/*.md` rapora **o hafta** aktarılsın,
sona bırakma.

### Rapora mutlaka girecek dürüstlük maddeleri
- [x] Etiket hatası bulundu ve düzeltildi (**KUSUR-1** — bu bir güç göstergesi) → **BULUNDU**: VisDrone'da 1 dejenere + 8 kopya kutu; donusturucu sertlestirildi ([veri_karti.md](../veri_karti.md))
- [x] UAP/UAI verisi sentetik, gerçek örnek sayısı belirtildi
- [x] Hangi hipotezler doğrulandı, hangileri **reddedildi**
- [x] ORB-SLAM3 neden kullanılamadı
- [x] Test setinin ne zaman ayrıldığı ve eğitimde kullanılmadığı

## F2 · Sunum *(ana iş)*
Mevcut `docs/sunum/` altındaki belgeler hazır:
`konusma_metni.md`, `savunma_notlari.md`, `teknoloji_karar_tablosu.md`,
`butun_sunumun_mantigi.md`, `kalkinma_plani_uyumu.md`

**Yeni sonuçlar geldikçe güncelle** — özellikle sayılar değişecek (yeniden eğitim sonrası).

## F3 · Lisans envanteri (NFR_010) *(hafif, ~yarım gün)*
**Dosya:** `docs/lisans_envanteri.md`

| Bileşen | Tür | Lisans | Ticari kullanım |
|---|---|---|---|
| ultralytics | kütüphane | **AGPL-3.0** ⚠️ | Dikkat — yayılgan lisans |
| YOLO11n ağırlıkları | model | AGPL-3.0 | ⚠️ |
| OpenCV | kütüphane | Apache-2.0 | ✅ |
| PyTorch | kütüphane | BSD-3 | ✅ |
| supervision | kütüphane | MIT | ✅ |
| VisDrone | veri | *doğrula* | Akademik |
| KITTI | veri | CC BY-NC-SA | ❌ ticari değil |
| Mid-Air | veri | Akademik, ticari için izin | ❌ |
| Bayraktar TB2 modeli | 3B varlık | **CC BY 4.0** — atıf zorunlu | ✅ atıfla |

> ⚠️ **ultralytics AGPL-3.0** — raporda mutlaka değin. Akademik kullanım sorun değil
> ama "ürünleştirme" konuşulursa bu bir kısıt. Bunu bilmek **artı puan**.

### Kabul kriteri
- [x] Her bileşenin lisansı **kaynağından** doğrulandı (tahmin değil)
- [x] Atıf gerektirenler listelendi, atıflar yapıldı

## F4 · Karar ve onay *(sürekli, hafif)*
Senin onayın olmadan ilerlemeyecek kararlar:
- [x] Hedef risk **α** değeri ne olacak? (konformal için — ör. 0,10) → **α = 0,10** secildi ve ampirik olarak dogrulandi ([konformal_dogrulama.md](../konformal_dogrulama.md))
- [x] İnsan mAP hedefi ne? (öneri: 0,55) → hedef 0,55 idi, **0,589** olculdu
- [x] Hangi model son sürüm olacak? (A4 matrisinden seçim) → `yolo11n_visdrone_v3.pt` @1600; gerekcesi ablasyon belgesinde
- [x] Bölünme oranı 70/15/15 uygun mu?
- [x] Ek veri kümeleri ✅ **ÜÇÜ DE ALINDI** (1 Ocak 2027) — **HERIDAL** 8,3 GB, hazırlandı (train 1378 görüntü / 2865 parça, test 101 / 909; AB-5 kuyrukta). **TinyPerson** 1610 görüntü, kendi şemamıza çevrildi (746+786, 43.796 kutu); lisansı ticari kullanımı ve tanınabilir insan görüntülerinin yayılmasını yasaklıyor, **hiçbir görüntü depoya veya siteye girmeyecek**. **EuRoC** vicon_room1 6,04 GB, V1_01_easy açıldı ve AB-17'de kullanıldı. Alınmayanların gerekçesi Bırakılanlar tablosunda

## F5 · Demo sayfası güncelleme *(hafif)*
`C:\Users\ferhan\Desktop\algin-demo` — yeni sayılar geldikçe güncelle.
Sergide yerel çalıştır:
```
py -m http.server 8777 --directory C:/Users/ferhan/Desktop/algin-demo
```

## F6 · Haftalık entegrasyon kontrolü *(hafif, ~1 saat/hafta)*
- [x] `master` üzerinde 70+ test geçiyor mu?
- [x] A ve B'nin dalları birleşti mi? → **konusuz**: tek kişilik projede ayrı dal yok, her şey `master`'da
- [x] Bu haftanın kabul kriterleri sağlandı mı?

---

# BÖLÜM 5 — Sıralama ve Bağımlılıklar

## Bağımlılık zinciri (kritik yol)
```
A1 (etiket+yeniden eğitim)  ──┐
A2 (üçlü bölünme) ────────────┼──> B3 (konformal) ──> B4 (H4)
B1 (süre ölçümü) ─────────────┤
B2 (kanıt vektörü) ───────────┘
A5 (bozulma) ─────────────────────> B4 (H1, H2)
B5 (Mid-Air) ─────────────────────> B4 (H3)
```

## Sprint planı (4 × 2 hafta — final tarihine göre sıkıştırın)

### Sprint 1 — Temizlik ve temel
| Kişi | Görev |
|---|---|
| **A** | **A1** (etiket + yeniden eğitim), **A2** (üçlü bölünme) |
| **B** | **B1** (süre ölçümü), **B7** (CI) |
| **F** | **F3** (lisans), rapor iskeleti, **F4** kararları ver |

🚩 **Sprint 1 bitişi = bütün sayılar güvenilir.** Bu kilometre taşı geçilmeden
hiçbir sonuç rapora yazılmasın.

### Sprint 2 — Katkı katmanı
| Kişi | Görev |
|---|---|
| **A** | **A5** (bozulma modülü) → B'ye teslim, **A3** başla |
| **B** | **B2** (kanıt vektörü), **B3** başla |
| **F** | Rapor: yöntem bölümü |

### Sprint 3 — Deneyler
| Kişi | Görev |
|---|---|
| **A** | **A3** bitir, **A4** (model matrisi), **A6** (UAP/UAI) |
| **B** | **B3** bitir, **B4** (H1-H4), **B5** (odometri) |
| **F** | Rapor: bulgular; sunum güncelle |

### Sprint 4 — Tamamlama
| Kişi | Görev |
|---|---|
| **A** | **A7** (veri kartı), son eğitim, teslim paketi |
| **B** | **B6** (inceleme arayüzü), **B8** (izlenebilirlik), kod temizliği |
| **F** | Rapor bitir, sunum provası, demo |

---

# BÖLÜM 6 — Veri Seti Araştırması

## 6.1 Şu an kullanılanlar
| Küme | Rol | Durum |
|---|---|---|
| VisDrone2019-DET | Ana tespit | ✅ train 6.471 / val 548 — **test-dev eklenecek (A2)** |
| KITTI odometry | Odometri tabanı | ✅ 151 kare — kara aracı (sınır) |
| Sentetik UAP/UAI | UAP/UAI | ⚠️ 400, hepsi sentetik |

## 6.2 Eklenmesi önerilenler

### Tespit — insan (A3 için)
| Küme | Neden | Risk |
|---|---|---|
| **TinyPerson** | Minik insan için özel tasarım — en iyi eşleşme | Deniz/kıyı ağırlıklı |
| **HERIDAL** | 40-65 m, doğal arazi, arama-kurtarma | Boyutu kaynaklarda tutarsız — **indirince say** |
| **SeaDronesSee** | WACV 2023-25 yarışmaları, bakımlı | Deniz arka planı (alan kayması) |
| **Okutama-Action** | İHA'dan insan | İkincil |

> Zorluk sıralaması (bir çalışmaya göre): HERIDAL (minik) < SeaDronesSee (orta).
> **Alan kayması riski:** deniz verisi kentsel VisDrone'a her zaman iyi aktarılmaz.
> Önce küçük bir alt kümeyle dene, işe yaramazsa vazgeç.

### Odometri (B5 için)
| Küme | Neden | Not |
|---|---|---|
| ⭐ **Mid-Air** | Alçak irtifa İHA, ground-truth poz, simüle GPS+IMU, **aynı yörünge farklı havada** | **Birincil seçim** |
| **TartanAir** | 1.037 dizi, zorlu koşullar, SLAM sınırlarını zorlamak için | H1/H2 için doğal bozulma |
| **EuRoC MAV** | 11 stereo dizi, mocap/lazer ground truth | Standart kıyas — **ama iç mekân** |

> Önerilen: **Mid-Air birincil** (dış mekân İHA), **EuRoC kıyas** (herkes onu kullanıyor,
> sonucun karşılaştırılabilir olur).

### Takip değerlendirmesi
**VisDrone-MOT** — ByteTrack'i gerçek çoklu nesne takip ölçütleriyle (MOTA, IDF1)
değerlendirmek için. Şu an takip hiç nicel ölçülmüyor. **Bu bir boşluk.**

## 6.3 ⚠️ Veri alırken uyulacak kurallar
1. **Lisansı indirmeden önce oku**, F'ye bildir (NFR_010)
2. Her kümeyi **kendi boş klasörüne** indir
3. Sınıf eşlemesini **belgele** (o kümenin "person"ı senin "İnsan"ın mı?)
4. **Test setine asla ek veri karıştırma**
5. Alan kayması riskini ölç: ek veri VisDrone'daki başarıyı **düşürürse** geri al

---

# BÖLÜM 7 — "Bitti" Tanımı

Proje şunların **hepsi** sağlandığında biter:

## Kod
- [x] `master`'da bütün testler geçiyor (hedef: **100+ test**)
- [x] CI yeşil, ruff + mypy temiz → **CI yeşil, ruff temiz**; `mypy` bilerek yok, gerekçesi iş akışı
      dosyasında. 1 Ocak 2027: `py -I scripts/ci_taklidi.py` ile ağır paketsiz de doğrulandı
      (269 geçiyor, 12 atlanıyor, **0 hata**) — bu denetim sırasında CI'yi kıracak bir içe
      aktarma hatası bulunup düzeltildi.
- [x] FR_001–021 ve NFR_001–010'un **hepsi** karşılandı ya da **neden karşılanmadığı yazılı**

## Model
- [x] Doğru etiketlerle yeniden eğitildi
- [x] **Test setinde** (hiç eğitimde kullanılmamış) ölçüldü
- [x] Model seçimi gerekçeli (A4 matrisi)

## Katkı
- [x] Y1 kanıt vektörü çalışıyor
- [x] Y2 konformal kalibrasyon çalışıyor, **garanti ampirik olarak doğrulandı**
- [x] H1–H4 koşuldu, sonuçlar yazıldı

## Belge
- [ ] Rapor bitti ⛔ **KULLANICIDA**
- [x] Lisans envanteri bitti → envanter `veri_karti.md`'de; **LICENSE eklendi** (AGPL-3.0, ultralytics zorunlu kiliyor)
- [x] Veri kartı bitti
- [ ] Sunum provası yapıldı ⛔ **YAPILMADI**

---

# BÖLÜM 8 — Riskler

| Risk | Olasılık | Etki | Önlem |
|---|---|---|---|
| Yeniden eğitim GPU bulamamak | Orta | Yüksek | Colab Pro; sprint 1'de hemen başla |
| İnsan mAP hedefi tutmaz | Orta | Orta | Hedefi düşür, **nedenini ölç** — bu da sonuç |
| Mid-Air indirme/boyut sorunu | Orta | Orta | Alt kümeyle başla |
| ORB-SLAM3 yine derlenmez | **Yüksek** | Düşük | 1 gün sınır koy, sonra vazgeç ve belgele |
| Ek veri alan kayması yaratır | Orta | Orta | Küçük alt kümeyle dene, zarar görürsen geri al |
| A ve B aynı dosyayı bozar | Düşük | Yüksek | Dosya sahipliği tablosu (Bölüm 3) |
| Konformal garanti tutmaz | Düşük | **Yüksek** | Önce sentetik veriyle doğrula (B3 kabul kriteri) |
| Son hafta entegrasyon krizi | Orta | Yüksek | **F6 haftalık kontrol** — biriktirme |

---

# BÖLÜM 9 — İlk Hafta: Hemen Başlanacaklar

| Kim | Ne | Neden hemen |
|---|---|---|
| **A** | VisDrone train setini indirmeye başla (~1,4 GB) | Her şeyin önkoşulu, indirme uzun sürer |
| **A** | Etiketleri yeniden dönüştür, **38.759**'u doğrula | KUSUR-1/2 |
| **B** | `timing.py` yaz | Kısa iş, A4'ü açar |
| **B** | CI kur | Bir kez kurulur, sürekli korur |
| **F** | **F4**'teki 5 kararı ver | A ve B bunları bekliyor |
| **F** | Lisans envanterine başla | Veri indirmeden önce lisansları bilmek gerek |

---

**Son söz:** Bu projenin mimarisi zaten sağlam ve testleri geçiyor.
Kalan iş **yeni bir sistem kurmak değil** — mevcut sistemdeki üç boşluğu kapatmak:
*doğru veri*, *dürüst ölçüm*, *vaat edilen güvenilirlik katmanı*.
Üçü de tanımlı, bölünmüş ve ölçülebilir.

- [ ] **yolo11s VE yolo11m satırlarını sessiz makinede yeniden ölç**
      (eş-gecikme). İki satırın da **süreleri** kirli: ölçüm sırasında ayrı bir
      işlemci işi koşuyordu. Kanıt: her ikisinde de daha yüksek çözünürlük daha
      hızlı görünüyor (`yolo11s` 1600 < 1280; `yolo11m` 1280 < 960) — fiziksel
      olarak imkânsız. Temiz olan `yolo11n` ve `yolo11n+P2` satırları, ben
      makineye iş vermeden önce (05:37–05:52) ölçüldü ve karar onlara dayanıyor.
      **Doğruluk değerleri etkilenmedi**, yalnız süreler. Bu iki modelin hiçbir
      ayarı bütçeye sığmadığı için sonuç değişmiyor; tablo yine de düzeltilmeli.
      GPU boşalınca: `py scripts/es_gecikme.py --butce-ms 33`, başka hiçbir iş
      koşmasın. Ayrıntı: `docs/es_gecikme.md` bölüm H2.

- [ ] **1920 pikseli dene (ucuz, egitim yok)** — es-gecikme olcumu n@1600'un
      23,2 ms'de kaldigini, yani **10 ms bosluk** oldugunu gosterdi; cozunurluk
      artisi da tekduze kazandiriyordu (0,4512 → 0,5392 → 0,5757 → 0,5868).
      1920 butceye sigarsa kazanc bedavaya gelir. **Beklenti dusuk tutulmali:**
      1280→1600 yalnizca +0,011 verdi, yani 1600→1920 buyuk olasilikla gurultu
      esiginin (0,0111) icinde kalir; ayrica model 960'ta egitildi, cozunurluk
      acildikca olcek uyumsuzlugu buyuyor. Yine de 6 dakikalik bir dogrulama
      kosusu. GPU bosalinca:
      `py scripts/es_gecikme.py --butce-ms 33` icindeki COZUNURLUK listesine
      1920 eklenip yalniz yolo11n kolu kosulabilir.


---

## 1 Ocak 2027 gecesinin açtığı işler

Gece yedi kol koştu. Sonuçlar: `docs/rapor_sayilari.md` bölüm 7,
`docs/ablasyon_veri_model.md`, `docs/elenenler_defteri.md` A7–A10.

- [ ] **AB-5'i dağıtım tarifiyle yeniden eğit (960'ta eğitim, 1600'de ölçüm).**
  Gecenin tek kazananı: HERIDAL testinde 0,1992 → **0,6599** (3,3 kat),
  VisDrone'daki bedeli sıfır. **Ama bir ayrımı korumak şart:** ön kayıt
  ölçütü "VisDrone test-dev'de v3'ü geçmek" diyor ve AB-5 bunu geçmeyecek
  (VisDrone'da farkı gürültüde). AB-5 sisteme **doğruluk kazancı olarak
  değil, kapsam kararı olarak** girer: arazi ortamı yeteneği ekliyor,
  şehirden bir şey götürmüyor. Ölçütü sonradan gevşetmiyoruz, kolu farklı
  bir gerekçeyle alıyoruz — rapora böyle yazılacak.
- [ ] **Sert negatif madenciliği (UAP/UAİ).** Çatı, otopark, kort, beton saha
  içeren gerçek görüntüleri UAP/UAİ etiketi *olmadan* eğitime katmak.
  Hayaletin tam olarak çıktığı yerler bunlar. Veri toplamadan yapılabilecek
  en ucuz iyileştirme. `docs/uap_uai_hayalet_tanisi.md`.
- [x] **AB-23 Shape-IoU** yazıldı, kuyrukta (7 test).
- [x] **AB-24 Soft-NMS** yazıldı, kuyrukta (7 test). Eğitim istemiyor.
- [ ] **UAP ve UAİ'yi tek sınıfa indirmeyi değerlendir.** Model ikisini zaten
  ayırt etmiyor (kosinüs benzerliği 0,998); iki ayrı sınıf iddiası ölçümle
  desteklenmiyor.
- [x] **AB-21'in sayaç sorunu kapandı** (paylaşılan sayaç yerine ön uçuş kontrolü). `workers > 0` iken
  süreç-içi sayaç yanlış alarm veriyor (bkz. elenenler defteri D3). Bekçinin
  kendisi güvenilir değilse bekçi değildir.
- [x] **NWD yerleşimi sorusu kapandı** — atamaya da kayba da koymak
  kazandırmıyor (A7, A8); uyarlanan ağırlık zarar veriyor (A9).
- [x] **AB-5 koştu ve doğru metrikle ölçüldü.**
