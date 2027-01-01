# 3. Tez Hakkında Literatür Taraması

## 3.1. Sorunun literatürdeki tanımı

Nesne tespiti literatüründe "küçük nesne" terimi genellikle MS-COCO ölçütüyle
tanımlanır: alanı 32×32 pikselin altında kalan hedefler. Hava aracı
görüntülerinde bu sınıf istisna değil **kuraldır**. Zhu vd. (2021) tarafından
yayımlanan VisDrone veri kümesinde nesnelerin önemli bir bölümü bu eşiğin
altında kalmakta, Yu vd. (2020) tarafından tanıtılan TinyPerson kümesinde ise
ortalama insan yüksekliği yalnızca birkaç piksel düzeyindedir. Küçük nesnenin
zorluğu üç mekanizmaya dayandırılır: (i) evrişimli omurgalarda ardışık
indirgeme sonucu ince ayrıntının yok olması, (ii) çapa (anchor) tabanlı ya da
merkez tabanlı etiket atamasında küçük hedeflerin yeterli pozitif örnek
alamaması, (iii) IoU ölçütünün küçük kutularda birkaç piksellik kaymaya karşı
aşırı duyarlı olması.

Bu üç mekanizma, literatürdeki çözüm ailelerinin de ayrım çizgisini belirler.

## 3.2. Çıkarım anında dilimleme

Akyon vd. (2022) tarafından önerilen SAHI (Slicing Aided Hyper Inference),
görüntüyü örtüşen dilimlere bölüp her dilimi tam çözünürlükte işleyerek küçük
nesnenin etkin piksel sayısını artırır. Yöntemin cazibesi eğitim gerektirmemesi
ve herhangi bir dedektörün üzerine takılabilmesidir. Bedeli ise doğrudan
gecikmedir: dilim sayısı kadar ileri geçiş yapılır. Bu tezde SAHI ölçülmüş,
doğruluk kazancının gerçek olduğu ancak gerçek zamanlı bütçede
karşılanamayacağı görülmüştür; ayrıntı Bölüm 5'te verilmiştir.

## 3.3. Etiket ataması ve kayıp fonksiyonu

Wang vd. (2021), küçük nesnelerde IoU'nun kararsızlığını gidermek için
Normalleştirilmiş Wasserstein Mesafesi'ni (NWD) önermiştir: kutu iki boyutlu
bir Gauss dağılımı kabul edilerek dağılımlar arası mesafe ölçülür. NWD hem
atama ölçütü hem kayıp terimi olarak kullanılabilir; bu tezde her iki yerleşim
de ayrı ayrı denenmiştir.

Xu vd. (2022) tarafından ECCV'de sunulan RFLA (Receptive Field based Label
Assignment), atamayı çapa kutusu yerine **alıcı alan** üzerinden kurar ve
küçük nesnelerin pozitif örnek açlığını doğrudan hedefler. Daha güncel
çalışmalar bu ekseni sürdürmektedir: DALA (2026) nesne başına pozitif örnek
sayısını orana göre seçmeyi, E-STAL ve CASA-Net (2026) ise YOLO ailesinin
atama mekanizmasını İHA'ya özgü biçimde yeniden düzenlemeyi önerir. FO-YOLO
kapsamında sunulan OTA-E (2025), optimal taşıma tabanlı atamayı EIoU ile
birleştirir.

Kayıp geometrisi ekseninde Zhang ve Zhang (2023) tarafından önerilen
**Shape-IoU**, cezayı kutunun şekli ve ölçeğiyle ağırlıklandırır ve küçük nesne
için ayrıca Shape-NWD varyantı önerir. Inner-IoU ve MPDIoU (2023–2024) yardımcı
kutu ve köşe mesafesi üzerinden benzer bir amacı güder; Wise-IoU v3 ise
gürültülü etikete dayanıklılığı hedefler.

Bu ailede tezimiz açısından en öğretici kaynak **InterpIoU** (2025)
çalışmasıdır. Yazarlar, IoU tabanlı kayıplardaki geometrik ceza terimlerinin
küçük kutularda **kararsızlaştığını** belirtir ve ara değerlemeye dayalı bir
çözüm önerir. Bu tezde, NWD ağırlığını kutu boyuna göre uyarlayan kol
(AB-20) ölçülmüş ve gürültü bandının dışında **zarar verdiği** (−0,0184)
görülmüştür. InterpIoU bu negatif sonucun nedenini bağımsız olarak
açıklamaktadır; dolayısıyla tezde bildirilen negatif sonuç, açıklaması olan
bir negatif sonuçtur.

## 3.4. Mimari: yüksek çözünürlüklü özellik

Küçük nesne için en yaygın mimari müdahale, özellik piramidine daha yüksek
çözünürlüklü bir seviye (P2) eklemektir. Literatürde bu seçenek çoğunlukla
koşulsuz bir iyileştirme olarak sunulur. Bu tezin bulgusu koşulu
göstermektedir: P2, düşük çözünürlükte kazandırırken yüksek çözünürlükte
kaybettirmektedir (Bölüm 5).

Sunkara ve Luo (2022) tarafından ECML PKDD'de sunulan **SPD-Conv**, sorunu
indirgeme katmanının kendisinde görür: adımlı (stride) evrişim ve havuzlama
tamamen kaldırılıp yerine "uzayı kanala taşıma" (space-to-depth) ve adımsız
evrişim konur. Gerekçe, adımlı indirgemenin ince ayrıntıyı yok etmesi ve bu
kaybın en çok küçük nesnede acıtmasıdır. CPD-FCOS (2026) ölçek-yalıtılmış bir
P2 yolu önerirken, H2-DETR (2026) hiyerarşik hibrit bir transformer mimarisi
sunar; ikincisi bu tezin donanım bütçesine sığmamaktadır.

## 3.5. Süper çözünürlük ve veri yaklaşımları

Girdiyi süper çözünürlükle büyütme yaklaşımı literatürde denenmiş, ancak
hesap maliyeti ile kazanç oranı çoğu durumda doğrudan yüksek çözünürlükte
çalışmanın gerisinde kalmıştır. Veri tarafında ise kopyala-yapıştır türü
artırmalar ve sentetik örnek üretimi öne çıkar. Bu tezde her iki yol da
denenmiş; sentetik veriyle eğitilen sınıfların gerçek görüntüde yanlış
pozitif ürettiği gösterilmiştir (Bölüm 5).

## 3.6. Veri kümeleri

Değerlendirmede kullanılan kümeler ve gerekçeleri şöyledir. **VisDrone**
(Zhu vd., 2021) şehir içi İHA görüntülerinden oluşan ve küçük nesne
yoğunluğu yüksek referans kümedir. **HERIDAL** (Božić-Štulić vd., 2019) arama
kurtarma bağlamında dağ ve kır arazisinde insan tespitine odaklanır; şehir
dışı ortamı temsil etmesi bakımından bu tezde ayrı bir sınama kümesi olarak
kullanılmıştır. **TinyPerson** (Yu vd., 2020) çok küçük insan hedefleri
içerir; lisansı ticari kullanıma kapalı olduğundan yalnızca iç değerlendirmede
kullanılmıştır. Görsel odometri sınaması için **KITTI** (Geiger vd., 2012)
odometri dizileri kullanılmıştır.

## 3.6b. Son işlem: bastırma aşaması

Küçük nesne tespitinde az tartışılan ama etkili bir eksen, ardıl işlem
aşamasıdır. Bodla vd. (2017) tarafından ICCV'de önerilen **Soft-NMS**, klasik
maksimum olmayanı bastırma yönteminin örtüşen kutuları doğrudan silmesini
eleştirir ve silme yerine güven skorunu örtüşme oranıyla orantılı biçimde
azaltmayı önerir. Gerekçe, kalabalık sahnelerde birbirine yakın iki gerçek
nesnenin sert eşikle birbirini yok etmesidir. Yöntem eğitim gerektirmediği
için maliyeti düşüktür ve bu tezde bu nedenle denenmiştir. Ancak ölçüm,
literatürdeki beklentinin VisDrone gibi çok yoğun sahnelerde tersine
dönebildiğini göstermiştir: skor azaltma kümülatif olduğundan, çok sayıda
komşusu bulunan gerçek bir tespit sıralamada aşağı düşmekte ve ortalama
kesinlik gerilemektedir (Bölüm 5).

Değerlendirme ölçütü tarafında ise literatürde mAP yaygın olarak IoU 0,5
eşiğiyle raporlanır; TEKNOFEST teknik şartnamesi de aynı eşiği
benimsemektedir. Bu tezde birincil ölçüt mAP50 olarak seçilmiş, ikincil
olarak mAP50-95 izlenmiştir. Ayrıca ölçümlerin tekrarlanabilirliği için
üç tohumla gürültü tabanı kestirilmiş ve bu bandın altındaki farklar
sonuç sayılmamıştır; bu yaklaşım, küçük nesne literatüründe sıkça
karşılaşılan "gürültü düzeyindeki kazanımın iyileştirme olarak
sunulması" sorununa karşı alınmış bir önlemdir.

## 3.7. Takip, eşleme ve güvenilirlik

Çoklu nesne takibinde Zhang vd. (2022) tarafından önerilen **ByteTrack**,
düşük güvenli tespitleri de ilişkilendirmeye katarak kalabalık sahnelerde
kimlik tutarlılığını artırır. Referans görüntü eşlemede Lowe (2004)
tarafından önerilen **SIFT** betimleyicileri ile Fischler ve Bolles (1981)
tarafından önerilen **RANSAC** geometrik doğrulaması birlikte kullanılmıştır.
Güvenilirlik katmanında Angelopoulos vd. (2024) tarafından ICLR'de sunulan
**konformal risk kontrolü** uygulanmış; böylece tespit çıktılarına istatistiksel
garanti taşıyan bir çekinme mekanizması eklenmiştir.

## 3.8. Literatürdeki boşluk ve bu tezin konumu

Taramanın tekrar eden bir şikâyeti, **gecikme sayılarının karşılaştırılamaz
olmasıdır.** Yayımlanan süreler donanıma, kuantizasyona ve çözme ayarlarına
göre öylesine değişmektedir ki aynı modelin bir hızlandırıcı yapılandırmasında
72,9 ms, başka birinde 602,8 ms ölçüldüğü örnekler bulunmaktadır. 2026 tarihli
bir çalışma, İHA kenar tespiti için **"dağıtım odaklı, başarımı donanım
maliyetine bağlayan"** bir analiz gereğini açıkça dile getirmektedir.

Bu tezin literatüre katkı iddiası tam olarak bu boşluğa yöneliktir: yöntemler
sabit çözünürlükte değil, **tek makinede ölçülmüş gerçek bir gecikme bütçesi
altında** karşılaştırılmıştır. 16 (model, çözünürlük) çifti için ön işleme,
çıkarım ve NMS dahil uçtan uca süre aynı boru hattıyla ölçülmüş; hangi
yapılandırmanın hangi bütçede kazandığı gösterilmiştir. Ayrıca yarışma
şartnamesinin varsaydığı 1000 ms'lik bütçe ile gerçek zamanlı 33 ms'lik bütçe
ayrı ayrı raporlanarak, **bütçe seçiminin yöntem seçiminden daha belirleyici
olabileceği** gösterilmiştir.
