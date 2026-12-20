# Slayt 10 — Dokuz Unsur Projede Tam Olarak Nerede?

> **🧭 Nereden başlamalı?** Bütün sunumun mantığını baştan sona anlatan ana belge:
> **`butun_sunumun_mantigi.md`**. Bu dosya onun 10 bölümünün derinleştirilmiş hâli.

> Slaytta dokuz kart var, altısı ●, biri ◐, ikisi —.
> Hoca herhangi birini işaret edip **"bu nerede?"** diye sorabilir.
> Bu belge her birinin **dosya adıyla** cevabını veriyor.
> Hepsi depoda doğrulandı, uydurma yok.

---

# Hızlı tablo — ezberlenecek hâli

| # | Unsur | Durum | Projede nerede | Tek cümlelik cevap |
|---|---|---|---|---|
| 1 | **Büyük Veri** | ● | VisDrone + kanıt kayıtları | *6.471 eğitim görüntüsü, 38.759 etiket, her kareden 13 ölçüm* |
| 2 | **Otonom Robotlar** | ● | Karar araç üstünde | *İHA'nın algılama ve karar yetisi; bağlantı kopsa da çalışır* |
| 3 | **Simülasyon** | ● | `session_simulator.py` + sentetik veri | *Sunucuyu ve GPS kesintisini yerelde taklit ediyorum* |
| 4 | **Sistem Entegrasyonu** | ● | `schema.py` | *Beş modül aynı kare kimliğini paylaşıyor* |
| 5 | **Nesnelerin İnterneti** | ● | `teknofest_client.py` | *Araç ile sunucu tanımlı bir protokolle haberleşiyor* |
| 6 | **Siber Güvenlik** | ● | `.gitignore` + pydantic + SQLite | *Sır yönetimi, paket doğrulama, denetim kaydı* ⚠️ en zayıfı |
| 7 | **Bulut Bilişim** | ◐ | Colab | *Eğitim bulutta, karar araçta* |
| 8 | Eklemeli İmalat | — | — | *Kapsam dışı* |
| 9 | Artırılmış Gerçeklik | — | — | *Kapsam dışı* |

---

# 1 ● Büyük Veri — *"en güçlüsü"*

Slaytta turuncu çizgili olan bu, yani en iddialı olduğun unsur. Haklısın da.

### Somut karşılığı
| Nerede | Ne |
|---|---|
| VisDrone veri kümesi | **6.471 eğitim + 548 doğrulama** görüntüsü |
| Etiket dönüşümü | **38.759 etiket** resmî şemaya çevrildi (`convert_visdrone_labels.py`) |
| Kanıt vektörü | Her kareden **13 ölçüm** |
| Oturum kaydı | `logs/session_demo.jsonl` — her kare bir satır |
| Veritabanı | `db.py` → SQLite: Oturum / Kare / Gözlem / Konum / Referans / Eşleşme / Deney tabloları |

### 🔴 "6.500 görüntü büyük veri mi?" derse
> "Hacim olarak değil — **üretim hızı ve sürekliliği** olarak. Saniyede 30 kare,
> her kareden 13 gösterge: tek bir uçuşta on binlerce kayıt. Endüstri 4.0'daki
> büyük veri vurgusu da zaten hacimden çok **sürekli akan sensör verisinden
> karar üretmek** üzerine. Ayrıca veriyi sadece tüketmiyorum, **üretiyorum** da:
> her kareden yeni ölçümler çıkıp kalıcı kayda yazılıyor."

Bu cevap iyi çünkü tartışmayı "kaç gigabayt" olmaktan çıkarıp doğru yere taşıyor.

---

# 2 ● Otonom Robotlar

### Somut karşılığı
- Sistem bir **insansız hava aracı** üzerinde çalışıyor — robot bu.
- Karar **araç üstünde** veriliyor, yere sorulmuyor.
- `NFR_001`: çevrimdışı çalışabilme gereksinimi — model ağırlıkları yerelde,
  internet olmadan çalışıyor.
- Çekinme mekanizması: sistem kendi kendine *"ben bu kareye karar vermiyorum"* diyebiliyor.

### 🔴 "İHA'yı sen mi uçuruyorsun?" derse
> "Uçuş kontrolü benim kapsamımda değil — otopilot ayrı bir sistem.
> Benim otonom olan kısmım **algılama ve karar.** Eşik seçimi yerden komut
> beklemeden araç üstünde yapılıyor; Slayt 11'deki **özerk yönetim** prensibi bu."

Bu ayrımı net yapman önemli, yoksa yapmadığın bir şeyi iddia etmiş olursun.

---

# 3 ● Simülasyon

Burada **üç ayrı** simülasyon var, hepsini say:

| Ne simüle ediliyor | Dosya | Niye |
|---|---|---|
| **Yarışma sunucusu** | `io/session_simulator.py` | Gerçek sunucu yarışma gününde açılıyor. Onun kurallarını (tek gönderim/kare, sıra dışı atlama yok, HTTP 406) yerelde taklit edip önceden test ediyorum |
| **GPS kesintisi** | Odometri testi | Gerçekte GPS'i kapatıp uçamam. Simüle ettim — **16.66 m** sayısı buradan çıktı |
| **UAP/UAİ işaretleri** | `generate_synthetic_uap_uai_v2.py` | Resmî veri yok. Şartnamedeki görsel özellikleri gerçek arka planlara sentetik yerleştirdim |

### Vurgulanacak nokta
> "Simülasyon bende süs değil — **16.66 metrelik sonucu simülasyon üretti.**
> GPS kesintisini gerçek uçuşta defalarca deneyemem; sanalda istediğim kadar denedim."

---

# 4 ● Sistem Entegrasyonu

### Somut karşılığı: `src/uav_perception/schema.py`

Bu dosya projenin omurgası. Beş modülün hepsi **aynı kare kimliğini** kullanıyor:

```
(session_id, sira_no)
```

Yani tespit modülünün ürettiği kutu, odometri modülünün ürettiği konum ve
referans eşleştirmenin sonucu — hepsi **aynı kareye** bağlı, sonradan birleştirilebiliyor.

| Dosya | Rolü |
|---|---|
| `schema.py` | Ortak veri modeli (pydantic), resmî protokol alan adları |
| `pipeline/session_runner.py` | Modüller arası akışı yürüten kısım |
| `pipeline/output_schema.py` | Dışarı giden paketin şekli |
| `db.py` | Kalıcı kayıt — 7 tablo, hepsi aynı anahtarla bağlı |

### Söylenecek cümle
> "Modülleri birbirine bağlayan şey ortak bir **kare kimliği.** Her ölçüm hangi
> karede üretildiyse o kimlikle etiketleniyor; bu sayede beş modülün çıktısı
> sonradan tek bir kayıtta buluşabiliyor. Slayt 12'deki **dikey entegrasyon** da bu."

---

# 5 ● Nesnelerin İnterneti

### Somut karşılığı: `src/uav_perception/io/teknofest_client.py`

Araç ile sunucu arasında **tanımlı bir protokol** var:

```
POST  auth/         → token alınır
GET   frames/       → sıradaki kare
GET   translation/  → konum bilgisi + health_status
GET   reference/    → aranacak referans nesne
POST  prediction/   → sonuç gönderilir
```

Üstelik hız limitleri de uygulanmış (frames ~300/dk, reference ~5/dk) —
yani sadece "bağlanıyor" değil, **protokole uyuyor.**

### Söylenecek cümle
> "Nesnelerin interneti dediğimiz şey, cihazların ortak bir dille konuşması.
> Bende araç, kamera ve yer istasyonu **tek bir şema** üzerinden haberleşiyor;
> protokolü resmî depodan çıkarıp uyguladım, hız limitleri dâhil."

---

# 6 ● Siber Güvenlik — ⚠️ EN ZAYIF HALKAN, DİKKAT

Dürüst olalım: bu kartı ● yapmak biraz iddialı. Ama savunulabilir — **yeter ki
iddiayı kendin daraltasın.**

### Elinde gerçekten ne var?

| Var olan | Dosya | Ne işe yarıyor |
|---|---|---|
| **Sır yönetimi** | `.gitignore` satır 24: `config/*.env` | Takım şifresi **git'e hiç girmiyor.** `teknofest.env.example` şablon olarak duruyor, gerçek değerler yerelde |
| **Kimlik doğrulama** | `teknofest_client.py` | Token tabanlı: `Authorization: Token <token>` |
| **Paket doğrulama** | `schema.py` (pydantic) | Giden her paket gönderilmeden önce doğrulanıyor — bozuk/eksik veri çıkamıyor (FR_019) |
| **Denetim kaydı** | `db.py` + `experiment_log.py` | Her karar kaydediliyor; model çıktısı ile gerçek etiket **ayrı tablolarda** (`source` sütunu) — karıştırılamıyor |

### Elinde olmayan
Şifreleme, saldırı tespiti, imzalama, tehdit modeli. **Yok.**

### 🔴 Cevabın (iddiayı daralt, bu seni kurtarır)
> "Burada iddiam dar ve bunu belirtmek isterim: **veri bütünlüğü ve sır yönetimi**
> düzeyinde. Üç somut şey var — takım şifresi git'e hiç girmiyor, sunucuya giden
> her paket gönderilmeden önce şema doğrulamasından geçiyor, ve her kararın
> izlenebilir bir kaydı tutuluyor; model çıktısıyla gerçek etiket ayrı tablolarda
> duruyor ki karıştırılamasın. **Şifreleme ve tehdit modellemesi kapsam dışı.**"

### Dördüncü dayanak: sistem hata karşısında çökmüyor

Bunu da say, çünkü güvenliğin **erişilebilirlik** boyutuna giriyor:
`quality.py` içindeki **`SafeFrameGuard`** (NFR_004) modül, protokol ve görüntü
hatalarını ayrı ayrı kaydediyor ve **uygulamayı kontrolsüz kapatmıyor.**
Üstelik bu, **hata enjeksiyonu testleriyle** sınanıyor — yani bozuk veri bilerek
sisteme veriliyor ve çökmediği doğrulanıyor.

### 🛡️ Güçlü çerçeve: güvenliğin üç boyutu

Hoca "bu siber güvenlik mi?" derse, konuyu **güvenliğin standart üç boyutuna** taşı.
Bu çerçeve seni ● iddiasında haklı çıkarır:

| Boyut | Projede karşılığı | Durum |
|---|---|---|
| **Gizlilik** | Takım şifresi git'e girmiyor (`config/*.env`), token tabanlı kimlik doğrulama | ✅ var |
| **Bütünlük** | Her paket pydantic ile doğrulanıyor; model çıktısı ve gerçek etiket ayrı tablolarda | ✅ var |
| **Erişilebilirlik** | `SafeFrameGuard` — bozuk veri sistemi çökertmiyor, hata enjeksiyonuyla test edildi | ✅ var |

> **Söylenecek cümle:** *"Güvenliği üç boyutta ele alırsak — gizlilik, bütünlük,
> erişilebilirlik — üçünde de somut uygulamam var: şifre git'e hiç girmiyor,
> giden her paket doğrulanıyor, ve bozuk veri geldiğinde sistem çökmek yerine
> hatayı kaydedip devam ediyor; bunu hata enjeksiyonu testiyle doğruladım.
> Şifreleme ve tehdit modellemesi kapsam dışı, onu belirtmek isterim."*

Bu çerçeveyle ● işareti savunulabilir hâle geliyor: **üç boyutta da bir şey var**,
sadece derinlik sınırlı — ve sınırı kendin söylüyorsun.

---

# 7 ◐ Bulut Bilişim — neden yarım?

### Somut karşılığı
| Bulutta | Araçta |
|---|---|
| Model eğitimi (Google Colab, T4 GPU, 50 epoch, ~1.8 saat) | Çıkarım ve karar (`device: cpu`, yerel) |

### Söylenecek cümle
> "Eğitim bulutta çünkü GPU gerekiyor. Ama **çıkarım ve karar araç üstünde**, ve
> bu bilinçli bir tercih: bağlantı koptuğunda sistemin durmaması gerekiyor.
> Yani bulut var ama **kritik yolda değil** — bu yüzden tam değil, yarım işaretledim."

Bu aslında güçlü bir cevap: yarım olması bir eksiklik değil, **tasarım kararı.**

---

# 8, 9 — Eklemeli İmalat ve Artırılmış Gerçeklik

### Neden gri?
Eklemeli imalat 3B baskıyla parça üretmek. Artırılmış gerçeklik gerçek görüntünün
üstüne bilgi bindirmek. **İkisinin de bu projede yeri yok.**

### 🔴 "Bunları da bağlayamaz mıydın?" derse
> "Zorlasam bağlardım — mesela 'tespit kutuları operatör ekranına bindirilirse
> artırılmış gerçeklik olur' diyebilirdim. Ama bu **gerçek bir uygulama olmaz**,
> kelime oyunu olur. Dokuz unsurun hepsini zorla doldurmak yerine altısını
> **gerçekten** gösterip ikisini kapsam dışı bırakmayı tercih ettim."

👉 Bu cevap aslında **puan kazandırır.** Hocalar her kutuyu doldurmaya çalışan
öğrenciyi değil, neyin olmadığını bilen öğrenciyi ciddiye alır.

---

# Son kontrol — bakmadan cevapla

1. Büyük veri iddiasını üç somut sayıyla destekle.
2. "6.500 görüntü büyük veri mi?" → cevabın?
3. Projede kaç farklı simülasyon var, hangileri?
4. Modülleri birbirine bağlayan şey tam olarak ne? Hangi dosyada?
5. Araç–sunucu haberleşmesi hangi dosyada, kaç uç nokta var?
6. Siber güvenlik iddian neyi **kapsıyor**, neyi **kapsamıyor**?
7. Bulut neden yarım, ve bu neden bir eksiklik değil?
8. İki gri kartı neden zorla doldurmadın?

---

**Bir cümlelik özet:**

> *Altısını dosya adıyla gösterebiliyorum, birinin yarım olmasının sebebi tasarım
> kararı, ikisi de kapsam dışı — ve bunu saklamak yerine slayta yazdım.*
