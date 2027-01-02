# 6. Tezin Sonuçları

Tez, hava aracı görüntülerinde çok görevli algılama problemini gerçek bir
gecikme bütçesi altında ele almış ve aşağıdaki sonuçlara ulaşmıştır.

**1. Gecikme bütçesi altında kapasite, çözünürlükten daha iyi bir
yatırımdır — ama yalnızca bir kademe.** 16 (model, çözünürlük) çifti tek
makinede uçtan uca ölçülmüş; 33 ms'lik bütçede en iyi yapılandırmanın
`yolo11s @1280` (26,8 ms, mAP50 = 0,6201) olduğu belirlenmiştir. Modeli bir
beden büyütüp çözünürlüğü bir kademe düşürmek `yolo11n → yolo11s` adımında
+0,0333 kazandırmakta, `yolo11s → yolo11m` adımında ise bandın içinde
kalmaktadır. Yani doğru soru "büyük model mi, yüksek çözünürlük mü"
değil, "bu bütçede kapasite nerede doymaya başlıyor"dur.

**2. Yüksek çözünürlüklü özellik başlığı (P2) çözünürlüğün tamamlayıcısı
değil ikamesidir.** P2, düşük çözünürlükte kazandırırken yüksek çözünürlükte
kaybettirmektedir. Literatürde koşulsuz bir iyileştirme olarak sunulan bu
müdahalenin koşulu ölçümle gösterilmiştir.

**3. Bütçe varsayımı, yöntem seçiminden daha belirleyici olabilir.** Aynı
16 ölçüm, 1000 ms'lik bir bütçe altında farklı bir kazanan vermektedir
(yolo11m @1600, mAP50 = 0,6530). Aradaki +0,0329'luk fark, tezde denenen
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

**8. Yüksek çözünürlükte eğitmek, yüksek çözünürlükte ölçmekle aynı yöne
işaret etmektedir.** Eğitim çözünürlüğü 640'tan 960 piksele çıkarıldığında
kazanç +0,1171 olmuştur; bu, tezde ölçülen en büyük tekil farktır. Ancak
bellek kısıtı nedeniyle yığın boyutu da düştüğü için kol tek değişkenli
değildir ve sonuç bu kayıtla raporlanmaktadır.

Bu sonuçların ortak yanı, hepsinin **ölçülmüş** olmasıdır. Tezde, gürültü
tabanı koşulardan önce ilan edilmiş, bu bandın altındaki hiçbir fark sonuç
sayılmamış ve denenip başarısız olan her yol gerekçesiyle kayda geçirilmiştir.

---

# 7. Sağladığınız Akademik Etkinlik Koşulunun Bilgisi ve Kanıtı

*(Bu bölüm öğrenci tarafından doldurulacaktır.)*

---

# 8. İş - Zaman - Görev Paylaşım Planı

Tez çalışmasının tamamı tek öğrenci tarafından yürütülmüştür; literatür
taraması, veri hazırlama, model eğitimi, ölçüm altyapısı, yazılım geliştirme
ve raporlama işlerinin hepsi aynı kişiye aittir. Bu nedenle aşağıdaki çizelge
kişiler arası bir paylaşım değil, **işin zamana bölünmesidir.**

Çalışma dört ayda (Ekim – Ocak) tamamlanmıştır. İşler birbirine bağımlı olduğu
için sıra rastgele değildir: veri bölme disiplini kurulmadan eğitim, gürültü
tabanı kestirilmeden de ablasyon yorumlanmamıştır.

| İş paketi | Dönem | İçerik |
|---|---|---|
| İP1 — Literatür ve tasarım | Ekim | Problem tanımı, yöntem ailelerinin taranması, sistem mimarisinin tasarlanması |
| İP2 — Veri | Ekim – Kasım | Küme temini, lisans envanteri, dizi düzeyinde bölme, sızıntı denetimi |
| İP3 — Algılama | Kasım – Aralık | Dedektör eğitimi, değerlendirme altyapısı, sınıf şeması |
| İP4 — Modüller | Aralık | Takip ve hareket telafisi, görsel odometri, referans eşleme |
| İP5 — Hipotez sınamaları | Aralık – Ocak | H1–H4 sınamaları, ölçüm kümelerinin ayrılması |
| İP6 — Ölçüm ve ablasyon | Aralık – Ocak | Eş-gecikme çerçevesi, gürültü tabanı, ablasyon kolları, ölçüm hijyeni bekçileri |
| İP7 — Güvenilirlik | Ocak | Konformal risk kontrolü, çekinme mekanizması |
| İP8 — Raporlama | Ocak | Rapor, sunum, belgelerin derlenmesi |

Aylık iş dağılımı ve Gantt çizelgesi aşağıdaki şablon tablolarında
verilmiştir.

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
