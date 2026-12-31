# GAZEBO PLANI — Kısa Yoldan Uçuş Simülasyonu

**Tarih:** 31 Aralık 2026
**Karar:** Simülasyon yapılacak, ama **planın istediği tam yığın değil.**

---

# 1. NEDEN TAHMİN DÜŞTÜ

Eski plan **1,5–2 hafta** diyordu. O tahmin şu yığın içindi:

```
WSL2 + Ubuntu + ROS 2 + Gazebo + PX4 SITL + ros_gz_bridge + Micro XRCE-DDS Agent
```

Ortamı yokladım, iki şey çıktı:

| Bulgu | Etkisi |
|---|---|
| **WSL2 + Ubuntu 26.04 zaten kurulu** (20 çekirdek, 15 GB RAM, 955 GB boş) | En büyük engel yok |
| **`/dev/dxg` var** → GPU geçişi çalışıyor | Donanımsal hızlandırma mümkün |
| Gazebo'nun resmî deposu **Ubuntu 26.04'ü destekliyor** (`resolute` → HTTP 200) | Kaynaktan derleme yok |
| Kurulacak sürüm: **Gazebo Jetty**, tek meta paket `gz-jetty` | Tek `apt install` |

## Asıl indirim: ROS 2'yi tamamen atıyoruz

ROS 2 o tahminin yarısıydı. **Bize gerekmiyor.**

Boru hattımız ROS'tan mesaj okumuyor — **diskten görüntü dosyası** okuyor.
Gazebo'nun kamerası görüntüyü doğrudan dosyaya yazabilir. Araya ROS koymak
sadece köprü, ajan ve sürüm uyumu derdi getirir.

---

# 2. SİMÜLASYONDAN GERÇEKTE NE İSTİYORUZ

Bloke olan işlere bakalım:

| Bloke iş | Gerçek ihtiyacı |
|---|---|
| **Slayt H3** — kesintide konum hatası | Havadan görüntü + **kesin gerçek konum** |
| **B6** — odometri İHA'da ölçülmedi | Aynı şey |
| **B5/H3** — kesinti süresi ↔ hata | Aynı şey, farklı kesinti süreleriyle |
| **AB-16** — IMU kolu | Yukarıdakiler + IMU verisi |

> Hepsinin ortak ihtiyacı tek cümle:
> **aşağı bakan kameradan kare dizisi + her karenin kesin konumu.**
>
> Uçuş dinamiği, otopilot, kapalı döngü görev — **hiçbiri gerekmiyor.**

---

# 3. ÜÇ KADEME — İHTİYACA GÖRE

| Kademe | Ne kurulur | Ne açar | Süre | Risk |
|---|---|---|---|---|
| **S1 · Kamera + yörünge** | yalnız `gz-jetty` | **H3, B6, B5** | ~1 gün | düşük |
| **S2 · + PX4 SITL** | PX4 derlemesi, `x500_mono_cam_down` | **AB-16 (IMU)**, gerçekçi hareket | +1–2 gün | orta |
| ~~S3 · + ROS 2~~ | ros_gz_bridge, XRCE-DDS | **hiçbir şey** | +1 hafta | yüksek |

**S1 zorunlu. S2 isteğe bağlı. S3 atılıyor.**

S1'de ne yapacağız: zemin dokulu bir dünya, aşağı bakan kamerası olan bir gövde,
betikle verilmiş bir yörünge. Her karede hem görüntüyü hem **kesin konumu** diske yazarız.
KITTI'de yaptığımız ölçümün aynısını, bu sefer **havadan** koştururuz.

---

# 4. BASAMAK BASAMAK — HER BİRİ KANITLI

Her basamak bir öncekini kanıtlamadan sonrakine geçmiyoruz.

| # | Basamak | Kanıt | Süre |
|---|---|---|---|
| **K1** | `gz-jetty` kuruldu, boş dünya başlıyor | `gz sim -s` hatasız açılıyor | 20 dk |
| **K2** | 🔴 **Kamera görüntü üretiyor** | Diske düşmüş tek bir PNG | 30 dk |
| **K3** | Aşağı bakan kamera + dokulu zemin + yörünge | 100 kare + konum kaydı | 2 saat |
| **K4** | 3 senaryo kaydedildi | düz uçuş / dönüş / yükseklik değişimi, ~500'er kare | 3 saat |
| **K5** | Kareler VO hattına girdi, hata ölçüldü | **havada H3 tablosu** | 3 saat |
| **K6** | *(isteğe bağlı)* PX4 + IMU | AB-16 tablosu | +1–2 gün |

## 🔴 K2 geçit noktasıdır

**En kritik basamak K2.** WSL'de Gazebo'nun kamerası OGRE ile çizim yapar;
WSL'de çizim bazen hiç çalışmaz, bazen yazılımsal moda düşer. `/dev/dxg` var,
yani şansımız iyi — ama garanti değil.

**Kural:** K2'ye **2 saatten fazla uğraşmayacağız.** Çözülmezse:

| Yedek | Ne verir |
|---|---|
| `LIBGL_ALWAYS_SOFTWARE=1` yazılımsal çizim | Yavaş ama çalışır; 500 kare bir gecede biter |
| Çözülmezse → simülasyonu bırak | `docs/simulasyon_karari.md` gerekçeyi yazar, H3 araç verisiyle savunulur |

> Bu geçit, "iki hafta Gazebo'ya gömülüp rapora vakit kalmaması" riskini kapatır.
> Eski planın en büyük tehlikesi buydu.

---

# 5. İŞ BÖLÜMÜ

| Kim | Ne |
|---|---|
| **Sen** | WSL'de `sudo` şifresini yazmak (kurulum senin onayını ister) |
| **Ben** | Dünya dosyası (SDF), kamera eklentisi, yörünge betiği, kayıt, ölçüm, grafikler |
| **Makine** | Kare üretimi — yazılımsal çizime düşersek gece koşar |

> `sudo` şifresiz değil, bu yüzden kurulumu senin başlatman gerekiyor. Komutu ben vereceğim.

---

# 6. BU NEYİ DEĞİŞTİRİR

| Önce | Sonra |
|---|---|
| B4 "başlanmadı", olgunluk %0 | S1 biterse simülasyon **%60**, S2 ile **%85** |
| H3 yalnız araç verisinde (KITTI) | **İHA uçuşunda da ölçülmüş** |
| "İHA'da ölçmedim" savunması | "Hem araç verisinde hem simülasyonda ölçtüm" |
| Mid-Air'e bağımlılık | Kalkar — kendi verimizi üretiyoruz |

> **Mid-Air başvurusu yine de yapılsın.** Gelirse gerçek uçuş verisi olur,
> simülasyon sonucunu doğrular. Gelmezse simülasyon zaten yerini tutar.

---

# 7. TAKVİME ETKİSİ

Tek kişilik plandaki 6 günüme **1 gün (S1)** ekleniyor, S2 yapılırsa 2–3.
Senin 5 gününe eklenen: **şifre yazmak.**

```
GUN 1   yedek · GPU · veri indirme          [onceki plan]
        aksam: egitimler                     [makine]
GUN 2   K1 + K2 + K3   <- GAZEBO BURADA      [sen sifre, ben kurulum]
GUN 3   K4 + K5  -> havada H3 tablosu
GUN 4+  onceki plandaki Z5-Z11 devam
```

Gazebo'yu **2. güne** koydum: erken denenirse, tutmazsa planı bozmadan bırakılır.
Sona bırakılırsa rapor vaktini yer.

---

# 8. İLK KOMUT

WSL'de, sen çalıştıracaksın (şifre soracak):

```
wsl -d Ubuntu -- bash -lc 'sudo apt-get update && sudo apt-get install -y lsb-release gnupg curl'
```

Sonrasını ben sürdürürüm: depo anahtarı → `gz-jetty` → K1 → K2.

---

# 9. DÜRÜST SINIR

Simülasyon **gerçek uçuş değildir.** Raporda böyle yazılacak:

> *"Havadan odometri, Gazebo Jetty ile üretilen sentetik uçuşlarda ölçüldü.
> Gerçek İHA uçuşunda ölçüm yapılmadı. Simülasyon kamera modeli idealdir;
> gerçek lenste bulunan bozulma, titreşim ve haberleşme gecikmesi yoktur."*

Bu cümle jürinin soracağı soruyu baştan cevaplar.

---

# 10. K1 ve K2 SONUÇLARI (31 Aralık 2026, akşam)

## ✅ K1 — Kurulum

`gz-jetty 1.0.0-2~resolute`, **gz-sim 10.8.0**, Ubuntu 26.04 (resolute).
Resmî OSRF deposundan tek `apt install` ile geldi; kaynaktan derleme gerekmedi.

## ✅ K2 — GEÇİT AŞILDI

Aşağı bakan kamera 640×480 görüntü üretti ve diske yazdı. Örnek kare:
`sim/ornek/k2_kamera_sinamasi.png` — zemin, kutu ve gölgesi doğru görünüyor.

### Kare üretim hızı

| Çizim yolu | Hız | Karar |
|---|---|---|
| **Yazılımsal (`kms_swrast`)** | **24,6 kare/sn** | ✅ kullanılacak |
| `GALLIUM_DRIVER=d3d12` | 4,4 kare/sn | ❌ 5,5 kat yavaş |

> Beklentinin tersi çıktı: `/dev/dxg` olmasına rağmen donanım yolu yazılımsaldan
> **yavaş.** Ölçtüm, yazılımsal çizimde kaldım. K4'ün ihtiyacı 3 senaryo × ~500 kare
> = 1.500 kare; bu hızda yaklaşık **1 dakika.** Darboğaz değil.

### Yol boyunca çıkan üç tuzak

| Tuzak | Belirti | Çözüm |
|---|---|---|
| **Abone olmadan çizim yok** | `--iterations` ile koşuda 0 PNG, log temiz | Kamera konusuna abone olunca kareler akmaya başladı. `<always_on>1</always_on>` tek başına yetmiyor. |
| **`::` içeren dosya adları** | `/mnt/c`'ye kopyalanan kareler okunamadı | Sensörün kapsamlı adı dosya adına giriyor; Windows `:` kabul etmediği için `U+F03A`'ya dönüşüyor. Kareler `/tmp`'de üretilip kopyalarken yeniden adlandırılacak. |
| **CRLF satır sonları** | `set: pipefail: invalid option name` | Betikler LF ile yazılıyor; `.gitattributes`'a `*.sh text eol=lf` eklendi. |

### Hâlâ açık

`libEGL warning: egl: failed to create dri2 screen` uyarısı sürüyor ama zararsız —
çizim yazılımsal yoldan tamamlanıyor. Performans yettiği için kovalanmadı.

## Sıradaki: K3

Dokulu zemin hazır (`scripts/make_sim_ground.py`, 4096×4096, **5.000 izlenebilir köşe**,
gerçek VisDrone karelerinden). Sırada aşağı bakan kameralı gövde ve yörünge betiği var.


## ✅ K3 — Yörüngeli uçuş çalışıyor

`sim/worlds/ucus.sdf`: 60×60 m dokulu zemin, aşağı bakan kameralı gövde,
hız komutuyla sürülüyor. **Yerçekimi kapalı** — uçuş dinamiği benzetilmiyor,
yalnız kamera hareketi ve kesin konum üretiliyor.

| Ölçüm | Değer |
|---|---|
| Kayıt | 220 kare, 20 sn, `sim/ucuslar/duz_01/` |
| Kare başına izlenebilir köşe | **728 – 1.284** (VO için gereken: >100) |
| Ardışık kareler arası fark | 35,8 (0 olsaydı görüntü donmuş olurdu) |
| Gerçek konum | (−20, 0, 15) → (20,94, 0, 15), **40,94 m / 21,9 sn** |
| Kayıt boyutu | ~114 MB / uçuş (kareler depoya girmiyor) |

Örnek kare: `sim/ornek/k3_ucus_karesi.png` — araçlar, yollar, ağaçlar görünüyor. (Dosya depoda değil: zemin dokusu VisDrone türevi olduğu için izlemeden çıkarıldı, bkz. veri kartı açık konu 4. Yerel olarak `scripts/setup_gazebo.sh` ile yeniden üretilir.)

### Bilinen sınır — K4'te yumuşatıldı (tamamen kalkmadı)

Mozaik karolarının birleşme yerlerinde **yapay düz çizgiler** vardı (2×2 ızgara).
K4'te karolar bindirmeli yerleştirilip kosinüs rampasıyla harmanlandı. Ölçüm,
karo sınırlarındaki yatay değişimin artık genel ortalamanın **0,42–0,70 katı**
olduğunu, yani o sütunların en keskin değil en yumuşak sütunlar hâline geldiğini
gösteriyor; en keskin sütun karo içinde, yani gerçek görüntü içeriği.

Ama sorun yok olmadı, **yer değiştirdi**: sert çizginin yerini iki ayrı hava
görüntüsünün karıştığı yumuşak bir bant aldı (örnek karede ortada görülüyor).
Bant 96 piksel, yani yerde ~1,76 m; her 18,75 m'de bir geliyor ve dokunun
yaklaşık %18'ini kaplıyor. Görsel odometri için önceki hâlinden iyi — takip
edeceği yapay düz kenar kalmadı — ama doğal bir görüntü de değil. Rapora bu
şekilde yazılacak.

### Kare–konum eşleştirmesi

Kareler diske sıralı adla yazılıyor, zaman damgası taşımıyor. `camera_info`
her kareyle aynı damgayı yayınladığı için kare sırasını zamana bağlayan köprü o.
`scripts/parse_sim_odom.py` ikisini eşleştirip `gercek_konum.csv` üretiyor.

## K4 — 12 bağımsız uçuş ✅

Vize raporunun eşli bootstrap protokolü en az 10 bağımsız uçuş istiyor.
**12 uçuş kaydedildi**, üç senaryoda dörder tane: düz uçuş, dönüş,
yükseklik değişimi. Betikler: `scripts/k4_tum_ucuslar.sh` (kayıt),
`scripts/k4_dogrula.py` (denetim), `scripts/k4_ortusme.py` (bağımsızlık).

### Yol boyunca çözülen üç sorun

Hiçbiri kareler gözle bakıldığında görünmüyordu; üçü de ölçümle çıktı.

**1. Uçuş süresi tekrarlanabilir değildi.** Simülasyon serbest koşuyor, makine
yüküne göre aynı 20 duvar saniyesinde 20 ile 234 saniye arası sim zamanı
geçiyordu. Yörüngenin nereye varacağı belirsizdi. Önce `gz service multi_step`
denendi; dünyayı adım adım yürütmek yerine serbest bıraktı. Çözüm: dünya
duraklatılmış başlatılıyor, abone ve hız komutu hazır olunca açılıyor, süre
odometrinin kendi zaman damgasından okunuyor. Sonuç: her uçuş **20,0–20,6 sn**.

**2. "Taşma" ölçütü fazla katıydı.** Geometrik hesap kameranın geniş kenarını
her iki dünya eksenine birden uyguluyordu ve 6 uçuşu kaldı sayıyordu. Oysa
varsayım yapmadan ölçülebilirdi: zemin dışında gökyüzü görünür, arka plan rengi
dokuda bulunmayan açık mavidir. Ölçüm, en kötü karede bile gökyüzü oranının
**%0,12** olduğunu gösterdi — zemin kenarı hiçbir karede görünmüyor. Ölçüt
piksel sayımına bağlandı, geometrik pay yalnız bilgi olarak raporlanıyor.

**3. Uçuşlar bağımsız değildi.** İlk tur 60×60 m zeminde yapıldı. Ayak izlerinin
toplamı 10.571 m², zemin ise 3.600 m²: ortalama ikili örtüşme **%46**, bir çift
**%100** (aynı koridor). Bu haliyle eşli bootstrap'in "bağımsız gözlem" şartı
karşılanmıyordu. Zemin 150×150 m'ye, doku 8192 piksele (54,6 piksel/m) çıkarıldı
ve uçuşlar 4×3 ızgaraya dağıtıldı. Satır arası 37 m, kameranın en geniş hâli
±12,7 m, yani satırlar birbirine hiç binmiyor.

| | İlk tur (60 m) | Son tur (150 m) |
|---|---|---|
| Ortalama ikili örtüşme | %46 | **%0,3** |
| En yüksek çift | %100 | **%13** |
| %10'u aşan çift | çoğu | **1 / 66** |
| Tekrar sayılan alan | 6.971 m² | **161 m²** |

Koridor haritası: `sim/ornek/k4_koridorlar.png` (beyaz = birden fazla uçuşun
geçtiği yer; yalnız iki küçük leke var).

### Kayıtların denetimi

12/12 uçuş geçti, **2.449 kare**. Her uçuşta ölçülenler:

| Ölçü | Aralık | Neden bakılıyor |
|---|---|---|
| Kare sayısı | 201 – 207 | 10 Hz × 20 sn ≈ 200 beklenir |
| Süre | 20,0 – 20,6 sn | komut edilen süreyle uyum |
| Kat edilen yol | hız × süreye %15 içinde | hız komutu gerçekten uygulanmış mı |
| Kare başına köşe | **872 – 2.000** | VO'nun aradığı asgari: 100 |
| Ardışık kare farkı | 8,2 – 17,0 | 0 olsaydı görüntü donmuş olurdu |
| Gökyüzü oranı | %0,00 – %0,12 | görüntü zeminden taşmış mı |

Örnek kare: `sim/ornek/k4_ucus_karesi.png`. (Dosya depoda değil, yukarıdakiyle aynı gerekçe.)

### Her uçuşun yanında ne var

| Dosya | İçerik |
|---|---|
| `gercek_konum.csv` | kare başına kesin konum ve yönelim (kare, t, x, y, z, q) |
| `kamera.json` | fx 554,38 · fy 554,38 · cx 320 · cy 240 · bozulma 0 |
| `ucus.json` | komut edilen hız, süre, başlangıç konumu, kare sayısı |

`kamera.json` elle hesaplanmıyor, simülasyonun kendi bildirdiği değerlerden
çıkarılıyor: görsel odometri yanlış odak uzaklığıyla beslenirse ölçek hatası
doğar ve hatanın kaynağı kamera mı yöntem mi, ayırt edilemez.

Kareler depoya girmiyor (~1,2 GB, `.gitignore`); `scripts/k4_tum_ucuslar.sh`
ile yeniden üretilebiliyor.

### Duran sınırlar

- VisDrone kareleri eğik çekim, tam dik (nadir) değil. Doku görünüm
  gerçekçiliği sağlar, **geometrik gerçekçilik iddiası taşımaz**.
- Yerçekimi kapalı, uçuş dinamiği benzetilmiyor: gövde hız komutuyla
  sürülüyor. Amaç kamera hareketi ve kesin konum üretmek.
- Kayıt, dünya açıldıktan ~1 sn sonra başlıyor; İHA kayda girmeden önce
  ~2 m yol alıyor. Başlangıç konumları bu kaymaya pay bırakacak şekilde seçildi.

## Sıradaki: K5 — kareleri VO hattına vermek

`BaselineVisualOdometry` gri kare + `CameraIntrinsics` + `camera_height_m`
bekliyor; üçü de elde. Kesinti hatası ölçülüp H3 tablosu çıkarılacak.
