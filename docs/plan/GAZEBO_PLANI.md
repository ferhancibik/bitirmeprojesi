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

Örnek kare: `sim/ornek/k3_ucus_karesi.png` — araçlar, yollar, ağaçlar görünüyor.

### Bilinen sınır

Mozaik karolarının birleşme yerlerinde **yapay düz çizgiler** var (2×2 ızgara).
Görsel odometri için zararsız (köşe köşedir) ama doğal bir görüntü değil.
Rapora yazılacak; gerekirse daha ince ızgara ya da karışımlı geçiş yapılır.

### Kare–konum eşleştirmesi

Kareler diske sıralı adla yazılıyor, zaman damgası taşımıyor. `camera_info`
her kareyle aynı damgayı yayınladığı için kare sırasını zamana bağlayan köprü o.
`scripts/parse_sim_odom.py` ikisini eşleştirip `gercek_konum.csv` üretiyor.

## Sıradaki: K4 — 10+ bağımsız uçuş

Vize raporunun istediği eşli bootstrap için gereken kayıtlar.
3 senaryo: düz uçuş, dönüş, yükseklik değişimi.
