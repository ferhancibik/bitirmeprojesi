# DÜZELTME — Gerçek Bitirme Belgelerine Göre

**Tarih:** 31 Aralık 2026
**Sebep:** Önceki analizlerde Endüstri 4.0 dersinin slaytlarını bitirme belgesi sandım.
Gerçek belgeler: **vize raporu (FC-VZ-01, 13.11.2026)** ve **gereksinim raporu**.
**Danışman:** Dr. Öğr. Üyesi Gamzepelin Aksoy

---

# 1. ÖNCE EN ÖNEMLİSİ: HİÇBİR ŞEY ÇÖPE GİTMEDİ

## H1–H4 zaten vize raporunda yazılı

Slaytlardaki dört hipotezi "başka dersin belgesi" diye bir kenara koyacaktım. Koymaya gerek yok —
**vize raporu aynı dördünü tanımlıyor**, hem de ölçütü ve karşılaştırma tabanıyla:

| | Vize raporundaki tanım | Ana ölçüt | Karşılaştırma tabanı |
|---|---|---|---|
| **H1** | Taşıt hareketi — kamera telafisi | Makro F1 + karışıklık matrisi | Aynı izler, **kamera telafisi kapalı** |
| **H2** | İniş uygunluğu | Yanlış uygun oranı + alanı bulma oranı | **Yalnız insan/taşıt tespiti** |
| **H3** | Konum kesintisi | Kesintide ortalama Öklid hatası + RMSE | Aynı odometri, ilk hizalama |
| **H4** | Referans eşleştirme | Yanlış kabul + IoU 0,25/0,50 | Aynı özellikler, **geometrik doğrulama kapalı** |

Slaytlar bu dördünü bitirme projesinden almış. Yani önceki analizim **yanlış gerekçeyle doğruydu**:
H1, H2, H4 gerçekten ölçülmemiş — ama "slayt değişemiyor" diye değil,
**vize raporunda danışmana söz verildiği için.** Bu çok daha bağlayıcı.

## Y1 kanıt vektörü de vize raporunda var

Vize raporu, birebir şu cümleyle:

> *"aynı kare için tespit güveni, arka plan dönüşüm desteği, bulanıklık ve iz kaybı gibi göstergeler
> **ortak kayıtta** birleştirilecektir. Bu kayıt hareket ve iniş kararlarında **eşik/ret davranışını**,
> odometride yeniden hizalama kararını ve referansta eşleşme kabulünü yönlendirecektir."*

Bu tarif **tam olarak Y1'dir.** Arkadaşının yazdığı `reliability/evidence.py` bunu uyguluyor.

## Y2 konformal — raporlarda geçmiyor, ama çelişmiyor

İki bitirme belgesinde de şu kelimeler **hiç geçmiyor:** konformal, risk kontrolü,
kalibrasyon, çekinme, güvenilirlik.

Y2 gerçekten **Endüstri 4.0 / TÜBİTAK araştırmasının katkısı.** Ama atılacak bir şey değil —
tam tersine, raporun **açık bıraktığı boşluğu** dolduruyor:

> Vize raporu *"göstergeler eşik/ret davranışını yönlendirecek"* diyor.
> **Eşiğin nasıl seçileceğini hiç söylemiyor.**

Konformal risk kontrolü tam o soruyu cevaplıyor: eşiği keyfî seçmek yerine istenen hata
oranından türetiyor ve sonlu örneklemde garanti veriyor.

### Savunmada söylenecek cümle

> *"Vize raporunda göstergelerin eşik ve ret davranışını yönlendireceğini yazmıştım, ama eşiği
> nasıl seçeceğimi belirtmemiştim. Konformal risk kontrolü o boşluğu dolduruyor: eşik keyfî
> değil, hedef hata oranından türetiliyor. Hedef %10 iken test kümesinde %7,3 ölçtüm."*

**Sonuç: araştırman boşa gitmedi, raporun eksiğini kapattı.**

---

# 2. 🔴 EN KRİTİK YENİ BULGU: 10 BAĞIMSIZ UÇUŞ ŞARTI

Vize raporu, H1–H4 için **kesin bir istatistik protokolü** taahhüt ediyor:

| Kural | Raporda yazan |
|---|---|
| Yeniden örnekleme | **Eşli bootstrap, 5.000 tekrar** |
| Gereken kayıt | **En az 10 bağımsız test uçuşu veya oturumu** |
| Çoklu karşılaştırma | **Bonferroni düzeltmesi** |
| Güven aralığı | **%98,75** |
| Bulgu sayılma koşulu | Farkın **alt sınırı sıfırın üzerinde** olacak |
| H2/H4 güvenlik freni | Olumlu örnekleri bulma oranı **5 puandan fazla düşerse** iyileşme sayılmaz |
| Yetersizse | *"Daha az bağımsız kayıt varsa sonuçlar **yalnız betimsel** verilecektir"* |

> `config/default.yaml` içinde zaten şu satır var:
> `confidence_level_corrected: 0.9875   # %98.75 (gereksinim raporu 3. bolum)`
> Yani kod bu protokolü baştan biliyor. Uygulanmamış olan **deney düzeni.**

## Bu, Gazebo'yu zorunlu yapıyor

Şu an elimizde **10 bağımsız havadan uçuş yok.** VisDrone durağan görüntüler, KITTI tek kısa
araç dizisi. On bağımsız oturumu üretebilecek tek şey **simülasyon.**

| Gazebo olmadan | Gazebo ile |
|---|---|
| H1–H4 "yalnız betimsel" | **Eşli bootstrap + Bonferroni, raporun söz verdiği gibi** |
| "10 kayıt bulunamadı" | 10+ bağımsız uçuş, aynı yörüngeler iki kolda |
| Danışmana eksik teslim | Protokol birebir uygulanmış |

> **Gazebo artık "isteğe bağlı" değil.** Önceki planda Kademe 3'teydi, oraya geri koymuştum;
> şimdi **Kademe 1'e çıkıyor.** Sen zaten yapalım demiştin — gerekçesi bu.

---

# 3. RAPORDA SÖZ VERİLİP YAPILMAYANLAR

Vize raporunu tarayınca, kodda karşılığı olmayan taahhütler çıktı:

| Taahhüt | Raporda nasıl geçiyor | Durum | Ne yapılacak |
|---|---|---|---|
| **ORB-SLAM3 monoküler** | "**Zorunlu çekirdek**", odometrinin başlangıç yöntemi | ✅ Gerekçesi yazıldı | Bırakılanlar tablosu: ölçek kurtarmayla 1,70 m |
| **Mid-Air** | "54 yörünge, 420.000+ kare, aşağı bakan kamera **kullanılacaktır**" | ✅ Gerekçesi yazıldı | Bırakılanlar tablosu; H3 benzetimle ölçüldü |
| **RIFT / termal–RGB** | "Zorunlu çekirdek: sınırlı RIFT deneyi"; LLVIP | ✅ Gerekçesi yazıldı (1 Ocak) | Bırakılanlar tablosu: ikinci sensör kapsam dışı |
| **UAVDT** | Başlangıç verisi olarak incelenecek | ✅ Gerekçesi yazıldı (1 Ocak) | Bırakılanlar tablosu + `veri_indirme_notlari.md` |
| **Makro F1** (hareket) | H1'in ana ölçütü | ✅ **Ölçüldü** | Telafili 1,000 / telafisiz 0,1602 → [h1](../h1_hareket_telafisi.md) |
| **Yanlış uygun oranı** | H2'nin ana ölçütü, paydası tanımlı | ✅ **Ölçüldü** | 0,7491 → 0,3139 → [h2](../h2_inis_uygunlugu.md) |
| **Yanlış kabul oranı** | H4'ün ana ölçütü, IoU 0,25 **ve** 0,50 | ✅ **Ölçüldü** | 0,0272 → 0,0039 → [h4](../h4_referans_esleme.md) |
| **2.250 karelik oturum, 60 dk** | Dönem sonu kabul ölçütü | 🟡 Kısmi | Uçtan uca koşu + süre ölçümü |
| **RT-DETR** | "Çekirdek tamamlanırsa sınırlı karşılaştırma" | ✅ Gerekçesi yazıldı (1 Ocak) | Koşul gerçekleşmedi; çözünürlük bulgusu da destekliyor |
| **SAHI parçalı çıkarım** | Çekirdek sonrası karşılaştırma | ✅ **Var** | `detection/tiling.py` |

> Bunların hepsi yapılmak zorunda değil. Ama **her biri ya yapılacak ya da raporda
> gerekçesiyle yazılacak.** Sessiz bırakılan taahhüt savunmada en kötü soruyu doğurur.

---

# 4. VİZE RAPORUNUN DOĞRULADIĞI İKİ ŞEY

## Donanım — zaten raporda yazılı

| Bileşen | Raporda | Benim ölçümüm |
|---|---|---|
| İşlemci | Intel Core i7-13700H | ✅ |
| Bellek | ~31,65 GiB | ✅ |
| **Ekran kartı** | **NVIDIA GeForce RTX 3050 6GB Laptop GPU** | ✅ sürücü 610.91 |

Yani "GPU'n var" bulgum yeni bir şey değil — **kendi raporunda yazıyor.** Eksik olan tek şey
CUDA'lı `torch` paketi.

## Proje bireysel

> *"Proje bireysel bitirme çalışması olarak yürütülecektir."*

Raporda böyle yazıyor. Arkadaşların çekilmesi bu yüzden **plana aykırı değil** — asıl düzen buydu.
Ama raporda başkasının yazdığı kodu kendi işin gibi sunamazsın. Teşekkür bölümü ya da
katkı notu gerekir; bunu danışmana sormak en temizi.

---

# 5. GÜNCELLENEN KADEME 1

| # | İş | Kim | Değişiklik |
|---|---|---|---|
| Z1 | Yedek + GitHub | ben | — |
| Z2 | CUDA'lı torch | ben | — |
| Z3 | VisDrone train + test-dev | ben | — |
| Z4 | Veriyi yeniden üret | ben | — |
| **Z5** | **Gazebo S1 — 10+ bağımsız uçuş** | sen+ben | 🔺 **Kademe 3'ten çıktı** |
| Z6 | **H1** = AB-11, Makro F1, telafi kapalı/açık | ben | ölçüt netleşti |
| Z7 | **H2** = yanlış uygun oranı, taban: yalnız tespit | ben | payda netleşti |
| Z8 | **H3** = kesintide Öklid hatası **+ RMSE ayrı** | ben | RMSE eklendi |
| Z9 | **H4** = yanlış kabul, **IoU 0,25 ve 0,50 ayrı** | ben | iki eşik eklendi |
| **Z10** | **Eşli bootstrap + Bonferroni, %98,75** | ben | 🆕 **raporun şartı** |
| Z11 | Y2'yi "raporun eşik boşluğunu dolduran yöntem" diye konumla | ben | 🆕 |
| Z12 | B'nin deneyleri → D1–D4 (ek kanıt) | ben | — |
| Z13 | Demo sayılarını düzelt | ben | — |
| Z14 | Yapılmayan taahhütlere gerekçe yaz | ben | 🆕 |
| Z15 | **Mid-Air başvurusu** | **sen** | 🔺 raporda adı geçiyor |
| Z16 | Rapor | **sen** | — |
| Z17 | Sunum provası | **sen** | — |

---

# 6. SIRA DEĞİŞTİ

```
GUN 1   Z1 yedek · Z2 GPU · Z3-Z4 veri        [ben]
        sen:  Z15 Mid-Air basvurusu (raporda sozu var)
        aksam: egitimler                       [makine]

GUN 2   Z5 GAZEBO S1  <- artik Kademe 1       [sen sifre, ben kurulum]
        K1 kurulum -> K2 kamera -> K3 yorunge

GUN 3   Z5 devam: K4 10+ bagimsiz ucus kaydi
        Z13 demo duzeltmesi

GUN 4   Z6 H1 (Makro F1)  ·  Z8 H3 (+RMSE)
GUN 5   Z7 H2  ·  Z9 H4 (IoU 0,25 + 0,50)
GUN 6   Z10 bootstrap + Bonferroni  ·  Z11 + Z12
GUN 7   Z14 gerekce belgeleri  ·  Kademe 2'ye gecis
GUN 8+  sen: RAPOR
```

---

# 7. ÖZET

1. **Araştırman boşa gitmedi.** H1–H4 zaten vize raporunda; Y1 de orada tarif edilmiş.
2. **Y2 konformal raporlarda yok ama çelişmiyor** — raporun açık bıraktığı
   "eşik nasıl seçilecek" sorusunu cevaplıyor. Eksiklik değil, katkı.
3. **Gazebo zorunlu oldu:** rapor 10 bağımsız uçuş + eşli bootstrap + Bonferroni söz veriyor,
   o kayıtları üretebilecek tek yol simülasyon.
4. **Ölçütler netleşti:** Makro F1, yanlış uygun oranı, Öklid + RMSE, yanlış kabul IoU 0,25/0,50.
5. **Raporda söz verilip yapılmayan 7 madde var** — her biri ya yapılacak ya gerekçelenecek.
