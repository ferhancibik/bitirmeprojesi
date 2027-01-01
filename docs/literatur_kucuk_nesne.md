# Literatür taraması: hava aracı görüntülerinde küçük insan tespiti

**Son güncelleme:** 1 Ocak 2027. Yeni tarama yapıldığında bu dosyaya eklenir.

Bu tarama rastgele yapılmadı. 1 Ocak 2027'de kendi test kümemizde ölçtüğümüz şu
tablo yüzünden yapıldı:

| Sınıf | Küçük (<32²) | Orta (32²–96²) | Büyük (>96²) |
|---|---|---|---|
| Taşıt | 0,673 | 0,857 | 0,862 |
| İnsan | **0,284** | 0,697 | 0,878 |

İnsan kutularının %90'ı (18.809/20.999) küçük kovada. Yani sistemin İnsan
recall'unun 0,359'da kalması bir sınıf sorunu değil, bir **ölçek** sorunu.
Aşağıdaki tarama "küçük nesneyi daha iyi nasıl buluruz?" sorusuna odaklanır.

---

## 1. Sorunun literatürdeki tanımı

Küçük nesne tespiti ayrı bir alt alan olarak çalışılıyor ve iki temel zorluk
tekrar tekrar aynı şekilde tanımlanıyor:

1. **Özellik haritası çözünürlüğü.** Evrişim ağları aşağı örnekledikçe küçük
   nesne birkaç pikselden bir piksel altına iner; derin katmanlarda sinyali
   kalmaz.
2. **IoU'nun konum kaymasına aşırı duyarlılığı.** Küçük kutularda birkaç
   piksellik kayma IoU'yu uçuruyor. [NWD makalesi](https://arxiv.org/pdf/2110.13389)
   bunu şöyle niceliyor: çok küçük bir hedefte küçük bir kayma IoU'yu 0,39'dan
   0,14'e düşürüyor. Bu, eğitim sırasında etiket ataması bozulduğu için
   doğrudan öğrenmeyi sakatlıyor.

İkinci madde bizim için önemli, çünkü bizim sorunumuz da tam olarak bu kovada.

## 2. Yöntem aileleri

### (a) Çıkarım anında dilimleme — SAHI

Büyük kareyi örtüşen parçalara bölüp her parçada dedektörü ayrı çalıştırmak.
Nesne, parçanın içinde göreli olarak büyüdüğü için yakalanıyor.

- Kazanç: recall'da ciddi artış, **model parametresi değişmeden**.
- Bedel: her parça için ayrı ileri geçiş, yani süre kat kat artıyor.

**Bizim için değerlendirme — tahmin etmedik, ÖLÇTÜK; sonra ölçümün kendisini
de düzelttik.** Bu satırda önce "SAHI bütçeyi öldürür" yazmıştık; akıl
yürütmeydi, ölçüm değildi. Ölçülünce iş bununla da bitmedi: ilk
karşılaştırma **adil değildi** ve bunu kendi sonucumuzu beğendikten sonra
fark ettik.

İlk koşuda SAHI'ye `image_size` verilmemişti, yani model varsayılanı olan
640'ta çalıştı; bizim dedektörümüz ise her pencereyi 1600'de işliyordu.
Yani kendi kodumuza yüksek çözünürlük, kütüphaneye düşük çözünürlük
vermiştik. Eşitleyip tekrarlandı. Üç ayar da burada:

| Kol | Süre | Recall | Tabana göre |
|---|---|---|---|
| Dilimleme yok (sistem varsayılanı) | 387 ms | 0,545 | — |
| SAHI, 640 dilim @640 (kütüphanenin varsayılanı) | 1.591 ms | 0,601 | +0,056 (×3,3) |
| SAHI, 640 dilim @1600 (bizimkiyle eşit) | 3.632 ms | 0,573 | +0,028 (×9,4) |
| **FR_006, 2×2 @1600 (kendi kodumuz)** | **1.163 ms** | **0,637** | **+0,092 (×3,1)** |

**Eşitleme SAHI'yi iyileştirmedi, kötüleştirdi** — bu da kendi başına bir
bulgu. 640'lık bir dilimi 1600'e büyütmek yeni bilgi getirmiyor, yalnız
hesap yakıyor; üstelik model nesneleri alışmadığı bir ölçekte gördüğü için
recall 0,601'den 0,573'e düşüyor. Bu, projenin "çözünürlük kapasiteyi yener"
bulgusunun sınırını gösteriyor: kazanç **gerçek** çözünürlükten geliyor,
büyütmeden değil.

**Karar: SAHI entegre edilmedi.** Kendi FR_006 uygulamamız iki ayarın
ikisini de hem recall'da hem süre tarafında geçiyor (+0,092 / ×3,1'e karşı
en iyi SAHI +0,056 / ×3,3). Yeni bağımlılığın karşılığı yok.

**Ama bu bir kütüphane katkısı değildir ve raporda öyle yazılmayacak.**
Tek veri kümesi, tek model, 40 görüntü. İki yöntem aynı şeyi yapıyor
(parçala, çıkar, IoU ile birleştir); fark algoritmada değil parça
geometrisi ve pencere başına çözünürlükte. Savunulabilir cümle şudur:
*bu veri kümesinde, bu modelde, bu ayarlarla kendi yapılandırmamız daha iyi
sonuç verdi.*

*Süre notu:* mutlak süreler eş zamanlı GPU eğitimi yüzünden şişkin; taban
başka koşulda 273 ms ölçülmüştü. Geçerli olan **oran**, çünkü bütün kollar
aynı yük altında ölçüldü.

### (b) Kayıp fonksiyonu ve etiket ataması — NWD

[Normalized Gaussian Wasserstein Distance](https://arxiv.org/pdf/2110.13389)
her kutuyu iki boyutlu Gauss dağılımı gibi ele alıp dağılımları karşılaştırıyor;
böylece IoU'nun küçük kutulardaki kırılganlığından kurtuluyor.

Pratikte IoU'nun yerine değil, **yanına** ağırlıklı toplamla ekleniyor
([RFWNet](https://arxiv.org/pdf/2503.00545) bunu CIoU ile birleştiriyor).
Benzer bir çizgide [Similarity Distance-Based Label
Assignment](https://arxiv.org/pdf/2407.02394) etiket atamasını değiştiriyor.

**Bizim için değerlendirme:** Bu ailenin en çekici yanı **çıkarım maliyetinin
sıfır olması** — yalnızca eğitim değişiyor, model ve süre aynı kalıyor.
Bizim darboğazımız CPU süresi olduğu için bu, SAHI'den daha uygun.
NWD'deki `C` sabiti veri kümesine göre ayarlanmak zorunda.

### (c) Mimari — yüksek çözünürlüklü özellik

[SSPNet](https://www.researchgate.net/publication/353049423_SSPNet_Scale_Selection_Pyramid_Network_for_Tiny_Person_Detection_from_UAV_Images)
(2021) minik insan tespiti için ölçek seçimi piramidi öneriyor: Bağlam Dikkat,
Ölçek Zenginleştirme ve Ölçek Seçim modülleri. TinyPerson ve Tiny CityPersons
üzerinde ölçülmüş. Aynı çizgide daha yeni bir iş, transformer tabanlı
dedektörlerde [atılan yüksek çözünürlüklü özelliği geri
getiriyor](https://arxiv.org/pdf/2611.07994).

**Bizim için değerlendirme — ve burada kendi ölçümümüz literatüre bir not
düşüyor.** Bu ailenin YOLO'daki karşılığı P2 başlığıdır (stride 4) ve biz
denedik:

| Ayar | mAP50 | CPU süresi |
|---|---|---|
| YOLO11n @640 | 0,451 | 32 ms |
| YOLO11n + P2 @640 | 0,471 | 47 ms |
| YOLO11n @1280 | 0,576 | 85 ms |
| YOLO11n + P2 @1280 | 0,579 | 143 ms |

P2, 640'ta +0,020 kazandırıyor ama **girdi çözünürlüğü yükseldiğinde kazanç
+0,003'e düşüyor**, süre ise neredeyse iki katına çıkıyor. Yani yüksek
çözünürlüklü özelliği mimariden eklemek ile girdiyi büyütmek **aynı işi
yapıyor** ve ikisini üst üste koymak ödemeye değmiyor. Literatürde P2/yüksek
çözünürlük önerileri genellikle sabit girdi boyutunda ölçüldüğü için bu takas
açıkça görünmüyor.

### (d) Süper çözünürlük

Girdiyi veya özellik haritasını yapay olarak büyütmek. Literatürde
inceleniyor ama ek bir ağ demek, yani CPU bütçemize ağır geliyor. Bu projede
denenmedi, gerekçesi budur.

### (e) Veri

En risksiz yol: daha fazla ve daha uygun veri. Bizde HERIDAL (arama-kurtarma,
yalnız insan sınıfı) bu amaçla hazırlandı — AB-5 deneyi.

## 3. Veri kümeleri

| Küme | Ne | Lisans / erişim | Bizim için |
|---|---|---|---|
| **TinyPerson** | denizde minik insan, 1920×1080; küçük nesne için kurulmuş ilk kıyas kümesi | indirme adresi doğrulanamadı | en uygun kıyas, erişim araştırılmalı |
| **SeaPerson** (TinyPersonV2) | TinyPerson'ın ~7 katı görüntü | — | büyük, muhtemelen gereksiz |
| **AI-TOD** | hava görüntülerinde minik nesne | CC BY-NC-SA 4.0; xView + sentez aracı gerekiyor | akademik kullanım uygun, kurulum zahmetli |
| **AI-TOD-v2** | düzeltilmiş sürüm, Hugging Face'te | ticari olmayan araştırma | daha kolay erişim |
| **SODA-A** | 2.513 hava görüntüsü, 872.069 yönlü kutu | doğrulanamadı | yönlü kutu bizim şemamıza uymuyor |
| **HERIDAL** | arama-kurtarma, insan | CC BY 3.0, indirildi | **kullanılıyor (AB-5)** |
| **SeaDronesSee / AFO** | deniz arama-kurtarma | — | alan bizden uzak |
| **RGBTDronePerson** | RGB + termal insan | — | termal kameramız yok |
| **Manipal-UAV** | İHA RGB, küçük insan | — | aday |

Kaynak taramaları: [hava görüntülerinde küçük nesne tespiti
derlemesi (2025)](https://link.springer.com/article/10.1007/s10462-025-11150-9),
[arama-kurtarma için hava aracından insan tespiti derlemesi
(2025)](https://spj.science.org/doi/10.34133/remotesensing.0474),
[denizde arama-kurtarma derlemesi](https://arxiv.org/html/2411.07649v2),
[ölçüt tabanlı denetim, TinyPerson sonuçlarıyla](https://www.mdpi.com/2073-431x/15/11/744).

## 4. Bu taramadan çıkan sonraki iş

Önceliklendirme, bizim darboğazımıza (CPU süresi) göre:

1. **NWD kaybı (AB-8 adayı).** Çıkarım maliyeti sıfır, yalnız eğitim değişir.
   Literatürdeki en uygun eşleşme. ~70 dakikalık bir eğitim.
2. **Seçici dilimleme.** Tam kare dilimleme ölçüldü: kendi FR_006
   kodumuzla +0,092 recall, 3,1 kat süre. Yalnız ilgi bölgesinde
   uygulanırsa bedel karenin küçük bir kısmına düşer. Çıkarım hattında yeni
   kod demek, sunuma bir hafta kala risk taşıyor. SAHI gerekmiyor.
3. **TinyPerson erişimi.** Kıyas kümesi olarak değerli, erişimi araştırılmalı.
4. Süper çözünürlük ve ağır mimari değişiklikleri: bu bütçede dışarıda.

---

## Tarama 3 — Etiket atama (1 Ocak 2027 gecesi)

**Neden bu tarama.** Ölçtüğümüz en zayıf sayı İnsan küçük kovada recall **0,284**
(orta kovada 0,697). Ve İnsan kutularının **%90'ı (18.809/20.999) küçük kovada.**
Yani sistemin asıl zaafı tek bir yerde toplanmış. Önceki taramalar çözünürlük ve
dilimlemeye bakmıştı; bu tarama "kutu zaten bulunamıyorsa kayıp fonksiyonu neyi
düzeltiyor" sorusunu sordu.

**Sorgular.** (ikisi de genişletilmiş arama)
1. `tiny person detection aerial images state of the art 2026 label assignment small object`
2. `YOLO task aligned assigner TaskAlignedAssigner NWD Wasserstein small object replace IoU metric`

**Bulunanlar.**

| Çalışma | Yer | Ne diyor | Bize ne |
|---|---|---|---|
| NWD-RKA (Xia ve ark.) | ISPRS 2022 | IoU tabanlı atama küçük nesnede çöküyor; NWD + sıralama tabanlı atama | Ana dayanak |
| CASA-Net | MDPI Remote Sensing 2026 | Küçük hedefe asgari sayıda pozitif çapa garantisi | En yeni; fikri aldık |
| DroneScan-YOLO | 2025 | SAL-NWD: ağırlık nesne alanıyla **ters** orantılı | AB-20'nin tohumu |
| CoSWA-YOLOv12 | 2025 | CIoU/NWD karışımı, GT boyutuna göre ağırlık | AB-20'nin tohumu |
| GS-YOLO | 2025 | Ağırlığı veri kümesindeki küçük hedef oranından türetiyor | Bizde o oran ölçüldü: %90 |
| MA-YOLO | 2025 | YOLO11n atayıcısını miras alıyor; topk=10, α=0,5, β=6,0 | Ayar aralığı |
| VisDrone/YOLOv8 çalışması | 2024 | topk 10 → 5 küçük nesnede kazandırmış | AB-19 |

**Sentez — ve bunun AB-8'i nasıl değiştirdiği.** Literatürün ortak noktası şu:
darboğaz kayıp fonksiyonunda değil, **atamada.** Kayıp fonksiyonu ancak kutu
*pozitif örnek seçildikten sonra* devreye girer. Küçük nesne hiç pozitif örnek
alamıyorsa hiçbir kayıp onu kurtaramaz. Bu, kuyruktaki AB-8'i (NWD'yi yalnız
`BboxLoss`'a koyan kol) yanlış yapmaz ama **sorunun yalnız alt yarısına**
dokunduğunu gösterir.

**Mekanizma kodda doğrulandı** (ultralytics 8.4.239, `utils/tal.py`):

    align_metric = skor^alpha * IoU^beta,    alpha = 0,5,  beta = 6,0

IoU **altıncı kuvvette**. Ölçülen İnsan kutusu 640 pikselde ortalama 11,3 piksel
(Taşıt 22,2; tüm kutular 18,8 — `runs/degerlendirme/kutu_boyutlari.npy`).
Böyle bir kutuda 5 piksel kayma:

| | benzerlik | atama ölçütü (^6) |
|---|---|---|
| saf CIoU | 0,077 | 2,1 × 10⁻⁷ |
| CIoU+NWD karışımı (0,5) | 0,382 | 3,1 × 10⁻³ |

Yaklaşık **15.000 kat**. Aday pratikte sıfırdan yarışabilir hâle geliyor.
Bkz. `docs/sekiller/sekil10_atayici_mekanizmasi.png`.

**Kurulan deneyler.**

- **AB-18** — NWD'yi `TaskAlignedAssigner.iou_calculation`'a koymak.
  Tek ve temiz müdahale noktası; `pair_overlaps` oradan geçiyor.
  C sabiti **ölçüldü, tahmin edilmedi**: atayıcıya kutular piksel biriminde
  gelir (`pred_bboxes * stride_tensor`), `BboxLoss`'taki stride biriminden
  farklıdır — o yüzden C = 18,83 (veri kümesi ortalaması), kayıptaki C = 2,0 değil.
  `scripts/train_nwd_atayici.py`
- **AB-19** — atayıcı `topk` 10 → 5.
- **AB-20** — boyuta göre uyarlanan NWD/CIoU ağırlığı; ölçülen %90 küçük
  oranımızdan türetilir. Özgün kısım burada: literatürdeki ağırlıklar ya sabit
  ya GT alanından; biz kendi veri kümemizin ölçülen dağılımından türeteceğiz.

AB-18 ile AB-8 birlikte koşunca **"NWD nereye konmalı: atamaya mı, kayba mı?"**
sorusunun ölçülmüş yanıtı elimizde olacak. Tek başına hiçbiri bunu söylemiyor.

**Sessiz başarısızlığa karşı.** `train_nwd_atayici.py` yamanın tuttuğunu
eğitimden **önce** sınıf adından doğrular, tutmazsa 2 koduyla durur; ayrıca
`iou_calculation` hiç çağrılmadıysa sonunda uyarır. Bu gece bir kez sahte
"sonuç" üretme riski yaşandı (Ultralytics'in iç içe çıktı yolu), bir daha olmasın.

---

## Tarama 4 — Sayılarımız literatüre göre nerede duruyor?

**Neden bu tarama.** Jürinin soracağı kaçınılmaz soru: *"İnsan'da 0,1965
iyi bir sayı mı?"* Tek başına bakıldığında kötü görünür. Bağlamı olmadan
savunulamaz.

**Sorgu:** `VisDrone pedestrian person class AP small object YOLO reported
results benchmark comparison 2025` (genişletilmiş arama)

**Bulunanlar ve sayıları.**

| Kaynak | Ne bildiriyor |
|---|---|
| SF-YOLO, IET Image Processing 2025 (hakemli) | pedestrian mAP50 %32,8; People %23,6. **YOLOv8n tabanı: pedestrian %24,1, People %13,7** |
| YOLOv12 tabanlı çerçeve (PMC) | Pedestrian 68,80; Person 55,0 — ölçüt ve bölme belirtilmemiş |
| HuggingFace yolo26 kartları | biri pedestrian 36,78 / people 21,58; diğeri 65,63 / 51,64 — aynı aileden iki kart, iki farklı dünya |
| Çözünürlük çalışması (GitHub) | çözünürlük iki katına çıkınca en küçük sınıflarda en büyük kazanç (pedestrian +%78, people +%85) |

**Bizim yerimiz.** İnsan sınıfımız VisDrone'un `pedestrian` ve `people`
sınıflarının **birleşimi**. Test-dev'de mAP50 **0,1965**. SF-YOLO'nun
YOLOv8n tabanı bu iki sınıfta %24,1 ve %13,7 veriyor; birleşik bir sınıfın
ikisinin arasına düşmesi beklenir — **0,1965 tam oraya düşüyor.**

Yani: sayı düşük, ama bu veri kümesinde bir nano-model için **beklenen
aralıkta.** Zaaf bizim hattımıza özgü bir kusur değil; VisDrone'da insan
sınıfı herkes için zor. SF-YOLO gibi özel mimariler %32,8'e çıkıyor ve
bunu ağır mimari değişiklikleriyle yapıyor.

**Ve bu tam olarak AB-18/AB-20/AB-21'in saldırdığı yer.** Çözünürlük
çalışmasının bulgusu da bizimkiyle uyuşuyor: en küçük sınıflarda en büyük
kazanç. Biz çözünürlüğü zaten 1600'e çıkarmıştık (AB-1); şimdi atama ve
veri tarafını deniyoruz.

**Kıyas sınırları — rapora mutlaka yazılacak.** Bu tablodaki sayılar
birbiriyle bile kıyaslanamaz, bizimkiyle de tam kıyaslanamaz:
- kimi `val`, kimi `test-dev` bildiriyor (test-dev daha zordur)
- kimi mAP@0,5, kimi mAP@0,5:0,95
- kimi `pedestrian` ile `people`yi ayrı, kimi birleşik veriyor
- bizim sınıf şemamız 4 sınıfa indirgenmiş, onlarınki 10 sınıf

Bu yüzden karşılaştırma **sıralama değil, büyüklük mertebesi** düzeyinde
okunmalı: "aynı mertebede miyiz?" sorusuna evet diyebiliriz, "daha iyiyiz"
ya da "daha kötüyüz" diyemeyiz. Hakemli tek sağlam referans SF-YOLO;
diğerleri model kartı ya da öğrenci çalışması.

---

# Tarama 5 — "denenmemiş yeni yöntemler" (1 Ocak 2027)

**Neden bu tarama.** İlk dört taramadan sonra denediğimiz her şey tek bir
eksende toplanmıştı: **atama/kayıp geometrisi** (NWD'nin üç varyantı) ve
**veri** (kopyala-yapıştır, HERIDAL). Dördü de VisDrone'da gürültü bandını
aşmadı. Aynı ekseni beşinci kez denemek yerine literatürün son iki yılına
bakıp **başka eksenler** arandı.

## Bulunanlar

### Atama ekseni (bizim AB-18/20/8 ile aynı eksen)
| Yöntem | Kaynak | Fikir |
|---|---|---|
| RFLA | ECCV 2022 | Gauss **alıcı alanı** üzerinden hiyerarşik atama |
| NWD-RKA | — | Kutuyu 2B Gauss kabul edip sıralama ataması (bizim AB-18) |
| DALA | CAAI Trans. Intel. Tech. 2026 | Nesne başına **pozitif örnek sayısını** oranla seçmek |
| E-STAL / CASA-Net | MDPI Remote Sensing 2026 | YOLOv26'nın STAL'ı üzerine UAV'ye özgü atama |
| OTA-E (FO-YOLO) | J. Supercomputing 2025 | **Optimal taşıma** + EIoU ataması |

### Mimari ekseni — *bizde hiç denenmedi*
| Yöntem | Kaynak | Fikir |
|---|---|---|
| **SPD-Conv** | ECML PKDD 2022, 2025 takipleri | Stride'lı conv ve havuzlamayı tamamen kaldır; **uzayı kanala taşı** (space-to-depth), sonra stride'sız conv. Gerekçe: stride'lı indirgeme ince ayrıntıyı yok ediyor, ve kayıp en çok küçük nesnede acıtıyor |
| CPD-FCOS | MDPI RS 2026 | Ölçek-yalıtılmış P2 yolu |
| H2-DETR | 2026 | Hiyerarşik hibrit transformer |

### Kayıp geometrisi ekseni
| Yöntem | Kaynak | Fikir |
|---|---|---|
| **Shape-IoU** | arXiv 2312.17663 | Kutunun **şekli ve ölçeği** ağırlıklandırılır; yazarları küçük nesne için Shape-NWD de öneriyor |
| InterpIoU | arXiv 2507.12420 | *"IoU kayıplarındaki geometrik ceza terimleri küçük kutularda kararsızlaşıyor"* — aradeğerleme tabanlı çözüm |
| Inner-IoU, MPDIoU | 2023–2024 | Yardımcı kutu / köşe mesafesi |
| Wise-IoU v3 | 2026 | Gürültülü etikete dayanıklılık |

## Bu taramanın bize söylediği iki şey

**1. InterpIoU bizim AB-20 bulgumuzu bağımsız olarak doğruluyor.** Biz NWD
ağırlığını kutu boyuna göre uyarlayınca (AB-20) sonucun **kötüleştiğini**
ölçtük (−0,0184). InterpIoU'nun çıkış noktası tam olarak bu: küçük kutularda
geometrik ceza terimleri kararsız. Kendi negatif sonucumuzun literatürde
karşılığı var — rapora bu şekilde yazılacak, çünkü negatif sonucu *açıklanmış*
bir negatif sonuç yapıyor.

**2. Eş-gecikme çerçevemiz literatürde işaret edilen bir boşluğa denk
geliyor.** Taramada tekrar eden şikâyet: yayımlanan gecikme sayıları donanım,
kuantizasyon ve çözme ayarına göre öyle değişiyor ki karşılaştırılamıyor
(aynı modelin bir NPU kartında 72,9 ms, başka bir ayarda 602,8 ms ölçüldüğü
bir örnek var). Bir 2026 çalışması da UAV kenar tespitinin **"dağıtım odaklı,
başarımı donanım maliyetine bağlayan bir analiz"** gerektirdiğini yazıyor.
Bizim yaptığımız tam olarak bu: 16 (model, çözünürlük) çifti, **tek makinede,
uçtan uca, aynı boru hattıyla.** Özgün değer iddiamız burada.

## Seçim: ne denenecek, ne denenmeyecek

Ölçüt: (a) bizim **ölçülmüş** bir bulgumuzla bağlantılı mı, (b) 6 GB GPU ve
kalan bir haftaya sığıyor mu, (c) denediğimiz eksenin tekrarı mı.

### Denenecek

| # | Yöntem | Neden bu |
|---|---|---|
| **AB-22** | **SPD-Conv** | **Tamamen yeni eksen.** Üstelik bizim en güçlü bulgumuzla doğrudan bağlantılı: "parayı kapasiteye değil çözünürlüğe harca" dedik, SPD-Conv ise *"indirgerken bilgi kaybetme"* diyor — yani düşük çözünürlükte yüksek çözünürlük etkisi vadediyor. **Özgün soru:** eş-gecikme altında SPD-Conv, çözünürlük artışının ucuz ikamesi mi? Literatür SPD-Conv'u hep sabit çözünürlükte ölçmüş, gecikme bütçesi altında değil |
| **AB-23** | **Shape-IoU** | Kayıp ekseninde küçük nesne için en doğrudan kanıtı olan yöntem; uygulaması tek fonksiyon |
| **AB-24** | **Soft-NMS** | **Eğitim gerektirmiyor** — saatler değil dakikalar. VisDrone kalabalık sahne, sert NMS komşu küçük nesneyi siliyor olabilir |
| **AB-25** | **Sert negatif madenciliği** | Ölçülmüş bir arızayı (hayalet iniş pisti) doğrudan hedefliyor; `docs/uap_uai_hayalet_tanisi.md` |

### Denenmeyecek (gerekçeli)

| Yöntem | Neden değil |
|---|---|
| RFLA | Atama ekseni — orada üç varyant (AB-18/20/8) denendi, hiçbiri bandı aşmadı. Dördüncü deneme için beklenti düşük. **Kuyruğun sonuna kondu**, zaman kalırsa koşar |
| DALA, CASA-Net / E-STAL | 2026 yayını, hazır kod yok ve E-STAL YOLOv26 tabanlı. Sıfırdan uygulama maliyeti kalan haftaya sığmıyor |
| H2-DETR | Transformer; 6 GB GPU'ya eğitim için sığmaz, ayrıca gerçek zaman hedefimizle çelişiyor |
| Wise-IoU v3 | Çözdüğü sorun **gürültülü etiket**; bizim etiketlerimiz VisDrone'un resmî etiketleri. Yanlış soruna doğru ilaç |
| Inner-IoU, MPDIoU | Kanıtları tek birer uygulama makalesinden; Shape-IoU varken ikinci bir kayıp varyantı GPU saatine değmez |

