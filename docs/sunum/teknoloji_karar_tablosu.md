# Neden Bu Teknoloji? — Karar Tablosu

> Hocanın en sevdiği soru: **"Bunu neden tercih ettin?"**
> Her satırda: ne seçtik, neden, alternatifi neydi, neden o değil.
>
> ⚠️ Son sütun kritik: bazı kararlar **bilinçli tercih**, bazıları **kısıt kaynaklı.**
> İkisini karıştırma — kısıtı tercih gibi sunarsan yakalanırsın.

---

# 1. Dil ve Çatı

| Seçim | Neden bu | Alternatif | Neden o değil | Karar tipi |
|---|---|---|---|---|
| **Python** | Bilgisayarlı görü ekosisteminin tamamı burada; PyTorch, OpenCV, ultralytics hepsi Python öncelikli | C++ | Daha hızlı ama geliştirme süresi kat kat uzun; bitirme projesi zaman kısıtında prototip hızı önemli | 🟢 Tercih |
| **PyTorch** | ultralytics PyTorch üzerine kurulu; araştırma dünyasının fiili standardı, makaleler PyTorch kodu yayınlıyor | TensorFlow | Mobil/üretim tarafı güçlü ama araştırma ekosistemi küçüldü; YOLO11 resmî desteği yok | 🟢 Tercih |
| **ultralytics** | Eğitim, doğrulama, çıkarım, dışa aktarma tek API'de; `model.val()` mAP'ı kendi hesaplıyor | Sıfırdan PyTorch | Veri yükleyici, kayıp fonksiyonu, NMS, mAP hesabını elle yazmak aylar alır ve hata riski yüksek | 🟢 Tercih |

---

# 2. Tespit (Detection)

| Seçim | Neden bu | Alternatif | Neden o değil | Karar tipi |
|---|---|---|---|---|
| **YOLO (tek aşamalı)** | Gerçek zamanlı çalışması şart — İHA üzerinde kare kare karar üretiliyor | Faster R-CNN (iki aşamalı) | Daha doğru ama çok yavaş; bölge önerisi + sınıflandırma iki geçiş demek | 🟢 Tercih |
| | | DETR / RT-DETR | Transformer tabanlı, çok veri ve uzun eğitim istiyor; küçük nesnede YOLO kadar olgun değil | 🟢 Tercih |
| **YOLO11** | Ultralytics'in o an **resmî ve bakımı yapılan** sürümü; belgelenmiş, tekrarlanabilir | YOLOv8 | Daha eski. ⚠️ **Doğruluk gerekçe değil:** aynı eğitimde test mAP50 0,449, YOLO11n 0,452 ([AB-2](../ablasyon_veri_model.md)) | 🟢 Tercih |
| | | YOLOv10 | Araştırma kodu olarak çıktı, ultralytics entegrasyonu YOLO11 kadar oturmuş değil | 🟢 Tercih |
| | | YOLOv12+ | Proje başladığında henüz yoktu / olgunlaşmamıştı | 🟡 Zamanlama |
| **nano (n)** | CPU'da çalışabilmesi gerekiyordu; yerel cihazda GPU yok. Taban çizgisi kurmak için yeterli | s / m / l / x | Daha doğru ama CPU'da kare hızı kabul edilemez; bu makinede eğitim süresi de katlanır | 🔴 **Kısıt** |

> **🔴 "Neden nano?" sorusunun dürüst cevabı:**
> *"Donanım kısıtı. Bu bir taban çizgisi — daha büyük model doğruluğu artırır ama
> benim araştırma sorum model boyutu değil, **kararın güvenilirliği.** Aynı çerçeve
> daha büyük modelde de çalışır; n ile kurmak hipotezi test etmeye yetiyor."*

---

# 3. Takip (Tracking)

| Seçim | Neden bu | Alternatif | Neden o değil | Karar tipi |
|---|---|---|---|---|
| **ByteTrack** | **Düşük skorlu kutuları atmıyor**, ikinci turda eşleştiriyor — bulanık/kalabalık karede kimlik korunuyor. Projenin bozulma temasıyla birebir uyumlu | SORT | Düşük skorluları siler; tam da bizim önemsediğimiz zor karelerde kimlik kaybeder | 🟢 Tercih |
| | | DeepSORT | Görünüm özniteliği için ek CNN çalıştırır → CPU'da ağır | 🟢 Tercih |
| | | BoT-SORT | Daha güçlü ama daha karmaşık; ByteTrack sade ve yeterli | 🟢 Tercih |
| **supervision 0.24** | ByteTrack'in bakımlı bir uygulaması | supervision 0.25+ | **ByteTrack'i kaldırdı** — sürüm sabitlemek zorunda kaldık | 🔴 **Kısıt** |

---

# 4. Referans Eşleme

| Seçim | Neden bu | Alternatif | Neden o değil | Karar tipi |
|---|---|---|---|---|
| **SIFT** | Ölçek ve döndürmeye dayanıklı; İHA farklı yükseklik/açıdan bakıyor. Lowe 2004, 20 yıldır sınanmış | ORB | Daha hızlı ama ölçek değişiminde zayıf — İHA'da yükseklik sürekli değişiyor | 🟢 Tercih |
| | | SuperPoint / LightGlue | Öğrenme tabanlı, daha başarılı ama ek model + GPU gerektirir | 🟡 Kısıt + sadelik |
| **RANSAC** | Yanlış eşleşmeler kaçınılmaz; RANSAC aykırıları eleyip geometrik olarak tutarlı olanı bulur. Fischler & Bolles 1981 | Eşik/filtre | Yanlış eşleşmeyi geometriyle değil sayıyla elemek güvenilmez | 🟢 Tercih |
| **Homografi** | Düzlemsel sahne varsayımıyla iki görüntü arasındaki dönüşümü 3×3 matrisle verir | Tam 3B poz | Çok daha karmaşık, bu görev için gereksiz | 🟢 Tercih |

> ⚠️ Homografinin dürüst sınırı: **düz zemin varsayıyor.** Engebeli arazide hata yapar — kodda yorum olarak yazılı.

---

# 5. Odometri

| Seçim | Neden bu | Alternatif | Neden o değil | Karar tipi |
|---|---|---|---|---|
| **Essential Matrix + recoverPose** | OpenCV içinde hazır, bağımlılık yok; taban çizgisi kurmaya yetiyor | ORB-SLAM3 | C++ bağımlılıkları (Pangolin, g2o, DBoW2, Eigen3) Windows'ta derlenemedi | 🔴 **Kısıt** |

> **Bu satırı nasıl savunacaksın:**
> *"Taban sürümü yazdım ve **nerede kırıldığını ölçtüm**: sağlıklı 0.70 m,
> GPS kesintisinde 16.66 m. ORB-SLAM3'e geçiş gerekçem artık varsayım değil, ölçüm."*

---

# 6. Kalite ve Güvenilirlik

| Seçim | Neden bu | Alternatif | Neden o değil | Karar tipi |
|---|---|---|---|---|
| **Laplacian varyansı** (bulanıklık) | Tek satırlık, hızlı, yorumlanabilir; eşiği açıklanabilir | Öğrenilmiş IQA modeli | Ek model + etiketli bulanıklık verisi gerektirir; kara kutu | 🟢 Tercih (sadelik) |
| **Konformal risk kontrolü** | **Dağılımdan bağımsız** ve **sonlu örneklemde** garanti verir — "modelim %90 emin" demekle aynı şey değil | Softmax eşiği | Softmax olasılıkları kalibre değil; %0.9 çıktısı %90 doğruluk demek değil | 🟢 Tercih ⭐ |
| | | Bayesçi / MC-dropout | Belirsizlik verir ama **garanti vermez**; model varsayımına bağlı | 🟢 Tercih ⭐ |

> ⭐ **Projenin özgün katkısı bu satır.** En çok buradan soru gelir.

---

# 7. Veri Katmanı

| Seçim | Neden bu | Alternatif | Neden o değil | Karar tipi |
|---|---|---|---|---|
| **SQLite** | Sunucu gerektirmez, tek dosya, çevrimdışı (NFR_001). İHA üzerinde PostgreSQL sunucusu çalışmaz | PostgreSQL / MySQL | Sunucu kurulumu, servis yönetimi — gömülü senaryoya uygun değil | 🟢 Tercih |
| | | CSV / JSON dosyaları | İlişki, kısıt ve sorgu yok; tutarlılığı garanti edemezsin | 🟢 Tercih |
| **SQLAlchemy (ORM)** | SQL enjeksiyonu riski yok, tablo yapısı Python sınıfı, veritabanı değişse kod aynı kalır | Çıplak `sqlite3` | SQL metnini elle birleştirmek hem riskli hem taşınamaz | 🟢 Tercih |
| **pydantic** | Dış veri (API yanıtı) sisteme girmeden **sınırda** doğrulanır; hata en erken yerde yakalanır | Elle `if` kontrolleri | Dağınık, unutulur, test edilemez | 🟢 Tercih |

---

# 8. Veri Kümeleri

| Seçim | Neden bu | Alternatif | Neden o değil | Karar tipi |
|---|---|---|---|---|
| **VisDrone2019-DET** | İHA bakış açısı, küçük nesne, kalabalık sahne — görev tanımıyla birebir. Açık ve yaygın, karşılaştırılabilir | COCO | Yer seviyesi fotoğraflar; İHA perspektifi yok | 🟢 Tercih |
| | | DOTA | Uydu/hava ama yönlü kutular ve farklı sınıflar | 🟢 Tercih |
| **KITTI (odometri)** | **Resmî ground-truth pozları var** — hatayı metre cinsinden ölçmenin tek yolu | Hiçbir şey | Doğru bilinmeden "16.66 m saptım" denemez | 🟡 Vekil |
| **Mid-Air** (planlı) | İHA verisi + ground-truth poz + simüle GPS + **aynı yörünge farklı hava koşullarında** | KITTI'de kalmak | KITTI kara aracı; İHA'ya özgü doğrulama yapılamaz | 🟢 Sıradaki |
| **Sentetik UAP/UAI** | Resmî veri yoktu; **0 örnek** vardı. Şartnameden görsel özellikler çıkarılıp üretildi | Beklemek | Beklemek = o sınıfları hiç test edememek | 🔴 **Kısıt** |

> 🔴 Sentetik veri **açıkça** sentetik olarak belgelendi. "Gerçek veriyle değiştirilmeli"
> notu kodda ve dokümanda yazılı. **Bunu sen söyle, hoca sormadan.**

---

# 9. Eğitim Kararları

| Seçim | Neden bu | Karar tipi |
|---|---|---|
| **imgsz 640** (temel model) | Küçük nesne için çözünürlük kritik; YOLO'nun en ince ızgarası stride 8, 640'ta ~8 px altı nesne temsil edilemiyor. Ölçüm: İnsan mAP50 512'de 0,156, 640'ta 0,207, 1600'de 0,371 ([AB-4](../ablasyon_veri_model.md)) | 🟢 Tercih |
| **imgsz 512** (ince ayar) | Bellek/süre kısıtı — ⚠️ ama bu yüzden çıkarımda ölçeği **açıkça** vermek gerekiyor | 🔴 Kısıt |
| **freeze=10** | İlk 10 katman donduruldu — yeni sınıf öğrenirken eskisini unutmasın (catastrophic forgetting). ⚠️ **Ölçtük, gerek çıkmadı:** korumasız kol yalnız 0,006 mAP50 kaybetti ([AB-6](../ablasyon_veri_model.md)) | 🟢 Tercih |
| **Tekrar (replay) verisi** | Sentetik UAP/UAI yanına gerçek Taşıt/İnsan konuldu; aynı sebep. ⚠️ AB-6'da belirgin koruma sağlamadı | 🟢 Tercih |
| **CPU / yerel** | GPU yok | 🔴 Kısıt |

---

# 10. 🔴 Veri bölünmesi — gerçek sayılar

Depodan birebir sayıldı:

| Veri kümesi | train | val | Oran |
|---|---|---|---|
| synthetic_uap_uai (v1) | 64 | 16 | 80 / 20 |
| **synthetic_uap_uai_v2** | **320** | **80** | **80 / 20** |
| **visdrone_val_smoketest** | **439** | **109** | **80 / 20** |
| *uap_finetune (ikisi birlikte)* | *759* | *189* | *80 / 20* |

**Temel model** (`models/yolov10n.pt` — mimarisi aslında **YOLO11n**):
`visdrone_real/dataset.yaml`, 50 epoch, imgsz 640, batch 16 → VisDrone resmî bölünmesi **6471 train / 548 val**

**İnce ayar** (`runs/finetune/uap_uai_ft`): 25 epoch, imgsz **512**, batch 8, freeze 10

## 10.1 Toplam veri — birebir sayıldı

### Diskte şu an ne var (398 MB)

| Kaynak | Görüntü | Kutu (etiket) |
|---|---|---|
| VisDrone2019-DET-val (ham) | 548 | — |
| → visdrone_val_smoketest (YOLO formatı) | *548 (aynı görüntüler)* | **31.009** |
| synthetic_uap_uai **v2** (kullanılan) | 400 | **27.268** |
| synthetic_uap_uai v1 (eski sürüm) | 80 | — |
| KITTI odometri örneği | 151 | poz var, kutu yok |
| demo oturumu | 30 | — |
| **Benzersiz görüntü** | **~1.209** | **~58.277 kutu** |

### Diskte olmayan ama eğitimde kullanılan
**VisDrone train: 6.471 görüntü** — temel model bununla eğitildi, sonra yer açmak için silindi.

### 👉 Toplam
```
6.471 (train, silinmiş)  +  1.209 (diskte)  ≈  7.680 görüntü
```

---

## 10.2 🔴🔴 SINIF DENGESİZLİĞİ — en kırılgan noktan

Bütün etiketlerin sınıf dağılımı:

| Sınıf | Kutu sayısı | Kaynağı |
|---|---|---|
| **Taşıt** | 34.382 | Gerçek (VisDrone) + sentetik |
| **İnsan** | 23.495 | Gerçek (VisDrone) + sentetik |
| **UAP** | **196** | ⚠️ **%100 sentetik** |
| **UAI** | **204** | ⚠️ **%100 sentetik** |

### Oran: Taşıt / UAP ≈ **175 : 1**

Bu çok ciddi bir dengesizlik. Ve daha kötüsü:

> **Gerçek UAP/UAI örneği sayısı: SIFIR.**
> O iki sınıfı modelin öğrendiği her şey sentetik.

### Hoca "UAP sonuçların ne?" derse — hazır cevap
> *"UAP ve UAI için **hiç gerçek örneğim yok** — 196 ve 204 örneğin tamamı sentetik,
> şartnamedeki görsel tanımdan üretildi. Dolayısıyla bu iki sınıf için raporladığım
> hiçbir sayıyı gerçek başarım olarak sunmuyorum; **boru hattının o sınıfları
> işleyebildiğini** gösteriyor, doğruluğunu değil. Resmî veri geldiğinde ilk iş
> bu iki sınıfı yeniden eğitmek."*

### ⚠️ Asla deme
> ~~"UAP tespitinde şu mAP'ı aldım"~~ → sentetik veride alınan mAP, gerçek başarıyı
> göstermez. Sentetik veri kendi kendini test ediyor.

---

## ⚠️⚠️ EN ÖNEMLİ DÜRÜSTLÜK NOTU

> **Projede TEST SETİ YOK.** Her yerde sadece **train / val** var.

Bu ciddi bir eksik, çünkü:

1. `val` hem **model seçimi** için kullanılıyor (ultralytics `best.pt`'yi val mAP'ına göre seçiyor) hem de **sonuç olarak raporlanıyor** → iyimser yanlı
2. **Slayt 7'nin çerçevesi üç parça istiyor:** eğitim / **kalibrasyon** / test. Şu an iki parça var
3. VisDrone'un resmî **test-dev** bölünmesi var ama kullanılmıyor

### Hoca sorarsa — hazır cevap

> **BU CEVAP ARTIK GECERSIZ (1 Ocak 2027).** Asagidaki eski metin "ayri bir test
> seti yok" diyordu. **Var.** Bu cevabi oldugu gibi verirsen coktan kapattigin
> bir eksigi itiraf etmis olursun.

**Guncel durum:** VisDrone'un **resmi test-dev** bolmesi kuruldu ve kullaniliyor:
**1037 goruntu, 49.503 kutu** (`data/processed/yolo/visdrone_test/`). Raporlanan
**mAP50 = 0,6181** bu kume uzerinde — yani model seciminin yapildigi kume degil.
Iyimser yanlilik **ortadan kalkti.**

**Yeni hazir cevap:**
> *"Ayrimi ucte aldik. Model secimi dogrulama kumesinde yapildi; raporladigim
> mAP50 = 0,6181 ise modelin hic gormedigi **resmi test-dev** bolmesinde
> olculdu — 1037 goruntu, 49.503 kutu. Dogrulamada 0,7295 cikiyor; aradaki
> fark zaten secim yanliliginin buyuklugunu gosteriyor, onu saklamiyoruz.
> Konformal kalibrasyon katmaninin istedigi ucuncu parca da bu bolunmeyle
> hazir."*

Bu yanit **daha guclu**, cunku yanliligin varligini kabul edip **sayisini da**
veriyor (0,7295 → 0,6181).

<details><summary>Eski (gecersiz) cevap — kayit icin</summary>

> *"Haklısınız. Şu an train/val var, ayrı bir test seti yok — yani raporladığım
> mAP50=0.589 model seçiminin yapıldığı küme üzerinde, dolayısıyla **iyimser yanlı.**
> Konformal kalibrasyon katmanı zaten üçlü bölünme gerektiriyor: eğitim, kalibrasyon,
> test. Bu bölünmeyi kurmak **bir sonraki adım**, ve VisDrone'un resmî test-dev
> kümesi bunun için hazır duruyor."*

</details>

👉 Kural aynı kalıyor: yanlılığı **kendin söylersen** metodolojik olgunluk olur.

---

# 11. Mid-Air neden sıradaki? (kaynak [54])

**Fonder & Van Droogenbroeck, Université de Liège, CVPR Workshops 2019, s. 553-562**
Site: midair.ulg.ac.be

| Özellik | Projene faydası |
|---|---|
| **İHA uçuşu** (alçak irtifa, doğal arazi) | KITTI'nin "kara aracı" sınırını kapatır |
| **Ground-truth poz** | Odometri hatasını metre cinsinden ölçmeyi sürdürebilirsin |
| **Simüle GPS + IMU** | GPS kesintisini **gerçekçi biçimde** canlandırabilirsin |
| ⭐ **Aynı yörünge, farklı hava koşulları** | Sadece koşulun değiştiği **kontrollü deney** — H1/H2/H3 için ideal |
| 54 yörünge, 420.000+ kare | Taban çizginin ötesinde istatistik kurmaya yeter |

## ⭐ En güçlü gerekçe
Aynı uçuş **farklı iklim koşullarında** yeniden işleniyor. Yani:

```
Aynı yörünge + açık hava   → hata X
Aynı yörünge + sisli/yağışlı → hata Y
```

**Tek değişen koşul.** Senin bütün tezin "bozulma arttıkça ne oluyor" üzerine —
bu veri kümesi o deneyi kurmanı sağlıyor. KITTI'de bu mümkün değil.

## ⚠️ Dürüst sınırları (kendin söyle)
| Sınır | Nasıl söylersin |
|---|---|
| **Sentetik** (sanal ortamda üretilmiş uçuşlar) | *"Gerçek uçuş değil, sim-to-real farkı var; gerçek veriyle doğrulama gerekir"* |
| **Orman/kırsal**, kentsel değil | *"VisDrone kentsel, Mid-Air kırsal — tespit ve odometri farklı ortamlarda ölçülmüş olur"* |
| **Henüz indirilmedi/kullanılmadı** | *"Planlı, kaynak [54]"* — **"kullanıyorum" deme** |

---

# 12. Simülasyon olarak ne kullanıyoruz?

> ⚠️ "Simülasyon" bu projede **üç ayrı şeyi** anlatıyor. Karıştırma — hoca
> "simülasyon kullandın mı?" diye sorduğunda hangisini kastettiğini netleştir.

## 12.1 ✅ VAR — Yerel sunucu benzetimi (`LocalServerSimulator`)

Bu bir **uçuş** simülasyonu değil, **yarışma sunucusu** benzetimi.

Gerçek TEKNOFEST sunucusuna bağlanmadan onun kurallarını yerel olarak uyguluyor:

| Kural | Karşılığı |
|---|---|
| Kare başına tek gönderim | `DuplicateSubmissionError` = gerçek sunucudaki **HTTP 406** |
| Sıra dışı atlama yok | Kare, gönderilmeden ilerlemiyor |
| Aynı kare tekrar döner | Sunucu "ilerletmediyse" aynı kare gelir |

**Niye değerli:** gerçek sunucuda tek şansın var. Hatalı gönderim sırası orada
anlaşılırsa yarışmayı kaybedersin. Bu benzetim o riski önceden eliyor.
Gereksinim raporunda söz verilmişti (s. 501) ve **teslim edildi.**

## 12.2 ✅ VAR — GPS kesintisi simülasyonu

`scripts/eval_vo_kitti_sample.py` içinde, ve **iyi tasarlanmış:**

```
İlk  %60  →  SAĞLIKLI : VO her karede ground truth ile yeniden hizalanıyor
Son  %40  →  KESİNTİ  : ground truth VO'ya VERİLMİYOR,
                        sadece değerlendirme için saklanıyor
```

🔑 Kritik nokta: kesinti bölümünde doğru cevap modele **gösterilmiyor**, sadece
hatayı ölçmek için tutuluyor. Yani bu **dürüst bir kesinti benzetimi** —
0.70 m / 16.66 m sayıları buradan çıkıyor.

## 12.3 ✅ VAR — Sentetik veri üretimi

`generate_synthetic_uap_uai_v2.py`: şartnameden çıkarılan UAP/UAI görsel özellikleri
(açık mavi/kırmızı daire + beyaz yazı, 4.5 m çap) gerçek VisDrone arka planlarına
yapıştırılıyor, `landing_status` otomatik hesaplanıyor.

⚠️ Bu bir **simülatör değil, veri üreteci.** Ayrımı koru.

---

## 12.4 ❌ YOK — Uçuş simülatörü (AirSim / Gazebo / PX4)

Depoda **hiçbiri yok.** Aradım, tek satır geçmiyor.

### Niye yok, nasıl savunulur
> *"Uçuş simülatörü kurmak başlı başına ayrı bir mühendislik projesi: ortam
> modelleme, uçuş dinamiği, sensör modeli. Benim araştırma sorum uçuş kontrolü
> değil, **algılamanın güvenilirliği.** O yüzden simülatörü kendim kurmak yerine
> **başkasının simülasyonunun çıktısını** kullanıyorum."*

### 👉 İşte cevap: **simülasyon olarak Mid-Air'i kullanacağız**

Mid-Air zaten **sanal ortamda üretilmiş** uçuş verisi. Sen simülatörü
**çalıştırmıyorsun**, önceden üretilmiş çıktısını indiriyorsun:

| Simülatör kursaydın | Mid-Air ile |
|---|---|
| Ortam + uçuş dinamiği modellemen gerekir | Hazır, 54 yörünge |
| Ground truth'u kendin üretirsin | Resmî ground-truth poz var |
| Hava koşulu varyasyonunu kendin kurarsın | **Aynı yörünge farklı koşullarda** hazır |
| Aylar sürer | İndirip kullanırsın |

**Tek cümlelik cevap:**
> *"Simülasyon olarak Mid-Air veri kümesini kullanacağım — sanal ortamda üretilmiş,
> ground-truth pozlu, simüle GPS ve IMU içeren alçak irtifa İHA uçuşları.
> Simülatörü kendim çalıştırmak yerine doğrulanmış çıktısını kullanmak hem
> tekrarlanabilir hem de karşılaştırılabilir — başkaları da aynı veriyle ölçüyor."*

Son cümle önemli: **kendi simülatörün = kimse sonucunu doğrulayamaz.
Ortak veri kümesi = karşılaştırılabilir bilim.**

---

## 12.5 ❌ YOK — Bozulma (degradation) simülasyonu

**Bu gerçek bir eksik ve kendin söylemelisin.**

H1 ve H2 "bozulma arttıkça ne oluyor" diyor. Bunu ölçmek için bozulmayı
**kademeli olarak üretebilmen** gerekiyor:

```
Temiz görüntü → hafif bulanık → orta bulanık → ağır bulanık
                              ↓
              her seviyede mAP ve çekinme oranı ölç
```

Depoda şu an **bulanıklığı ÖLÇEN** kod var (`laplacian_variance`, `is_blurry`),
ama bulanıklığı **ÜRETEN** sistematik bir modül **yok.** Sadece
`make_demo_session.py` içinde demo amaçlı tek bir `GaussianBlur` var.

### Hoca sorarsa
> *"Şu an bozulmayı **tespit** edebiliyorum ama kontrollü biçimde **üretemiyorum.**
> H1/H2'yi test etmek için seviyelendirilmiş bir bozulma modülü gerekiyor —
> bulanıklık, gürültü, düşük ışık, sıkıştırma artefaktı. Bu **sıradaki adım.**
> Mid-Air'in farklı hava koşulları bunun bir kısmını doğal olarak sağlıyor."*

---

## 12.6 Özet tablo

| # | Ne | Durum | Nerede |
|---|---|---|---|
| 1 | Yarışma sunucusu benzetimi | ✅ Çalışıyor | `io/session_simulator.py` |
| 2 | GPS kesintisi benzetimi | ✅ Çalışıyor | `scripts/eval_vo_kitti_sample.py` |
| 3 | Sentetik UAP/UAI üretimi | ✅ Çalışıyor | `scripts/generate_synthetic_uap_uai_v2.py` |
| 4 | Uçuş simülasyonu | 🔵 Mid-Air ile karşılanacak | planlı, kaynak [54] |
| 5 | Bozulma simülasyonu | ❌ **Eksik** | H1/H2 için gerekli |

> **Söylemen gereken cümle:**
> *"Üç benzetim çalışıyor: sunucu, GPS kesintisi ve sentetik veri. Uçuş tarafını
> Mid-Air ile karşılayacağım. Eksiğim kontrollü bozulma üretimi — onu kendim
> söylüyorum çünkü H1/H2'nin ön koşulu."*

---

# 13. Son kontrol

1. Hangi kararlar **kısıt** kaynaklı (🔴)? En az üçünü say.
2. "Neden nano?" sorusuna dürüst cevabın ne?
3. ByteTrack'i SORT'a tercih etme sebebin projenin hangi temasıyla örtüşüyor?
4. Konformal yaklaşımı softmax eşiğine tercih etme sebebin ne? (iki kelime: *garanti*, *kalibre değil*)
5. Projede test seti var mı? Yoksa bunu nasıl söyleyeceksin?
6. Mid-Air'in KITTI'de olmayan **en kritik** özelliği ne?
7. Sentetik UAP/UAI verisi hakkında hoca sormadan ne söylemelisin?

---

**Altın kural:**
> Kısıt kaynaklı kararı **tercih gibi** sunma. *"Donanım kısıtıydı, ama taban çizgisi
> kurmaya yetiyor ve araştırma sorum bu değil"* demek, *"nano daha iyiydi"* demekten
> **kat kat** güçlü.
