# 1. Tez Adı

**Hava Aracı Görüntülerinden Çok Görevli Algılama ve Konum Kestirimi**

---

# 2. Tez Konusunun Özeti

İnsansız hava araçlarından (İHA) alınan görüntülerde nesne tespiti, klasik
nesne tespitinden üç bakımdan ayrılır: hedefler çok küçüktür (VisDrone
kümesinde kutuların büyük kısmı 32×32 pikselin altındadır), sahne kalabalıktır
ve hava aracı kendisi hareket hâlinde olduğu için arka plan sürekli kayar. Bu
tez, tek bir hava aracı görüntü akışı üzerinde dört görevi birlikte yürüten bir
algılama sistemi geliştirmektedir: (1) taşıt ve insan tespiti, (2) iniş için
uygun alan (UAP) ve uygun olmayan alan (UAİ) tespiti, (3) GPS kesintisinde
görsel odometri ile konum kestirimi, (4) referans görüntü eşleme.

Çalışmanın ayırt edici yanı, yöntemleri sabit çözünürlükte değil **gerçek bir
gecikme bütçesi altında** karşılaştırmasıdır. Literatürde küçük nesne tespiti
iyileştirmeleri neredeyse her zaman sabit girdi boyutunda raporlanır; oysa
gerçek bir İHA'da kısıt model değil **kare bütçesidir**. Bu tezde 16 (model,
çözünürlük) çifti tek makinede, uçtan uca ve aynı boru hattıyla ölçülmüş;
33 ms'lik (30 FPS) bütçede hangi yapılandırmanın en yüksek doğruluğu verdiği
belirlenmiştir. Ortaya çıkan bulgu, küçük nesne tespitinde yaygın
refleksin tersidir: **çözünürlüğe harcanan milisaniye, kapasiteye
harcanandan daha kötü bir yatırımdır.** Bütçeye sığan en iyi yapılandırma
`yolo11s @1280 px` (26,8 ms, mAP50 = 0,6201) olup, aynı modelin daha yüksek
çözünürlüklü hâlini de daha küçük modelin en yüksek çözünürlüklü hâlini de
geçmektedir. Takasın kazandırdığı nokta sınırlıdır: bir beden daha büyümek
(yolo11m) aynı bütçede artık ödememektedir.

Tez ayrıca ölçüm disiplinini bir sonuç olarak ele alır. Üç tohumla kestirilen
gürültü tabanı (2σ = 0,0111) koşulardan **önce** ilan edilmiş, bu bandın
altındaki farklar sonuç sayılmamıştır. Denenip başarısız olan yöntemler
gerekçeleriyle birlikte kayda geçirilmiş; örneğin kutu boyuna göre uyarlanan
NWD ağırlığının zarar verdiği (−0,0184) ölçülmüş ve bu negatif sonucun
literatürdeki karşılığı (InterpIoU, 2025) gösterilmiştir. Benzer biçimde,
yalnızca sentetik veriyle eğitilen iniş alanı sınıflarının gerçek görüntüde
"hayalet iniş pisti" ürettiği tespit edilmiş, sorunun kaynağı sınıflandırma
başlığının ağırlıkları düzeyinde teşhis edilmiştir (UAP ve UAİ başlıkları
arasında kosinüs benzerliği 0,998).

Sistem 19 modül ve yaklaşık 2 500 satır kaynak koddan oluşmakta, 305 birim
testiyle doğrulanmakta ve TEKNOFEST Havacılıkta Yapay Zekâ Yarışması'nın resmî
haberleşme protokolünü uygulamaktadır.
