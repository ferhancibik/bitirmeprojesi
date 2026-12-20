# Kullanılan Teknolojiler ve Neden Onlar?

> Hepsi depodan doğrulandı (`requirements.txt`, kaynak dosyalar, model ağırlıkları).
> Hoca "neden bunu seçtin?" diye sorarsa cevabın burada.
>
> **Altın kural:** her seçimin arkasında **bir kısıt** var. "Popülerdi" deme,
> "şu kısıt yüzünden bunu seçtim" de.

---

# 🔴 ÖNCE ŞUNU OKU — dosya adı tuzağı

Depodaki model dosyasının adı **`models/yolov10n.pt`**.
Ama o dosyanın içindeki eğitim kaydı şunu diyor:

```
train_args.model = yolo11n.pt
```

### Yani: mimari YOLO11n. Dosya adı yanıltıcı.

Dosya adı eski bir denemeden kalmış. Hoca ekranda dosya adını görüp
*"v10 mu kullandın v11 mi?"* derse:

> *"Mimari **YOLO11n**. Dosya adı önceki bir denemeden kalma, içeriğiyle uyumsuz —
> ağırlığın eğitim kaydında başlangıç modeli `yolo11n.pt` olarak yazılı.
> Dosyayı yeniden adlandıracağım."*

⚠️ Bunu bilmeden girersen çok kötü olur. **Sunumdan önce dosyayı
`yolo11n_visdrone.pt` diye yeniden adlandırman en temizi.**

---

# 1. Neden Python?

| Gerekçe | Açıklama |
|---|---|
| Ekosistem | Bilgisayarlı görü ve derin öğrenmenin fiilî standardı |
| Tek dil | Veri hazırlama, eğitim, çıkarım ve değerlendirme aynı dilde — ara katman yok |
| Sürüm | **3.11+** (`pyproject.toml`) |

> *"Alternatif C++ olurdu — daha hızlı ama geliştirme süresi kat kat uzun.
> Bitirme projesinin kısıtı zaman, o yüzden Python."*

---

# 2. Neden YOLO? (başka tespit yöntemi değil)

### Kısıt: karar **araç üstünde** ve **gerçek zamanlı** verilmeli

| Aile | Durum | Neden seçilmedi |
|---|---|---|
| **YOLO** (tek aşamalı) | ✅ Seçildi | Tek geçişte tespit, en hızlısı |
| Faster R-CNN (iki aşamalı) | ❌ | Daha doğru ama çok yavaş — önce bölge öner, sonra sınıflandır |
| DETR / transformer tabanlı | ❌ | Yüksek doğruluk ama ağır; küçük nesnede zayıf, çok veri ister |

> *"İHA üstünde sınırlı güçte, gerçek zamanlı çalışması gerekiyor.
> İki aşamalı yöntemler daha doğru olabilir ama kare hızını karşılamıyor.
> YOLO ailesi bu kısıtta en olgun seçenek."*

### 🔑 Güçlü ek cümle
> *"Ayrıca model benim katkım değil — **değiştirilebilir bir bileşen.**
> Arayüz sabit kaldığı sürece modeli değiştirebilirim; Slayt 11'deki
> **hizmet oryantasyonu** prensibi tam olarak bu."*

Bu cümle modeli tartışma konusu olmaktan çıkarır.

---

# 3. Neden YOLO**11**? (v8, v10 değil)

| Gerekçe | Açıklama |
|---|---|
| Güncel nesil | Ultralytics'in o anki güncel sürümü |
| Aynı API | v8/v10/v11 aynı arayüzü paylaşıyor — değiştirmek tek satır |
| Küçük nesne | Her nesilde küçük nesne başarımı iyileşti; VisDrone'da nesneler çok küçük |

> *"Sürüm seçimi kritik değil çünkü API aynı — asıl kritik olan **boyut** seçimi."*

Bu dürüst cevap. Sürümler arası fark, senin probleminde boyut seçiminden çok daha küçük.

---

# 4. Neden **n** (nano)? — en çok sorulacak soru

YOLO beş boyutta gelir: **n** < s < m < l < x. Sen en küçüğünü seçtin.

### Üç gerekçe

| # | Gerekçe | Somut |
|---|---|---|
| 1 | **Araç üstünde çalışacak** | Büyük model İHA'nın işlemcisinde gerçek zamanlı koşmaz |
| 2 | **Yerelde GPU yok** | Bu makinede CUDA kurulu değil, çıkarım `device: cpu` |
| 3 | **Eğitim bütçesi** | Colab T4'te 50 epoch zaten ~1.8 saat sürdü. `s` veya `m` ile kat kat uzardı |

Model dosyası **5.3 MB** — bu küçüklük tesadüf değil, tercih.

### 🔴 "n yerine s kullansan mAP artmaz mıydı?"
> *"Artardı, evet. Ama bu bir **ödünleşim**: daha büyük model daha yüksek mAP
> verir, karşılığında kare süresi uzar ve araç üstünde gerçek zamanlılık bozulur.
> Benim kısıtım gerçek zamanlılık olduğu için n'i seçtim. Ayrıca **asıl katkım
> model değil, kararın güvenilirliği** — daha büyük model o katkıyı değiştirmez,
> sadece başlangıç noktasını yukarı taşır."*

Son cümle önemli: tartışmayı senin katkına geri getiriyor.

---

# 5. Eğitim ayarları — neden bu değerler?

Doğrulanmış gerçek ayarlar (model ağırlığının içinden okundu):

| Ayar | Ana model | İnce ayar | Neden |
|---|---|---|---|
| Başlangıç | `yolo11n.pt` | `yolov10n.pt` (kendi modelin) | Sıfırdan değil, **hazır ağırlıktan** — transfer öğrenme |
| epochs | 50 | 25 | Son 10 epoch'ta kazanç düzleşti (+0.001-0.002) — durmak mantıklıydı |
| imgsz | 640 | **512** | 640 standart; ince ayarda bellek için 512 |
| batch | 16 | 8 | GPU belleğine göre |
| freeze | yok | **10** | İnce ayarda **omurga donduruldu** — eski bilgiyi unutmasın diye |

### 🔑 "freeze=10" neden önemli, mutlaka anlat
UAP/UAİ eklerken modelin Taşıt/İnsan'ı **unutma riski** vardı (buna
*catastrophic forgetting* denir). İki önlem aldın:
1. İlk 10 katmanı dondurdun — temel özellik çıkarıcı değişmedi
2. Eğitime gerçek VisDrone verisini de kattın ("tekrar verisi")

**Sonuç:** UAP 0.000 → 0.896, UAİ 0.000 → 0.862, **ve hiçbir sınıf bozulmadı**
(Taşıt 0.600 → 0.626, İnsan 0.312 → 0.320).

> *"Yeni sınıf eklerken eskiyi bozmamak bir mühendislik problemi.
> Omurgayı dondurup tekrar verisi kullanarak çözdüm, ve sonuç sınıf bazında ölçüldü."*

### ⚠️ Transfer öğrenme sorulabilir
> *"Sıfırdan eğitmedim, COCO üzerinde önceden eğitilmiş ağırlıktan başladım.
> Kenar, doku, şekil gibi temel özellikler zaten öğrenilmişti; ben onları
> hava görüntüsüne uyarladım. 6.500 görüntüyle sıfırdan eğitmek yetersiz kalırdı."*

---

# 6. Neden `ultralytics`?

| Gerekçe | Açıklama |
|---|---|
| Referans uygulama | YOLO'nun resmî/standart kütüphanesi |
| Eğitim + çıkarım + değerlendirme | mAP hesabı dâhil, hepsi tek pakette |
| Model değiştirilebilir | `YOLO("herhangi.pt")` — tek satır |

### ⚠️ `imgsz` tuzağı — anlatırsan puan getirir

#### Önce: `imgsz` nedir?
Model senin 1920×1080 görüntüne **olduğu gibi bakmaz.** Önce kare bir boyuta
küçültür — mesela 640×640. İşte o boyuta `imgsz` deniyor.

Neden küçültüyor? Çünkü ağın girişi sabit boyutlu, ve büyük görüntü kat kat yavaş.

#### Küçültmek küçük nesneleri öldürür
1920 piksel genişlikteki bir görüntüde 20 piksellik bir insan düşün:

| imgsz | Küçültme oranı | İnsan kaç piksel kalır |
|---|---|---|
| 512 | ×0.27 | **~5 piksel** ❌ |
| 640 | ×0.33 | ~7 piksel |
| 800 | ×0.42 | **~8 piksel** ✅ |

YOLO'nun en ince tespit ızgarası **8 piksellik** hücrelerden oluşur.
5 piksellik bir nesne o ızgaranın altında kalıyor — yani **model onu temsil bile edemiyor.**

#### Tuzak tam olarak şu
Beklersin ki: *"imgsz vermezsem varsayılan 640 kullanılır."*

Gerçek: **ultralytics, modelin eğitimde kullandığı ölçeği hatırlar ve onu kullanır.**

İnce ayarlı modelin 512'de eğitilmişti. Dolayısıyla `imgsz` vermediğin her koşu
**sessizce 512'deydi** — yani insanlar için mümkün olan en kötü ölçek. Sen 640'ta
olduğunu sanıyordun.

Belirti: panoramada araçlar bulunuyor ama **insanlar kayboluyordu.**

#### Nasıl bulundu
Tahmin etmek yerine **ölçtün**: ölçeği tarayan bir teşhis betiği yazıp
(`diag_imgsz.py`) her ölçekte sınıf bazında tespit saydın.

| imgsz | Ham insan | UAP merkez hatası |
|---|---|---|
| 512 | 72 | **0.20°** ✅ |
| 800 | **231** ✅ | 5.0° ❌ |

#### Ve çıkan ikinci ders: tek ölçek ikisine birden yaramıyor
İnsan küçük → yüksek çözünürlük ister.
İniş işareti büyük → 800'de tek pencereye sığmayıp merkezi kayıyor.

**Çözüm:** pencere bir kez üretiliyor, **iki ölçekte** değerlendiriliyor,
her ölçekten yalnız kendi sınıf grubu alınıyor:

```python
SCALES = [(800, {Tasit, Insan}),
          (512, {UAP, UAI})]
```

Maliyet: çıkarım iki katı. Kazanç: her sınıf kendi en iyi ölçeğinde.

#### Neden anlatmaya değer
> *"Bu detayı ancak gerçekten koşturmuş biri bilir."*

Üç şey gösteriyor: **(1)** hatayı tahminle değil **ölçerek** buldun,
**(2)** çözünürlük–nesne boyutu ilişkisini anlıyorsun,
**(3)** maliyeti bilerek kabul ettiğin bir **mühendislik ödünleşimi** yaptın.

> ℹ️ Not: bu tecrübe demo sayfasının 360° panoramasında model koşarken çıktı,
> ana pipeline'da değil. Anlatırken bunu belirt — dersin kendisi genel.

---

# 7. Neden ByteTrack (+ `supervision==0.24.0`)?

### ByteTrack nedir, neden o?
Çoğu takip yöntemi **düşük güvenli tespitleri atar.** ByteTrack atmaz —
onları da ikinci bir eşleştirme turunda değerlendirir.

**Senin sahnende bu kritik:** 100 metreden bir insan birkaç piksel, güveni düşük
çıkıyor. Atılsaydı takip sürekli kopardı.

### Neden sürüm sabitlenmiş?
`requirements.txt`'te açık not var:
```
supervision==0.24.0  # 0.25+ ByteTrack'i kaldirdi
```
Kütüphane 0.25'te ByteTrack'i kaldırdı. Sürümü sabitlemek **bilinçli bir karar.**

> *"Bağımlılık sürümünü sabitlemek yeniden üretilebilirlik için şart —
> kod bugün çalışıyorsa altı ay sonra da çalışmalı."*

### 🔑 Takip ≠ hareket kararı
Kodda bu ayrım özellikle yapılmış: iz kimliğini korumak (`tracker.py`) ile
"bu araç dünyaya göre hareketli mi" kararı (`motion_status.py`) **ayrı tutuluyor.**
Çünkü kamera da hareketli — iz kaymış olması aracın gittiğini kanıtlamaz.

---

# 8. Neden OpenCV (`opencv-contrib-python`)?

Klasik bilgisayarlı görü işlerinin tamamı burada: görüntü okuma, bulanıklık ölçümü
(Laplacian), özellik çıkarma (SIFT), homografi, Essential Matrix.

**`contrib` sürümü** ek algoritmaları da içerdiği için seçildi.

---

# 9. Neden SIFT + RANSAC? (derin öğrenme tabanlı eşleştirme değil)

Referans eşleştirme modülünün çekirdeği — kaynaklar kodda yazılı:
**Lowe 2004** (SIFT), **Fischler & Bolles 1981** (RANSAC).

| Gerekçe | Açıklama |
|---|---|
| **Eğitim verisi gerekmiyor** | Referans nesne yarışma günü verilecek. Öğrenmeye zaman yok |
| **Ölçek ve dönmeye dayanıklı** | İHA yükseklik ve açı değiştiriyor |
| **Açıklanabilir** | Kaç nokta tuttu, kaçı geometriye uydu — hepsi sayılabilir |
| **Kanıt üretiyor** | Slayt 6'daki geometri grubunun 6 ölçümü buradan çıkıyor |

### 🔴 "Neden LoFTR / SuperGlue gibi öğrenmeli eşleştirme değil?"
> *"Üç sebep: birincisi referans nesne **önceden bilinmiyor**, yarışma günü
> veriliyor — eğitim yapacak zaman yok. İkincisi öğrenmeli yöntemler ağır,
> araç üstünde gerçek zamanlı koşmaz. Üçüncüsü ve benim için en önemlisi:
> SIFT+RANSAC **açıklanabilir sayılar üretiyor** — inlier sayısı, izdüşüm hatası,
> nokta dağılımı. Bunlar doğrudan kanıt vektörüme giriyor. Kara kutu bir
> eşleştirici bana bu sayıları vermezdi."*

👉 Üçüncü sebep çok güçlü: **teknoloji seçimini projenin özüne bağlıyor.**

### Ayrıca: arka plan eşleşmesi kanıt değil
Kodda yazılı kural: nokta **sayısına** değil, noktaların **hedef bölgeye dağılımına**
ve geometrik desteğe bakılıyor. Yetersizse kutu üretilmiyor, bunun yerine
`rejection_reason` yazılıyor (NFR_008 — gerekçe metinle gösterilir).

---

# 10. Neden homografi (kamera telafisi)?

Nesne bölgeleri **dışındaki** arka plan noktaları eşleştiriliyor, yeterli
geometrik destek varsa 2B dönüşüm (homografi) kestiriliyor. Böylece kameranın
kendi hareketi çıkarılıp geriye aracın gerçek hareketi kalıyor.

### ⚠️ Bilinen sınır — kodda yazılı, sen de söyle
Homografi **düz zemin varsayar.** Yüksek binalar ve farklı derinlikler bu varsayımı
bozar. Bu yüzden `support_ratio` ve `reprojection_error` ayrıca raporlanıyor —
yani **güvenilmez olduğunda bunu biliyorsun.**

> *"2B kamera telafisi ile 3B konum kestirimi asla karıştırılmıyor, bunlar ayrı modüller."*

---

# 11. Odometri — sıfırdan

## 11.1 "Odometri" kelimesi ne demek?

Arabanın **kilometre sayacı**ndan geliyor. Sayaç ne yapar? Ne kadar yol gittiğini sayar.

**Görsel odometri** = aynı işi **sadece kamerayla** yapmak:
*"Ne tarafa, ne kadar hareket ettim?"*

### Niye lazım?
Normalde bunu GPS söyler. Ama GPS kesilebilir — binalar arası, karıştırma (jamming),
ya da yarışma kuralı gereği. **GPS gidince elinde sadece kamera kalıyor.**

İşte FR_013-015 bu: GPS yokken yerini görüntüden bulmak.

---

## 11.2 Kamera hareketi nasıl hesaplıyor?

Üç adım, mantığı basit:

```
1. A karesinde belirgin noktalar bul   (bina köşesi, yol çizgisi, çatı ucu)
2. Aynı noktaları B karesinde bul      (eşleştir)
3. Noktalar görüntüde nasıl kaydıysa,
   kameranın nasıl hareket ettiğini geriye doğru hesapla
```

Yani: *noktalar sola kaydıysa, kamera sağa gitmiştir.*

**Essential Matrix** bu hesabın matematiksel aracı — iki kamera konumu arasındaki
geometrik ilişkiyi tutan 3×3'lük bir tablo. **`recoverPose`** da o tablodan iki şey çıkarır:
- Kamera ne kadar **döndü**
- Hangi **yöne** gitti

---

## 11.3 🔴 ASIL PROBLEM: ölçek belirsizliği

Burayı anlarsan gerisi kolay.

### Fotoğraf benzetmesi
Bir binanın fotoğrafına bakıyorsun. Söyle bakalım:
- Bu **100 metre ötedeki gerçek bir bina** mı?
- Yoksa **1 metre ötedeki maketi** mi?

**Fotoğraftan anlayamazsın.** Çünkü uzaktaki büyük şey ile yakındaki küçük şey
**aynı görüntüyü** üretir.

### Aynısı harekette de geçerli
İki kareye bakıp *"kamera sağa gitti"* diyebilirsin.
Ama *"1 metre mi gitti, 10 metre mi?"* — **diyemezsin.**

Çünkü:
- Küçük bir odada 1 metre gitmek
- 10 kat büyük bir alanda 10 metre gitmek

görüntüde **birebir aynı değişimi** yaratır.

### Sonuç
`recoverPose` sana **her zaman 1 birim uzunlukta** bir yön vektörü döndürür.
Yön doğru, **uzunluk anlamsız.** Buna **monoküler ölçek belirsizliği** deniyor.

> **Monoküler** = tek gözlü, tek kamera. İki kamera (stereo) olsaydı,
> iki göz arasındaki bilinen mesafe sayesinde ölçek çözülürdü — tıpkı
> iki gözümüzle derinlik algılamamız gibi.

---

## 11.4 Bu niye zamanla büyüyen bir hataya dönüşüyor?

### Karanlıkta adım sayma benzetmesi
Zifiri karanlıkta yürüyorsun. Her adımda **yönü** biliyorsun ama mesafeyi bilmiyorsun,
o yüzden "herhalde 70 cm'dir" diye **varsayıyorsun.**

Adımın gerçekte 75 cm ise: 100 adım sonra **5 metre** şaşmışsın.
Ve bu hata **asla düzelmiyor** — her adımda biraz daha büyüyor.

İşte buna **sapma (drift)** deniyor. Taban VO'nun derdi tam olarak bu.

---

## 11.5 Peki 0.70 ve 16.66 neyi ölçüyor?

### Test nasıl yapıldı
**KITTI** veri kümesinden 151 kare — gerçek bir sürüş, ve **resmî ground-truth
pozlarıyla** birlikte. Yani kameranın gerçekte nerede olduğu **tam olarak biliniyor.**

Taban VO'yu koşturup tahmin ettiği yolu gerçek yolla karşılaştırdın.

| Senaryo | Ne oluyor | Ortalama hata |
|---|---|---|
| **Sağlıklı** | GPS var, ölçeği arada bir düzeltiyor | **0.70 m** ✅ |
| **GPS kesintisi** | Ölçeği düzeltecek bir şey yok, saf görüntü | **16.66 m** ❌ |

### 🔑 Aradaki farkın anlamı
Sağlıklı durumda doğru olmasının sebebi, **eksik olan ölçeği GPS'in vermesi.**
GPS gidince kamera tek başına ölçeği üretemiyor → sapma başlıyor → 16.66 metre.

**Yani 16.66 sayısı, ölçek belirsizliğinin metre cinsinden bedeli.**

---

## 11.6 ORB-SLAM3 ne yapardı?

### VO ile SLAM arasındaki fark
**VO (odometri)** sadece bir önceki kareye bakar. **Hafızası yok.**
Hata birikir ve asla geri alınmaz.

**SLAM** ayrıca bir **harita** kurar, yerleri hatırlar.

### Döngü kapatma (loop closure)
Daha önce gittiğin bir yere geri döndüğünde SLAM burayı **tanır** ve der ki:

> *"Dur — ben başladığım noktadayım. Ama hesabım 16 metre ötede olduğumu söylüyor.
> Demek ki yol boyunca 16 metre hata biriktirmişim. Bu düzeltmeyi geriye doğru
> bütün yola dağıtayım."*

### Benzetmeyle
- **VO:** karanlıkta adım sayarak yürümek — hata sürekli birikir
- **SLAM:** yürürken ara ara tanıdık bir yer görmek — *"burası başladığım kapı,
  demek ki sayımım şaşmış"* deyip düzeltmek

### Neden kullanılamadı
ORB-SLAM3 ağır bir **C++** kütüphanesi: Pangolin, g2o, DBoW2, Eigen3 bağımlılıkları var
ve Windows'ta derlenmesi zor. Bu ortamda kurulamadı — kodda açıkça yazılı.

---

## 11.7 🔑 Bunu nasıl anlatacaksın (en önemli kısım)

Çoğu öğrenci *"X yapacaktım ama yapamadım"* der. Bu **başarısızlık** gibi duyulur.

Sen şunu diyorsun:

> *"Önce basit sürümü yazdım, sonra **nerede kırıldığını ölçtüm.**
> Sağlıklı durumda 0.70 metre, GPS kesintisinde 16.66 metre.
> Yani ORB-SLAM3'e geçiş gerekçem artık bir varsayım değil, **ölçüm.**"*

### Neden bu güçlü?
Bilim böyle işler: **önce taban çizgisini kurarsın**, sonra iyileştirme iddia edersin.
Taban çizgisi olmadan "benim yöntemim daha iyi" cümlesinin anlamı yoktur.

**16.66 bir başarısızlık değil, bir SONUÇTUR.** Ve doğrudan **H3 hipotezinin**
taban çizgisi — H3'ün iddiası bu sayıyı aşağı çekmek.

### ⚠️ Dikkat: bir sınırını kendin söyle
> *"Bu test KITTI'de yapıldı, yani bir **kara aracı** veri kümesi.
> İHA'ya özgü doğrulama için Mid-Air veri kümesi planlı — kaynak [54]."*

---

# 12. Neden pydantic?

| Gerekçe | Açıklama |
|---|---|
| Şema doğrulama | Sunucuya giden her paket **gönderilmeden önce** doğrulanıyor (FR_019) |
| Ortak veri modeli | Beş modül aynı `schema.py`'yi kullanıyor → sistem entegrasyonu |
| Tip güvenliği | Alan adı/tipi yanlışsa çalışma anında yakalanıyor |

> *"Bu aynı zamanda Slayt 10'daki **siber güvenlik** iddiamın bütünlük ayağı:
> bozuk veya eksik paket sistemden çıkamıyor."*

---

# 13. SQLite + SQLAlchemy — neden İKİSİ birden?

## 13.1 Bunlar iki ayrı veritabanı değil

En sık karıştırılan yer burası. İkisi **rakip değil, farklı katman:**

| | Ne? | İşi |
|---|---|---|
| **SQLite** | Veritabanının **kendisi** | Veriyi diskte tek bir dosyada saklar |
| **SQLAlchemy** | Python **kütüphanesi** | Python kodundan o veritabanıyla konuşmanı sağlar |

### Benzetme
**SQLite = depo.** İçine mal konur, raflar vardır.
**SQLAlchemy = depo görevlisi.** Sen "şu kutuyu getir" dersin, o gidip alır.

Depo olmadan görevlinin işi yok; görevli olmadan deponun kapısında sen uğraşırsın.

## 13.2 SQLAlchemy olmasa ne olurdu?

Elle SQL yazardın:

```python
# SQLAlchemy'siz — SQL metni elle
cur.execute("INSERT INTO kare (session_id, sira_no) VALUES ('%s', %d)"
            % (sid, no))
```

```python
# SQLAlchemy ile — Python nesnesi
kare = Kare(session_id=sid, sira_no=no)
session.add(kare)
```

### Üç kazanç
| Kazanç | Açıklama |
|---|---|
| **Güvenlik** | Yukarıdaki elle yazılan SQL **SQL enjeksiyonuna açık.** SQLAlchemy değerleri ayrı taşır |
| **Tip güvenliği** | Tablo yapısı Python sınıfı olarak tanımlı; yanlış alan adı yazarsan hemen yakalanır |
| **Taşınabilirlik** | Yarın SQLite yerine PostgreSQL'e geçersen **sadece bağlantı adresi** değişir, kod aynı kalır |

👉 Üçüncüsü Slayt 11'deki **modülerlik** prensibinin birebir örneği.

## 13.3 Kodda tam olarak ne kullanılıyor?

`db.py` SQLAlchemy'nin **ORM** katmanını kullanıyor (`DeclarativeBase`, `Mapped`,
`mapped_column`, `relationship`) — yani **her tablo bir Python sınıfı:**

```
Oturum → Kare → Gözlem
              → Konum
Referans → Eşleşme
Deney
```

Tablolar arası bağlar (`relationship`) kodda tanımlı, elle JOIN yazmıyorsun.

## 13.4 Neden SQLite? (PostgreSQL / MySQL değil)

| Gerekçe | Açıklama |
|---|---|
| **Sunucu gerektirmez** | Tek dosya. İHA'nın üstünde PostgreSQL sunucusu çalıştıramazsın |
| **Çevrimdışı** | NFR_001'e uygun — internet yok, kurulum yok |
| **Taşınabilir** | Oturum kaydı tek dosya, kopyalayıp başka makinede açarsın |

## 13.5 🔑 Kritik tasarım kararı

Model çıktısı ve gerçek etiket **aynı tabloda ama `source` sütunuyla ayrılmış**
("model" / "label"). İkisi asla karışmıyor — **değerlendirmenin dürüstlüğü
veritabanı seviyesinde garanti altında.**

## 13.6 Sürüm sabitlemesi
```
SQLAlchemy>=2.0,<2.1  # 2.1'in Cython eklentisi bu makinede engellendi
```
Yeniden üretilebilirlik için bilinçli sabitleme.

---

# 14. Diğerleri — kısa kısa

| Teknoloji | Neden |
|---|---|
| **NumPy / SciPy** | Sayısal işlemlerin temeli |
| **PyYAML** | Yapılandırma dosyaları (`config/*.yaml`) — ayarlar koddan ayrı |
| **requests** | TEKNOFEST sunucusuyla HTTP haberleşmesi |
| **pytest** | **70 birim testi** — kod doğruluğunun kanıtı |
| **matplotlib** | Grafikler (mAP çubukları, KITTI yörünge grafiği) |
| **pandas** | Değerlendirme tablolarının işlenmesi |
| **tqdm** | Uzun eğitim/çıkarım koşularında ilerleme |
| **Google Colab (T4 GPU)** | Yerelde CUDA yok; eğitim bulutta, **karar araçta** (Slayt 10'daki ◐) |
| **Git / GitHub** | Sürüm takibi — commit geçmişi projenin ilerleme kanıtı |

---

# 15. Veri kümeleri — bunlar da birer seçim

| Veri | Neden |
|---|---|
| **VisDrone2019-DET** | İHA bakış açısından, küçük ve yoğun nesneli, **resmî train/val ayrımı olan** standart kıyas kümesi (6.471 + 548) |
| **KITTI odometry** | Odometri testi için **resmî ground-truth pozu** olan açık veri |
| **Sentetik UAP/UAİ** | Resmî TEKNOFEST verisi henüz yok; şartnamedeki görsel özelliklerden üretildi |

## KITTI'yi tam olarak ne için kullandık? (ve bıraktık mı?)

### 🔴 Önce netleşsin: KITTI sistemin bir parçası DEĞİL

KITTI bir **ölçü aleti.** Sisteme dahil değil, sistemi **ölçmek** için kullanıldı.

Kanıtı: KITTI kodda yalnızca **tek bir yerde** geçiyor —
`scripts/eval_vo_kitti_sample.py`. Yani `src/` altındaki sistem kodunda **yok.**
Bir değerlendirme betiği, bir bileşen değil.

### KITTI nedir?
Almanya'da gerçek bir arabaya kamera, LIDAR ve **yüksek hassasiyetli GPS/IMU**
takılarak toplanmış açık veri kümesi. Kritik özelliği şu:

> **Kameranın her karede gerçekte nerede olduğu tam olarak biliniyor.**
> Buna *ground truth* (gerçek referans) deniyor.

### Niye buna ihtiyacın vardı?
Çünkü **hatayı ölçmek için doğrusunu bilmen gerekir.**

Kendi VO'nun "şuradayım" diyor. Peki gerçekten orada mı? Karşılaştıracak bir
doğru olmadan "16.66 metre saptım" diyemezsin. KITTI o doğruyu veriyor.

```
VO'nun tahmini yol  ──┐
                      ├──► fark = hata (metre)
KITTI gerçek yol    ──┘
```

151 kare üzerinde bu karşılaştırma yapıldı → **0.70 m** ve **16.66 m** buradan çıktı.

### Bıraktık mı? — Hayır, işini yaptı

| Soru | Cevap |
|---|---|
| Hâlâ kullanılıyor mu? | Sürekli değil — **tek seferlik bir ölçümdü** |
| Başarısız mı oldu? | Hayır, **tam tersi**: taban çizgisini kurdu |
| Niye tekrar koşmuyoruz? | Çünkü sorusunu cevapladı: taban VO kesintide yetersiz |
| Yerine ne gelecek? | **Mid-Air** (kaynak [54]) — İHA'ya özgü doğrulama için |

### 🔴 "KITTI bir kara aracı veri kümesi, neden İHA'da kullandın?"
> *"Haklısınız, bu bir sınırlama. KITTI'yi seçmemin sebebi **resmî ground-truth
> pozlarının olması** — hatayı metre cinsinden ölçebilmem için gerçek bir referans
> gerekiyordu ve İHA veri kümelerinde bunu kurmak daha zahmetliydi. İlk kanıt
> niteliğinde kullandım, ve amacına ulaştı: taban yöntemin GPS kesintisinde
> yetersiz kaldığını **sayısal olarak** gösterdi. İHA'ya özgü doğrulama için
> **Mid-Air** veri kümesi planlı, kaynak listemde [54] numarada."*

### 🔑 Özetle
> *KITTI projenin bir parçası değil, **H3 hipotezinin taban çizgisini kuran ölçüm.**
> Bir termometre gibi — ateşi ölçtün, termometreyi sürekli taşımana gerek yok.*

---

# 16. Son kontrol — bakmadan cevapla

1. Neden YOLO, hangi iki alternatif ve neden onlar değil?
2. Neden **n** boyutu? Üç gerekçe.
3. "n yerine s kullansan mAP artmaz mıydı?" → cevabın?
4. `freeze=10` ne işe yaradı, hangi riski önledi?
5. Neden SIFT, neden öğrenmeli eşleştirme değil? **Üçüncü sebep ne?**
6. `supervision` sürümü neden sabitlenmiş?
7. ORB-SLAM3 neden kullanılmadı ve ne çözerdi?
8. Model dosyasının adı neden yanıltıcı?
9. Homografinin bilinen sınırı ne?
10. KITTI neden seçildi, zayıf yanı ne?

---

**Bir cümlelik özet:**

> *Her seçimin arkasında bir kısıt var: gerçek zamanlılık, araç üstü donanım,
> eğitim verisinin yokluğu ve açıklanabilirlik. Model ise bilerek
> değiştirilebilir bir bileşen — asıl katkım onun üstündeki karar katmanı.*
