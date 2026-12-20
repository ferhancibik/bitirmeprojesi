# KİŞİ A — Veri ve Model Mühendisi
## Görev Dosyası

**Proje:** Hava Aracı Görüntülerinden Çok Görevli Algılama ve Konum Kestirimi
**Depo:** https://github.com/ferhancibik/bitirmeprojesi
**Rolün:** Veri hattı ve tespit modelinden sorumlusun
**Takım:** F (Ferhan — rapor/sunum/onay) · **A (sen)** · B (sistem ve güvenilirlik)

---

# 1. Önce Projeyi Anla

## 1.1 Proje ne yapıyor?

Tek bir İHA kamerasından gelen görüntü akışı üzerinde **beş görevi birlikte** yürüten
bir görüş sistemi:

| # | Görev | Ne yapıyor |
|---|---|---|
| 1 | **Nesne tespiti** | Taşıt ve İnsan bulma |
| 2 | **Hareket analizi** | Nesne hareketli mi, duruyor mu (kamera hareketini telafi ederek) |
| 3 | **İniş alanı** | UAP (uygun) / UAI (uygun değil) işaretlerini bulup iniş kararı verme |
| 4 | **Konum kestirimi** | GPS kesildiğinde görüntüden konum bulma (görsel odometri) |
| 5 | **Referans eşleştirme** | Verilen referans görüntüyü sahnede arama (SIFT + RANSAC) |

**Projenin özgün iddiası** şu: sistem sadece cevap vermiyor, **cevabına ne kadar
güvenilebileceğini de ölçüyor** ve güvenemediğinde **karar vermekten çekiniyor.**
Bu güvenilirlik katmanını **B** yazacak; sen ona sağlam veri ve model vereceksin.

## 1.2 Sınıf şeması

```
0 = Taşıt    1 = İnsan    2 = UAP    3 = UAI
```

> ⚠️ **Önemli kural:** TEKNOFEST 2026 Teknik Şartnamesi (bölüm 2.1.1) uyarınca
> **sürücü + araç = tek taşıt etiketi**. Yani `bicycle`, `motor`, `tricycle`,
> `awning-tricycle` kategorilerinin hepsi doğrudan **Taşıt**'a çevrilir.
> Bu kural zaten `scripts/convert_visdrone_labels.py` içinde uygulanmış durumda.

## 1.3 Bugünkü durum — dürüst özet

| Konu | Durum |
|---|---|
| Mimari | ✅ Tamamlanmış, 19 modül, 2.480 satır |
| Testler | ✅ **70/70 geçiyor** (~24 sn) |
| Uçtan uca boru hattı | ✅ Gerçek modelle çalışıyor |
| Eğitilmiş model | 🔴 **Var ama eksik etiketlerle eğitilmiş** (senin ilk işin) |
| Test seti | 🔴 **Yok** |
| İnsan tespiti | 🔴 mAP50 = **0,412** (zayıf) |
| UAP/UAI verisi | 🔴 400 örnek, **hepsi sentetik** |

---

# 2. Kurulum

```powershell
# Python 3.12 gerekli
py -m pip install torch torchvision
py -m pip install -r requirements.txt

# Kurulumu doğrula
py scripts/setup_check.py

# Testleri çalıştır — 70/70 geçmeli
py -m pytest tests -q
```

> Bu makinede `python` bozuk bir Microsoft Store kısayolu. **Her zaman `py` kullan.**

## Eğitim nerede yapılıyor?
Yerelde GPU yok. Eğitim **Google Colab** (T4 GPU) üzerinde yapılıyor.
Referans koşu: YOLO11n, 50 epoch, imgsz 640, ~1,8 saat.

---

# 3. Dosya Sahipliğin

> **Altın kural: iki kişi aynı dosyaya dokunmaz.**

## Senin sahip olduğun
```
data/                              ← bütün veri
scripts/convert_visdrone_labels.py
scripts/prepare_yolo_dataset*.py
scripts/train_detector.py
scripts/generate_synthetic_uap_uai*.py
scripts/finetune_uap_uai.py
scripts/compare_models.py
scripts/make_splits.py             ← yeni yazacaksın
src/uav_perception/detection/
src/uav_perception/degradation.py  ← yeni yazacaksın
models/
```

## Dokunmayacakların (B'nin)
```
src/uav_perception/reliability/    ← B yazacak
src/uav_perception/evaluation/
src/uav_perception/pipeline/
src/uav_perception/odometry/
src/uav_perception/timing.py
scripts/run_experiment.py
.github/
```

## Ortak — önce haber ver
```
src/uav_perception/schema.py   ← B'nin sorumluluğunda
src/uav_perception/db.py       ← B'nin sorumluluğunda
```

## Dal ve PR düzeni
```bash
git checkout -b veri/a1-etiket-duzeltme
# ... çalış ...
py -m pytest tests -q        # 70/70 geçmeli, yoksa PR açma
git push -u origin veri/a1-etiket-duzeltme
```
PR başlığı: `[A1] Etiket düzeltmesi ve yeniden eğitim`

---

# 4. GÖREVLERİN

> Sıra **önemli**. A1 ve A2 bitmeden B çalışamaz ve hiçbir sayı güvenilir değildir.

---

## 🔴 A1 · Etiket Düzeltmesini Veriye ve Modele Yansıt
**Öncelik: EN YÜKSEK · Tahmini: 3-4 gün (eğitim süresi dahil)**

### Sorun ne?

Dosya tarihleriyle kanıtlandı:

```
models/yolov10n.pt                 → 15 Aralık 02:50   ← model burada eğitildi
labels_4class.json (düzeltilmiş)   → 15 Aralık 03:22   ← etiketler 32 dk SONRA düzeldi
```

**Ne olmuştu:** `bicycle / motor / tricycle / awning-tricycle` kategorileri başlangıçta
"inceleme gerekli" diye **dışarıda bırakılmıştı**. Kullanılan: 31.009 kutu,
**atılan: 7.750 kutu**. Sonra şartnameden doğru kural bulunup düzeltildi → 38.759 kutu.

**Ama model düzeltmeden önce eğitildi.** Yani:

> ### Taşıt örneklerinin yaklaşık **%20'si** modele hiç gösterilmedi.

Ayrıca `data/processed/yolo/visdrone_val_smoketest/labels` klasörü de **13 Aralık**
tarihli — yani **o da bayat**, hâlâ 31.009 kutu içeriyor.

### Niye bu iyi bir haber?
Çünkü yeniden eğitim **muhtemelen Taşıt mAP'ını belirgin yükseltecek.** Ve rapora
güçlü bir bulgu olarak girecek: *"etiket şemasında bir hata bulduk, kaynağından
doğruladık, düzelttik, farkı ölçtük."* Bu, gerçekten çalışmış bir ekibin bulgusudur.

### Adımlar

**1) VisDrone train setini yeniden indir** (şu an diskte yok, silinmiş)
```
data/raw/VisDrone2019-DET-train/    ~1,4 GB
```
> İndirme uzun sürer. **İlk gün başlat**, diğer işlere devam et.

**2) Etiketleri güncel kuralla dönüştür**
```powershell
py scripts/convert_visdrone_labels.py   # train + val
py scripts/prepare_yolo_dataset_real.py
```

**3) smoketest setini yeniden üret** — sonra mutlaka doğrula:
```bash
find data/processed/yolo/visdrone_val_smoketest/labels -name '*.txt' | xargs cat | wc -l
# Beklenen: 38759   (31009 görürsen dönüşüm çalışmamış)
```

**4) Temel modeli yeniden eğit** (Colab T4)
```
model=yolo11n.pt  epochs=50  imgsz=640  batch=16  patience=10
```

**5) Önce/sonra karşılaştırması yap** — `scripts/compare_models.py` bunun için var.

### ⚠️ Yan iş: dosya adı yanıltıcı
`models/yolov10n.pt` dosyasının içindeki `train_args.model` değeri `yolo11n.pt`.
Yani **mimari YOLO11n, dosya adı yanlış.** Yeni modeli doğru adla kaydet:
```
models/yolo11n_visdrone_v2.pt
```
Eskisini **silme**, `models/eski/` altına taşı.

### ✅ Kabul kriteri
- [ ] Etiket sayısı doğrulandı: **38.759**
- [ ] `models/yolo11n_visdrone_v2.pt` var, doğru adla
- [ ] `docs/model_karsilastirma.md` yazıldı: eski vs yeni, sınıf bazında mAP50 ve mAP50-95
- [ ] `py -m pytest tests -q` → 70/70 geçiyor
- [ ] F'ye yeni sayılar bildirildi (rapora girecek)

---

## 🔴 A2 · Üçlü Bölünme: Eğitim / Kalibrasyon / Test
**Öncelik: EN YÜKSEK · Tahmini: 2 gün**
**⚠️ B'nin konformal işi buna bağlı. Geciktirirsen B bloke olur.**

### Sorun ne?
Projede **test seti yok.** Her yerde sadece `train/val` var. Bu iki sebepten kötü:

1. `val` hem **model seçiminde** kullanılıyor (ultralytics `best.pt`'yi val mAP'ına göre
   seçiyor) hem de **sonuç olarak raporlanıyor** → raporlanan sayı **iyimser yanlı**
2. Konformal kalibrasyon **üç** parça gerektiriyor: eğitim / kalibrasyon / test

Bu aynı zamanda **NFR_006 ihlali**:
> *"Aynı uçuş veya hedefin benzer görüntüleri eğitim ve son test arasında
> kontrolsüz dağılmayacaktır."*

### Adımlar

**1) VisDrone test-dev setini indir** (~1.610 görüntü — indirince sayıyı doğrula)

**2) `scripts/make_splits.py` yaz**

```python
"""Sekans düzeyinde üçlü bölünme (NFR_006).

Aynı videodan gelen kareler ASLA iki ayrı bölüme dağılmaz.
VisDrone dosya adı:  0000001_02999_d_0000005.jpg
                     ^^^^^^^ sekans kimliği
"""
def sequence_id(filename: str) -> str:
    return filename.split('_')[0]

def make_splits(images, ratios=(0.70, 0.15, 0.15), seed=42) -> dict:
    """Sekansları gruplar, grupları böler. Çıktı: {train, calib, test}"""
```

Çıktı: `data/processed/splits.json`
```json
{
  "train":  ["..."],
  "calib":  ["..."],
  "test":   ["..."],
  "hashes": {"train": "sha256:...", "calib": "...", "test": "..."},
  "seed": 42,
  "policy": "sekans duzeyinde, 70/15/15"
}
```

**3) `tests/test_splits.py` yaz**
```python
def test_sekanslar_kesismiyor():
    """Hiçbir sekans kimliği iki bölümde birden olmamalı."""
```

### 🔴 Namus kuralı
> **Test seti eğitimde ASLA kullanılmayacak.** Hiperparametre seçerken de bakılmayacak.
> Sadece **en sonda, bir kez** ölçülecek. Buna uymazsan projenin bütün sayıları çöp olur.

### ✅ Kabul kriteri
- [ ] `splits.json` var, üç bölüm de dolu, özetler (hash) yazılı
- [ ] `tests/test_splits.py` geçiyor: sekans kesişimi **boş**
- [ ] `docs/veri_bolunmesi.md`: politika, sayılar, oranlar
- [ ] **B'ye haber verildi** — kalibrasyon setini bekliyor

---

## A3 · İnsan Tespitini İyileştir
**Öncelik: Yüksek · Tahmini: 1-2 hafta · Hedef: mAP50 0,412 → ≥ 0,55**

Bu projenin **en görünür zayıflığı**. En büyük iyileştirme fırsatı da burada.

### Neden zayıf?
VisDrone'da insanlar **çok küçük** (çoğu 10-20 piksel) ve **çok yoğun**.
YOLO'nun en ince tespit ızgarası **stride 8** — yani 640 çözünürlükte ~8 pikselden
küçük nesneler temsil bile edilemiyor.

### Üç koldan saldır

#### (a) Ek veri — küçük insan

| Veri kümesi | Neden uygun | Risk |
|---|---|---|
| **TinyPerson** | Minik insan tespiti için **özel tasarlanmış** — en iyi eşleşme | Deniz/kıyı ağırlıklı |
| **HERIDAL** | 40-65 m irtifa, doğal arazi, arama-kurtarma | Boyutu kaynaklarda tutarsız (1.700 ile 68.000 arası) — **indirince kendin say** |
| **SeaDronesSee** | WACV 2023-2025 yarışmalarının veri kümesi, bakımlı | Deniz arka planı → alan kayması |
| **Okutama-Action** | İHA'dan insan hareketleri | İkincil öncelik |

> **Zorluk sıralaması** (bir karşılaştırma çalışmasına göre):
> HERIDAL (minik) → SeaDronesSee (orta) → Mobdrone (küçük)

#### (b) Küçük nesne teknikleri — en yüksek getiri burada

| Teknik | Açıklama | Beklenen etki |
|---|---|---|
| **imgsz 640 → 960** | Daha yüksek çözünürlük = daha çok piksel | 🟢 En kolay, en yüksek getirili tek değişiklik |
| **Döşeme (tiling / SAHI)** | Görüntüyü parçalara böl, her parçada çıkarım yap, birleştir | 🟢 Küçük nesnede çok etkili |
| **P2 başlığı** | YOLO'nun stride-4 seviyesini aç | 🟡 Model değişikliği, dikkatli ol |

#### (c) Sınıf dengesizliği
- **Copy-paste artırma:** insan kırpıntılarını başka karelere yapıştır
- Sınıf ağırlıklı kayıp fonksiyonu

### ⚠️ Alan kayması tuzağı
Deniz verisi (SeaDronesSee) kentsel VisDrone'a **her zaman iyi aktarılmaz.**
Ek veri bazen başarıyı **düşürür**.

> **Yöntem:** Önce küçük bir alt kümeyle dene. VisDrone test setindeki başarı
> **düşerse geri al.** Her denemeyi kaydet — düşen deneme de bir sonuçtur.

### ✅ Kabul kriteri
- [ ] `docs/insan_tespiti_deneyleri.md`: **her deneme ayrı satır** (ne denendi, sonuç ne)
- [ ] En iyi yapılandırma **test setinde** (A2'den) ölçüldü
- [ ] İnsan mAP50 ≥ **0,55**
- [ ] *Hedefe ulaşılmadıysa: neden ulaşılmadığı yazılı analizle açıklandı* — bu da geçerli bir sonuçtur
- [ ] Her ek veri kümesinin **lisansı F'ye bildirildi**

---

## A4 · Model Karşılaştırma Matrisi
**Öncelik: Orta · Tahmini: 3-4 gün · Bağımlılık: B1 (süre ölçümü)**

Tek bir model sunma — **gerekçeli seçim** sun. Hoca "neden bu modeli seçtin?" diye
soracak; cevabın bir tablo olmalı.

### Denenecek yapılandırmalar (en az 6)

| Model | Çözünürlük | Döşeme |
|---|---|---|
| YOLO11n | 640 | yok |
| YOLO11n | 960 | yok |
| YOLO11n | 640 | var |
| YOLO11s | 640 | yok |
| YOLO11s | 960 | yok |
| YOLO11s | 640 | var |

### Tabloda olacak sütunlar
`mAP50` · `mAP50-95` · `Taşıt mAP50` · `İnsan mAP50` · **`kare süresi (ms, CPU)`** ·
`model boyutu (MB)` · `parametre sayısı`

> Süre sütunu için **B1'in `timing.py` modülünü** kullan. B ile konuş.

### ✅ Kabul kriteri
- [ ] En az 6 yapılandırma ölçüldü, hepsi **aynı test setinde**
- [ ] `docs/model_matrisi.md` tablo halinde
- [ ] **Seçim gerekçesi yazılı** — doğruluk/hız dengesi nasıl kuruldu
- [ ] F'ye sunuldu, F onayladı (F4 kararı)

---

## 🔴 A5 · Bozulma Üretme Modülü
**Öncelik: Yüksek · Tahmini: 3-4 gün**
**⚠️ B'nin H1 ve H2 hipotezleri buna bağlı. Sprint 2'de teslim et.**

### Neden gerekli?
Projenin ana tezi: *"görüntü bozuldukça ne oluyor?"*
Bunu ölçmek için bozulmayı **kademeli olarak üretebilmen** gerekiyor.

Şu an kodda bulanıklığı **ölçen** fonksiyon var (`quality.laplacian_variance`),
ama **üreten** sistematik modül **yok**.

### Dosya
`src/uav_perception/degradation.py`

### İstenen arayüz
```python
import numpy as np
from typing import Literal

BozulmaTuru = Literal['blur', 'noise', 'lowlight', 'jpeg', 'fog', 'motion']

def degrade(img: np.ndarray, kind: BozulmaTuru, level: int, seed: int) -> np.ndarray:
    """Görüntüye kontrollü bozulma uygular.

    kind  : bozulma türü
    level : 0 (hiç bozulma yok) .. 5 (ağır bozulma)
    seed  : tekrarlanabilirlik için ZORUNLU

    Garanti: aynı (img, kind, level, seed) -> bit düzeyinde aynı çıktı.
    """
```

### Zorunlu şartlar

| Şart | Açıklama |
|---|---|
| **Determinizm** | Aynı girdi + aynı tohum → **bit düzeyinde aynı** çıktı. Rastgelelik `np.random.default_rng(seed)` ile |
| **Seviye 0 = kimlik** | `level=0` girdiyi **hiç değiştirmemeli** (`np.array_equal` ile test et) |
| **Monotonluk** | Seviye arttıkça bozulma artmalı. Blur için: `laplacian_variance` monoton **azalmalı** |

### ✅ Kabul kriteri
- [ ] 6 tür × 6 seviye = 36 kombinasyon çalışıyor
- [ ] `tests/test_degradation.py`:
  - [ ] determinizm testi (aynı tohum iki kez → aynı dizi)
  - [ ] seviye-0 kimlik testi
  - [ ] blur için monotonluk testi
- [ ] `docs/bozulma_katalogu.md`: her tür × seviye için **örnek görsel ızgara**
- [ ] **B'ye teslim edildi ve B onayladı** — B bunsuz H1/H2 yapamaz

---

## A6 · UAP/UAI Verisini Ciddiye Al
**Öncelik: Orta-Yüksek · Tahmini: 1 hafta**

### Sorun ne?
```
UAP:  196 kutu     ← hepsi sentetik
UAI:  204 kutu     ← hepsi sentetik
Taşıt/UAP oranı ≈ 175 : 1
```

> **Gerçek UAP/UAI örneği sayısı: SIFIR.**

Bu projenin en kırılgan yeri. Hoca buraya mutlaka dokunacak.

### İşaretlerin gerçek görsel özellikleri
TEKNOFEST 2026 Teknik Şartnamesi (bölüm 2.1.2):
- **Açık mavi daire + beyaz yazı** → UAP (uygun alan)
- **Kırmızı daire + beyaz yazı** → UAI (uygun değil)
- Çap: **4,5 metre**

### Adımlar

**1) Sentetik üreteci geliştir** → `scripts/generate_synthetic_uap_uai_v3.py`

Mevcut v2 üreteci işaretleri düz yapıştırıyor. Eklenecekler:

| Eklenti | Neden |
|---|---|
| **Perspektif bozulması** | İHA her zaman tam dik bakmıyor |
| **Gölge ve güneş açısı** | Gerçek sahnede işaretin gölgesi olur |
| **Farklı zemin** | Asfalt, toprak, çim, beton |
| **Kısmi örtülme** | Araç/ağaç işaretin bir kısmını kapatabilir |
| **Hava koşulu** | A5'teki `degrade()` fonksiyonunu burada kullan |

Hedef: **≥ 2.000 örnek**

**2) ⭐ Gerçek çekim dene** — bu en değerli iş

İşareti ölçekli yazdır (A0 posteri veya zemine tebeşir), yüksek bir binadan ya da
dronla fotoğrafla.

> **50 gerçek kare bile** "hiç gerçek veri yok" durumunu bitirir ve raporda
> çok güçlü durur. Mümkünse bunu atlama.

**3) Ayrı UAP/UAI test seti** — sentetik eğitim verisinden tamamen bağımsız

### ✅ Kabul kriteri
- [ ] ≥ 2.000 sentetik örnek, çeşitlilik belgeli
- [ ] Gerçek çekim **denendi** (olmadıysa **neden olmadığı yazılı**)
- [ ] `docs/uap_uai_veri_karti.md` — **"SENTETİK" uyarısı en üstte, büyük puntoyla**
- [ ] Ayrı test seti oluşturuldu

---

## A7 · Veri Kartı
**Öncelik: Orta · Tahmini: 1-2 gün · Sprint 4**

### Dosya
`docs/veri_karti.md`

Kullanılan **her** veri kümesi için:

| Alan | Örnek |
|---|---|
| Kaynak | VisDrone2019-DET, Tianjin Üniversitesi |
| Lisans | *(kaynağından doğrula)* |
| Görüntü sayısı | train 6.471 / val 548 / test-dev 1.610 |
| Kutu sayısı | 38.759 (val) |
| Sınıf dağılımı | Taşıt %X, İnsan %Y |
| Bölünme | A2'deki politika |
| Bilinen yanlılıklar | Kentsel, Çin, gündüz ağırlıklı |
| Sentetik mi? | Hayır / **Evet** |

### ✅ Kabul kriteri
- [ ] Kullanılan her veri kümesi listede
- [ ] Her birinin lisansı **kaynağından** doğrulanmış (tahmin değil)
- [ ] **F'ye teslim** → NFR_010 lisans envanterine girdi olacak

---

## 🔬 A8 · GEREKÇE DENEYLERİ (Ablasyon)
**Öncelik: Yüksek · Tahmini: 1 hafta · Sprint 3**

### Neden bu görev var?

Hoca her teknoloji için soracak: **"Bunu neden seçtin?"**

*"Çünkü daha iyi"* bir cevap değil — **iddia**. Cevabın bir **sayı** olmalı:

> ❌ *"YOLO11n'i seçtim çünkü hızlı."*
> ✅ *"YOLO11n'i seçtim: YOLO11s'ten 2,3× hızlı, mAP farkı sadece 0,03. Tablo şurada."*

Ablasyon = **bir şeyi çıkarıp/değiştirip farkı ölçmek.** Her tasarım kararının
arkasına bir ölçüm koyuyoruz.

> 🔑 **Kural: her deney tek bir değişkeni değiştirir.** İki şeyi aynı anda değiştirirsen
> farkın hangisinden geldiğini bilemezsin. Diğer her şey (tohum, epoch, veri, bölünme)
> sabit kalacak.

### Ortak protokol — hepsinde aynı

| Ayar | Değer |
|---|---|
| Tohum (seed) | **42** (hepsinde aynı) |
| Ölçüm kümesi | **test** seti (A2'den), asla val değil |
| Tekrar | Mümkünse 3 tohum, ortalama ± std |
| Kayıt | `runs/ablation/<deney_adi>/` |
| Rapor | `docs/ablasyon_veri_model.md` — tek tablo |

---

### AB-1 · Neden VisDrone? (veri seti gerekçesi)

**İddia:** Yer seviyesi verisiyle eğitilmiş model İHA görüntüsünde yetersiz kalır.

| Kol | Model |
|---|---|
| A | COCO önceden eğitilmiş YOLO11n, **ince ayar yok** |
| B | Aynı model, **VisDrone ile ince ayarlı** |

Aynı İHA test setinde ölç.

**Beklenen:** A çok düşük çıkacak. Bu, VisDrone seçimini **sayıyla** gerekçelendirir.

✅ **Çıktı:** *"COCO ile mAP50 = X, VisDrone ince ayarıyla = Y. İHA perspektifi
ayrı bir alan ve kendi verisini gerektiriyor."*

---

### AB-2 · Neden YOLO11? (sürüm gerekçesi)

| Kol | Model |
|---|---|
| A | YOLOv8n |
| B | **YOLO11n** |
| C | YOLO11s |

Aynı veri, aynı epoch (50), aynı imgsz (640), aynı tohum.

✅ **Çıktı:** sürüm seçiminin ölçülmüş gerekçesi.

---

### AB-3 · Neden nano? (boyut gerekçesi) ⭐ önemli

Bu, savunmadaki en hassas sorulardan biri — *"neden daha büyük model kullanmadın?"*

| Kol | mAP50 | Kare süresi (ms, CPU) | Boyut (MB) |
|---|---|---|---|
| YOLO11**n** | | | |
| YOLO11**s** | | | |
| YOLO11**m** | | | |

**Pareto eğrisi çiz:** x = kare süresi, y = mAP50.

✅ **Çıktı:** *"n, s'ten %X hızlı ve mAP farkı sadece Y. Gerçek zamanlı bütçede
(33 ms) sadece n sığıyor."* — Bu, "donanım kısıtıydı" demekten **çok daha güçlü.**

---

### AB-4 · Neden bu çözünürlük?

| Kol | imgsz | Özellikle bak |
|---|---|---|
| A | 512 | |
| B | **640** | |
| C | 960 | **İnsan sınıfı** — küçük nesne |

✅ **Çıktı:** çözünürlük–doğruluk–süre dengesi, **İnsan sınıfında ayrı tablo**.

> Burada muhtemelen çarpıcı bir sonuç çıkacak: 960'ta İnsan mAP'ı belirgin artabilir.

---

### AB-5 · Ek veri gerçekten işe yarıyor mu?

| Kol | Eğitim verisi |
|---|---|
| A | Sadece VisDrone |
| B | VisDrone + TinyPerson |
| C | VisDrone + HERIDAL |
| D | VisDrone + hepsi |

**Hem VisDrone test setinde hem ek verinin test setinde ölç.**

> ⚠️ **Alan kayması burada görünür:** ek veri kendi alanında iyileştirip
> VisDrone'da kötüleştirebilir. Bu **negatif sonuç da değerlidir** — raporda dürüstçe yaz.

✅ **Çıktı:** her ek veri kümesinin **net katkısı**, sayıyla.

---

### AB-6 · freeze=10 + replay gerçekten unutmayı önlüyor mu? ⭐

Bu, ince ayar tasarımının **doğrudan testi**. Dört kol:

| Kol | freeze | Replay verisi | Beklenen |
|---|---|---|---|
| A | yok | yok | **Felaket unutma** — Taşıt/İnsan çöker |
| B | **10** | yok | Kısmi koruma |
| C | yok | **var** | Kısmi koruma |
| D | **10** | **var** | ✅ En iyi (mevcut tasarım) |

**Ölçülecek:** ince ayardan **sonra** eski sınıfların (Taşıt, İnsan) mAP'ı ne kadar düştü?

✅ **Çıktı:** *"Replay'siz Taşıt mAP'ı 0,77'den X'e düşüyor; replay ile Y'de kalıyor.
Felaket unutma ölçülmüş bir olgu, tasarım kararı buna dayanıyor."*

> Bu deney sunumda **çok iyi durur** — kavramı bilmek başka, ölçmüş olmak başka.

---

### AB-7 · Sentetik veri çeşitliliği işe yarıyor mu?

| Kol | Veri |
|---|---|
| A | v1 (80 örnek, düz yapıştırma) |
| B | v2 (400 örnek) |
| C | v3 (2.000 örnek, perspektif + gölge + zemin çeşitliliği) |

✅ **Çıktı:** çeşitlilik artışının UAP/UAI tespitine etkisi.

> ⚠️ Ölçüm **sentetik test setinde** olacağı için bunu "gerçek başarı" diye sunma.
> Sadece **çeşitliliğin etkisini** gösteriyor.

---

### ✅ A8 Kabul kriteri
- [ ] 7 ablasyonun hepsi koşuldu
- [ ] `docs/ablasyon_veri_model.md`: **tek birleşik tablo** + her deneyin yorumu
- [ ] Her deneyde **tek değişken** değişti, diğerleri sabit — bu belgede yazılı
- [ ] Tohum ve yapılandırmalar kayıtlı (tekrarlanabilir)
- [ ] **Negatif sonuçlar da yazıldı** (işe yaramayan şeyler)
- [ ] Her sonuç `docs/sunum/teknoloji_karar_tablosu.md`'deki ilgili satıra bağlandı
- [ ] F'ye teslim — rapora doğrudan girecek

> 🔑 **Bu görev bitince** `teknoloji_karar_tablosu.md`'deki her "neden bu" satırının
> arkasında bir **sayı** olacak. Savunmada en çok işine yarayacak şey bu.

---

# 5. Veri İndirme Kuralları

> Bu kurallar güvenlik ve akademik dürüstlük için. İstisnasız uygula.

1. **Lisansı indirmeden ÖNCE oku.** F'ye bildir (NFR_010 gereği)
2. Her veri kümesini **kendi boş klasörüne** indir
3. İndirilen arşivler **güvenilmeyen veri**dir — kendi betiklerini ayrı klasörde tut,
   yolları argüman olarak geçir
4. **Sınıf eşlemesini belgele:** o kümenin "person" sınıfı senin "İnsan" sınıfın mı?
   Yaş/boyut eşiği farklı olabilir
5. **Test setine asla ek veri karıştırma**
6. Alan kayması riskini **ölç**: ek veri VisDrone başarısını düşürürse **geri al**

---

# 6. Zaman Planı

| Sprint | Görevlerin |
|---|---|
| **Sprint 1** | **A1** (etiket + yeniden eğitim), **A2** (üçlü bölünme) |
| **Sprint 2** | **A5** (bozulma modülü) → B'ye teslim · **A3** başla |
| **Sprint 3** | **A3** bitir · **A4** (model matrisi) · **A6** (UAP/UAI) |
| **Sprint 4** | **A7** (veri kartı) · son eğitim · teslim paketi |

🚩 **Sprint 1 kilometre taşı:** A1 ve A2 bitmeden **hiçbir sayı rapora yazılmaz.**
F bunu bekliyor.

---

# 7. Kiminle Ne Zaman Konuşacaksın

| Durum | Kime | Ne zaman |
|---|---|---|
| A2 bitti (kalibrasyon seti hazır) | **B** | Hemen — B bloke bekliyor |
| A5 bitti (bozulma modülü) | **B** | Hemen — H1/H2 buna bağlı |
| Süre ölçümü lazım (A4 için) | **B** | B1 bitince |
| Yeni veri kümesi lisansı | **F** | İndirmeden önce |
| Yeni model sayıları | **F** | Her eğitim sonrası |
| Model seçimi onayı | **F** | A4 bitince |

---

# 8. Kontrol Listesi — İşin Bittiğinde

- [ ] A1 — Etiketler düzeltildi (38.759), model yeniden eğitildi
- [ ] A2 — Üçlü bölünme var, sekans kesişimi yok
- [ ] A3 — İnsan mAP ölçüldü ve belgelendi
- [ ] A4 — En az 6 yapılandırma karşılaştırıldı, seçim gerekçeli
- [ ] A5 — Bozulma modülü B'ye teslim edildi
- [ ] A6 — UAP/UAI verisi ≥ 2.000, gerçek çekim denendi
- [ ] A7 — Veri kartı F'ye teslim edildi
- [ ] Bütün testler geçiyor
- [ ] Bütün dalların master'a birleşti

---

**Son not:** Bu projenin mimarisi sağlam. Senin işin yeni sistem kurmak değil —
**veriyi dürüst ve doğru hale getirmek.** Projedeki en büyük tek iyileştirme
(A1 yeniden eğitim) senin elinde.
