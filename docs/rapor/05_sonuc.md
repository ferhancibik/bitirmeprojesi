# 6. Tezin Sonuçları

Tez, hava aracı görüntülerinde çok görevli algılama problemini gerçek bir
gecikme bütçesi altında ele almış ve aşağıdaki sonuçlara ulaşmıştır.

**1. Gecikme bütçesi altında çözünürlük, kapasiteden daha iyi bir
yatırımdır.** 16 (model, çözünürlük) çifti tek makinede uçtan uca ölçülmüş;
33 ms'lik bütçede en iyi yapılandırmanın küçük modelin yüksek çözünürlüklü
hâli olduğu (yolo11n @1600, mAP50 = 0,5868) belirlenmiştir. Bu sonuç, küçük
nesne tespitinde model kapasitesini artırma refleksinin sabit bir kare
bütçesi altında yanlış olabileceğini göstermektedir.

**2. Yüksek çözünürlüklü özellik başlığı (P2) çözünürlüğün tamamlayıcısı
değil ikamesidir.** P2, düşük çözünürlükte kazandırırken yüksek çözünürlükte
kaybettirmektedir. Literatürde koşulsuz bir iyileştirme olarak sunulan bu
müdahalenin koşulu ölçümle gösterilmiştir.

**3. Bütçe varsayımı, yöntem seçiminden daha belirleyici olabilir.** Aynı
16 ölçüm, 1000 ms'lik bir bütçe altında farklı bir kazanan vermektedir
(yolo11m @1600, mAP50 = 0,6530). Aradaki +0,0662'lik fark, tezde denenen
bütün müdahalelerin toplamından büyüktür.

**4. Denenen küçük nesne müdahalelerinin hiçbiri gürültü bandını yukarı
aşmamıştır.** Dört müdahaleden ikisi bandı aşağı yönde aşmış, yani zarar
vermiştir. Her iki negatif sonuç da açıklanabilmiştir: uyarlanan NWD ağırlığı
için literatürdeki InterpIoU bulgusu, SPD-Conv için ise yeni katmanın hazır
ağırlıkları kullanamaması. Negatif sonuçların açıklamasıyla birlikte
raporlanması, tezin bilimsel katkısının bir parçası sayılmaktadır.

**5. Değerlendirme kümesinin seçimi, müdahalenin kendisi kadar
belirleyicidir.** Aynı ağırlık, şehir verisinde etkisiz (−0,0023) ölçülürken
kır arazisinde 3,3 kat iyileşme (+0,4607) vermiştir. Bir müdahalenin kattığı
yetenek, o yeteneğin ölçülmediği kümede görünmemektedir.

**6. Yalnızca sentetik veriyle eğitilen sınıflar gerçek görüntüde sistematik
yanlış pozitif üretmektedir** ve bu sorun eşik ayarıyla değil ağırlık
düzeyinde teşhisle çözülmelidir. İki iniş alanı sınıfının başlık ağırlıkları
arasındaki kosinüs benzerliğinin 0,998 olması, modelin bu iki sınıfı
ayırt etmediğini ve ikisini de "geniş düz alan" olarak öğrendiğini
göstermektedir.

**7. Sistem uçtan uca çalışmakta ve deterministiktir.** Gerçek bir görüntü
dizisinde sıfır hatayla koşmakta, aynı girdi için aynı çıktıyı üretmektedir.

Bu sonuçların ortak yanı, hepsinin **ölçülmüş** olmasıdır. Tezde, gürültü
tabanı koşulardan önce ilan edilmiş, bu bandın altındaki hiçbir fark sonuç
sayılmamış ve denenip başarısız olan her yol gerekçesiyle kayda geçirilmiştir.

---

# 7. Sağladığınız Akademik Etkinlik Koşulunun Bilgisi ve Kanıtı

*(Bu bölüm öğrenci tarafından doldurulacaktır.)*

---

# 8. İş - Zaman - Görev Paylaşım Planı

Proje üç kişilik bir ekiple yürütülmüş, dosya sahipliği çakışmayacak biçimde
bölünmüştür.

| Kişi | Sorumluluk alanı | Başlıca çıktılar |
|---|---|---|
| Öğrenci 1 | Proje yönetimi, raporlama, sunum, lisans envanteri | Rapor, sunum, veri lisans denetimi, saha çekimi |
| Öğrenci 2 | Veri ve model mühendisliği | Veri hazırlama, eğitim koşuları, ablasyon kolları, eş-gecikme ölçümü |
| Öğrenci 3 | Sistem ve güvenilirlik mühendisliği | Boru hattı, takip, odometri, referans eşleme, güvenilirlik katmanı, testler |

Aylık iş dağılımı ve Gantt çizelgesi aşağıdaki şablon
tablolarında verilmiştir.

---

# 9. Finale Kadar Yapılması Planlanan İşler

| # | İş | Durum |
|---|---|---|
| 1 | Shape-IoU kolunun tamamlanması | Koşuyor |
| 2 | Soft-NMS için σ taraması (0,5 / 1,0 / 2,0) | Koşuyor |
| 3 | Sert negatif madenciliğiyle yeniden eğitim | Koşuyor |
| 4 | Dağıtım tarifiyle eğitim (960 px eğitim, 1600 px ölçüm) | Koşuyor |
| 5 | Gecikme ölçümünün sessiz ve soğuk makinede yinelenmesi | Planlandı |
| 6 | Görsel odometrinin hava aracı verisinde ölçülmesi | Planlandı |
| 7 | 1920 piksel çözünürlüğün denenmesi | Planlandı |
| 8 | İniş alanı sınıflarının tek sınıfta birleştirilmesinin değerlendirilmesi | Planlandı |
| 9 | Saha çekimi ve etiketli video kaydı | Planlandı |

Bu işlerin tamamlanmasıyla birlikte, ölçülmüş ancak henüz rapora girmemiş
sonuçlar ilgili bölümlere işlenecektir.
