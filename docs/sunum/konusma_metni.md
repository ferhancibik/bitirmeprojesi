# Konuşma Metni — Bitirme Projesi Araştırma Önerisi Sunumu

**Sahnede ~11,5 dakika.** Net konuşma 8,7 dakika; başlıklardaki süreler
duraklama ve slayt geçişleri dâhil ölçülmüş değerlerdir ve toplamı 11 dk 20 sn eder.
İsteğe bağlı ek bu süreye dâhil değil.

> **Üslup:** Cümleler kısa. Terimi önce günlük dille söyle, sonra adını koy.
> Slaytta yazanı okuma. Köşeli parantezler sahne yönergesidir, söylenmez.

---

## Slayt 1 — Kapak · 35 sn

Herkese iyi günler. Ben Ferhan Çıbık, bilgisayar mühendisliği son sınıf öğrencisiyim.

Projem tek cümleyle şu: bir insansız hava aracı uçuyor, altında aşağı bakan bir kamera var. Ben bu görüntüden dört soruya aynı anda cevap arıyorum — **aşağıda ne var, hareket ediyor mu, buraya inilebilir mi, ben neredeyim.**

Ama projenin asıl derdi bu soruları cevaplamak değil. Asıl derdi şu: **verdiğim cevaba ne kadar güvenebileceğimi bilmek.**

[Bir saniye bekle, sonra geç.]

---

## Slayt 2 — İçindekiler · 15 sn

Sunum iki bölüm. İlk altı slaytta projeyi anlatacağım. Sonraki altı slaytta derste gördüğümüz Endüstri 4.0 kavramlarının projede nerede karşılık bulduğunu göstereceğim.

---

## Slayt 3 — Problem ve Motivasyon · 55 sn

Ekrandaki, hava aracının yüz metreden gördüğü sahne. Buradan dört iş çıkarmam gerekiyor.

**Bir:** nesneler çok küçük — yüz metreden bir insan sadece birkaç piksel.

**İki:** kamera da hareket ediyor. Görüntüde bir araba kayıyorsa, araba mı gidiyor yoksa ben mi uçuyorum, ayırmam lazım.

**Üç:** iniş için düz bir yer arıyorum ama orada tanımadığım bir engel olabilir. Gölge bile yanıltabilir.

**Dört:** GPS kesilirse nerede olduğumu sadece görüntüden bulmalıyım.

Ve kritik nokta — [yavaşla] bunlar dört ayrı problem değil. **Dördü de aynı kareden çıkıyor.** Görüntü bozulunca dört cevap birden bozuluyor. Bugün bu modüller birbirinden habersiz çalışıyor; biri görüntünün bozuk olduğunu fark etse bile diğerlerine söylemiyor.

---

## Slayt 4 — Amaç, Kapsam ve Literatürdeki Boşluk · 55 sn

Üstteki koyu şerit projenin amacı: **görüntünün kalitesi ve geometrisi hakkındaki bilgiyi kararlar arasında paylaşmak, ve bunun hatayı ne kadar azalttığını ölçmek.**

Tablo, literatürdeki beş yöntem ailesini gösteriyor; her birinin güçlü olduğu ve eksik kaldığı bir yer var. Nesne bulan yöntemler hızlı ama hareketi söylemiyor. Konum kestirenler tek kamerayla mesafeyi ölçemiyor. İniş analizi düzlüğü buluyor ama gölgeye yanılıyor.

Son satır benim için en önemlisi. Hata oranına matematiksel güvence veren yöntemler var — buna **risk denetimi** deniyor. Ama literatürde hep *tek bir göreve* uygulanmış.

Turuncu şerit boşluğu söylüyor: bu güvence **hiç ortak bir görüntü kanıtına ve birden fazla göreve bağlanmamış.** Doldurmayı önerdiğim boşluk bu.

---

## Slayt 5 — Sistem Mimarisi · 55 sn

Bu şema sistemin tamamı, soldan sağa okuyorum.

**Solda** kamera sürekli kare üretiyor; her kareyle zaman damgası ve GPS'in çalışıp çalışmadığı bilgisi geliyor.

**Ortada** dört görev modülü: tespit, hareket analizi, iniş alanı, odometri. Şu an birbirinden bağımsız çalışıyorlar.

**Sağdaki turuncu kutu projenin yeni kısmı.** Her kare için on üç ölçüm topluyorum — görüntü ne kadar bulanık, ışık nasıl, geometri tutarlı mı, takip kararlı mı. Ben bunlara **kanıt** diyorum. Karar eşiğini de bu kanıta bakarak seçiyorum.

**En sağda üç sonuç var:** ya net karar, ya güven etiketiyle karar, ya da kanıt zayıfsa **çekinme** — yani "ben bu kareye karar vermiyorum".

---

## Slayt 6 — Kanıt Vektörü · 65 sn

Sunum boyunca "kanıt" diyorum; burada ne olduğunu gösteriyorum. On üç ölçümü üç soru altında topluyorum.

**Görüntü net mi?** Bulanıklık ve ışık.
**Sahne tutarlı mı?** Yani kameranın hareketini ne kadar güvenilir hesaplayabiliyorum — eşleşen nokta sayısı, bunların ne kadarının geometriyle uyuştuğu.
**Takip sürüyor mu?** Nesneyi ya da kendi konumumu kaybetmiş miyim.

Şunu özellikle vurgulayayım: **bu ölçümlerin çoğunu modüller zaten hesaplıyor**, ama kendi içinde kullanıp atıyor. Ben sıfırdan yeni ölçüm icat etmiyorum — **zaten var olan ama çöpe giden bilgiyi** saklayıp karara veriyorum.

Her sütun iyi, orta ya da zayıf diye etiketleniyor. Sağdaki kart karenin genel durumu ve **üçünün en kötüsü** seçiliyor. Bu örnekte görüntü iyi ama takip zayıf, o yüzden kare zayıf sayılıyor. Bilerek böyle: **tek bir ciddi sorun, iyi ölçümlerin arkasına saklanmasın diye.**

---

## Slayt 7 — Özgün Katkı · 95 sn  ⭐ *en önemli slayt — acele etme*

Projenin kalbi bu slayt.

**Soldaki turuncu kutu bugün yaygın olarak yapılan şey:** eşik deneme-yanılmayla seçiliyor, elimdeki veride en iyi skoru veren değer alınıyor. Çalışır, ama [yavaşla] **bu eşik hata oranı konusunda hiçbir söz vermiyor.** Hava kararınca ya da daha yüksekten uçunca aynı sonucu vermiyor.

"Eşik" derken şunu kastediyorum: sistem her karar için bir puan üretir, ben hangi puanın üstünde "evet" diyeceğime karar vermek zorundayım.

**Sağdaki mavi kutu önerdiğim yöntem, üç adım.** Bir: verinin bir kısmını sadece eşik hesaplamak için ayırıyorum — kalibrasyon kümesi. İki: o kareleri iyi, orta, zayıf etiketine göre üç gruba ayırıyorum. Üç: her grup için "en fazla yüzde beş hata" gibi bir hedef koyup eşiği **o hedeften geriye doğru hesaplıyorum.**

Sonuç alttaki kutuda: beklenen hata hedefi aşmıyor. Ve bu bir tahmin değil, **ispatlanmış bir güvence.** Yöntemin adı konformal risk denetimi.

[Tabloya geç]

Alttaki tablo dört hipotezim ve her birini hangi ölçütle sınayacağım. Dördünde de **önerdiğim yöntemi aynı sistemin yeniliksiz hâliyle karşılaştırıyorum** — iddiamı "güzel çalıştı" diyerek değil, yeniliksiz hâli geçip geçmediğine bakarak doğrulayacağım.

---

## Slayt 8 — Bir Uçuşta Ne Oluyor · 50 sn

Pratikte ne demek, görelim. Üç panelde **aynı sahne** var; değişen tek şey görüntünün kalitesi.

**Solda** her şey yolunda, sistem "inişe uygun" diyor. Mevcut yaklaşım da aynı şeyi söylerdi — fark yok.

**Ortada** gölge düşmüş. Sistem yine karar veriyor, ama yanına "bundan şu kadar eminim" bilgisini ekliyor.

**Sağda** görüntü bulanık, GPS kesik. [Vurgula] Mevcut yaklaşım burada **yine "uygun" derdi** — çünkü görüntünün bozulduğunu bilmiyor. Önerdiğim sistem karar vermiyor, kareyi operatöre bırakıyor.

Net söyleyeyim: **çekinme bir arıza değil, bilerek tasarladığım bir davranış.** Yanlış "uygun" demenin bedeli, "emin değilim" demenin bedelinden çok daha ağır.

---

## Slayt 9 — Endüstri 4.0'ın Üç Yapısı · 35 sn

Buradan sonrası Endüstri 4.0 bölümü. Derste üç temel yapıyı gördük; üçü de projede var.

**Nesnelerin interneti:** uçak, kamera ve yer istasyonu ortak bir veri formatıyla haberleşiyor.
**Hizmetlerin interneti:** algılamayı servis gibi tasarladım — arayüz sabit kaldıkça arkadaki modeli değiştirebilirim.
**Siber-fiziksel sistem:** uçuşun sanal bir kopyası var, kararlar uçağın üstünde veriliyor.

Derste bunları fabrika üzerinden konuştuk. **Fabrikanın yerine hava aracı koyunca mantık değişmiyor.**

---

## Slayt 10 — Dokuz Teknolojik Unsur · 35 sn

Dersteki dokuz unsura tek tek baktım.

**Altısı doğrudan var:** büyük veri, otonom robotlar, simülasyon, sistem entegrasyonu, nesnelerin interneti, siber güvenlik. Turuncu çizgili büyük veri en güçlüsü — her kareden on üç ölçüm çıkıyor.

**Bulut bilişim yarım:** model bulutta eğitiliyor, karar uçakta veriliyor.

**Eklemeli imalat ve artırılmış gerçeklik bilerek gri** — bu projenin konusu değiller. Hepsini zorla bağlamak yerine **olmayanı açıkça söylemeyi tercih ettim.**

---

## Slayt 11 — Altı Prensip · 45 sn  ⭐ *Endüstri 4.0 bölümünün en önemlisi*

Bu bölümün en önemli slaydı. Her prensibin yanında projedeki karşılığı **ve onu hangi sayıyla ölçeceğim** yazıyor — prensibi sadece iddia etmiyorum, ölçülebilir hâle getiriyorum.

**Karşılıklı çalışabilirlik:** modüller ortak kare kimliği ve kanıt kaydı üzerinden konuşuyor.
**Sanallaştırma:** gerçekte tekrarlayamadığım GPS kesintilerini sanalda istediğim kadar deniyorum.

**Turuncu satır, özerk yönetim, en güçlü iddiam:** eşik **uçağın üstünde** seçiliyor, yere sorulmuyor. Bağlantı kopsa bile sistem karar üretmeye devam ediyor.

**Gerçek zamanlı yetenek:** kanıt ve karar aynı karede oluşuyor.
**Son ikisi:** model değiştirilebiliyor, yeni görev eklemek eskileri bozmuyor.

---

## Slayt 12 — Üç Entegrasyon · 35 sn

Derste entegrasyonun üç türünü gördük.

**Dikey** — en alttaki sensörden en üstteki sisteme. Bende karşılığı uçağın içi: kameradan yer istasyonuna kadar her adım **aynı kare numarasına** bağlı.

**Yatay** — dış dünyayla bağlantı: açık veri kümeleri, hazır model ağırlıkları, ortak değerlendirme ölçütleri.

**Turuncu kart, uçtan uca:** ham görüntüden deney raporuna kadar format hiç kopmuyor. Bu sayede herhangi bir karar için sonradan **"bu karar neden böyle verildi"** sorusunu cevaplayabiliyorum.

---

## Slayt 13 — Sanallaştırma ve Veri Analitiği · 30 sn

**Sanal kopya:** yüksekliği, ışığı ve bulanıklığı istediğim gibi ayarlayabildiğim uçuş ortamı.
**Senaryo tekrarı:** GPS kesintisini gerçek uçuşta denemek tehlikeli ve pahalı; sanalda elli kez deneyebilirim.
**Veri analitiği:** on üç ölçüm üç başlığa iniyor, her uçuştan sonra otomatik rapor çıkıyor.
**Güvenilir karar:** eşik hedef hata oranından türetiliyor.

Alttaki şerit bunları derste gördüğümüz dört değerlendirme başlığına bağlıyor.

---

## Slayt 14 — Siber-Fiziksel Katmanlar · 40 sn

Son içerik slaydı, katmanları aşağıdan yukarı okuyorum.

En altta **fiziksel sistem** — uçak, kamera, yer istasyonu. Üstünde **uç bilişim**, hesaplar uçakta. Sonra **her kararın kaydı.** Turuncu katman sistemin merkezi: **otonom karar.** En üstte **sanal ikiz ve insan-makine iş birliği.**

Bu, Lee'nin siber-fiziksel sistem mimarisine dayanıyor; ben projeye uyarlarken katmanları ayırdım.

Derste gördüğümüz SCADA ile de bağlanabilir: SCADA bir fabrikayı uzaktan izleyip veri toplayan sistemdi; burada yer istasyonu aynı işi yapıyor — **tek fark izlenen şeyin havada uçması.**

---

## Slayt 15 — Kaynaklar ve Kapanış · 35 sn

Kaynaklarım burada: solda projenin teknik temelleri, sağda Endüstri 4.0 kaynakları. Numaralar rapordaki listeyle aynı, toplam altmış bir kaynak var.

**[Kapanış — ezberle:]**

Özetle: dört görev aynı görüntüden besleniyor, o görüntü bozulunca dördü birden bozuluyor. Ben görüntünün ne kadar güvenilir olduğunu ölçüp **bu bilgiyi karar eşiğine bağlıyorum**; kanıt zayıfsa sistem karar vermek yerine çekiniyor. İddiamı dört hipotezle, yeniliksiz hâliyle karşılaştırarak sınayacağım.

Dinlediğiniz için teşekkür ederim. Sorularınızı alabilirim.

---

## ⚑ İSTEĞE BAĞLI EK — "Şu ana kadar ne yaptın?" · 55 sn

> Hoca sorarsa, ya da Slayt 7'den sonra kendin eklemek istersen.
> **Öneriyi "sadece fikir" olmaktan çıkarır.** Süreye dahil değil.

Şu ana kadar sistemin **iskeleti kodlandı ve çalışıyor:** dört görev modülü de yazıldı, yetmiş birim testi geçiyor, uçtan uca bir oturum baştan sona hatasız akıyor.

Nesne tespiti için VisDrone veri kümesiyle gerçek bir model eğittim — altı bin beş yüz görüntü, elli epoch. mAP elli skoru, modelin **hiç görmediği resmî test kümesinde**, **sıfır virgül altı bir sekiz**; taşıt sınıfında sıfır virgül seksen dört.

Odometriyi KITTI'den gerçek veriyle test ettim: sağlıklı durumda ortalama hata **0.70 metre**, GPS kesintisi simüle edilince **16.66 metreye** çıkıyor. Yani önerimin çözmeye çalıştığı problemin gerçek olduğunu sayısal olarak gösterdim.

Sırada **kanıt vektörünü tek kayıtta toplamak ve eşik kalibrasyonunu kurmak** var — Y1 ve Y2. Dört hipotez deneyi ondan sonra koşulacak.
