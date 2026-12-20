# KİŞİ B — Sistem ve Güvenilirlik Mühendisi
## Görev Dosyası

**Proje:** Hava Aracı Görüntülerinden Çok Görevli Algılama ve Konum Kestirimi
**Depo:** https://github.com/ferhancibik/bitirmeprojesi
**Rolün:** Projenin **özgün bilimsel katkısını** ve simülasyon/deney altyapısını sen yazacaksın
**Takım:** F (Ferhan — rapor/sunum/arayüz/ablasyon) · A (veri ve model) · **B (sen)**

---

# 1. Önce Projeyi Anla

## 1.1 Sistem ne yapıyor?

Tek bir İHA kamerasından gelen görüntü akışında **beş görev** birlikte koşuyor:
nesne tespiti, hareket analizi, iniş alanı kararı, konum kestirimi (GPS yokken),
referans eşleştirme.

## 1.2 🔑 Projenin özgün iddiası — ve senin işin

Çalışan bir tespit sistemi yapmak yeni bir şey değil. Bu projenin iddiası şu:

> **Sistem sadece cevap vermiyor; cevabına ne kadar güvenilebileceğini de ölçüyor
> ve güvenemediğinde karar vermekten çekiniyor.**

Bunun iki katmanı var ve **ikisi de şu anda kodda YOK:**

| Katman | Ne yapacak | Durum |
|---|---|---|
| **Y1 — Kanıt vektörü** | Her kareden 13 gösterge toplayıp 3 boyuta indirir, İYİ/ORTA/ZAYIF der | ❌ Yazılmamış |
| **Y2 — Konformal risk kontrolü** | Hedef hata oranından eşik türetir, kanıt zayıfsa çekinir | ❌ Yazılmamış |

> ### Bu iki katmanı sen yazacaksın. Projenin bilimsel katkısı senin elinde.

## 1.3 Neden "konformal risk kontrolü"?

Alışılmış yaklaşım: eşiği sezgiyle seç (0,5? 0,7?), sonra hata ne çıkarsa ona bak.

Bu projenin yaklaşımı **tersi**: *"en fazla %10 hata kaldırabilirim"* de,
**eşik oradan geriye doğru hesaplansın.**

Konformal risk kontrolünün (Angelopoulos vd., ICLR 2024) verdiği garanti:

```
E[L] ≤ α
```

Ve bu garanti **dağılımdan bağımsız** (modelin doğru olduğunu varsaymıyor) ve
**sonlu örneklemde** geçerli (asimptotik değil). Tek şartı: **değişilebilirlik**
(exchangeability) — kalibrasyon ve test verisinin aynı dağılımdan gelmesi.

> ⚠️ **Projenin en kırılgan noktası burası.** Videoda ardışık kareler bağımsız değil.
> Çözüm: kalibrasyon/test ayrımını **kare düzeyinde değil, uçuş/sekans düzeyinde** yap.
> A bunu `splits.json`'da zaten sekans düzeyinde yapıyor — ona güven ama **doğrula.**

## 1.4 Bugünkü durum

| Konu | Durum |
|---|---|
| Mimari | ✅ 19 modül, 2.480 satır |
| Testler | ✅ **70/70 geçiyor** (~24 sn) |
| Boru hattı | ✅ Uçtan uca çalışıyor |
| **Y1 + Y2** | 🔴 **Yok — senin işin** |
| Süre ölçümü | 🔴 Yok |
| Simülasyon (uçuş) | 🔴 Yok |
| Odometri | 🟡 Taban sürüm: sağlıklı 0,70 m / GPS kesintisinde **16,66 m** |

---

# 2. Kurulum

```powershell
py -m pip install torch torchvision
py -m pip install -r requirements.txt
py scripts/setup_check.py
py -m pytest tests -q          # 70/70 geçmeli
```

> Bu makinede `python` bozuk bir Store kısayolu. **Her zaman `py` kullan.**

## Mimariyi anlamak için okunacak sıra
```
1. src/uav_perception/schema.py             ← veri sözleşmeleri
2. src/uav_perception/pipeline/session_runner.py  ← her şeyin aktığı yer
3. src/uav_perception/db.py                 ← 7 tablo, SQLAlchemy ORM
4. src/uav_perception/quality.py            ← Laplacian, SafeFrameGuard
5. src/uav_perception/evaluation/           ← mevcut değerlendirme
```

---

# 3. Dosya Sahipliğin

## Senin
```
src/uav_perception/reliability/    ← YENİ, sen kuracaksın
src/uav_perception/timing.py       ← YENİ
src/uav_perception/evaluation/
src/uav_perception/pipeline/
src/uav_perception/odometry/
src/uav_perception/schema.py       ← senin sorumluluğunda (A haber verir)
src/uav_perception/db.py           ← senin sorumluluğunda
scripts/run_experiment.py          ← YENİ
sim/                               ← YENİ, simülasyon
```

## Dokunmayacakların
```
data/                              ← A
src/uav_perception/detection/      ← A
src/uav_perception/degradation.py  ← A yazar, sen KULLANIRSIN
scripts/ (veri ve eğitim olanlar)  ← A
src/uav_perception/review/         ← F (inceleme arayüzü)
.github/                           ← F (CI)
docs/sunum/                        ← F
```

## Dal düzeni
```bash
git checkout -b sistem/b2-kanit-vektoru
py -m pytest tests -q      # geçmeden PR açma
git push -u origin sistem/b2-kanit-vektoru
```

---

# 4. GÖREVLERİN

---

## 🔴 B1 · Süre Ölçümü
**Öncelik: EN YÜKSEK · Tahmini: 2 gün · İLK İŞ**
**⚠️ A'nın model matrisi (A4) buna bağlı — hızlı bitir.**

### Neden?
Sunumdaki Slayt 11 iki gösterge vaat ediyor: **"araçta karar gecikmesi [ms]"** ve
**"kare süresi [ms]"**. İkisi de **ölçülmüyor.**

`experiment_log.py` sadece deneyin **tamamının** süresini tutuyor
(`duration_sec`). `teknofest_client.py`'deki `time.monotonic()` ölçüm değil,
**hız sınırlama**.

### Dosya
`src/uav_perception/timing.py`

```python
from contextlib import contextmanager
from time import perf_counter

@contextmanager
def stage(name: str, sink: TimingSink):
    """Aşama süresini perf_counter ile ölçer ve sink'e yazar."""
    t0 = perf_counter()
    try:
        yield
    finally:
        sink.record(name, (perf_counter() - t0) * 1000.0)  # ms
```

### Adımlar
1. `timing.py` yaz
2. `session_runner.py`'de **her aşamayı** sar:
   `kalite` · `tespit` · `takip` · `iniş` · `odometri` · `referans` · `gönderim`
3. `db.py`'ye yeni tablo: **`KareSure`** → `frame_id`, `asama`, `sure_ms`
4. `scripts/timing_report.py`: aşama başına **p50 / p95 / maks** tablosu

### ✅ Kabul kriteri
- [ ] 30 karelik demo oturumunda **bütün aşamalar** ölçülüyor
- [ ] Veritabanına yazılıyor ve geri okunabiliyor
- [ ] `scripts/timing_report.py` tablo üretiyor
- [ ] **Ölçüm yükü toplam sürenin < %2'si** (ölçüm sistemi yavaşlatmamalı — bunu ölç ve yaz)
- [ ] `tests/test_timing.py` geçiyor
- [ ] **A'ya haber ver** — A4 için bekliyor

---

## 🔴 B2 · Y1 — Kanıt Vektörü Toplama Katmanı
**Öncelik: EN YÜKSEK · Tahmini: 1 hafta**

### Durum
13 göstergenin **yaklaşık 9'u zaten modüllerin içinde hesaplanıyor** — ama onları
**toplayan, kaydeden ve özetleyen katman yok.**

### Dosya
`src/uav_perception/reliability/evidence.py`

### 13 gösterge

| # | Gösterge | Kaynak | Durum |
|---|---|---|---|
| 1 | Laplacian varyansı (netlik) | `quality.py` | ✅ var |
| 2 | Parlaklık / kontrast | `quality.py` | ✅ var |
| 3 | Tespit sayısı | `detection/detector.py` | ✅ var |
| 4 | Ortalama güven | `detection/detector.py` | ✅ var |
| 5 | Güven dağılımının entropisi | — | 🆕 yaz |
| 6 | Kutu boyutu dağılımı (medyan alan) | `detector.py` | ✅ var |
| 7 | Takip kimliği kararlılığı | `tracking/tracker.py` | ✅ var |
| 8 | Takip kaybı sayısı | `tracking/tracker.py` | ✅ var |
| 9 | Homografi iç-nokta oranı | `tracking/motion_compensation.py` | ✅ var |
| 10 | SIFT eşleşme sayısı | `reference_matching/sift_matcher.py` | ✅ var |
| 11 | RANSAC iç-nokta oranı | `sift_matcher.py` | ✅ var |
| 12 | VO yeniden izdüşüm hatası | `odometry/visual_odometry.py` | ✅ var |
| 13 | Kareler arası tutarlılık | — | 🆕 yaz |

### Tasarım

```python
@dataclass(frozen=True)
class EvidenceVector:
    frame_id: int
    values: dict[str, float]     # 13 gösterge
    def to_dimensions(self) -> tuple[float, float, float]: ...
    def grade(self) -> Literal["IYI", "ORTA", "ZAYIF"]: ...

def collect(frame_ctx) -> EvidenceVector: ...
```

### 13 → 3 boyut indirgeme

| Boyut | Hangi göstergeler |
|---|---|
| **Görüntü kalitesi** | 1, 2, 13 |
| **Tespit güveni** | 3, 4, 5, 6 |
| **Geometrik tutarlılık** | 7, 8, 9, 10, 11, 12 |

> 🔑 **PCA yerine elle tanımlı gruplama tercih et.** PCA daha "havalı" ama
> **yorumlanamaz** — hoca "bu boyut ne demek?" diye sorduğunda cevabın olmalı.
> Elle tanımlıysa: *"birinci boyut görüntünün ne kadar net olduğu."* Net cevap.

### Eksik gösterge politikası
Bir gösterge hesaplanamazsa (örn. referans verilmemişse SIFT yok):
**`None` bırakma** — **gerekçeli bir varsayılan** ata ve bunu `docs/kanit_vektoru.md`'de
belgele. Yoksa aşağıdaki konformal katman çöker.

### ✅ Kabul kriteri
- [ ] 13 göstergenin hepsi her karede üretiliyor
- [ ] Eksik gösterge politikası uygulandı ve belgelendi
- [ ] `KanitVektoru` DB tablosu, yazılıp okunabiliyor
- [ ] Demo oturumunda 13×30 matris üretildi
- [ ] `docs/kanit_vektoru.md`: her göstergenin **tanımı, aralığı, neden seçildiği**
- [ ] `tests/test_evidence.py`

---

## 🔴 B3 · Y2 — Konformal Risk Kontrolü
**Öncelik: EN YÜKSEK · Tahmini: 1,5 hafta**
**Bağımlılık:** A2 (kalibrasyon seti) + B2 (kanıt vektörü)

### Dosya
`src/uav_perception/reliability/conformal.py`

```python
def calibrate(scores, losses, alpha: float, groups=None) -> Threshold:
    """Hedef risk alpha icin esigi kalibrasyon kumesinden turetir.

    (n+1) paydasi ZORUNLU - sonlu orneklem duzeltmesi.
    groups verilirse Mondrian (grup-kosullu) kalibrasyon yapar.
    """

def decide(score, threshold) -> Literal["karar", "cekin"]: ...
```

### Zorunlu teknik şartlar

| Şart | Neden |
|---|---|
| **(n+1) paydası** | Sonlu örneklem düzeltmesi. `n` kullanırsan garanti **tutmaz** |
| **Mondrian gruplama** | İYİ/ORTA/ZAYIF grupları **ayrı** kalibre edilecek |
| **Sekans düzeyinde ayrım** | Kalibrasyon/test **uçuş düzeyinde** ayrı. Kare düzeyinde bölersen değişilebilirlik kırılır ve garanti **yalan** olur |
| **Çekinme oranı** | Her α için raporlanacak |

### 🔑 Garanti doğrulaması — bu adımı atlama

Kod yazmak yetmez, **garantinin tuttuğunu göstermen** gerekiyor:

```
1. Sentetik veri üret (dağılımını sen biliyorsun)
2. 1.000 kez tekrarla: kalibre et → test et → gerçekleşen riski kaydet
3. Ampirik risk ≤ α olmalı (tolerans içinde)
4. Histogram çiz
```

Bu, savunmada **en güçlü slaytın** olacak: *"garantiyi iddia etmiyorum, ölçtüm."*

### ✅ Kabul kriteri
- [ ] Sentetik doğrulama: 1.000 tekrarda ampirik risk ≤ α
- [ ] Gerçek kalibrasyon kümesinde eşik türetildi
- [ ] **Test setinde gerçekleşen risk ≤ α** gösterildi
- [ ] **Risk–çekinme eğrisi** grafiği (α değiştikçe çekinme oranı nasıl değişiyor)
- [ ] Mondrian gruplama çalışıyor, ZAYIF grubunda da garanti tutuyor
- [ ] `docs/konformal_dogrulama.md`
- [ ] `tests/test_conformal.py`

> 🔑 **Bu görev bittiğinde projenin özgün katkısı artık iddia değil, çalışan kod.**

---

## 🔴 B4 · Simülasyon Ortamı (Gazebo + PX4 SITL)
**Öncelik: Yüksek · Tahmini: 1,5-2 hafta · ⚠️ Riskli iş, go/no-go kapısı var**

### Neden simülasyon?

Şu an projede **üç** benzetim var ama hiçbiri **uçuş** benzetimi değil:

| Var olan | Ne benzetiyor |
|---|---|
| `LocalServerSimulator` | Yarışma **sunucusunu** (HTTP 406, sıra kuralı) |
| `eval_vo_kitti_sample.py` | **GPS kesintisini** (ilk %60 sağlıklı, son %40 kesinti) |
| Sentetik UAP/UAI üreteci | Veri üretimi (simülatör değil) |

**Uçuş simülatörü yok.** Gazebo bunu verir, ve üç şeyi birden çözer:

| Kazanım | Açıklama |
|---|---|
| ⭐ **Bedava ground truth** | Simülatör aracın gerçek konumunu **tam olarak** bilir → odometri hatası doğrudan ölçülür |
| ⭐ **Kapalı döngü test** | GPS'i uçuşun ortasında kesip sistemin tepkisini canlı ölç — **H3'ün ideal ortamı** |
| ⭐ **Kontrollü koşul** | İrtifa, ışık, sis, güneş açısı kadranla ayarlanır — **H1/H2'nin ideal ortamı** |

### Doğrulanmış yığın (2026 itibarıyla)

```
PX4 v1.17  +  Gazebo Harmonic  +  ROS 2 Humble (veya Jazzy)
```

| Bileşen | Rol |
|---|---|
| **PX4 SITL** | Uçuş kontrol yazılımı, yazılım içinde koşuyor |
| **Gazebo Harmonic** | Fizik + görsel sahne + sensör modelleri |
| **ROS 2** | Görüntüyü ve telemetriyi dışarı taşıyan omurga |
| `ros_gz_bridge` | Gazebo kamera akışını ROS 2'ye köprüler |
| **Micro XRCE-DDS Agent** | PX4 ↔ ROS 2 bağlantısı |

### ⭐ Kritik ayrıntı: doğru airframe

```bash
make px4_sitl gz_x500_mono_cam_down
```

`gz_x500_mono_cam_down` = **aşağı bakan tek kameralı quadrotor.**
Bu tam olarak bizim senaryomuz. `gz_x500` (kamerasız) ile başlama, zaman kaybı.

### Aşamalı kurulum — her aşama bir kontrol noktası

```
Aşama 1: WSL2 + Ubuntu 22.04 kur
         ✓ Kontrol: uname -a çalışıyor

Aşama 2: PX4 SITL + Gazebo Harmonic
         ✓ Kontrol: make px4_sitl gz_x500  → araç havalanıyor

Aşama 3: Kameralı airframe
         ✓ Kontrol: make px4_sitl gz_x500_mono_cam_down → Gazebo'da kamera görünüyor

Aşama 4: ROS 2 köprüsü
         ✓ Kontrol: ros2 topic echo /camera → sensor_msgs/msg/Image akıyor

Aşama 5: Boru hattına bağla
         ✓ Kontrol: session_runner simülasyon karelerini işliyor

Aşama 6: Senaryolar
         ✓ Kontrol: GPS kesintili uçuş kaydı alınabiliyor
```

### ⚠️ Bilinen tuzak
Bir kullanıcı kamerayı Gazebo'da görüp ROS 2'de görememiş. Sebep: **sürüm uyuşmazlığı**
— birden fazla gazebo kurulumu çakışmış. Çözüm: **bütün gazebo kurulumlarını kaldır**,
ROS 2 dokümanındaki tek sürümü kur.

> Ayrıca: ROS 2'de sensör verisi almak, o verinin PX4 kestiricisine gittiği
> anlamına **gelmez**. İkisi ayrı şeyler.

### 🚦 GO / NO-GO KAPISI

> **Aşama 3'e (kameralı airframe) 5 iş günü içinde ulaşamazsan DUR.**
>
> Yedek plan: **Mid-Air** veri kümesi
> (Fonder & Van Droogenbroeck, CVPR Workshops 2019 — midair.ulg.ac.be).
> Hazır üretilmiş İHA uçuşları, ground-truth poz, simüle GPS+IMU ve
> ⭐ **aynı yörünge farklı hava koşullarında** — H1/H2/H3 için fazlasıyla yeterli.
>
> Bu bir başarısızlık değil, **zaman yönetimi.** F'ye haber ver ve geç.

### Yararlanılabilecek hazır örnekler
Topluluk depolarında PX4 + ROS 2 + Gazebo + YOLO kuran hazır şablonlar var
(ör. `PX4-ROS2-Gazebo-YOLOv8`, Docker tabanlı referans ortamlar).
**Sıfırdan kurma — çalışan bir şablondan başla.**

### ✅ Kabul kriteri
- [ ] `sim/README.md`: adım adım kurulum, **başkası tekrar edebilmeli**
- [ ] Kameralı araç uçuyor, görüntü ROS 2'den alınıyor
- [ ] En az **3 senaryo** tanımlı: normal uçuş · GPS kesintili · düşük ışık/sisli
- [ ] Her senaryodan **kayıt** alınabiliyor (görüntü + ground-truth poz)
- [ ] Kayıtlar `session_runner`'a besleniyor
- [ ] Docker ya da betikle **tek komutla** ayağa kalkıyor
- [ ] NO-GO olduysa: karar ve gerekçe `docs/simulasyon_karari.md`'de yazılı

---

## B5 · H1–H4 Deney Altyapısı
**Öncelik: Yüksek · Tahmini: 1 hafta**
**Bağımlılık:** A5 (bozulma modülü) + B2 + B3 + B4 (veya Mid-Air)

### Dosya
`scripts/run_experiment.py`

```
Girdi : YAML yapılandırma
Çıktı : runs/experiments/<ad>/sonuc.jsonl
Kayıt : yapılandırma + git özeti + tohum + ortam + sonuç
Şart  : aynı tohum → aynı sonuç
```

### Dört hipotez

| Hipotez | Bağımsız değişken | Ölçülen | Taban |
|---|---|---|---|
| **H1** | Bozulma seviyesi 0→5 | mAP50, çekinme oranı | — |
| **H2** | Bozulma türü (6 tür) | Hangi tür en çok zarar veriyor | — |
| **H3** | GPS kesinti süresi | Konum hatası [m] | **16,66 m** |
| **H4** | Kalibrasyon var/yok | Gerçekleşen risk vs hedef risk α | — |

### ✅ Kabul kriteri
- [ ] Dört hipotez de koşuldu, sonuç dosyaları var
- [ ] Her hipotez için grafik
- [ ] `docs/hipotez_sonuclari.md`: her biri **doğrulandı / reddedildi**, sayıyla
- [ ] Tekrarlanabilirlik kanıtı: aynı tohumla iki koşu, aynı sonuç
- [ ] **Reddedilen hipotez dürüstçe yazıldı** — bu başarısızlık değil, bulgudur

---

## B6 · Odometri v2
**Öncelik: Orta · Tahmini: 1 hafta**

### Mevcut durum
```
Sağlıklı (GPS ölçeği veriyor) :  0,70 m
GPS kesintisi (saf görüntü)   : 16,66 m   ← düşürülecek
```

**Kök sebep:** monoküler **ölçek belirsizliği**. `recoverPose` **birim uzunlukta**
öteleme döndürüyor — yön doğru, mesafe bilinmiyor.

### Denenecekler

| Yöntem | Açıklama | Zorluk |
|---|---|---|
| **(a) Bilinen yükseklik** | Düz zemin + bilinen kamera yüksekliği → ölçek çıkar | 🟢 Kolay, önce bunu dene |
| **(b) IMU tümleştirme** | Mid-Air'de ve Gazebo'da simüle IMU var | 🟡 Orta |
| **(c) ORB-SLAM3** | Döngü kapatma birikmiş hatayı geri alır | 🔴 Zor |

### ⚠️ ORB-SLAM3 hakkında
Windows'ta bir kez denendi ve **yenildi** (Pangolin, g2o, DBoW2, Eigen3 derlenemedi).
WSL2 kurulduysa (B4) tekrar denenebilir.

> **1 iş günü sınırı koy.** Olmuyorsa bırak ve `docs/odometri_v2.md`'ye
> *"denendi, şu sebeple olmadı"* yaz. Bu geçerli bir sonuçtur.

### ✅ Kabul kriteri
- [ ] Mid-Air (veya Gazebo) üzerinde taban VO ölçüldü — **KITTI ile aynı protokol**
- [ ] En az **bir** ölçek kurtarma yöntemi denendi
- [ ] Önce/sonra tablosu: kesinti hatası ne oldu?
- [ ] İyileşme yoksa **neden olmadığı** yazılı
- [ ] `docs/odometri_v2.md`

---

## 🔬 B7 · Güvenilirlik Yöntem Ablasyonları
**Öncelik: Yüksek · Tahmini: 4-5 gün · Sprint 3**

> F de ablasyon yapıyor (takip, eşleştirme) ve A da (veri, model).
> **Senin payın: güvenilirlik ve kalite yöntemleri.** Çakışma yok.

### Ortak protokol
Tohum **42** · ölçüm **test** setinde · 3 tekrar · `runs/ablation/` · tek değişken

---

#### AB-12 · Neden konformal? (softmax eşiği değil) ⭐ en önemlisi

| Kol | Yöntem |
|---|---|
| A | Softmax eşiği (0,5 sabit) |
| B | Softmax eşiği (val'de ayarlanmış) |
| C | MC-dropout belirsizliği |
| D | **Konformal risk kontrolü** |

**Ölçülecek:** hedef risk α = 0,10 verildiğinde **gerçekleşen risk** ne?

**Beklenen:** A, B, C hedefi **tutturamaz** (softmax olasılıkları kalibre değildir),
D tutturur.

✅ **Çıktı:** *"Softmax eşiğiyle hedef %10 risk istendiğinde gerçekleşen %X oldu;
konformal ile %Y — hedefin altında. Garanti farkı budur."*

> Bu tablo savunmanın **en güçlü kanıtı.** Buraya emek ver.

---

#### AB-13 · Mondrian gruplama gerekli mi?

| Kol | Kalibrasyon |
|---|---|
| A | Marjinal (tek eşik, herkese) |
| B | **Mondrian** (İYİ/ORTA/ZAYIF ayrı eşik) |

**Ölçülecek:** **ZAYIF** grubunda risk tutuyor mu?

**Beklenen:** Marjinal kalibrasyon ortalamada tutar ama **zor karelerde patlar**.
Mondrian her grupta tutar.

✅ **Çıktı:** gruplamanın gerekliliğinin sayısal kanıtı.

---

#### AB-14 · Neden Laplacian varyansı?

| Kol | Bulanıklık ölçütü |
|---|---|
| A | **Laplacian varyansı** (mevcut) |
| B | Tenengrad (Sobel gradyan) |
| C | Brenner gradyanı |
| D | FFT yüksek frekans enerjisi |

A5'in bozulma modülünü **yer gerçeği** olarak kullan (hangi karenin ne kadar
bulanık olduğunu biliyorsun) → her ölçütün **AUC**'unu hesapla.

✅ **Çıktı:** *"Laplacian AUC = X ile en iyi/yeterli, üstelik en ucuz."*

---

#### AB-15 · Kanıt vektörü gerçekten bilgi taşıyor mu? ⭐

Bu, **Y1'in varlık sebebinin testi.**

| Kol | Girdi |
|---|---|
| A | Sadece model güveni |
| B | **13 göstergenin tamamı** |
| C | 3 boyuta indirgenmiş hali |

**Ölçülecek:** hatayı önceden kestirme başarısı (AUC).

**Beklenen:** B > A. Eğer **B ≈ A** çıkarsa kanıt vektörü ek bilgi taşımıyor demektir
— bu da **dürüstçe raporlanacak önemli bir bulgudur.**

✅ **Çıktı:** 13 göstergeyi toplamanın gerekçesi (ya da gereksizliğinin itirafı).

---

#### AB-16 · Ölçek kurtarma ne kadar işe yarıyor?

| Kol | Odometri |
|---|---|
| A | Taban (ölçek yok) — **16,66 m** |
| B | Bilinen yükseklikten ölçek |
| C | IMU tümleştirmeli |

✅ **Çıktı:** H3 için doğrudan kanıt.

---

### ✅ B7 Kabul kriteri
- [ ] 5 ablasyon koşuldu (AB-12 … AB-16)
- [ ] `docs/ablasyon_guvenilirlik.md`: tablo + yorum
- [ ] Her deneyde tek değişken değişti, bu belgede yazılı
- [ ] **Negatif sonuçlar da yazıldı**
- [ ] F'ye teslim — `teknoloji_karar_tablosu.md`'ye bağlanacak

---

## B8 · İzlenebilirlik (NFR_007)
**Öncelik: Orta · Tahmini: 2-3 gün · Sprint 4**

Gereksinim:
> *"Kararın kare, model ve yapılandırması sonradan bulunabilecektir."*

Her karar kaydına bağlanacak: **kare kimliği · model sürümü ve özeti (hash) ·
yapılandırma özeti · git commit özeti · tohum**

### ✅ Kabul kriteri
- [ ] Herhangi bir karardan geriye: hangi model, hangi ayar, hangi kod sürümü — bulunabiliyor
- [ ] `tests/test_traceability.py`

---

# 5. Zaman Planı

| Sprint | Görevlerin |
|---|---|
| **Sprint 1** | **B1** (süre ölçümü — hızlı bitir, A bekliyor) · **B4** kuruluma başla (uzun iş) |
| **Sprint 2** | **B2** (kanıt vektörü) · **B3** başla · **B4** devam + **go/no-go kararı** |
| **Sprint 3** | **B3** bitir · **B5** (H1-H4) · **B7** (ablasyonlar) |
| **Sprint 4** | **B6** (odometri) · **B8** (izlenebilirlik) · kod temizliği |

## Kritik yol
```
A2 (kalibrasyon seti) ──┐
B2 (kanıt vektörü) ─────┼──> B3 (konformal) ──> B5 (H4) ──> B7 (AB-12,13,15)
A5 (bozulma) ───────────┴──> B5 (H1, H2)
B4 (simülasyon) ────────────> B5 (H3) ──> B6
```

---

# 6. Kiminle Ne Zaman Konuşacaksın

| Durum | Kime | Ne zaman |
|---|---|---|
| B1 bitti (süre ölçümü) | **A** | Hemen — A4 bekliyor |
| Kalibrasyon seti lazım | **A** | A2 bitince |
| Bozulma modülü lazım | **A** | A5 bitince |
| `schema.py` / `db.py` değişecek | **A** | Değişiklikten **önce** |
| Simülasyon go/no-go | **F** | 5. iş günü |
| Ablasyon sonuçları | **F** | B7 bitince |
| Hipotez sonuçları | **F** | B5 bitince |

---

# 7. Kontrol Listesi

- [ ] B1 — Süre ölçümü, yük < %2
- [ ] B2 — 13 gösterge toplanıyor, 3 boyuta iniyor
- [ ] B3 — Konformal çalışıyor, **garanti ampirik olarak doğrulandı**
- [ ] B4 — Simülasyon ayakta **ya da** NO-GO kararı belgeli
- [ ] B5 — H1-H4 koşuldu
- [ ] B6 — Odometri v2 ölçüldü
- [ ] B7 — 5 ablasyon bitti
- [ ] B8 — İzlenebilirlik
- [ ] Bütün testler geçiyor
- [ ] Dalların master'a birleşti

---

**Son not:** Senin yazdığın iki modül (Y1 ve Y2) olmadan bu proje
"çalışan bir YOLO uygulaması" olarak kalır. Onlarla birlikte
**bir araştırma katkısı** olur. En kritik rol sende.
