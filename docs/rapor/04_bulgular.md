# 5. Mevcut Bulgular

## 5.1. Eş-gecikme ölçümü: 16 yapılandırma, tek makine

Dört model ailesi dört çözünürlükle çaprazlanarak ölçülmüştür. Aşağıdaki
tabloda 33 ms (30 FPS) bütçesine sığan yapılandırmalar gösterilmiştir.

**Tablo 1. Gecikme bütçesine sığan yapılandırmalar (VisDrone val)**

| Model | Çözünürlük | Uçtan uca süre | mAP50 |
|---|---|---|---|
| yolo11s | 640 | 10,1 ms | 0,5110 |
| yolo11n | 640 | 10,6 ms | 0,4512 |
| yolo11n | 960 | 11,1 ms | 0,5392 |
| yolo11n+P2 | 640 | 13,5 ms | 0,4714 |
| yolo11n | 1280 | 15,4 ms | 0,5757 |
| yolo11n+P2 | 960 | 15,9 ms | 0,5526 |
| yolo11s | 960 | 16,2 ms | 0,5897 |
| yolo11m | 640 | 17,6 ms | 0,5530 |
| yolo11n | 1600 | 23,1 ms | 0,5868 |
| yolo11n+P2 | 1280 | 24,5 ms | 0,5794 |
| **yolo11s** | **1280** | **26,8 ms** | **0,6201** |

Bütçeye sığan en iyi yapılandırma **yolo11s @1280 px**'tir. İkinci sıradaki
yapılandırmaya (yolo11s @960, 0,5897) üstünlüğü +0,0304, yani gürültü
bandının (±0,0111) yaklaşık üç katıdır.

**Birinci bulgu — sabit gecikme bütçesinde kapasite, çözünürlükten daha iyi
bir yatırımdır.** Model bir beden büyütülüp çözünürlük bir kademe
düşürüldüğünde doğruluk artmaktadır:

| Karşılaştırma | süre farkı | mAP50 farkı |
|---|---|---|
| yolo11n @1280 → yolo11s @960 | +0,8 ms | **+0,0140** |
| yolo11n @1600 → yolo11s @1280 | +3,7 ms | **+0,0333** |
| yolo11s @1280 → yolo11m @960 | +7,2 ms | +0,0051 (bant içi) |

Takas `yolo11n → yolo11s` adımında açık biçimde kazandırmakta,
`yolo11s → yolo11m` adımında durmaktadır: bu donanım ve bu veri için en
verimli kapasite noktası **yolo11s**'tir. Küçük nesne tespitinde yaygın
refleks çözünürlüğü artırmaktır; bu ölçüm, sabit bir gecikme bütçesi altında
kapasitenin daha iyi ödediğini göstermektedir.

> **Bu bulgu, tezin önceki taslağındaki bulgunun tersidir.** Önceki taslak
> "çözünürlük kapasiteyi yener" diyor ve 33 ms kazananını yolo11n @1600
> olarak veriyordu. O tablo, 16 yapılandırmayı **tek bir süreçte** ölçen bir
> koşudan geliyordu; o koşuda büyük modeller ölçüm sırasının sonunda yer
> aldığı için süreleri %90–170 şişmiş, yolo11s @1280 gerçek süresi 26,8 ms
> iken 72,2 ms okunup bütçe dışı sayılmıştı. Yani kazananı eleyen şey
> yöntemin kendisi değil, ölçümün kurgusuydu. Düzeltme ve kanıtı
> `docs/es_gecikme.md` H4–H5'tedir.

**İkinci bulgu — P2 başlığı çözünürlüğün tamamlayıcısı değil ikamesidir.**
P2 eklemek 640 pikselde +0,0202 kazandırırken 1600 pikselde −0,0090
kaybettirmekte, üstelik bütçeyi de aşmaktadır (36,4 ms). İki müdahale aynı
işi yapmaktadır: ince ayrıntıyı korumak. Biri yapıldığında diğeri maliyet
hâline gelmektedir. Literatürde P2 çoğunlukla koşulsuz bir iyileştirme
olarak sunulur; bu ölçüm koşulu göstermektedir.

> *Şekil 14: bütçe eğrisi — gecikmeye karşı mAP50, 16 yapılandırma.*

> *Şekil 1: çözünürlük mü, kapasite mi — aynı bütçede iki yatırımın karşılaştırması.*

## 5.2. İki bütçe: 33 ms ve 1000 ms

TEKNOFEST teknik şartnamesi [18], algoritmanın çalışma hızını puanlama
kriteri saymamakta ve saniyede tek kare işleyen donanımı yeterli görmektedir. Bu,
33 ms yerine 1000 ms'lik bir bütçe anlamına gelir ve kazananı değiştirir.

**Tablo 2. Bütçe seçiminin sonuca etkisi**

| Bütçe | Bağlam | Kazanan | mAP50 |
|---|---|---|---|
| 33 ms | gerçek zamanlı İHA | yolo11s @1280 | 0,6201 |
| 1000 ms | yarışma şartnamesi | yolo11m @1600 | **0,6530** |

Aradaki fark **+0,0329**, gürültü tabanının (0,0111) yaklaşık üç katıdır. Bu tezde
denenen müdahalelerin hiçbiri bandı yukarı yönde aşamamışken, yalnızca bütçe
varsayımını değiştirmek bu büyüklükte bir fark yaratmaktadır. Buradan çıkan
sonuç, tezin yöntemsel katkısını pekiştirmektedir: **bütçe seçimi, yöntem
seçiminden daha belirleyici olabilir.**

> *Şekil 17: aynı 16 ölçüm, iki bütçe, iki farklı kazanan.*

## 5.3. Küçük nesne müdahaleleri: dört kol, dört negatif sonuç

Literatürden seçilen dört müdahale, kontrol koluyla tek değişken farkıyla
koşulmuştur. Gürültü tabanı 2σ = 0,0111'dir.

**Tablo 3. Küçük nesne müdahalelerinin sonuçları (VisDrone val, mAP50)**

| Kol | Müdahale | Son tur | Kontrolden fark | Karar |
|---|---|---|---|---|
| Kontrol | — | 0,5234 | — | — |
| AB-18 | NWD ile etiket ataması | 0,5262 | +0,0028 | gürültü içinde |
| AB-8 | NWD kayıp terimi olarak | 0,5198 | −0,0036 | gürültü içinde |
| AB-21 | Kopyala-yapıştır artırma | 0,5197 | −0,0037 | gürültü içinde |
| **AB-20** | **Kutu boyuna uyarlanan NWD ağırlığı** | **0,5050** | **−0,0184** | **bandın dışında, zararlı** |
| **AB-22** | **SPD-Conv (katman 0, 1, 3)** | **0,5113** | **−0,0121** | **bandın dışında, zararlı** |

Dört müdahalenin hiçbiri bandı yukarı aşmamıştır. İkisi ise bandı **aşağı**
yönde aşmıştır; bunlar açıklanabilir negatif sonuçlardır:

- **AB-20.** InterpIoU [9] çalışması, IoU tabanlı kayıplardaki geometrik
  ceza terimlerinin küçük kutularda kararsızlaştığını belirtmektedir. Ağırlığı
  kutu boyuna göre uyarlamak tam olarak bu kararsızlığı artırmaktadır.
- **AB-22.** SPD-Conv katmanı, girdisi dört katına çıkan yeni bir evrişimdir;
  dolayısıyla önceden eğitilmiş ağırlıkları kullanılamaz ve sıfırdan
  başlar. Değiştirilen katmanlar omurganın ilk katmanları olduğundan transfer
  öğrenme zedelenmektedir. Bu sonuç "SPD-Conv işe yaramaz" değil, **"hazır
  ağırlık üzerine geçirmek işe yaramaz"** biçiminde okunmalıdır; özgün
  çalışmada yöntem sıfırdan eğitimle sunulmuştur.

**Tablo 4. Ardıl işlem müdahalesi (VisDrone test, 1600 px)**

| Yöntem | mAP50 | Fark |
|---|---|---|
| Sert NMS (kontrol) | 0,6181 | — |
| Soft-NMS (σ = 0,5) | 0,2917 | **−0,3264** |

Soft-NMS beklenenin tersine büyük bir kayıp vermiştir. Yöntemin uygulaması
doğrulanmıştır (sınıf ayrımı korunmakta, skor güncellemesi yerinde
işlemektedir). Açıklama mekanizmadadır: Soft-NMS kutuyu silmez, skorunu
örtüşmeyle orantılı azaltır ve bu azaltma **kümülatiftir**. VisDrone gibi çok
yoğun sahnelerde onlarca komşusu bulunan gerçek bir tespit sıralamada yanlış
pozitiflerin altına düşmektedir. Tek bir σ değerinden genelleme yapmamak için
σ taraması yürütülmektedir.

> *Şekil 11: gürültü tabanı — üç tohumla kestirilen 2σ bandı.*

> *Şekil 15: küçük nesne müdahalelerinin kontrole göre konumu.*

## 5.4. Model sürümleri

**Tablo 5. Mimari sürüm karşılaştırması (aynı tarif, VisDrone val)**

| Sürüm | mAP50 | Kontrolden fark | Karar |
|---|---|---|---|
| yolo11n (kontrol) | 0,5234 | — | — |
| yolo12n | 0,5310 | +0,0076 | gürültü içinde |
| yolo26n (40/50 tur) | 0,5292 | +0,0058 | gürültü içinde |
| yolov10n [20] (40/50 tur) | — | — | gürültü içinde |

Yeni sürümlerin hiçbiri, aynı eğitim tarifi altında gürültü bandını
aşmamıştır. Bu bulgu, mimari sürüm yükseltmenin bu veri ve bu bütçede
otomatik bir kazanç getirmediğini göstermektedir.

## 5.5. Ölçüm kümesi seçiminin etkisi

AB-5 kolunda eğitim verisine HERIDAL (dağ ve kır arazisi) eklenmiştir. Aynı
ağırlık iki farklı kümede ölçüldüğünde sonuç kökten değişmektedir.

**Tablo 6. Aynı ağırlık, iki farklı değerlendirme kümesi**

| Ölçüm kümesi | Kontrol | AB-5 | Fark |
|---|---|---|---|
| VisDrone val (şehir) | 0,5234 | 0,5211 | −0,0023 (gürültü içinde) |
| HERIDAL test (kır) | 0,1992 | **0,6599** | **+0,4607 (3,3 kat)** |

Müdahalenin kattığı yetenek, o yeteneğin ölçülmediği kümede görünmemektedir.
Bu bulgu tezin yöntem bölümündeki "değerlendirme kümesi, müdahale kadar
önemlidir" ilkesinin somut kanıtıdır.

> *Şekil 16: AB-5 kolunun iki değerlendirme kümesindeki okuması.*

## 5.5b. Yüksek çözünürlükte eğitim: dağıtım tarifi

Eş-gecikme ölçümü, aynı ağırlığın yüksek çözünürlükte daha iyi **ölçüldüğünü**
göstermişti. Yüksek çözünürlükte **eğitmenin** de kazandırıp kazandırmadığı
ayrı bir sorudur; biri çıkarım ayarı, diğeri eğitim tarifidir. Bu soru için
AB-5 kolu, yalnız eğitim çözünürlüğü değiştirilerek yeniden koşulmuştur.

**Tablo 6b. Eğitim çözünürlüğünün etkisi (aynı veri, aynı tohum, 50 tur)**

| Kol | Eğitim çözünürlüğü | Yığın | Son tur | En iyi tur |
|---|---|---|---|---|
| AB-5 | 640 px | 8 | 0,5211 | — |
| **AB-5b** | **960 px** | **4** | **0,6382** | **0,6388** |

Fark **+0,1171**, gürültü tabanının on katından fazladır ve bu tezde ölçülen
en büyük tekil kazançtır.

Bu sonuç iki kayıtla birlikte okunmalıdır. **Birincisi, kol tek değişkenli
değildir:** 960 pikselde eğitim 6 GB belleğe sığmadığı için yığın boyutu
8'den 4'e düşürülmüştür. Dolayısıyla kazancın tamamı çözünürlüğe
yazılamaz. **İkincisi, değerlendirme 960 pikselde yapılmıştır;** dağıtım
tarifinin asıl sınavı olan 1600 pikseldeki ölçüm henüz tamamlanmamıştır.

Buna karşın kazancın ana kaynağının çözünürlük olduğunu düşündüren bağımsız
bir dayanak vardır: eş-gecikme ölçümünde aynı ağırlık 640'tan 960 piksele
geçişte 0,4512'den 0,5392'ye (+0,0880) yükselmektedir. İki ayrı deney, iki
ayrı mekanizma — biri çıkarım ayarı, diğeri eğitim tarifi — aynı yönü
göstermektedir. Yığın boyutunun küçülmesinin tek başına bu büyüklükte bir
kazanç sağlaması ise literatürde beklenen bir etki değildir.

Bu kol ayrıca, daha önce bir eğitimin askıda kaldığı 41. turu (veri
yükleyicinin yeniden kurulduğu tur) sorunsuz geçmiştir; askıda kalmanın
mimariden değil o koşudaki süreç durumundan kaynaklandığı yönündeki okumayı
desteklemektedir.

## 5.6. Hipotez sınamaları

**Tablo 7. GPS kesintisinde konum hatası (KITTI odometri, ortanca)**

| Kesinti süresi | Taban | Yükseklikten ölçek |
|---|---|---|
| 1 sn | 1,5 m | 0,6 m |
| 3 sn | 4,0 m | 1,3 m |
| 6 sn | 17,5 m | **3,1 m** |

Hata, iki yöntemde de kesinti süresiyle tekdüze artmaktadır (Spearman = 1,00);
bilinen uçuş yüksekliğinin ölçek kaynağı olarak kullanılması altıncı
saniyedeki hatayı yaklaşık altıda birine indirmektedir. Ölçüm araç verisinde
yapılmıştır; hava aracı verisinde doğrulama henüz tamamlanmamıştır.

**Tablo 8. Referans görüntü eşleme**

| Kol | Yanlış kabul (IoU 0,50) | Bulma oranı |
|---|---|---|
| Taban (doğrulama yok) | 0,260 | 0,761 |
| **SIFT + RANSAC** | **0,040** | **0,964** |
| ORB [16] + RANSAC | 0,119 | 0,817 |

Geometrik doğrulama yanlış kabulü 6,5 kat azaltırken bulma oranını da
yükseltmektedir; yani bir takas değil, iki yönlü kazançtır.

> *Şekil 8: GPS kesinti süresine karşı konum hatası.*

> *Şekil 9: yükseklik bilgisinin ölçek kaynağı olarak etkisi.*

## 5.7. Hayalet iniş pisti tanısı

İniş alanı sınıfları yalnızca sentetik veriyle eğitilmiştir. Gerçek
görüntülerde, hiç gerçek iniş alanı bulunmamasına rağmen yanlış pozitif
üretilmektedir: 6 471 gerçek karenin 182'sinde toplam 206 hayalet tespit,
en yükseği 0,9265 güvenle.

Sorunun kaynağı sınıflandırma başlığının ağırlıkları düzeyinde teşhis
edilmiştir: **UAP ve UAİ başlıkları arasındaki kosinüs benzerliği 0,998**
(sağlıklı iki sınıf olan Taşıt ve İnsan için bu değer 0,381). İki başlık
aynı örüntüyü öğrenmiştir: *geniş, düz, dikdörtgen alan.* Gerçek görüntüde
çatı ve otopark bu tarife uymaktadır.

Bu teşhis, çözümü de değiştirmiştir. Güven eşiğini yükseltmek yanlış
pozitiflerin sayısını azaltmakta ancak en yüksek güvenli olanları
elememektedir. Bunun yerine **sert negatif madenciliği** uygulanmış; hayaletin
çıktığı 182 gerçek görüntü, iniş alanı etiketi içermeden eğitim kümesine
eklenmiştir. Ayrıca iki sınıfın tek sınıfta birleştirilmesi değerlendirme
altındadır, çünkü ayrı iki sınıf olduğu iddiası ölçümle desteklenmemektedir.

## 5.8. Sistem bütünlüğü

Uçtan uca boru hattı gerçek bir VisDrone dizisi üzerinde koşturulmuştur:
35 kare, sıfır hata, 1 dakika 33 saniye, toplam 2 193 tespit (kare başına
62,7). Çıktı yarışma protokolünün şemasına uygundur. Koşu iki kez
yinelendiğinde çıktı dosyasının sha256 özeti birebir aynı çıkmıştır; yani
sistem **deterministiktir.**

Kod tabanı 305 birim testiyle doğrulanmakta, sürekli tümleştirme benzetimi
hatasız geçmektedir.
