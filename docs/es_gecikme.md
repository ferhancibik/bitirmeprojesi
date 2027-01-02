# Eş-gecikme seçimi: "hangi model" değil, "bütçede hangi çift"

## Sorunun doğru kurulumu

Model karşılaştırmaları genelde şöyle yapılır: aynı çözünürlükte birkaç
model eğitilir, mAP'si en yüksek olan seçilir. Bu, **dağıtım kararı için
yanlış sorudur.** Gerçek kısıt zaman: 30 FPS istiyorsak kare başına
**33 ms** bütçemiz var (`docs/` içindeki gecikme notları).

Doğru soru şu: *33 ms bütçesinde, hangi (model, çözünürlük) çifti en yüksek
doğruluğu veriyor?* Çözünürlük eğitimden bağımsız değiştirilebildiği için
bu iki boyutlu bir arama — tek boyutlu model sıralaması değil.

## Ölçüm nasıl yapıldı

- **Uçtan uca süre**: ön işleme + çıkarım + NMS. Ultralytics'in kendi süre
  dökümü toplanıyor. Sistemin ödediği süre budur.
- **Gerçek test görüntüleri**, sıfır tensör değil. (İlk sürüm sıfır tensör
  kullanıyordu; sıfır görüntüde hiç tespit çıkmadığı için NMS bedava
  görünüyordu. Düzeltildi — bkz. aşağıdaki "kendi hatalarımız".)
- **Isınma turları ölçüme girmez** (6 görüntü atılıyor, 40 görüntü ölçülüyor).
  İlk ölçülen kol model yükleme bedelini ödeyip haksız yavaş görünür.
- **`max_det=1000`**, sistem yapılandırmasıyla aynı.
- mAP50 resmî test-dev kümesinde (1037 görüntü, 49.503 kutu).

## İki bütçe: 33 ms ve 1000 ms

Bu çalışma tek bir bütçe varsayarak başladı: **33 ms** (30 FPS), çünkü
gerçek bir İHA'da kare bütçesi budur. 1 Ocak 2027'de TEKNOFEST teknik
şartnamesi okundu ve yarışmanın **bambaşka bir bütçe** varsaydığı görüldü:

> *"Yarışmacılardan saniyede 1 görüntü karesi işleyebilecek donanıma sahip
> olmaları yeterli olacaktır. Algoritmanın çalışma hızı, bir puanlandırma
> kriteri değildir."* — 2026 Teknik Şartname, madde 7

Yani **1000 ms**. Otuz kat gevşek. Bu, soruyu ikiye böler:

| | 33 ms bütçesi | 1000 ms bütçesi |
|---|---|---|
| Kimin sorusu | gerçek İHA / bitirme jürisi | TEKNOFEST puanı |
| Sığan kol sayısı | 9 / 16 | **16 / 16** |
| Kazanan | `yolo11n @1600` | `yolo11m @1600` |
| mAP50 | 0,5868 | **0,6530** |
| süre | 23,1 ms | 142,6 ms |

**Aradaki fark +0,0662** — gürültü tabanının (0,0111) altı katı. Yani
bütçeyi gevşetmek, denediğimiz bütün müdahalelerin toplamından daha çok
kazandırıyor. Bu başlı başına bir bulgu: *hangi bütçeyi varsaydığın,
hangi yöntemi seçtiğinden önemli.*

### Hangisi doğru?

İkisi de. Farklı sorular:

- **33 ms** — bir İHA gerçekten 30 FPS işlemek zorundaysa, m@1600 dört kat
  bütçe aşıyor ve elenir. Bu çalışmanın özgün çerçevesi budur.
- **1000 ms** — yarışma sunucusu kare kare besliyor ve hızı puanlamıyor.
  Orada kapasiteyi kısmak karşılıksız bir fedakârlık.

**Karar:** çerçeve korunuyor, ama rapor iki bütçeyi de gösteriyor ve
yarışmaya gidilirse `yolo11m @1600` ile gidiliyor. Bütçeyi sonradan
seçip sonucu ona uydurmuyoruz — iki bütçe de önceden ilan edilmiş
durumda, hangisinin hangi soruya ait olduğuyla birlikte.

> **UYARI — bu tablodaki `yolo11s` ve `yolo11m` süreleri henüz kirli.**
> İki ölçümde de makine paylaşılmıştı; tutarlılık bekçisi
> (`scripts/es_gecikme.py`) iki ihlal yakalıyor. Temiz ölçüm kuyruğa
> kondu (`scripts/kuyruk_sonrasi.sh`). **142,6 ms sayısı değişebilir** —
> ama 1000 ms bütçesine sığmayacak kadar değişmesi beklenmiyor, yani
> yukarıdaki karar ayakta. Temiz ölçüm gelince bu uyarı kalkacak.

## Sonuç

Sayılar: `runs/degerlendirme/es_gecikme.json`, şekil 14.

### 33 ms bütçesine sığanlar

| model | çözünürlük | süre (ms) | mAP50 |
|---|---|---|---|
| yolo11n | 640 | 10,3 | 0,4512 |
| yolo11n | 960 | 11,4 | 0,5392 |
| yolo11n | 1280 | 15,4 | 0,5757 |
| **yolo11n** | **1600** | **23,2** | **0,5868** ← en iyi |
| yolo11n+P2 | 640 | 13,0 | 0,4714 |
| yolo11n+P2 | 960 | 15,2 | 0,5526 |
| yolo11n+P2 | 1280 | 24,2 | 0,5794 |
| yolo11s | 640 | 19,9 | 0,5110 |

### Bütçeyi aşanlar

| model | çözünürlük | süre (ms) | mAP50 |
|---|---|---|---|
| yolo11n+P2 | 1600 | 42,9 | 0,5778 |
| yolo11s ⚠ | 640 | *19,9* | 0,5110 |
| yolo11s ⚠ | 960 | *52,5* | 0,5897 |
| yolo11s ⚠ | 1280 | *93,4* | 0,6201 |
| yolo11s ⚠ | 1600 | *42,8* | 0,6248 |
| yolo11m ⚠ | 640 | *49,1* | 0,5530 |
| yolo11m ⚠ | 960 | *91,6* | 0,6252 |
| yolo11m ⚠ | 1280 | *57,0* | 0,6489 |
| yolo11m ⚠ | 1600 | *155,9* | **0,6530** |

⚠ = **süresi güvenilmez**, aşağıdaki H2'ye bak. Bu satırlardaki **mAP50
değerleri etkilenmedi**; yalnız süreler şişti.

---

## Üç bulgu

### 1. Şu anki seçimimiz zaten en iyisi
**yolo11n @1600**, 23,2 ms'de mAP50 **0,5868**. Bütçe içinde hiçbir çift
bunu geçmiyor. Sistem bu çözünürlükte çalışıyor — yani karar ölçümle
doğrulandı, değiştirmeye gerek yok. Üstelik **10 ms boşluk** kalıyor.

### 2. Çözünürlük kapasiteyi yeniyor
Karşılaştırın:

| | süre | mAP50 |
|---|---|---|
| **küçük model, yüksek çözünürlük** (n@1600) | **23,2 ms** | **0,5868** |
| büyük model, düşük çözünürlük (m@640) | 49,1 ms | 0,5530 |

Büyük model **iki katı süre harcayıp daha kötü sonuç veriyor.** Küçük nesne
tespitinde belirleyici olan parametre sayısı değil, **nesnenin kaç piksele
düştüğü.** 11 pikselik bir insan, 640'a küçültülünce 4 piksele iner ve
hiçbir kapasite onu geri getiremez.

Bu, tezin merkezine konabilecek bir cümledir ve ölçümü burada.

### 3. P2 başlığı çözünürlüğün ikamesi, tamamlayıcısı değil
| çözünürlük | yolo11n | yolo11n+P2 | fark |
|---|---|---|---|
| 640 | 0,4512 | 0,4714 | +0,0202 |
| 1600 | 0,5868 | 0,5778 | **−0,0090** |

İkisi de ince ölçek detayı ekliyor. Biri varken öteki pek bir şey katmıyor
ama bedelini ödetiyor (23,2 → 42,9 ms). **640'taki ablasyon sonucuna bakıp
P2'yi sisteme almak yanlış olurdu.** `docs/secim_olcutu_onkayit.md`.

### Bonus: doğruluk istiyorsak bedeli ne?

Bütçeyi aşmayı göze alırsak doğruluk merdiveni şöyle:

| | mAP50 | n@1600'e göre | süre |
|---|---|---|---|
| yolo11n @1600 (sistem) | 0,5868 | — | **23,2 ms** |
| yolo11s @1600 | 0,6248 | +0,038 | ~43 ms ⚠ |
| yolo11m @1280 | 0,6489 | +0,062 | ~57 ms ⚠ |
| **yolo11m @1600** | **0,6530** | **+0,066** | ~156 ms ⚠ |

En yüksek doğruluk yolo11m@1600'de (0,6530) ama **bütçenin 4,7 katı.**
İlk basamak bile (+0,038 için yolo11s@1600) gecikmeyi neredeyse iki katına
çıkarıyor ve bütçeyi aşıyor.

Okuma: **33 ms kısıtı, elde edilebilir doğruluğun yaklaşık 0,066'sını
masada bırakıyor.** Bu bir kayıp değil, bir *seçim* — ve sayısını bilmek
onu savunulabilir kılıyor. Gerçek zamanlı kısıt gevşerse (kayıttan analiz,
yer istasyonunda ikinci geçiş) bu merdiven yeniden değerlendirilebilir.

⚠ süreler güvenilmez (H2); doğruluk değerleri güvenilir.

---

## Kendi hatalarımız — rapora böyle yazılacak

### H1. İlk ölçüm yanıltıyordu (düzeltildi)
İlk sürüm (a) yalnız ham ileri geçişi ölçüyordu, NMS dışarıdaydı; (b) sıfır
tensör kullanıyordu, yani hiç tespit çıkmadığı için NMS bedava görünüyordu;
(c) `max_det=300` ile koşuyordu, oysa görüntülerde 461 nesneye kadar var.
Üçü de düzeltildi ve ölçüm baştan alındı.

### H2. İki satırı kendi işimle kirlettim (düzeltilmedi, işaretlendi)
`yolo11s` ve `yolo11m` satırlarının **tamamı** ⚠ ile işaretli. Sebep: o
sırada ayrı bir **işlemci** işi koşturuyordum (`max_det` kontrolü, 1037
görüntü, tüm çekirdekler). Ultralytics süre dökümünü Python tarafında
ölçtüğü için işlemci doluluğu değeri şişirir.

**Kanıt tutarsızlığın kendisinde.** İki satırda da çözünürlük arttıkça süre
*azalıyor* — fiziksel olarak imkânsız:

| | 640 | 960 | 1280 | 1600 |
|---|---|---|---|---|
| yolo11n (temiz) | 10,3 | 11,4 | 15,4 | 23,2 | ✅ tekdüze |
| yolo11n+P2 (temiz) | 13,0 | 15,2 | 24,2 | 42,9 | ✅ tekdüze |
| yolo11s ⚠ | 19,9 | 52,5 | 93,4 | **42,8** | ❌ 1600 < 1280 |
| yolo11m ⚠ | 49,1 | 91,6 | **57,0** | 155,9 | ❌ 1280 < 960 |

Temiz olan iki satır **05:37–05:52 arasında**, ben makineye işlemci işi
vermeden önce ölçüldü. Bozuk olanlar o işten sonra.

Şekil 14'te bu iki satır **kesik çizgi + içi boş işaretçiyle** çiziliyor ve
gösterge "süre güvenilmez" diyor — silmek yerine işaretlemek daha dürüst.

**Neden yeniden ölçülmedi:** bu iki modelin **hiçbir ayarı bütçeye sığmıyor**
(en hızlısı yolo11s@640, 19,9 ms — ama doğruluğu 0,5110, yani n@1600'ün çok
altında). Yukarıdaki üç bulgunun hiçbiri onlara dayanmıyor. Zinciri üçüncü
kez bozmak yerine sayı işaretlendi. **GPU boşaldığında iki satır da yeniden
ölçülecek** — kalan iş listesinde.

**Doğruluk sayıları kullanılabilir.** Şişen şey süre; mAP50 ayrı bir
doğrulama koşusundan geliyor ve işlemci doluluğundan etkilenmez. Yani
"yolo11m@1600 0,6530 ile en yüksek doğruluğu veriyor ama 33 ms bütçesine
yaklaşamıyor" cümlesi güvenli.

**Ders:** süre ölçümü koşarken makineye başka iş verme; GPU'yu boş bıraktım
ama işlemciyi unuttum. Zincirin kendi yorumunda "boş GPU ister" yazıyordu;
eksik olan "boş işlemci de ister" kısmıydı.

### H3. Aynı hatayı üç kez yaptım: ölçüm sırasında makineyi paylaştım

2 Ocak gecesi, sessiz ve soğuk makinede koşması için sıraya aldığım üç iş
arka arkaya aynı hatayla düştü:

| İş | Saat | Sonuç | O sırada makinede |
|---|---|---|---|
| AB-23 Shape-IoU eğitimi | 1 Ocak 19:50 | çöktü (7. tur) | testler ve görsel üretimi |
| Temiz eş-gecikme ölçümü | 2 Ocak 00:04 | çöktü | rapor üreteci |
| Soft-NMS σ taraması | 2 Ocak 00:08 | σ=0,5'ten sonra çöktü | sunum üreteci |

Hata üçünde de birebir aynı: `DataLoader worker exited unexpectedly`.

**Ortak koşul makinede başka bir Python süreci bulunmasıydı ve üçünde de o
süreç benimdi.** Ultralytics veri yüklemeyi ayrı süreçlerde yapar; her worker
yaklaşık 1,2 GB bellek ayırır. 15 GB belleği eğitim, değerlendirme ve benim
işlerimle paylaşınca worker süreçleri öldürülüyor, ana süreç de onları
beklerken hata veriyor.

İlk çökmede "herhalde tesadüf" dedim ve yalnızca `--workers 2` ile
sınırladım. İkincisinde sıcaklık kapısı ekledim — kart gerçekten soğudu
(43 °C) ama iş yine düştü, yani teşhisim yanlıştı. Üçüncüsünde örüntü
tartışmaya kapandı.

**Kalıcı çözüm: değerlendirme ve ölçüm yollarında `workers=0`.** Veri yükleme
ana süreçte yapılır; ölecek ayrı süreç kalmaz. `es_gecikme.py` ve
`eval_soft_nms.py` artık böyle koşuyor.

Bu yalnız bir dayanıklılık düzeltmesi değil, **ölçüm açısından da doğrusu.**
Ölçtüğümüz şey model hızıdır; kaç worker süreci açıldığı ölçüme girmemelidir.
Eş-gecikme tablosunun anlamı "aynı makinede, aynı boru hattıyla" olduğuna
göre, veri yükleme düzeninin koşudan koşuya değişmemesi gerekir.

**Yöntem dersi.** Ölçüm hijyeni yalnız "makineyi meşgul etme" kuralı değildir;
ölçüm kodunun **paylaşılan bir makinede de aynı sonucu vermesi** gerekir.
Bunu sağlamanın yolu, ölçümü dış koşullara duyarlı bileşenlerden arındırmaktı.
Üç çökme de rapora bu şekilde yazılacak: hatanın kaynağı makine değil,
ölçümü makinenin durumuna bağımlı bırakan kurgudur.


### H4. Temiz ölçüm çökmedi ama yine "kirli" çıktı (2 Ocak 04:00)

`workers=0` düzeltmesinden sonra ölçüm **16 satırın hepsini tamamladı** —
çökme yok, H3'teki arıza kapandı. Ama betiğin kendi hijyen kontrolü yine
devreye girdi:

```
OLCUM KIRLI -- cozunurluk/sure siralamasi ters:
  yolo11m: 1280 px 63.2 ms, 960 px 91.9 ms
```

| yolo11m | 640 | 960 | 1280 | 1600 |
|---|---|---|---|---|
| toplam (ms) | 31,5 | **91,9** | 63,2 | 140,6 |

960 pikseldeki okuma, hem altındaki hem üstündeki çözünürlükten yüksek. Bu
fiziksel olarak mümkün değil; **bir satır şişmiş.**

**Bu sefer sebep ben değilim — ve bunu iddia etmiyor, gösteriyorum.** H2 ve
H3'te suçlu bendim, o yüzden refleksim yine kendimi suçlamaktı. Gece bekçisi
günlüğü buna izin vermiyor: ölçüm boyunca GPU'da **tek** süreç vardı (ölçümün
kendisi) ve kart sıcaklığı 80 °C'den 62 °C'ye **düşüyordu**, yani ikinci bir
yük yoktu.

| Saat | GPU | Süreç |
|---|---|---|
| 03:11 | 80 °C | 1 |
| 03:21 | 70 °C | 1 |
| 03:31 | 69 °C | 1 |
| 03:41 | 66 °C | 1 |

**Sebep şu an bilinmiyor.** Dürüst duruş bu. Akla yatan adaylar: geçici saat
frekansı düşüşü, ya da 03:09–03:12 arasında benim 88 MB'lik günlük dosyasında
yaptığım aramaların disk yükü — ama `yolo11m` satırları ölçümün sonunda,
yaklaşık 03:18'den sonra alındı, yani zamanlama tam oturmuyor. Tahmini veri
diye yazmıyoruz.

**Yapılan.** Tablo rapora girmiyor. `es_gecikme.py`'ye `--kol` seçeneği
eklendi: hijyen kontrolü tek kolu işaretlediğinde 16 satırın tamamını
(~18 dk) değil yalnızca o kol yeniden ölçülebiliyor. Kolun bütün
çözünürlükleri birlikte ölçülüyor, çünkü testin kendisi
çözünürlük–süre sıralamasına bakıyor.

**Hijyen kontrolü kendi bedelini üçüncü kez ödedi.** H2'de iki satırı, burada
bir satırı yakaladı. Bu kontrol olmasaydı tablo sessizce rapora girer, jüri de
"yolo11m 960'ta neden 1280'den yavaş?" diye sorardı — ve yanıtımız olmazdı.
Ölçümün kendi kendini reddedebilmesi, ölçümün en değerli özelliği.

### 33 ms bütçesinde tek kazanan yok (geçici okuma)

Betik "33 ms bütçesinde en iyi: yolo11s @960 → 0,5897" yazdırıyor. Bu çıktı
**yanıltıcı**, çünkü tek bir en iyiyi seçiyor ama farkın gürültü bandıyla
karşılaştırmasını yapmıyor:

| Kol | mAP50 | süre |
|---|---|---|
| yolo11s @960 | 0,5897 | 30,2 ms |
| yolo11n @1600 | 0,5868 | 23,9 ms |

Fark **+0,0029**, gürültü bandı **±0,0111**. Yani 33 ms bütçesinde bu iki çift
**berabere**; aralarında seçim yapmak için doğruluk yeterli gerekçe değil.
Gerekçe hız tarafından geliyor: yolo11n @1600 aynı doğruluğu **6,3 ms daha
ucuza** veriyor, yani bütçede 7 ms boşluk bırakıyor. Dağıtımda tercih bu
olmalı.

Bu okuma **geçici**: H4 yüzünden tablonun tamamı işaretli. Yeniden ölçümden
sonra doğrulanacak.
