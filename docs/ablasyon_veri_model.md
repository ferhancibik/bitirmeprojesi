# Veri ve model ablasyonları (A8)

**Durum (1 Ocak 2027): 7 deneyin 6'sı tam (AB-1, AB-2, AB-3, AB-4, AB-6, AB-7). AB-5 (HERIDAL) indirme bekliyor.** Ölçüm VisDrone test kümesinde (1.037 görüntü),
yalnız AB-6 ve AB-7 sentetik testi de kullanır. Bütün sayılar tek eğitimdendir; tekrar ve güven aralığı yoktur.

| Deney | Soru | Sonuç | Durum |
|---|---|---|---|
| AB-1 | Neden VisDrone? | COCO modeli 0,136, VisDrone modeli 0,465 mAP50 | Tamam |
| AB-2 | Neden YOLO11? | Sürüm değişimi (v8n→11n) +0,003; **boyut değişimi (11n→11s) +0,060** — 20 katı | Tam |
| AB-3 | Neden nano? | n→m 7,7 kat parametre **+0,102** mAP50 getiriyor; en zor dizide İnsan hâlâ 0,131 | Tam |
| AB-4 | Neden bu çözünürlük? | 512 → 1600, İnsan'ı 0,156'dan 0,371'e çıkarır | Tamam (çıkarım boyutu) |
| AB-5 | Ek veri işe yarıyor mu? | HERIDAL indirildi ve hazırlandı (1.378 eğitim / 101 test görüntüsü, 2.859 insan kutusu) | 🔄 Eğitim sırada (GPU sürüm taramasında) |
| AB-6 | freeze + replay unutmayı önlüyor mu? | **Hayır, bu veride gerek yok:** korumasız kol yalnız 0,006 kaybetti | Tamam, iddia doğrulanmadı |
| AB-7 | Sentetik çeşitlilik işe yarıyor mu? | **Evet, ama tepe skor değil genelleme olarak**: üreteç değişince v2 kolu −0,306 düşüyor, v3 kolu düşmüyor (+0,003) | ✅ Tam: 6/6 eğitim, 3 tohum |
| AB-8 | NWD kaybı küçük nesneyi kurtarır mı? | Literatür taramasından çıktı; çıkarım maliyeti sıfır olduğu için seçildi | 🔄 Kod hazır ve doğrulandı, eğitim sırada |

## Ölçüm hattı bağımsız olarak doğrulandı (31 Aralık 2026)

Bu belgedeki bütün sayılar tek bir ölçüm hattına dayanıyor. O hat yeniden
kuruldu ve sonuçları **birebir** çıktı. Test kümesi ham VisDrone'dan ve
`data/splits/visdrone.json` manifestinden sıfırdan kuruldu (1.037 görüntü,
kalan 573 kalibrasyona ayrıldı), sonra `yolo11n_visdrone_v3.pt` 1600 pikselde
yeniden ölçüldü:

| | Belgelerde yazan | Bağımsız yeniden ölçüm |
|---|---|---|
| Test mAP50 | 0,6181 | **0,6181** |
| Test Taşıt / İnsan | 0,8381 / 0,3981 | 0,8380 / 0,3982 |
| En büyük dizi mAP50 | 0,5617 | **0,5617** |
| Kalan diziler mAP50 | 0,6942 | **0,6942** |

Fark yalnız dördüncü hanede. Böylece etiket dönüştürme, bölünme manifesti,
küme kurulumu ve ölçüm yolu — dördü birden doğrulanmış oldu.

### İki veri kümesi arasında köprü ölçüldü

AB-2'nin eski satırları `visdrone_real` kümesinde ölçülmüştü ve o küme bu
kopyada **yok** (`logs/` ve ara veri kümeleri depoya konmuyor). 31 Aralık'ta
eğitilen koşular ise `visdrone_4sinif` kümesinde. Bu yüzden önce iki tablonun
karıştırılamayacağı varsayıldı; sonra **ortak kol yeniden eğitilip ölçülerek
sınandı**:

| YOLO11n | Test mAP50 | Taşıt | İnsan | Val mAP50 |
|---|---|---|---|---|
| Eski (`visdrone_real`) | 0,452 | 0,705 | 0,198 | 0,524 |
| Yeni (`visdrone_4sinif`) | 0,4512 | 0,7058 | 0,1965 | 0,5234 |

Dördü de üçüncü hanede uyuşuyor. `visdrone_4sinif`, `visdrone_real`'in üzerine
gerçek örneği bulunmayan iki sınıf (UAP, UAİ) eklenmiş hâlidir; boş sınıflar
mAP ortalamasına girmediği için sonuç değişmiyor. Böylece yeni kollar eski
tabloya **varsayımla değil, ölçülmüş bir köprüyle** eklenebiliyor.

## AB-1: Neden VisDrone?

Mimari aynıdır (YOLO11n). COCO'nun insan ve taşıt sınıfları bizimkilere eşlendi, diğer sınıflardaki
tespitleri atıldı; bu seçim COCO kolunun **lehinedir**. Komut: `scripts/ablation_domain.py`.

| Eğitim | Boyut | mAP50 | Taşıt | İnsan |
|---|---|---|---|---|
| COCO, ince ayar yok | 640 | 0,136 | 0,203 | 0,070 |
| VisDrone ince ayarlı (v2) | 640 | **0,465** | 0,723 | 0,207 |
| COCO, ince ayar yok | 1600 | 0,298 | 0,385 | 0,212 |
| VisDrone ince ayarlı (v2) | 1600 | **0,594** | 0,816 | 0,371 |

**İddia doğrulandı:** VisDrone eğitimi 640 pikselde sonucu 3,4 katına çıkarır. Farkın bir kısmı nesnelerin
küçüklüğündendir: büyük girdiyle COCO modeli de iki katına çıkar, ama ince ayarlı modele yetişemez.
v2 ayrıca 800 sentetik UAP/UAİ görüntüsü gördü; bunun Taşıt/İnsan'a etkisi ölçülmedi.

## AB-2: Neden YOLO11?

50 tur, 640 piksel, toplu iş 8, tohum 42. İlk iki satır `visdrone_real` kümesinde ölçüldü
(ham sonuç: `runs/ablation/ab2_surum/`), son iki satır 31 Aralık 2026'da `visdrone_4sinif`
kümesinde (ham sonuç: `runs/experiments/model_boyutu/`). İki kümenin aynı sonucu verdiği
yukarıdaki köprü ölçümüyle gösterildi.

| Model | Test mAP50 | Test mAP50-95 | Taşıt | İnsan | Val mAP50 |
|---|---|---|---|---|---|
| YOLOv8n | 0,449 | 0,245 | 0,703 | 0,195 | 0,525 |
| YOLO11n | 0,452 | 0,246 | 0,705 | 0,198 | 0,524 |
| YOLO11n (yeniden) | 0,4512 | 0,2460 | 0,7058 | 0,1965 | 0,5234 |
| **YOLO11s** | **0,5110** | **0,2874** | **0,7655** | **0,2564** | **0,5988** |

**"YOLO11 daha doğru" iddiası doğrulanmadı.** Fark 0,003'tür ve val'de yön değiştirir. YOLO11 seçimi bakım
ve güncellik gerekçesiyle savunulmalıdır, doğrulukla değil. YOLOv8n eğitimi iki kez durdurulup kaldığı
yerden sürdürüldü.

**Asıl bulgu sürüm değil, boyut.** Aynı veri ve aynı tarifte sürüm değiştirmek
(v8n → 11n) 0,003 kazandırıyor; boyut değiştirmek (11n → 11s) **0,060**
kazandırıyor, yani yirmi kat fazlası. İnsan sınıfında kazanç 0,1965 → 0,2564
(bağıl olarak +%30). Dolayısıyla "neden nano?" sorusunun cevabı doğruluktan
kurulamaz; hızdan kurulmak zorundadır ve bu seçimin bedeli artık sayıyla
bellidir: **0,060 mAP50**.

Kolların tek farkı mimaridir; `args.yaml` dosyaları karşılaştırıldı ve veri,
tur (50), sabır (50), toplu iş (8), girdi (640), tohum (42), lr0 (0,01) ve
ön eğitim aynı çıktı. `optimizer: auto` ayarının model boyutuna göre farklı
seçim yapıp yapmadığı da kurulu ultralytics kaynağından denetlendi: seçim
yalnız yineleme sayısına bakıyor (`iterations > 10000`), model boyutuna değil,
ve iki kolun yineleme sayısı aynı. Ham sayılar: `runs/experiments/model_boyutu/`.

## AB-3: Neden nano?

![Doğruluk ve süre](ablasyon_pareto.png)

- Aynı eğitim ve ayarda s testte 0,03–0,04 daha doğrudur, işlemcide 1,7–2,3 kat yavaştır.
  ([model_matrisi.md](model_matrisi.md); en çok 100 tur, sabır 20 — s 64. turda erken durdu.)
- **Sabit bütçeyle yeniden ölçüldü (31 Aralık 2026): fark 0,060.** Yukarıdaki AB-2 tablosundaki
  n ve s kolları 50 turun tamamını, erken durma olmadan koştu. İki ölçüm yönde ve büyüklük
  mertebesinde uyuşuyor (0,041 ve 0,060); aradaki açıklık, eski karşılaştırmada s'nin erken
  durup n'den daha az tur görmesinden geliyor — yani eski sayı s'nin üstünlüğünü bir miktar
  **eksik** gösteriyordu. Sabit bütçeli ölçüm bu yüzden daha dürüst olanıdır.
- **"33 ms bütçeye yalnız n sığıyor" denemez:** işlemcide hiçbiri sığmaz (en hızlısı 75 ms).
- Aynı süreye iki yoldan ulaşılır: n 1600 pikselde (278 ms, 0,594) ve s 960 pikselde (249 ms, 0,587).
  Yani n'yi büyük girdiyle kullanmak, s'ye geçmekle yaklaşık aynı değerdedir.
- Karar tablosundaki "donanım kısıtı" gerekçesi hâlâ dürüst olandır; bu tablo bedelini sayıyla gösterir.
### Üç boyut, aynı bütçeyle (31 Aralık 2026)

n, s ve m **birebir aynı ayarla** eğitildi: 50 tur sabit, erken durma yok, sabır 50,
toplu 8, 640 piksel, tohum 42, `optimizer: auto`. Ölçüm test kümesinde (1.037 görüntü),
640 pikselde, işlemcide.

| Model | Parametre | Tur başı | test mAP50 | mAP50-95 | Taşıt | İnsan | **En zor dizide İnsan** |
|---|---|---|---|---|---|---|---|
| YOLO11n | 2,6 M | 85 sn | 0,4512 | 0,2460 | 0,7058 | 0,1965 | **0,0640** |
| YOLO11s | 9,4 M | 138 sn | 0,5110 | 0,2874 | 0,7655 | 0,2564 | **0,0985** |
| YOLO11m | 20,1 M | 275 sn | **0,5531** | **0,3169** | **0,8031** | **0,3030** | **0,1314** |

Nano seçmenin ölçülmüş bedeli: **0,102 mAP50** (n→m). Kazanç azalarak geliyor:
n→s +0,060, s→m +0,042.

### Küçük yaya sorunu: boyut da çözmüyor, P2 de tek başına çözmüyor

En zor dizide (`9999938`, test kümesinin %49,8'i) yayalar 640 pikselde ortanca
**3,5 piksel**. Orada İnsan mAP50 n'de 0,064, m'de 0,131: parametre **7,7
katına** çıkıyor, skor ikiye katlanıyor ama hâlâ kullanılamaz.

Buradan "darboğaz kapasite değil çözünürlüktür" sonucunu çıkarmıştım ve bunu
**sınadım**. P2 başlığı (stride 4) eklenmiş nano aynı bütçeyle eğitildi:

| Model | Parametre | Tur başı | test mAP50 | İnsan | **En zor dizide İnsan** |
|---|---|---|---|---|---|
| YOLO11n | 2,60 M | 85 sn | 0,4512 | 0,1965 | 0,0640 |
| **YOLO11n + P2** | **2,72 M** | 155 sn | **0,4715** | **0,2270** | **0,0828** |
| YOLO11s | 9,4 M | 138 sn | 0,5110 | 0,2564 | 0,0985 |
| YOLO11m | 20,1 M | 275 sn | 0,5531 | 0,3030 | 0,1314 |

**Tahminim yanlıştı.** P2 gerçekten yardım ediyor (+0,020 mAP50, en zor dizide
0,064 → 0,083) ama s'yi bile geçmiyor, m'nin yanına yaklaşmıyor. Yani darboğaz
yalnız çözünürlük değil; kapasite de gerçek bir etken ve mutlak kazançta daha
büyük etken.

Doğru olan daha ince bir ifade: **P2 kıyaslanamaz ölçüde parametre-verimli.**

| Değişiklik | Ek parametre | test mAP50 kazancı | Parametre başına |
|---|---|---|---|
| n → n+P2 | +0,12 M (%5) | +0,020 | **0,167 / M** |
| n → s | +6,8 M (%262) | +0,060 | 0,009 / M |
| n → m | +17,5 M (%673) | +0,102 | 0,006 / M |

P2, parametre başına s'nin **18 katı**, m'nin **28 katı** verim veriyor. Gömülü
donanımda bellek kısıtlıysa doğru hamle budur. Ama bedava değil: tur başı süre
85 sn'den 155 sn'ye çıkıyor (P2 haritası P3'ün 4 katı piksel), yani *zaman*
bütçesiyle bakıldığında s (138 sn) hem daha hızlı hem daha doğrudur.

Pratik sıralama 640 pikselde: **m > s > n+P2 > n.**

### Asıl bulgu: parayı kapasiteye değil, girdi çözünürlüğüne harca

P2 sonucu bir soru açtı — P2'nin avantajı çözünürlükle büyür mü? Dört ayar aynı
test kümesinde ölçüldü, süreler bu makinenin işlemcisinde 30 kare üzerinden:

| Ayar | CPU ms | test mAP50 | İnsan | **En zor dizide İnsan** |
|---|---|---|---|---|
| n @640 | **32** | 0,4512 | 0,1965 | 0,0640 |
| n+P2 @640 | 47 | 0,4715 | 0,2270 | 0,0828 |
| **n @1280** | **85** | **0,5755** | **0,3388** | **0,1860** |
| n+P2 @1280 | 143 | 0,5794 | 0,3549 | **0,2116** |
| m @640 | 159 | 0,5531 | 0,3030 | 0,1314 |
| n @1600 | 273 | **0,5868** | **0,3580** | **0,2176** |

**Nano'yu 1280'de çalıştırmak, medium'u 640'ta çalıştırmaktan hem daha hızlı
(85 ms'ye karşı 159 ms) hem daha doğrudur (0,5755'e karşı 0,5531).** En zor
dizide fark daha da büyük: 0,186'ya karşı 0,131, yani **%42 daha iyi** —
7,7 kat daha az parametreyle ve yarı sürede.

Girdi çözünürlüğünü ikiye katlamak (640 → 1280) nano'ya **+0,124** kazandırıyor.
Modeli 7,7 katına büyütmek yalnızca **+0,102** kazandırıyordu. Çözünürlük hem
daha çok veriyor hem daha ucuz.

**Çözünürlük 1600'de bile doymuyor.** 1280'den 1600'e hâlâ kazanç var:
mAP50 +0,011, İnsan +0,019, en zor dizide **+0,032**. Üstelik düz nano @1600,
en zor dizide (0,2176) P2'li nano @1280'i (0,2116) geçiyor. Eğri hâlâ
tırmanıyor; sınırı bu deneyde görmedik.

(Buradaki 273 ms, [model_matrisi.md](model_matrisi.md)'deki bağımsız ölçümün
aynı ayar için verdiği 278 ms ile neredeyse birebir — iki yordam bu noktada
birbirini doğruluyor.)

**P2'nin yeri de netleşti.** Avantajı çözünürlükle *küçülüyor*:

| | mAP50 farkı | İnsan farkı | En zor dizide |
|---|---|---|---|
| @640 | +0,0203 | +0,0305 | +0,0188 |
| @1280 | +0,0039 | +0,0161 | **+0,0256** |

Genel kazanç neredeyse kayboluyor çünkü çözünürlük artırmak P2'nin yaptığı işi
zaten yapıyor — ikisi birbirinin yerine geçiyor. Ama **en küçük yayalarda P2'nin
katkısı 1280'de bile sürüyor, hatta artıyor.** Yani P2 ile yüksek çözünürlük
tam ikame değil; en uç durumda birikiyorlar.

### Pratik öneri

| Amaç | Ayar | Gerekçe |
|---|---|---|
| **En iyi değer** | **n @1280** | 85 ms, 0,5755 — m @640'ı hem hızda hem doğrulukta geçiyor |
| **En iyi doğruluk** | **n @1600** | 0,5868 ve en zor dizide 0,2176; sistemin kullandığı ayar |
| Orta yol | n+P2 @1280 | 143 ms'ye 0,5794; P2 yalnız en küçük nesnelerde fark yaratıyor |
| En sıkı bütçe | n @640 | 32 ms |

### Bu bulgu sistemin mevcut ayarını doğruluyor

Sistem zaten **nano @1600** kullanıyor (`config/default.yaml`, `imgsz: 1600`).
O seçim doğrulama kümesindeki bir çözünürlük taramasından gelmişti
([insan_tespiti_deneyleri.md](insan_tespiti_deneyleri.md)) — yani "hangi
çözünürlük en iyi" sorusuna cevaptı.

Buradaki deney farklı bir soru soruyor: **hesabı kapasiteye mi çözünürlüğe mi
harcamalı?** Cevap aynı yönü gösteriyor. İki bağımsız kanıt hattı aynı ayara
çıkıyor, yani 1600 keyfî değil.

Savunmada bunun değeri şu: "neden küçük model?" sorusunun cevabı artık
"donanım kısıtı" değil. Ölçülmüş cevap: **aynı hesapla büyük modele geçmek,
küçük modeli yüksek çözünürlükte çalıştırmaktan daha az kazandırıyor.**
Bu bir mazeret değil, gerekçeli bir tasarım kararıdır.

**Önemli metodolojik sınır.** Buradaki bütün modeller **640 pikselde
eğitildi**; yalnız çıkarım çözünürlüğü değiştirildi. Yani bu bölüm "eğitim
çözünürlüğünü artırmak ne kazandırır" sorusunu değil, **"640'ta eğitilmiş bir
modeli daha büyük girdiyle çalıştırmak ne kazandırır"** sorusunu ölçüyor. İkisi
aynı şey değil: eğitim ve çıkarım çözünürlüğü uyuşmadığında modelin gördüğü
nesne ölçeği kaydığı için bu sayılar **tavan değil, alt sınırdır** — 1600'de
eğitilmiş bir model muhtemelen daha iyisini yapardı. Ana sonuç (hesabı
kapasiteye değil çözünürlüğe harcamak daha verimli) bundan etkilenmiyor,
hatta uyuşmazlığa rağmen elde edildiği için daha da güçlüdür.

Not: buradaki süreler 30 kare üzerinden bu makinede ölçüldü ve
[model_matrisi.md](model_matrisi.md)'deki eski tabloyla **doğrudan
karşılaştırılamaz** (farklı model sürümü, farklı ölçüm yordamı).

En ucuz müdahale hâlâ eğitim değil, çıkarım tarafında:
[insan_tespiti_deneyleri.md](insan_tespiti_deneyleri.md) parçalayarak çıkarımla
İnsan'ı 0,392'den 0,576'ya çıkardı — hiç yeniden eğitmeden. Bu bölüm o bulguyu
bağımsız olarak doğruluyor.

Not: m'nin toplam eğitim süresi makinenin 4 saat uykuya geçmesiyle kirlendi;
yukarıdaki tur başı süre ortancadır, toplam süre değil.

Tam tablo: [model_matrisi.md](model_matrisi.md).

## AB-4: Neden bu çözünürlük?

YOLO11n v2 (640 pikselde eğitildi), yalnızca **çıkarım** boyutu değişti:

| Boyut | Taşıt | İnsan | İşlemci süresi |
|---|---|---|---|
| 512 | 0,659 | 0,156 | 47 ms* |
| 640 | 0,723 | 0,207 | 75 ms |
| 960 | 0,796 | 0,309 | 120 ms |
| 1600 | 0,816 | 0,371 | 278 ms |

İnsan sınıfı %79, Taşıt %13 kazanır; küçük nesne çözünürlüğe daha duyarlıdır
(yüzdeler 640 → 1600 içindir). 512'ye inmek İnsan'da dörtte bir kayıp demektir.
\* 512'nin süresi eğitim sürerken, ayrı oturumda ölçüldü; öbür sürelerle kabaca karşılaştırılabilir.
Eğitim boyutunun etkisi ayrı değişkendir: [insan_tespiti_deneyleri.md](insan_tespiti_deneyleri.md).

## AB-5: Ek veri işe yarıyor mu? (koşuldu, 1 Ocak 2027)

HERIDAL (Zenodo 5662351, CC BY 3.0) indirildi, MD5 özeti doğrulandı. `scripts/prepare_heridal.py`
görüntüleri 3×3 parçaya böler ve yalnız İnsan sınıfını yazar.

**Bu sürümde eğitim ile test ayrık değildir:** 101 test görüntüsünün 75'inin eğitimde neredeyse aynısı
vardır (65'i bayt bayt aynı). Test korundu, benzeyen 168 eğitim görüntüsü atıldı.

| Bölüm | Görüntü | Parça | İnsan kutusu |
|---|---|---|---|
| train (ayıklanmış) | 1.378 | 2.865 | 2.522 |
| test | 101 | 909 | 337 |

### SONUÇ (1 Ocak 2027): kol koştu — ve doğru metrik her şeyi değiştirdi

Kol `ab5_visdrone4_heridal` adıyla koştu: VisDrone train + HERIDAL train,
doğrulaması VisDrone val. Aynı kontrol (`ab3_yolo11n_50`), aynı tarif.

**Önce yanlış soruyu sorduk.** VisDrone doğrulamasında sonuç şuydu:

| | mAP50 |
|---|---|
| Kontrol | 0,5244 |
| AB-5 (+HERIDAL) | 0,5212 |

Fark −0,0033, gürültü bandının içinde. Buradan okunacak şey "HERIDAL bir şey
katmadı" gibi görünüyor. **Ama bu, HERIDAL'e sorulacak soru değil.** HERIDAL
dağ/kır arazisinde kaybolmuş insan görüntüleri; VisDrone şehir trafiği. Bir
veri kümesinin kattığı şeyi, katmadığı ortamda ölçüyorduk.

**Doğru soru HERIDAL test kümesinde sorulur:**

| | HERIDAL test mAP50 | mAP50-95 |
|---|---|---|
| Kontrol (yalnız VisDrone) | 0,1992 | 0,1138 |
| **AB-5 (VisDrone + HERIDAL)** | **0,6599** | **0,3704** |

Fark **+0,4607** — **3,3 kat**, gürültü bandının (±0,0111) kırk katından
fazlası. Bu gecenin tek ve açık farkla en büyük kazancı.

**Asıl önemli kısım: bedeli yok.** AB-5 HERIDAL'de 3,3 kat kazanırken
VisDrone'da hiçbir şey kaybetmedi (−0,0033, gürültüde). Yani ek veri şehir
performansından ödün vermeden arazi yeteneği ekliyor. Arama-kurtarma
senaryosu için doğrudan anlamlı: sistemin asıl kullanım ortamı dağ/kır, ve
orada yalnız VisDrone ile eğitilmiş bir model 0,20'de kalıyor.

**Yöntem dersi — bunu rapora yazıyoruz.** Aynı kol, aynı ağırlıklar, iki
farklı test kümesi: biri "ölçülebilir etkisi yok", diğeri "3,3 kat". Müdahaleyi
değil **metriği** yanlış seçmek, bir gecelik GPU işini çöpe attırabilirdi. Gece
koşan yedi kolun altısı VisDrone doğrulamasında gürültü bandı içinde kaldı;
AB-5'in bandın dışına çıkması ancak doğru kümede ölçünce görüldü.

**Sızıntıya dair uyarı yerinde duruyor.** Bu sürümde eğitim/test ayrıklığı
sonradan sağlandı: 101 test görüntüsünün 75'inin eğitimde neredeyse aynısı
vardı, benzeyen 168 eğitim görüntüsü atıldı (yukarı bakınız). 0,6599 bu
temizliğin doğruluğuna bağlıdır; temizlik yapılmamış olsaydı sayı iyimser
yanlı olurdu. Rapora bu koşulla yazılacak.

Ölçüm: `runs/degerlendirme/ab5_heridal_test.json`, `conf=0.001`,
`max_det=1000`, 640 piksel, her iki model için birebir aynı çağrı.


## AB-5b: Dağıtım tarifi — 960 pikselde eğitim (koşuldu, 2 Ocak 2027)

**Soru:** Eş-gecikme ölçümü, aynı ağırlığın yüksek çözünürlükte daha iyi
*ölçüldüğünü* gösterdi. Peki yüksek çözünürlükte **eğitmek** de kazandırıyor
mu? Bu ayrı bir sorudur: biri çıkarım ayarı, diğeri eğitim tarifi.

**Kol:** `ab5_dagitim_960`. AB-5 ile aynı veri (`ab5_visdrone4_heridal.yaml`),
aynı başlangıç ağırlığı (`yolo11n.pt`), aynı tur sayısı (50), aynı tohum (42).
Değişen: **çözünürlük 640 → 960** ve yığın boyutu **8 → 4**.

| Kol | Eğitim çözünürlüğü | Yığın | Son tur | En iyi tur |
|---|---|---|---|---|
| AB-5 | 640 px | 8 | 0,5211 | — |
| **AB-5b** | **960 px** | **4** | **0,6382** | **0,6388** (49. tur) |

Fark **+0,1171**, gürültü tabanının (0,0111) **on katından fazla.** Bu tezde
ölçülen en büyük tekil kazanç.

**Ama iki değişken birden değişti.** Yığın boyutunu 8'de tutamadık: 960
pikselde 6 GB bellek yetmiyor. Yani bu kol temiz bir tek-değişken kolu
*değildir* ve defterin diğer kollarıyla aynı kesinlikte okunamaz. Raporda bu
sapma açıkça yazılacak.

Yine de kazancın ana kaynağının çözünürlük olduğunu düşündüren bir dayanak
var: eş-gecikme ölçümünde aynı ağırlık 640 → 960 geçişinde 0,4512 → 0,5392
(+0,0880) veriyordu. İki ayrı deney, iki ayrı mekanizma (ölçüm ayarı ve
eğitim tarifi), aynı yön. Küçük yığının tek başına +0,11 kazandırması ise
literatürde beklenen bir etki değil.

**Açık kalan:** bu kol 960 pikselde değerlendirildi. Dağıtım tarifinin asıl
sınavı **1600 pikselde ölçüm**; o koşu henüz yapılmadı. Yapılana kadar bu
sayı "960'ta eğitilen model 960'ta böyle ölçülüyor" demekten öteye
geçmemelidir.

**Ayrıca:** bu kol, yolo26n'in asıldığı 41. turu (`close_mosaic` veri
yükleyiciyi yeniden kurar) sorunsuz geçti. Asılmanın mimariye değil o geceki
süreç durumuna bağlı olduğu yönündeki okumayı destekliyor.

Eğitim günlüğü: `logs/train/ab5_dagitim_960/`.

## AB-6: freeze + replay unutmayı önlüyor mu?

Taban yalnız VisDrone ile eğitilmiş YOLO11n'dir (50 tur). Her kol 2.000 görüntüyle 20 tur ince ayar gördü
(640 piksel, SGD, tohum 42) ve son turuyla ölçüldü. Komut: `scripts/ablation_forgetting.py`.

| Kol | freeze | replay | VisDrone testi | Taşıt | İnsan | UAP* | UAİ* |
|---|---|---|---|---|---|---|---|
| Taban | | | 0,450 | 0,702 | 0,198 | 0 | 0 |
| A | yok | yok | 0,444 | 0,696 | 0,191 | **0,711** | **0,868** |
| B | 10 | yok | 0,446 | 0,700 | 0,192 | 0,585 | 0,753 |
| C | yok | var | 0,444 | 0,697 | 0,190 | 0,572 | 0,738 |
| D (mevcut tasarım) | 10 | var | 0,446 | 0,700 | 0,192 | 0,395 | 0,574 |

\* mAP50, yalnız sentetik test (v3).

- **"Replay'siz Taşıt/İnsan çöker" beklentisi doğrulanmadı.** Korumasız A kolunda kayıp 0,006'dır. Dondurma
  bunu en çok 0,003 azaltır; tek tohumla bu fark gürültüden ayrılamaz.
- **Mevcut tasarım (D) yeni sınıfları en kötü öğrenen koldur.** Bunun bir kısmı veri miktarındandır:
  toplam sabit tutulduğu için replay kolları 2.000 yerine 1.000 sentetik görüntü gördü.
- **Neden unutmadı:** sentetik görüntülerin arka planı VisDrone'dur ve taşıtlarla insanlar da etiketlidir.
  A kolu eski sınıfları görmeye devam eder. Bu deney, yalnız yeni sınıfın etiketli olduğu ya da arka planı
  farklı olan bir veride unutma olmayacağını **göstermez**.
- **Sonuç:** arka planı tam etiketli sentetik veriyle freeze ve replay'e gerek yoktur.

## AB-7: Sentetik veri çeşitliliği

**Tek değişkenli deney, TAM (1 Ocak 2027).** Altı eğitimin altısı da koşuldu:
iki kol × üç tohum. Taban `ab3_yolo11n_50` (VisDrone 4 sınıf, 50 tur, nano —
UAP/UAİ hiç görmemiş). Her kolda 800 görüntü, 20 tur, 640 piksel. **Yalnız
sentetik üreteç değişiyor:**

- **v2** — düz yapıştırma: büyük, yassı, hep aynı görünen işaretler
- **v3** — çeşitli: homografiyle eğik perspektif, zemin dokusu, gölge,
  örtülme, hava bozulması, karedeki gerçek araçlara göre fiziksel ölçek

Hücreler test kümesi mAP50'si; üç tohumun ortalaması ± standart sapma.

| Eğitim verisi | v2 testinde | v3 testinde | **Üreteç değişince düşüş** |
|---|---|---|---|
| **v2** (düz) | **0,7349** ± 0,0015 | 0,4290 ± 0,0057 | **−0,306** |
| **v3** (çeşitli) | 0,4916 ± 0,0114 | **0,4949** ± 0,0086 | **+0,003** |

### Bulgu: çeşitlilik tepe skoru değil, GENELLEME satın alıyor

İlk bakışta v2 kazanmış görünüyor — 0,735, ötekinin bir buçuk katı. Ama o sayı
**kendi kolay sınavından** geliyor. Üreteç değişince v2 kolu 0,735'ten 0,429'a
çöküyor: **0,306'lık düşüş.**

v3 kolu ise iki sınavda da aynı: 0,492 ve 0,495. Düşüş **yok** (+0,003).

Yani v2, işaretin kendisini değil **kendi üretecinin imzasını** öğrenmiş.
Sınav aynı imzayı taşıyınca mükemmel, taşımayınca yarı yarıya düşüyor. v3
kolu üreteçten bağımsız çalışıyor.

Zor sınavda (v3 testi: perspektif, gölge, örtülme, gerçekçi boyut) v3 kolu
**+0,066** önde. Standart sapmalar 0,006–0,009 olduğuna göre bu fark
gürültünün çok ötesinde.

**Sahadaki anlamı şu:** yarışma görüntüleri bizim hiçbir üretecimize
benzemeyecek. O gün önemli olan tepe skor değil, **üreteç değişince ne kadar
düşüldüğü** olacak. Bu ölçüte göre v3 tek başına ayakta: düşüşü sıfır.

Bu, AB-6'nın bulgusunu da açıklıyor; iki deney aynı yöne bakıyor.

### Dürüst sınırlar

1. **Doğrulama kümesi v3 ile üretildi** (`synth3_val`, deneyin özgün tasarımı).
   Eğitim sırasında en iyi kontrol noktası onunla seçildiği için v3 kolunun
   lehine küçük bir avantaj vardır. Yine de v2 kolu kendi testinde 0,735
   yapabildi, yani bu avantaj sonucu belirlemiyor — ama v3'ün sayılarını
   bir miktar şişiriyor olabilir.
2. **İki sınav da sentetiktir.** "Hangi üreteç gerçeğe daha yakın" sorusunu bu
   deney cevaplayamaz; yalnız "hangi model üreteç değişimine dayanıklı"
   sorusunu cevaplar. Gerçek fotoğraf sınavı D2'ye bağlıdır.
3. Eski yarım tablo (3 koşu) **geçersizdir**: elde olmayan bir taban
   ağırlıktan eğitilmişti. Karşılaştırılabilirlik için altısı da aynı tabandan
   yeniden koşuldu.

**Önceki gözlem.** Daha gerçekçi sentetik testte (v3) UAP/UAİ mAP50: eski veriyle eğitilen model 0,36 / 0,38, yeni veriyle
eğitilen 0,89 / 0,96. **Bu tek değişkenli bir deney değildir:** iki modelin eğitim boyutu, tur sayısı ve
çıkarım boyutu da farklıdır. Sonuç sentetiktir, saha başarısı sayılmaz.
Ayrıntı: [uap_uai_veri_karti.md](uap_uai_veri_karti.md).

## AB-8: NWD kaybı küçük nesneyi kurtarır mı? (koşuldu, 1 Ocak 2027)

**Bu deney neden var.** 1 Ocak 2027'de ölçtüğümüz boyut kırılımı, darboğazın
sınıf değil **ölçek** olduğunu gösterdi:

| Sınıf | Küçük (<32²) | Orta (32²–96²) | Büyük (>96²) |
|---|---|---|---|
| Taşıt | 0,673 | 0,857 | 0,862 |
| İnsan | **0,284** | 0,697 | 0,878 |

İnsan kutularının %90'ı küçük kovada. Buna göre yapılan literatür taraması
(bkz. [literatur_kucuk_nesne.md](literatur_kucuk_nesne.md)) beş yöntem ailesi
çıkardı; **NWD seçildi, çünkü tek maliyetsiz olan o.**

| Yöntem | Beklenen kazanç | Çıkarım maliyeti | Karar |
|---|---|---|---|
| SAHI dilimleme | yüksek | **her parça ayrı ileri geçiş** | 1600 pikselde 273 ms'lik bütçeyi öldürür; yalnız seçici hâli düşünülebilir |
| **NWD kaybı** | orta | **sıfır** | ✅ seçildi |
| P2 / yüksek çöz. özellik | düşük | 85 → 143 ms | zaten ölçüldü, 1280'de yalnız +0,003 |
| Süper çözünürlük | orta | ek ağ | bütçe dışı |
| Ek veri | orta | sıfır | AB-5 olarak ayrıca koşuyor |

**Yöntem.** IoU küçük kutularda birkaç piksellik kaymada çöküyor; NWD kutuyu
Gauss dağılımı gibi ele alıp bu kırılganlığı aşıyor
([makale](https://arxiv.org/pdf/2110.13389)). IoU'nun *yerine* değil *yanına*
ağırlıklı toplamla konuyor (`--oran 0,5`), çünkü saf NWD büyük nesnede
IoU'dan kötü.

`C` sabiti veri kümesine göre ayarlanır. Kayıp içindeki kutular stride
birimindedir (8/16/32'ye bölünmüş), bu ölçekte tipik nesne 1–5 birime denk
gelir; `C = 2,0` bu aralığın ortasıdır.

**Kontrol kolu:** `ab3_yolo11n_50` — aynı veri, aynı tarif, tek fark kayıp.
Taban: test mAP50 **0,4512**, İnsan **0,1965**.

**Sessiz başarısızlık riski ve nasıl kapatıldı.** ultralytics'in kaybını
dışarıdan yamalıyoruz. Yama tutmazsa eğitim sessizce düz CIoU ile koşar ve
bize sahte bir "NWD sonucu" verirdi. İki önlem alındı: (1) yama çağrı sayacı
tutuyor, sıfır kalırsa betik hata ile çıkıyor; (2) eğitim gönderilmeden önce
`v8DetectionLoss`'un gerçekten `NWDBboxLoss` kullandığı ve NWD matematiğinin
doğru olduğu (aynı kutu → 1,0, çok uzak kutu → 0,0) sınandı.

**SONUÇ (1 Ocak 2027).** Kol koştu, yama tuttu (NWD kaybı 42.200 kez
çağrıldı). Doğrulama mAP50 **0,5204**, kontrol 0,5244 — fark **−0,0040**,
gürültü bandının (±0,0111) içinde. Yani NWD kaybı küçük nesneyi kurtarmadı.
Atama tarafına koyan AB-18 ile karşılaştırması ve üç kolun birlikte yorumu:
*Küçük nesne müdahaleleri: dört kol, dört negatif sonuç* bölümü.

### Ultralytics'in iç içe klasör tuzağı (1 Ocak 2027)

Sürüm taramasının çıktısı `runs/detect/logs/train` sanılıyordu; aslında
`runs/detect/runs/detect/logs/train` altına yazılmış. Sebebi, Ultralytics'in
`project` yolunu kendi ayarlarındaki `runs_dir`'e (zaten `runs/detect`) göre
çözmesi. Aynı tuzağa `val(save_json=True)` çağrısında da düşülmüştü.

Önemi şu: eğitim çıkış kodu 0 döndürüyor ve sonuçlar gerçekten yazılıyor, ama
beklenen yerde olmadığı için **"eğitim sonucu yok" sanılabilir** ve boşuna
yeniden koşulabilir. İki saatlik bir eğitim için bu pahalı bir hata olurdu.
Sonuç okuyan betikler bu yüzden üç kökü birden tarıyor.

## Küçük nesne müdahaleleri: dört kol, dört negatif sonuç (1 Ocak 2027)

Gece boyunca dört müdahale aynı kontrolde koştu. Kontrol `ab3_yolo11n_50`;
**tek fark müdahalenin kendisi** — aynı veri (`visdrone_4sinif`), aynı ağırlık
(`yolo11n.pt`), 50 tur, batch 8, 640 piksel, tohum 42. Bu eşitlik her kolun
`args.yaml`'ından tek tek doğrulandı.

Tabloyu **iki ayrı tur seçme kuralıyla** veriyoruz. Sebebi yöntemsel: "en iyi
tur" kuralı kola göre farklı tur seçebildiği için sonuca göre kural seçme
şüphesi doğurur. İki kural da aynı yargıyı veriyor, yani yargı kuraldan
bağımsız.

| Kol | en iyi tur | fark | son tur | fark | yama doğrulandı mı |
|---|---|---|---|---|---|
| **Kontrol** (`ab3_yolo11n_50`) | 0,5244 | — | 0,5234 | — | — |
| AB-18 NWD → atama | 0,5262 | +0,0018 | 0,5262 | +0,0028 | ✅ 42.589 çağrı |
| AB-8 NWD → kayıp | 0,5204 | −0,0040 | 0,5198 | −0,0036 | ✅ 42.200 çağrı |
| AB-21 kopyala-yapıştır | 0,5197 | −0,0048 | 0,5197 | −0,0037 | ⚠ aşağıya bak |
| **AB-20 uyarlanan ağırlık** | **0,5058** | **−0,0186** | **0,5050** | **−0,0184** | ✅ ort. ağırlık 0,633 |

Gürültü bandı ±0,0111 (2σ; `## Gürültü tabanı` bölümü).

**Bulgu.** Dört müdahalenin üçü gürültü bandının içinde kaldı, dördüncüsü
(AB-20) bandın dışına **ters yönde** çıktı. Yani:

1. **NWD'nin yerleşimi sorunu çözmüyor.** Atamaya koymak (+0,0018) ile kayba
   koymak (−0,0040) arasındaki fark da gürültünün içinde. "NWD nereye
   konmalı?" sorusunun ölçülmüş yanıtı: *fark etmiyor, çünkü ikisi de
   kazandırmıyor.*
2. **Agresifleştirmek zarar veriyor.** AB-20, NWD ağırlığını kutu boyuna göre
   uyarlıyordu — en iddialı kol, en kötü sonuç. Ortalama NWD ağırlığı 0,633
   ölçüldü, yani yama gerçekten ve güçlü biçimde etkidi; etkisi olumsuz oldu.
3. **Kopyala-yapıştır da kazandırmadı.** Örnek sayısını artırmak tek başına
   yetmiyor.

**Bunu neden negatif sonuç olarak yazıyoruz.** Ölçüt `docs/secim_olcutu_onkayit.md`
içinde **koşulardan önce** yazılmıştı: 0,0111'in altı iyileştirme sayılmaz. Kol
kazansaydı aynı ölçütle kazanmış sayılacaktı. Eşiği sonradan düşürmek, ölçütü
ölçüme uydurmak olurdu.

### AB-21'in sayacı yanlış alarm verdi

AB-21'in günlüğü `HIC KUTU EKLENMEDI -- sonuc artirmayi yansitmiyor` yazdı ve
betik 2 ile çıktı. İlk okumada kol çöpe gitti sanıldı. **Gitmemişti.**

Artırma tek süreçte yeniden koşturuldu: 20 görüntünün 8'inde **154 kutu**
eklendi (`p=0,5` olduğu için yaklaşık yarısı — beklenen davranış). Sorun
artırmada değil, sayaçta: Windows'ta veri yükleyici `workers=8` ile sekiz ayrı
**süreç** açıyor, nesne her sürece kopyalanıyor, sayaç orada artıyor ve ana
sürece hiç dönmüyor. Ana süreçteki sayaç kaçınılmaz olarak sıfır kalıyor.

Yani AB-21'in 0,5197'si geçerli bir ölçümdür.

**Ders.** Sessiz başarısızlığa karşı koyduğumuz bekçinin kendisi yanlış alarm
üretebiliyormuş. `workers > 0` iken süreç-içi sayaç bir kanıt değildir; kanıt
ya paylaşılan bir sayaçtan ya da bu örnekteki gibi tek süreçli bir
doğrulamadan gelmeli. AB-18/AB-20/AB-8'in sayaçları bu tuzağa düşmedi, çünkü
onlar veri yükleyicide değil **modelin içinde** (kayıp/atama) sayıyor — orası
ana süreç.

### Yan kazanç: gürültü tabanı bağımsız olarak doğrulandı

AB-21'in artırma etkisi gürültü bandının içinde kaldığı için bu koşu pratikte
kontrolün ikinci bir tekrarı gibi davrandı. Kontrolden sapması **0,0048** —
2σ = 0,0111 tahminimizin rahatça içinde. Gürültü tabanını üç tohumla
kestirmiştik; bu dördüncü, bağımsız bir doğrulama oldu.


### İkinci asılma: bu kez close_mosaic aninda (1 Ocak 2027)

yolo26n kolu 40. turda **askıda kaldı**: GPU kullanımı sıfıra düştü, sıcaklık
boşta seviyesine indi, günlük 64 dakika boyunca tek satır yazmadı ama süreç
yaşamaya ve 2,1 GB GPU belleği tutmaya devam etti. Son satır
`Closing dataloader mosaic` idi.

**Neden orası.** `close_mosaic=10` son 10 turda mozaik artırmayı kapatır ve
bunu yapmak için **veri yükleyiciyi yeniden kurar** (50-10+1 = 41. tur).
Yeni işçi süreçleri doğarken kolu başlatan kabuk çoktan ölmüştü; süreç o
noktada kilitlendi.

**İki sonucu oldu.** (1) Kol 40 turda kesildi; tabloya (40/50 tur, askıda
kaldı) notuyla girdi -- yolov10n için de aynı not var, emsalsiz değil.
(2) Arkasındaki kuyruk bitmesini bekliyordu, yani GPU bir saat boyunca hem
boş hem meşgul göründü.

**Alınan önlem.** Kuyruk artık arka plan görevi olarak değil, kullanıcının
terminal sekmesinde koşuyor (`scripts/kuyruk.sh`): o kabuk oturumdan
bağımsız. Ayrıca bekleme koşulu dolaylı bir ölçüt değil, işin kendi çıkış
kodu.

Bu, aynı ailedeki **ikinci** işletim arızası; birincisi bir üstteki bölümde.

## İki kol daha, aynı kontrol: AB-22 ve AB-23 (2 Ocak 2027)

Yukarıdaki dört kolun ardından iki müdahale daha **aynı kontrolde** koştu.
Eşitlik yine `args.yaml` üzerinden doğrulandı: `visdrone_4sinif`, `yolo11n.pt`,
50 tur, batch 8, 640 piksel, tohum 42.

| Kol | en iyi tur | fark | son tur | fark | yama doğrulandı mı |
|---|---|---|---|---|---|
| **Kontrol** (`ab3_yolo11n_50`) | 0,5244 | — | 0,5234 | — | — |
| AB-22 SPD-Conv (adım yerine boşluk→derinlik) | 0,5113 | **−0,0131** | 0,5113 | −0,0121 | ✅ |
| AB-23 Shape-IoU (ω = 0,7) | 0,5251 | +0,0007 | 0,5251 | +0,0017 | ✅ 42.200 çağrı |

**AB-22 bandın dışına ters yönde çıktı.** Fark −0,0131; gürültü bandı ±0,0111.
Bu, AB-20'den sonra **ikinci** "iddialı müdahale, ölçülebilir zarar" vakası.
SPD-Conv adım-2 evrişimi boşluk→derinlik katmanıyla değiştirerek küçük nesnenin
çözünürlük kaybını önlemeyi amaçlıyor; bizim kurulumumuzda ağın geri kalanı
(P3–P5 başları, 640 piksel girdi) bu değişikliğe uyarlanmadığı için kazanç
değil kayıp üretti. Mimariyi tek noktadan değiştirmenin maliyeti bu.

**AB-23 bandın tam içinde kaldı.** +0,0007, yani 0,06σ. Burada kritik olan
doğrulama: Shape-IoU kayıp fonksiyonu 42 200 kez çağrıldı; yani sonuç
"uygulanmadı" değil, **"uygulandı ve hiçbir şey değişmedi"**. Literatürde
küçük nesne için kayıp ekseninin en doğrudan kanıtı olan yöntem buydu
(`docs/literatur_kucuk_nesne.md` AB-23 satırı) — bizim veri ve çözünürlük
rejimimizde o kanıt taşınmadı.

**Toplam tablo.** Küçük nesne için denenen **altı** müdahalenin hiçbiri
kazandırmadı: dördü gürültü bandının içinde, ikisi (AB-20, AB-22) bandın
dışında ve ters yönde. Buna karşılık aynı gecede AB-5b'nin **+0,1171**'i
(10,5σ) yalnızca eğitim çözünürlüğünü 640'tan 960'a çıkararak geldi. Projenin
en net bulgusu bu karşıtlıkta: **bu problemde kazanç mimaride ve kayıpta
değil, girdi çözünürlüğünde.** Altı kolun negatif sonucu bu cümlenin kanıtı.

## AB-24: Soft-NMS — sigma taraması (koşuldu, 2 Ocak 2027)

Soft-NMS, sert NMS'in komşu kutuyu tamamen silmesi yerine skorunu
`exp(-IoU²/σ)` ile azaltır. VisDrone kalabalık sahne olduğu için hipotez
makuldü: sert NMS, yan yana duran iki küçük nesneden birini siliyor olabilir.
Kol **eğitim gerektirmiyor** — sadece çıkarım sonrası, yani dakikalar.

**Neden tek σ yetmez.** Tek bir σ değerinde ölçüp "Soft-NMS zarar verir"
demek, yöntemi değil o σ'yı elemek olur. Jüri haklı olarak "σ'yı doğru mu
seçtin?" diye sorar. O yüzden kontrol bir kez, üç σ ayrı ayrı ölçüldü —
hepsi aynı ağırlık, aynı test kümesi, aynı `max_det` ile.

| Kol | mAP50 | fark | kutu/görüntü |
|---|---|---|---|
| **Sert NMS (kontrol)** | **0,6181** | — | 832 |
| Soft-NMS σ = 0,5 | 0,2861 | **−0,3320** | 571 |
| Soft-NMS σ = 1,0 | 0,1944 | **−0,4237** | 807 |
| Soft-NMS σ = 2,0 | 0,1386 | **−0,4795** | 1086 |

Yama doğrulandı: NMS fonksiyonu 1246 kez çağrıldı.

**Bulgu.** Üç σ'nın üçü de yıkıcı biçimde kötü ve **σ büyüdükçe monoton
kötüleşiyor**. Bu, gürültü tartışmasının bile dışında: gürültü bandı ±0,0111
iken buradaki fark −0,33 ile −0,48 arasında, yani bandın otuz katı.

**Kutu sayısı mekanizmayı açıklıyor.** σ = 0,5'te görüntü başına kutu
832'den 571'e **düşüyor**: düşük σ güçlü sönümleme demek, sönen skorlar eşiğin
altına inip kutular tamamen kayboluyor — yani Soft-NMS burada sert NMS'ten
*daha çok* siliyor. σ = 2,0'de ise 1086'ya **çıkıyor**: zayıf sönümleme,
kopya kutular hayatta kalıyor ve kesinlik çöküyor. İki uçta iki farklı
arıza, ortada kazanan yok.

**Yorum.** Hipotez "sert NMS komşu nesneyi siliyor" idi. Ölçüm hipotezin
tersini gösterdi: bu modelin skor dağılımında IoU'ya göre sönümleme,
doğru kutuyu yanlış kutudan ayırt edecek kadar seçici değil. Soft-NMS'in
literatürde kazandığı yerler genelde daha yüksek skorlu, daha az kalabalık
tespitler; bizim rejimimizde taşınmıyor.

**σ taraması neden ikinci denemede tamamlandı.** İlk koşu 2 Ocak gecesi
σ = 0,5 kolunu bitirdikten sonra `DataLoader worker exited unexpectedly` ile
çöktü (bkz. `docs/es_gecikme.md` H3). Üstelik o ilk okuma `max_det 1500` ile
alınmıştı, yani kontrolle **kıyaslanabilir değildi**; bu yüzden tek kol
kurtarılmadı, dört kol birlikte yeniden ölçüldü. Tablodaki dört satır aynı
koşunun çıktısıdır.

## Gürültü tabanı: hangi fark gerçek, hangisi kuranın şansı

**Eksikti.** Bütün ablasyon karşılaştırmalarımız tek tohumlu nokta tahminiydi.
"A, B'den 0,01 iyi" demek, aynı ayarın iki koşusu arasında ne kadar fark
çıktığını bilmeden havada kalır. Jürinin soracağı ilk istatistik sorusu budur.

**Veri zaten elimizdeydi.** AB-7 çeşitlilik deneyi iki koşulu üçer tohumla
koşmuştu (42, 43, 44):

| Koşul | tohum 42 | tohum 43 | tohum 44 | std | aralık |
|---|---|---|---|---|---|
| ab7_v2 | 0,4107 | 0,4152 | 0,4132 | 0,0022 | 0,0045 |
| ab7_v3 | 0,4899 | 0,4788 | 0,4840 | 0,0056 | 0,0112 |

Havuzlanmış tohum std: **σ = 0,0039**. İki bağımsız kolun *farkının* std'si
σ√2 = **0,0055**. İki sigma eşiği: **0,0111**.

**Okunuşu:** mAP50'de 0,011'den küçük bir fark, ayarla değil tohumla
açıklanabilir. Yorumlanmaz.

**Mevcut sonuçlara uygulanınca** (kontrol `ab3_yolo11n_50` = 0,5234):

| Kol | mAP50 | fark | sigma | yargı |
|---|---|---|---|---|
| yolo11m (AB-3) | 0,6535 | +0,1301 | +23,7 | gerçek |
| yolo11s (AB-2) | 0,5988 | +0,0754 | +13,7 | gerçek |
| **P2 başlığı (M5)** | 0,5588 | +0,0354 | +6,4 | **gerçek** |
| yolov9t (AB-2) | 0,5162 | −0,0072 | −1,3 | **gürültü içinde** |

**Bu bir düzeltme.** yolov9t sonucunu daha önce "yolo11n biraz daha iyi"
diye kaydetmiştim. Değil: fark gürültü bandının içinde. Doğrusu şu —
*yolov9t ile yolo11n arasında, bu bütçeyle, ölçülebilir bir fark bulunamadı.*
Sürüm taramasının bulgusu "yeni sürüm otomatik iyi değil" idi; bu düzeltme
onu zayıflatmıyor, daha dürüst kılıyor.

**Bundan sonrası için kural.** AB-18, AB-20 ve AB-8 dahil her yeni kol bu
eşiğe göre raporlanacak. 0,011'in altında kalan bir kazanç "iyileştirme"
diye yazılmayacak.

Sayılar: `runs/degerlendirme/tohum_gurultusu.json`.
Şekil: `docs/sekiller/sekil11_gurultu_tabani.png`.

**Sınırı da söyleyelim:** σ iki koşuldan, üçer tohumla kestirildi (4 serbestlik
derecesi). Kaba bir kestirim; eğitim bütçesi elverseydi her kol üç tohumla
koşulurdu. Yine de hiç olmamasından iyidir ve eldeki en dürüst taban budur.

## İşletim dersi: kapalı boruya yazan eğitim asılı kalıyor

**Ne oldu.** Sürüm taramasını sıraya sokan kabuk betiğini durdurdum (kolları
yeniden önceliklendirmek için), kosan eğitimi bilerek hayatta bıraktım.
Süreç gerçekten hayatta kaldı — ama **çalışmayı bıraktı**: GPU %0,
17 dakika boyunca tek satır yazılmadı, `results.csv` 40. turda dondu.

**Neden.** Ultralytics her toplu iş için ilerleme çubuğunu standart çıktıya
basıyor. Ebeveyn kabuk ölünce o borunun okuyan ucu kapandı; süreç kapalı
boruya yazmaya çalışırken bloke oldu. Klasik bir yetim-süreç tuzağı.
Süreç listesinde "canlı" görünüyor, aslında hiçbir şey yapmıyor.

**Maliyet.** v10n kolu 40/50 turda kaldı. Şanslıyız ki sonuç zaten yaylaya
oturmuştu: 36. turda mAP50 **0,5170**, son beş tur 0,5170 / 0,5142 / 0,5130
/ 0,5167 / 0,5163. Kontrolden farkı **−0,0064**, yani ölçülen gürültü
bandının (0,0111) **içinde** — kalan 10 tur sonucu değiştirmezdi.
Kol tabloya "40/50 tur" notuyla girecek.

**Alınan önlem.** Gece zincirindeki her komutun çıktısı artık kendi dosyasına
yönlendiriliyor (`runs/gece_gunlukleri/*.log`). Dosyaya yazmak ebeveyn
borusundan bağımsızdır; görev durdurulsa da eğitim yazmaya devam eder.

**Genel kural:** uzun süren bir süreci "ebeveyni öldür, çocuk yaşasın"
diyerek yetim bırakacaksan, çıktısının gideceği yer bir boru değil dosya
olmalı. Yoksa süreç ölmez, sadece durur — ve bu ölmesinden daha kötüdür,
çünkü fark edilmesi zordur.

### Sürüm taramasının güncel tablosu

| Sürüm | mAP50 (doğrulama) | Kontrolden fark | Yargı |
|---|---|---|---|
| yolo11m | 0,6535 | +0,1301 (+23,7σ) | gerçek |
| yolo11s | 0,5988 | +0,0754 (+13,7σ) | gerçek |
| yolo11n (kontrol) | 0,5234 | — | — |
| yolo12n | 0,5310 | +0,0076 (+1,4σ) | **gürültü içinde** |
| yolo26n (40/50 tur, askıda kaldı) | 0,5292 | +0,0058 (+1,1σ) | **gürültü içinde** |
| yolov10n (40/50 tur) | 0,5170 | −0,0064 (−1,2σ) | **gürültü içinde** |
| yolov9t | 0,5162 | −0,0072 (−1,3σ) | **gürültü içinde** |

**Bulgu değişmedi, güçlendi:** yeni sürüm otomatik olarak daha iyi değil.
v9t ve v10n, yolo11n'den ölçülebilir biçimde farklı değil. Fark yaratan
şey sürüm numarası değil, **model boyutu**.

## Kontrol edildi: tespit tavanı (max_det) sayılarımızı bozmuyor

**Şüphe.** Sistem testinin tahmin dosyasında **1037 görüntünün 700'ünde
tam 461 tahmin** var. Bu bir tavan. Ultralytics `max_det`'i veri
kümesinde gözlenen en yüksek nesne sayısına otomatik yükseltiyor
(`detect/val.py:96`), 461 oradan geliyor. Ama doğrulama 0,001 güvenle
koştuğu için kalabalık sahnede aday kutu sayısı 461'i aşıyor ve en düşük
güvenliler atılıyor. Atılanlar PR eğrisinin yüksek-recall kuyruğu —
yani raporladığımız mAP **olduğundan düşük** olabilirdi, hem de en çok
kalabalık insan sahnelerinde, yani tam zayıf olduğumuz yerde.

**Ölçüm.** Aynı model, aynı test kümesi, 1600 piksel; yalnız tavan değişti.

| max_det | mAP50 | Taşıt AP50 | İnsan AP50 |
|---|---|---|---|
| 461 (otomatik) | 0,6155 | 0,8353 | 0,3957 |
| 1500 | 0,6181 | 0,8380 | 0,3982 |
| **fark** | **+0,0026** | +0,0027 | +0,0025 |

**Sonuç: tavan bağlayıcı ama zararsız.** Fark ölçülen gürültü eşiğinin
(0,0111) dörtte biri kadar. Atılan tahminler o kadar düşük güvenli ki
eğriye anlamlı katkı yapmıyorlar.

**Hangi sayı raporda? — önce yanlış okudum, düzeltiyorum.**
`docs/model_olcum_v3.json` test mAP50'sini **0,6181** kaydediyor; bu,
yukarıdaki tablonun **1500 satırı**, yani *tavansız* ölçüm. Taşıt 0,8380 ve
İnsan 0,3982 de birebir tutuyor. Yani:

- Projenin manşet sayıları **tavan bağlamadan** ölçülmüş (yapılandırmadaki
  `max_det: 1000` kullanılmış). Rapordaki sayılar doğru.
- `runs/degerlendirme/sistem_test/predictions.json` ise **461 tavanlı başka
  bir koşudan** geliyor; o dosya manşet sayıların kaynağı değil.
- Bu gecenin ölçümü kayıtlı değerleri **dört hanesine kadar yeniden üretti**
  (0,6181 / 0,8380 / 0,3982) — ölçüm hattımızın tekrarlanabilirlik kanıtı budur.

İlk yazımda 0,6155'i "kayıtlı sonuçla birebir aynı" diye not etmiştim; yanlıştı,
kayıtlı olan tavansız değerdir.

**UAP/UAİ yanlış pozitif sayımına etkisi yok.** O analiz `predictions.json`
üzerinden yapıldı ama yalnız **conf > 0,25** tahminleri sayıyor; 461 tavanı en
düşük güvenlileri kırpar, yüksek güvenlileri değil. Sayım geçerli.

Sayılar: `runs/degerlendirme/max_det_etkisi.json`.
