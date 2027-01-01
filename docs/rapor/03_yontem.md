# 4. Tezde Kullanılacak Yöntem ve Metotlar

## 4.1. Sistem mimarisi

Sistem, tek bir hava aracı görüntü akışını uçtan uca işleyen modüler bir boru
hattı olarak tasarlanmıştır. Akış sırasıyla şu aşamalardan geçer:

1. **Giriş katmanı.** Görüntü kaynağı iki biçimde çalışabilir: yarışma
   sunucusundan HTTP üzerinden kare çeken resmî istemci, ya da diskteki bir
   oturum klasöründen kare okuyan yerel okuyucu. İkinci kip, modüllerin
   sunucudan bağımsız sınanabilmesi için tasarlanmıştır.
2. **Kalite kapısı.** Her kare, normalize edilmiş Laplacian varyansı ile
   bulanıklık açısından denetlenir; eşiğin altındaki kareler işaretlenir.
   Ayrıca ardışık kareler arasında ortalama mutlak fark ölçülerek yinelenen
   kareler ayıklanır.
3. **Tespit.** Eğitilmiş dedektör dört sınıf üretir: Taşıt, İnsan, iniş için
   uygun alan (UAP) ve uygun olmayan alan (UAİ). Sınıf başına ayrı güven eşiği
   tanımlanabilmekte, bu sayede yalnızca sentetik veriyle eğitilmiş sınıflar
   daha yüksek bir eşikle sınırlanabilmektedir.
4. **Takip.** ByteTrack tabanlı çoklu nesne takibi uygulanır. Hava aracının
   kendi hareketi arka planı kaydırdığı için, ardışık kareler arasında
   homografi kestirilip kamera hareketi telafi edilir; takip ilişkilendirmesi
   telafi edilmiş koordinatlarda yapılır.
5. **İniş uygunluğu.** Tespit edilen aday alanlar, üzerlerinde hareketli nesne
   bulunup bulunmadığına ve zamansal tutarlılığa göre değerlendirilir.
6. **Görsel odometri.** GPS kesintisi senaryosunda ardışık karelerden özellik
   eşleştirme ve öz matris çözümüyle [15] göreli hareket kestirilir. Tek kamera
   ölçek belirsizliği taşıdığından, bilinen uçuş yüksekliği ölçek kaynağı
   olarak kullanılabilmektedir.
7. **Referans eşleme.** Verilen bir referans görüntünün akış içinde hangi
   karede ve nerede göründüğü, SIFT betimleyicileri ve RANSAC ile homografi
   doğrulaması kullanılarak belirlenir.
8. **Güvenilirlik katmanı.** Konformal risk kontrolü ile çıktılara istatistiksel
   garanti taşıyan bir çekinme mekanizması eklenir; sistemin emin olmadığı
   kareler işaretlenerek insan incelemesine bırakılır.
9. **Kalıcılık ve gönderim.** Her karenin sonucu hem yarışma protokolünün
   beklediği biçimde gönderilir hem de yerel bir SQLite veritabanına süre ve
   kanıt kayıtlarıyla birlikte yazılır.

Sistem 19 modül ve yaklaşık 2 500 satır kaynak koddan oluşmakta, 305 birim
testiyle doğrulanmaktadır. Tüm rastgele üreteçler tek bir tohumla
sabitlenmekte; aynı girdi için aynı çıktının üretildiği, oturum çıktısının
sha256 özetinin iki koşuda birebir eşleşmesiyle doğrulanmıştır.

## 4.2. Veri hazırlama ve ayrım disiplini

Eğitim ve değerlendirme verisi, kaynak kümelerin sınıf şemaları proje şemasına
eşlenerek hazırlanmıştır. Veri ayrımında iki kural uygulanmıştır. Birincisi,
bölmelerin **dizi düzeyinde** ayrılmasıdır: aynı videodan gelen kareler hem
eğitim hem değerlendirme bölmesine giremez, aksi hâlde neredeyse aynı olan
komşu kareler yüzünden sonuç iyimser yanlı çıkar. İkincisi, ayrımın
**denetlenebilir** olmasıdır: her bölmedeki dosyaların sha256 özetleri
künyelenmiş ve bölmeler arası sızıntı olmadığı bir test dosyasıyla otomatik
olarak sınanmıştır.

İniş alanı sınıfları için gerçek etiketli veri bulunmadığından sentetik
örnekler üretilmiştir. Sentetik kümenin tek başına kullanılması yıkıcı
unutmaya yol açtığından, ince ayar sırasında gerçek Taşıt/İnsan örnekleri
"tekrar verisi" olarak birlikte verilmiştir.

## 4.3. Eş-gecikme ölçüm yöntemi

Tezin yöntemsel çekirdeği budur. Model karşılaştırmaları literatürde
çoğunlukla sabit girdi boyutunda yapılır; bu tezde karşılaştırma **gecikme
bütçesi** ekseninde kurulmuştur.

Dört model ailesi (yolo11n [10], yolo11n+P2, yolo11s, yolo11m) dört çözünürlükle
(640, 960, 1280, 1600 piksel) çaprazlanarak 16 yapılandırma oluşturulmuştur.
Her yapılandırma için ön işleme, çıkarım ve maksimum olmayanı bastırma dahil
**uçtan uca** süre ölçülmüş; ölçüm öncesinde ısınma geçişleri yapılmış ve
medyan alınmıştır. Doğruluk aynı değerlendirme bölmesinde mAP50 ile
ölçülmüştür.

Ölçümün geçerliliği için iki koruma tanımlanmıştır. Birincisi, ölçüm sırasında
makinede başka bir hesap işinin koşmamasıdır; bu kural ihlal edildiğinde
süreler kirlenmiş ve ölçüm tekrarlanmıştır. İkincisi, otomatik bir
**tutarlılık bekçisidir**: aynı model için çözünürlük arttıkça sürenin de
artması gerekir. Bu sıra bozulduğunda ölçüm betiği hata koduyla sonlanır ve
tablonun rapora girmemesi gerektiğini bildirir. Ayrıca ısınmış bir kartın
kendini kısması da süreleri bozduğundan, ölçüm öncesi sıcaklık kapısı
eklenmiştir.

Ölçüm hijyeni bu tezde üç başarısız koşunun ardından yeniden tanımlanmıştır.
Başlangıçta kural "ölçüm sırasında makinede başka iş koşturma" biçimindeydi;
ancak üç iş arka arkaya, makine sessiz ve kart soğukken bile aynı hatayla
(veri yükleme süreçlerinin beklenmedik biçimde sonlanması) düştü. Ortak koşul,
sınırlı bellekte çalışan ayrı veri yükleme süreçleriydi. Bu nedenle ölçüm ve
değerlendirme yollarında veri yükleme **ana sürece** alınmıştır. Değişiklik
yalnızca dayanıklılık sağlamaz; ölçülen büyüklük model hızı olduğundan, veri
yükleme düzeninin koşudan koşuya değişmemesi ölçümün karşılaştırılabilirliği
açısından da gereklidir. Buradan çıkan genel ilke şudur: ölçüm kurgusu,
makinenin o anki durumuna bağımlı bırakılmamalıdır.

## 4.4. Ablasyon tasarımı ve ön kayıt

Denenen her müdahale, yalnızca tek bir değişkeni farklı kılan bir "kol" olarak
kurgulanmıştır. Kontrol kolu ile aynı başlangıç ağırlığı, aynı veri, aynı tur
sayısı, aynı yığın boyutu, aynı çözünürlük ve aynı tohum kullanılmış; bu
eşitlik her kolun yapılandırma dosyası karşılaştırılarak doğrulanmıştır.

Sonuçların yorumlanmasında iki kural koşulardan **önce** ilan edilmiştir:

- **Gürültü tabanı.** Yalnızca tohum değiştirilerek yapılan üç koşudan
  standart sapma kestirilmiş ve 2σ = 0,0111 olarak bulunmuştur. Bu bandın
  içindeki farklar sonuç sayılmaz.
- **Tur seçimi.** "En iyi tur" ile "son tur" arasındaki seçim sonucu
  değiştirebileceğinden, her kol için **her iki değer de** raporlanmıştır.

Ek olarak, dışarıdan yapılan her yama için bir **sessiz başarısızlık bekçisi**
tanımlanmıştır. Bir kol, değiştirdiği fonksiyonun gerçekten çağrıldığını
sayaçla doğrulamadan sonuç üretmez; sayaç sıfırsa betik hata koduyla sonlanır.
Bu önlem olmasaydı, tutmayan bir yama "müdahalenin etkisi yok" biçiminde
yanlış raporlanabilirdi. Bekçinin kendisinin de yanılabileceği bir durum
yaşanmış (çoklu süreçli veri yükleyicide sayaç ana sürece dönmemektedir) ve
bekçi süreç-içi ön uçuş denetimiyle değiştirilmiştir.

## 4.5. Değerlendirme protokolü

Birincil ölçüt IoU 0,5 eşiğinde mAP'tir; bu eşik hem literatürdeki yaygın
kullanımla hem de yarışma şartnamesiyle uyumludur. Şehir içi başarımı
VisDrone bölmesinde, şehir dışı başarımı HERIDAL sınama kümesinde ayrı ayrı
ölçülmüştür. Bu ayrım önemlidir: bir müdahalenin etkisi, kattığı yeteneğin
ölçülmediği kümede görünmeyebilir. Tezde bunun somut bir örneği bulunmuş,
aynı ağırlığın bir kümede etkisiz, diğerinde kat kat iyi ölçüldüğü
gösterilmiştir.

Raporlanan her sayı, kaynağı ve ölçüm tarihiyle birlikte tek bir kayıt
belgesinde tutulmaktadır; böylece metindeki bir değerin hangi koşudan geldiği
izlenebilmektedir.

## 4.6. Donanım, yazılım ortamı ve eğitim ayarları

Tüm eğitim ve ölçümler tek bir dizüstü bilgisayarda, 6 GB belleğe sahip tek
bir grafik işlemcide yürütülmüştür. Bu kısıt tezin yöntem tercihlerini
doğrudan biçimlendirmiştir: transformer tabanlı mimariler bellek bütçesine
sığmadığı için denenmemiş, yüksek çözünürlüklü eğitimlerde yığın boyutu
düşürülmüş ve bu sapma açıkça kayda geçirilmiştir. Donanımın tek olması aynı
zamanda bir avantaj sağlamıştır: bütün gecikme ölçümleri aynı makinede
yapıldığı için birbiriyle karşılaştırılabilirdir; literatürdeki gecikme
sayılarının karşılaştırılamaz olmasının başlıca nedeni ise tam tersi
durumdur.

Yazılım tarafında Python 3.12 ve PyTorch tabanlı Ultralytics çatısı
kullanılmıştır. Çevrimdışı çalışma şartı nedeniyle model ağırlıkları yerel
olarak saklanmakta, çalışma zamanında ağdan indirme yapılmamaktadır; ağ
erişimi yalnızca yarışma sunucusuyla haberleşme için kullanılır.

Karşılaştırmalı koşularda ortak eğitim tarifi şudur: önceden eğitilmiş
ağırlıktan başlayarak 50 tur, 640 piksel girdi, 8'lik yığın, tohum 42.
Yalnızca sınanan değişken kola göre farklılaşır. Dağıtım tarifi ise
eğitimin 960 pikselde yapılıp değerlendirmenin 1600 pikselde koşulması
biçimindedir; bu tercih, eğitim belleğinin yüksek çözünürlüğe izin
vermemesinden doğan bir uzlaşmadır ve sonuçlarda ölçek uyumsuzluğu riski
olarak tartışılmıştır.

## 4.7. İzlenebilirlik

Her sonucun hangi kod sürümü, hangi veri bölmesi ve hangi yapılandırmayla
üretildiği kayıt altındadır. Koşu çıktıları yanında bir künye dosyası
yazılmakta; bu künye kod deposunun o anki sürümünü, veri bölmelerinin
özetlerini ve kullanılan tohumu içermektedir. Böylece rapordaki bir sayıdan
geriye doğru ilgili koşuya ulaşmak mümkündür.

