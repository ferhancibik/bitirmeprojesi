# D2 — UAP/UAİ gerçek çekim talimatı

**Süre: ~2 saat. Gereken: bir yazıcı (renkli), telefon, bant.**

## Neden fotoğraf çekilebiliyor

UAP ve UAİ doğada bulunan yerler değil — yarışma sahasına **konan işaretler**.
Bu yüzden "gerçek örnek" toplamanın yolu, şartnamedeki işareti basıp yukarıdan
fotoğraflamak. Dron havadan ne görecekse, sen de aynı şeyi küçültülmüş ölçekte
görüyorsun.

Şartname (2026 Havacılıkta Yapay Zekâ Teknik Şartnamesi, bölüm 2.1.2, s. 13)
resmî örnek veri setinin **sonra** paylaşılacağını söylüyor. Yani şu an kimsede
yok; biz araya köprü kuruyoruz.

İşaretin ölçüleri (Şekil 7/8):

| | Renk | Yazı | Boyut |
|---|---|---|---|
| **UAP** (inilebilir) | açık mavi RGB(136, 208, 241) | beyaz "UAP" | 4,5 m çapında daire |
| **UAİ** (inilemez) | kırmızı RGB(231, 35, 39) | beyaz "UAİ" | 4,5 m çapında daire |

## 1. Bas

`docs/baski/uap_uai_isaretleri.pdf` — 8 sayfa, renkli bas, **"sayfaya sığdır"
kapalı** olsun (ölçek bozulmasın).

Her sayfada tek daire var, çapı farklı. Çap önemli çünkü **hangi irtifayı
taklit ettiğini o belirliyor**:

| Basılı çap | 0,5 m'den çekersen | 1,0 m | 1,5 m | 2,0 m |
|---|---|---|---|---|
| 190 mm | 12 m | 24 m | 36 m | 47 m |
| 120 mm | 19 m | 38 m | 56 m | 75 m |
| 70 mm | 32 m | 64 m | 96 m | 129 m |
| 40 mm | 56 m | 112 m | 169 m | 225 m |

Yani **190 mm'lik daireyi yerden 0,5–2 m yükseklikten çekersen, dronun 12–47
metreden gördüğünü elde etmiş olursun.** En çok işine yarayacak satır bu.

## Yazıcın yoksa

Üç yol var, iyiden kötüye:

### A) Kırtasiye / fotokopici — en iyi sonuç

8 sayfa renkli baskı ≈ 10–20 TL, 10 dakika. PDF'i telefona at, gösterip bastır.
Baskıda **"sayfaya sığdır" kapalı** desin. Diğer iki yolun eksiklerinin hiçbiri
yok; mümkünse bunu yap.

### B) Ekrandan çek — masrafsız, hemen yapılabilir

`docs/baski/ekran_uap.png` ve `ekran_uai.png` dosyalarını bilgisayar ya da
tablet ekranında **tam ekran** aç, cihazı masaya/yere yatır, telefonla
tepeden çek.

Dikkat edilecekler:

| Sorun | Çözüm |
|---|---|
| **Moiré** (ekran pikselleriyle kameranın girişimi, dalgalı desen) | biraz uzaklaş, tam dik değil hafif açıyla çek |
| **Parlama / yansıma** | oda ışığını kapat, pencereye sırtını dönme |
| **Fazla parlak** | ekran parlaklığını %40–60'a indir |

Ölçek aynı mantık: **cetvelle ekrandaki dairenin çapını ölç**, yukarıdaki
tabloyu o çapla kullan. 19 cm'lik bir daire 1 metreden ≈ 24 m irtifa demek.

**Ekranla yapamayacağın tek şey:** gerçek gölge ve örtülme. Ekran kendi ışığını
üretir, üstüne gölge düşmez. Ekranın üstüne obje koymayı deneme (çizilir).

### C) Renkli karton + beyaz kâğıt — gerçek malzeme

Kırtasiyeden mavi ve kırmızı fon kartonu al, daire kes, harfleri beyaz kâğıttan
kesip yapıştır. Renk şartnameyle tam tutmaz — **ama bu zararlı değil.** Gerçek
sahadaki işaret de güneşte solar, baskıdan baskıya değişir. Renk çeşitliliği
modeli daha dayanıklı yapar.

### Hangisini seçersen seç: kaynakları ayrı tut

Farklı yolla ürettiğin kareleri **ayrı klasöre** koy:

- `data/raw/uap_uai_cekim/` — kâğıt baskı
- `data/raw/uap_uai_cekim_ekran/` — ekrandan
- `data/raw/uap_uai_cekim_karton/` — el yapımı

Sebep: projenin kuralı "gerçek ve yapay örnekler ayrı tutulacak" (gereksinim
raporu bölüm 5). Ekrandan çekilmiş kare, kâğıttan çekilmişle aynı şey değil;
karıştırırsak hangi sonucun nereden geldiğini bir daha ayıramayız. Betiği her
klasör için ayrı çalıştır.

## 2. Çek

Kâğıdı yere koy (bantla, rüzgâr uçurmasın), telefonu **yukarıdan aşağı
doğrultup** çek. 50+ kare hedefle. Çeşitlilik şart — hepsi aynı olursa model
ezberler:

| Ne değişsin | Nasıl |
|---|---|
| **Yükseklik** | 0,5 m / 1 m / 1,5 m / 2 m |
| **Açı** | tam tepeden + 15° / 30° eğik |
| **Zemin** | asfalt, çim, karo, beton, toprak |
| **Işık** | güneş, gölge, bulutlu, iç mekân |
| **Gölge** | kendi gölgen kâğıdın üstüne düşsün (birkaç karede) |
| **Örtülme** | üstüne bir şey koy: ayakkabı, çanta, taş |
| **Dönme** | kâğıdı çevir, yazı farklı yönlere baksın |

**Örtülme karelerini atlama.** `landing_status` kararı tam da budur: işaretin
üstünde bir engel varsa alan "inilemez" olur. Engelli/engelsiz ikisi de lazım.

İkisini aynı karede de çek (bir UAP bir UAİ yan yana) — birkaç tane.

## 3. Aktar ve etiketle

Fotoğrafları şuraya at: `data/raw/uap_uai_cekim/`

Sonra:

```
py scripts/etiketle_isaret_fotograflari.py --kaynak data/raw/uap_uai_cekim
```

Betik işaretleri renginden ve ortasındaki beyaz yazıdan bulup kutuları kendisi
çiziyor. **Elle etiketlemene gerek yok.** Çıktıda:

- `uap_uai_etiketli/images/` + `labels/` — YOLO biçiminde
- `KONTROL_SAYFASI.jpg` — bütün kutular tek sayfada

## 4. Kontrol et (bu adımı atlama)

`KONTROL_SAYFASI.jpg`'yi aç ve göz gezdir. Yanlış kutu varsa ya da betiğin
"bulunamayan" diye listelediği kare varsa söyle.

Otomatik etiketin yanlış olması elle etiketlemekten **daha tehlikelidir**,
çünkü fark edilmez ve model yanlış şeyi öğrenir. Bir dakikalık bakış yeterli.

## Sonrası bende

Gerisi D3: bu veriyle ince ayar, sentetik ve gerçek örnekler **ayrı tutularak**
(gereksinim raporu bölüm 5'in şartı) ölçüm. Sen çekimi bitirdiğinde haber ver.

## Neden bu iş kritik

Şu an UAP/UAİ için **sıfır gerçek örnek** var; model bu iki sınıfı yalnız
sentetik veriden öğrendi. Sentetik veri, gerçek bir kâğıdın üzerindeki
parlamayı, baskı renk sapmasını, gerçek gölgeyi ve kâğıdın kıvrımını
içermiyor. Jüri "gerçek veriyle denediniz mi?" diye sorarsa bugünkü cevap
"hayır". 2 saatlik iş bunu kapatıyor.
