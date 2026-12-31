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

**Bizim için değerlendirme — tahmin etmedik, ÖLÇTÜK.** Bu satırda önce
"SAHI bütçeyi öldürür" yazmıştık; bu akıl yürütmeydi, ölçüm değildi.
`scripts/sahi_olcumu.py` ile aynı 40 görüntüde düz çıkarım ile SAHI yan yana
koşuldu (640×640 dilim, %20 örtüşme, güven 0,35, CPU):

| | Süre | Recall |
|---|---|---|
| Düz çıkarım | 485 ms | 0,545 |
| SAHI dilimleme | 1.591 ms | **0,601** |
| | **×3,3** | **+0,056** |

**Sonuç iki yönlü.** SAHI gerçekten işe yarıyor: recall +0,056, göreli olarak
yaklaşık %10. Bu küçümsenecek bir kazanç değil. Ama bedeli 3,3 kat süre, ve
bizim hedefimiz CPU'da gerçek zamanlı çalışmak. Bu yüzden **tam kare SAHI
reddedildi, ama gerekçesi artık ölçüye dayanıyor.**

*Ölçüm notu:* buradaki mutlak süreler, ölçüm sırasında aynı makinede GPU
eğitimi koştuğu için şişkin (düz çıkarım başka koşulda 273 ms ölçülmüştü).
Geçerli olan **oran**, çünkü iki kol da aynı anda, aynı yük altında ölçüldü.

**Ama asıl bulgu şu: dilimleme bu projede zaten var ve SAHI'den iyi.**
`DetectorConfig.tile_grid` (FR_006) tam kareye ek olarak 2×2 parça işleyip
kutuları IoU ile birleştiriyor. Kod yazılmış ve testli, yalnız
`config/default.yaml` içinde kapalı. Aynı 40 görüntüde ölçüldü
(`scripts/parcali_cikarim_olcumu.py`):

| Kol | Süre | Recall | Tabana göre |
|---|---|---|---|
| Parçalı **kapalı** (sistem varsayılanı) | 371 ms | 0,545 | — |
| Parçalı açık, birleştirme 0,40 | 1.244 ms | 0,627 | +0,082 |
| Parçalı açık, **birleştirme 0,50** | 1.163 ms | **0,637** | **+0,092** |
| Parçalı açık, birleştirme 0,60 | 1.743 ms | 0,644 | +0,099 |

Hazır kütüphane (SAHI) aynı tabandan +0,056 veriyordu; **kendi uygulamamız
+0,092 veriyor**, yani yaklaşık 1,6 katı. İki betik birbirinden bağımsız
yazıldı ve ikisi de taban recall'u 0,545 ölçtü — bu, ölçüm hattının kendi
içinde tutarlı olduğunu gösteriyor.

**`config/default.yaml`'daki bekleyen karşılaştırma da böylece yapıldı.**
O dosyanın 28. satırında "0.40/0.50/0.60 karşılaştırılacak" notu duruyordu.
Recall eşikle birlikte tekdüze artıyor (0,627 → 0,637 → 0,644) ama kazanç
küçülüyor. Mevcut seçim olan **0,50 yerinde**: 0,60'ın verdiği fazladan
+0,007 recall, ölçüm gürültüsüyle aynı mertebede.

*Süre notu:* parçalı kollar arasındaki süre farkları (1.163 / 1.244 / 1.743 ms)
anlamlı değildir — birleştirme eşiği bir son-işlem parametresidir, çıkarım
süresini bu kadar değiştiremez. Fark, eş zamanlı GPU eğitiminin yarattığı
yüktendir. Güvenilir sinyal **recall** sütunudur; süre tarafında güvenilir
olan yalnız "açık ≈ 3 kat kapalı" oranıdır.

**Karar: varsayılan olarak açılmadı, ama kip olarak belgelendi.** Gerçek
zamanlı takipte 3 kat süre ödenemez. Buna karşılık arama-kurtarmada, kayıp
bir insanı ararken kare başına ~1,2 saniye kabul edilebilir bir bedeldir ve
+0,092 recall orada doğrudan hayat kurtarır. Bu yüzden `tile_inference`
operatörün seçtiği bir **"dikkatli tarama" kipi** olarak durur; varsayılan
kapalıdır ve bedeli ölçülmüştür.

Seçici dilimleme (yalnız ilgi bölgesinde) hâlâ denenmedi; o yapılırsa 3 kat
bedel bütün kareye değil küçük bir kısmına ödenir.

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
2. **Seçici SAHI.** Ölçtük: tam kare SAHI +0,056 recall veriyor ama 3,3 kat
   süre istiyor. Yalnız ilgi bölgesinde uygulanırsa bedel karenin küçük bir
   kısmına düşer. Çıkarım hattında yeni kod demek, sunuma bir hafta kala
   risk taşıyor.
3. **TinyPerson erişimi.** Kıyas kümesi olarak değerli, erişimi araştırılmalı.
4. Süper çözünürlük ve ağır mimari değişiklikleri: bu bütçede dışarıda.
