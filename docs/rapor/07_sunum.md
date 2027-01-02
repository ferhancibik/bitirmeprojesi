# Sunum slayt içerikleri

Her blok bir slayda karşılık gelir. `@sekil:` satırları ilgili slayda görsel
ekler. Biçim: `## <slayt no>. <şablondaki başlık>`

## 2. Tezin Amacı

- Bir İHA görüntü akışı üzerinde **dört görevi birlikte** yürüten algılama sistemi geliştirmek: tespit, iniş alanı değerlendirmesi, GPS'siz konum kestirimi, referans eşleme.
- Küçük nesne tespitini **sabit çözünürlükte değil, gerçek bir gecikme bütçesi altında** iyileştirmek.
- Her iddiayı ölçmek: hangi müdahalenin işe yaradığını **gürültü tabanıyla** ayırt etmek.
- Çalışmayan yöntemleri de gerekçesiyle kayda geçirmek.

Erişilmek istenen sonuç: 30 FPS bütçesinde en yüksek doğruluğu veren yapılandırmayı **ölçerek** belirlemek ve uçtan uca çalışan, deterministik bir sistem ortaya koymak.

## 3. Konu ve Kapsam

- **Konu:** hava aracı görüntülerinde çok görevli algılama ve konum kestirimi.
- **Neden zor:** hedefler 32×32 pikselin altında, sahne kalabalık, hava aracı hareket hâlinde olduğu için arka plan sürekli kayıyor.
- **Kapsam içi:** dedektör eğitimi ve ablasyonlar, gecikme ölçüm çerçevesi, takip, görsel odometri, referans eşleme, güvenilirlik katmanı, uçtan uca boru hattı.
- **Kapsam dışı:** uçuş kontrolü, görev planlama, donanım tasarımı.
- **Sınırlar:** tek dizüstü, tek 6 GB grafik işlemci — transformer tabanlı mimariler bu bütçeye sığmadığı için denenmedi.

## 4. Literatür Özeti

Küçük nesne tespitinde çözümler dört ailede toplanıyor:

- **Çıkarım anında dilimleme** (SAHI [1]): doğruluk kazancı gerçek, bedeli doğrudan gecikme.
- **Etiket ataması ve kayıp** (NWD [21], RFLA [22], Shape-IoU [24]): IoU küçük kutularda kararsız.
- **Mimari** (P2 başlığı [12], SPD-Conv [17]): indirgeme katmanı ince ayrıntıyı yok ediyor.
- **Veri** (kopyala-yapıştır [8], sentetik üretim).

**Literatürdeki boşluk:** yayımlanan gecikme sayıları donanım ve ayara göre öyle değişiyor ki karşılaştırılamıyor — aynı modelin bir ayarda 72,9 ms, başka birinde 602,8 ms ölçüldüğü örnekler var. 2026 tarihli bir çalışma İHA kenar tespiti için "dağıtım odaklı, başarımı donanım maliyetine bağlayan" bir analiz gerektiğini yazıyor.

27 kaynak tarandı ve numaralandırıldı; taramalar ile seçim gerekçeleri tezde belgelenmiştir. Slayt numaraları raporun Kaynaklar bölümüyle aynıdır.

## 5. Özgün Değer

**Hipotez:** Sabit bir kare bütçesi altında küçük nesne tespitinde çözünürlüğe harcanan milisaniye, model kapasitesine harcanandan daha iyi bir yatırımdır.

Literatüre katkı iddiası üç başlıkta:

- **Eş-gecikme karşılaştırma çerçevesi.** 16 (model, çözünürlük) çifti **tek makinede, uçtan uca, aynı boru hattıyla** ölçüldü. Literatürde işaret edilen karşılaştırılabilirlik boşluğuna doğrudan yanıt.
- **İki bütçe bulgusu.** Aynı 16 ölçüm, bütçe 33 ms'den 1000 ms'ye çıkınca **farklı bir kazanan** veriyor. Bütçe varsayımı, yöntem seçiminden daha belirleyici olabiliyor.
- **Açıklanmış negatif sonuçlar.** Gürültü tabanı koşulardan önce ilan edildi; bandın altındaki hiçbir fark sonuç sayılmadı. Zarar veren iki müdahalenin nedeni de gösterildi.

## 6. Yöntem

**İncelenen parametreler:** model kapasitesi, girdi çözünürlüğü, etiket atama ölçütü, kayıp geometrisi, ardıl işlem eşiği, eğitim verisi bileşimi.

- **Kol tasarımı:** her müdahale kontrolden **tek değişkenle** ayrılır; eşitlik yapılandırma dosyaları karşılaştırılarak doğrulanır.
- **Gürültü tabanı:** yalnızca tohum değiştirilen üç koşudan **2σ = 0,0111**. Bu bandın içi sonuç değildir.
- **Tur seçimi:** "en iyi tur" ve "son tur" birlikte raporlanır.
- **Sessiz başarısızlık bekçisi:** her kol, değiştirdiği fonksiyonun çağrıldığını sayaçla kanıtlamadan sonuç üretmez.
- **Ölçüm hijyeni:** gecikme ölçümü sessiz makinede yapılır; çözünürlük artarken süre düşerse betik hata verir. Isınmış kart da ölçümü bozduğu için sıcaklık kapısı eklendi.

## 7. Araştırma Bulguları ve Tartışma

@sekil:17

- **33 ms bütçesinde kazanan: yolo11s @1280 px** — 26,8 ms, mAP50 = 0,6201. Modeli bir beden büyütüp çözünürlüğü bir kademe düşürmek kazandırıyor (yolo11n @1600'e göre **+0,0333**) — ama yalnızca bir kademe: yolo11m'e çıkmak artık ödemiyor.
- **1000 ms bütçesinde kazanan değişiyor:** yolo11m @1600, mAP50 = 0,6530 (+0,0329). Denenen bütün müdahalelerin toplamından büyük bir fark.
- **P2 başlığı çözünürlüğün ikamesi:** 640 px'te +0,0202, 1600 px'te −0,0090. Literatür bunu koşulsuz iyileştirme olarak sunuyor; ölçüm koşulu gösteriyor.
- **Dört küçük nesne müdahalesinin hiçbiri bandı yukarı aşmadı**, ikisi aşağı aştı: uyarlanan NWD ağırlığı −0,0184, SPD-Conv −0,0121. Her ikisinin de açıklaması var.
- **Soft-NMS −0,3264:** kalabalık sahnede skor azaltma kümülatif olduğu için gerçek tespitler sıralamada düşüyor.
- **Ölçüm kümesi müdahale kadar belirleyici:** aynı ağırlık şehirde −0,0023, kır arazisinde **+0,4607 (3,3 kat)**.

## 8. Sonuç

- Gecikme bütçesi altında **çözünürlük, kapasiteden daha iyi bir yatırımdır.**
- **Bütçe varsayımı yöntem seçiminden daha belirleyicidir**; bu nedenle iki bütçe ayrı raporlanmıştır.
- Denenen müdahalelerin hiçbiri gürültü bandını yukarı aşmamış, ikisi zarar vermiştir; her iki negatif sonuç da açıklanabilmiştir.
- **Değerlendirme kümesinin seçimi müdahale kadar belirleyicidir.**
- Yalnızca sentetik veriyle eğitilen sınıflar gerçek görüntüde sistematik yanlış pozitif üretmekte; sorun eşikle değil **ağırlık düzeyinde teşhisle** çözülmektedir (UAP–UAİ kosinüs benzerliği 0,998).
- Sistem uçtan uca çalışmakta, **deterministiktir** (aynı girdi → birebir aynı sha256), 305 birim testiyle doğrulanmaktadır.

## 9. Tez Konusuyla İlgili Araştırma Olanakları

- **Hesaplama:** tek dizüstü, 6 GB bellekli tek grafik işlemci. Bütün eğitim ve ölçümler bu donanımda yürütülmüştür; ölçümlerin aynı makinede yapılmış olması karşılaştırılabilirliği sağlamıştır.
- **Veri:** açık erişimli VisDrone, HERIDAL ve KITTI kümeleri; lisans koşulları envanterlenmiş, ticari kullanıma kapalı küme yalnızca iç değerlendirmede kullanılmıştır.
- **Yazılım:** açık kaynak yığın (Python, PyTorch, Ultralytics, OpenCV); tüm koşular betiklerle yeniden üretilebilir.
- **Saha:** hava aracı görüntüsü çekimi ve etiketli video kaydı planlanmıştır.
- **İhtiyaç:** hedef kenar donanımı üzerinde gecikme ölçümünün yinelenmesi.

## 10. Yaygın Etki / Katma Değer

- **Arama kurtarma:** kır ve dağ arazisinde insan tespiti ölçüldü — eğitim verisine arazi görüntüsü eklendiğinde başarım 3,3 kat arttı. Afet sonrası tarama görevlerinde doğrudan karşılığı var.
- **Güvenli iniş:** iniş alanı değerlendirmesi, acil iniş kararını destekleyen bir bileşendir.
- **GPS kesintisinde süreklilik:** görsel odometri ile 6 saniyelik kesintide ortanca hata 3,1 metreye indirildi.
- **Yöntemsel katka:** eş-gecikme karşılaştırma çerçevesi, kenar donanımında çalışacak her görü sistemi için yeniden kullanılabilir. Gecikme sayılarının karşılaştırılamaz olması literatürde dile getirilen bir sorundur.
- **Şeffaflık:** çalışmayan yöntemler gerekçesiyle yayımlanmaktadır; bu, aynı yolu tekrar deneyecek araştırmacılar için zaman tasarrufudur.
- **Yararlananlar:** arama kurtarma ekipleri, İHA üreticileri, kenar donanımında görü sistemi geliştiren araştırmacılar.

## 11. İş Paketleri ve Zamanlama

Tez çalışmasının tamamı **tek öğrenci** tarafından yürütülmüştür; çizelge kişiler arası paylaşımı değil, işin zamana bölünmesini gösterir. Çalışma dört ayda tamamlanmıştır.

- **İP1 — Literatür ve tasarım** (Ekim): problem tanımı, yöntem ailelerinin taranması, mimari tasarım.
- **İP2 — Veri** (Ekim–Kasım): küme temini, lisans envanteri, dizi düzeyinde bölme, sızıntı denetimi.
- **İP3 — Algılama** (Kasım–Aralık): dedektör eğitimi, değerlendirme altyapısı, sınıf şeması.
- **İP4 — Modüller** (Aralık): takip ve hareket telafisi, görsel odometri, referans eşleme.
- **İP5 — Hipotez sınamaları** (Aralık–Ocak): H1–H4, ölçüm kümelerinin ayrılması.
- **İP6 — Ölçüm ve ablasyon** (Aralık–Ocak): eş-gecikme çerçevesi, gürültü tabanı, ablasyon kolları, ölçüm hijyeni bekçileri.
- **İP7 — Güvenilirlik** (Ocak): konformal risk kontrolü, çekinme mekanizması.
- **İP8 — Raporlama** (Ocak): rapor, sunum, belgelerin derlenmesi.

**Başlıca risk:** hedef donanımda gecikmenin dizüstü ölçümünden sapması. Azaltma: çerçeve donanımdan bağımsız kurgulandı, ölçüm hedef kartta yinelenecek.
