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
