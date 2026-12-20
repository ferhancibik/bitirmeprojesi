# Bütün Sunumun Mantığı — 15 Slayt, Sıfırdan

> **Bu dosya tek başına yeter.** Hepsini okursan sunumun tamamını anlarsın.
> Bir slaytı daha derin istersen sonunda hangi dosyaya bakacağın yazıyor.
>
> Ezber yok. Her slaytta üç şey var:
> **① Bu slayt niye var? ② Ne diyor? ③ Nasıl anlatacaksın?**

---

# 🎯 ÖNCE: Bütün sunum tek bir hikâye

Slaytlar rastgele sıralanmamış. Bir hikâye anlatıyorlar ve sıra şu:

```
3 →  "Bir sorun var."
4 →  "Kimse çözmemiş."
5 →  "Benim çözümüm şöyle duruyor."
6 →  "Çözümün kalbi olan şey tam olarak bu."
7 →  "Ve matematiği şöyle işliyor."
8 →  "Pratikte böyle görünüyor."
```

Bu altı cümleyi aklında tut. Metni tamamen unutsan bile bu sırayla konuşabilirsin.

İkinci yarı (9-14) ayrı bir hikâye: *"derste öğrendiklerimiz bu projede nerede?"*

---

# 📖 BÖLÜM I — PROJE

---

## SLAYT 1 — Kapak

### ① Niye var?
Seni tanıtmak ve **projeyi 30 saniyede anlatmak.** Dinleyici buradan sonra
"bu çocuk ne yapıyor" sorusuna cevap almış olmalı.

### ② Ne diyor?
Bir İHA uçuyor, altında aşağı bakan bir kamera var. Bu görüntüden **dört soru**:
- Aşağıda ne var?
- Hareket ediyor mu?
- Buraya inilebilir mi?
- Ben neredeyim?

### ③ Nasıl anlatacaksın?
Dört soruyu say, sonra **sus ve şu cümleyi ayrı söyle:**

> *"Ama projenin asıl derdi bu soruları cevaplamak değil.
> Asıl derdi, verdiğim cevaba ne kadar güvenebileceğimi bilmek."*

**Bu cümle sunumun tamamının anahtarı.** Herkes "nesne tespiti yaptım" der.
Sen "cevabıma ne kadar güveneceğimi ölçüyorum" diyorsun. Fark burada.

---

## SLAYT 2 — İçindekiler

### ① Niye var?
Dinleyiciye yol haritası vermek. 20 saniye, geç.

### ③ Nasıl anlatacaksın?
> *"İki bölüm: ilk altı slayt proje, sonraki altı slayt Endüstri 4.0."*

Hepsi bu. Burada oyalanma.

---

## SLAYT 3 — Problem ve Motivasyon

### ① Niye var?
**İhtiyacı kurmak.** Henüz çözümden bahsetmiyorsun; "ortada gerçek bir sorun var"
diyorsun. Bunu yapmadan çözüm anlatırsan kimse neden umursasın bilmez.

### ② Ne diyor?
Ekranda 100 metreden çekilmiş bir sahne. Dört zorluk:

| # | Zorluk | Günlük dille |
|---|---|---|
| 1 | Nesneler çok küçük | *100 metreden insan birkaç piksel* |
| 2 | Kamera da hareketli | *Araba mı gidiyor, ben mi uçuyorum?* |
| 3 | Engel belirsiz | *Gölgeyi çukur sanabilirim* |
| 4 | GPS kesilebilir | *O zaman yerimi sadece görüntüden bulmalıyım* |

### ③ Nasıl anlatacaksın?
Dördünü hızlıca say, sonra **yavaşla** ve asıl noktayı vur:

> *"Bunlar dört ayrı problem değil. **Dördü de aynı kareden çıkıyor.**
> Görüntü bozulunca dört cevap birden bozuluyor."*

Ve ekle:

> *"Bugün bu modüller birbirinden habersiz çalışıyor. Odometri 'ben kayboldum'
> dese bile iniş modülü bunu duymuyor ve kararını aynı rahatlıkla veriyor."*

👉 **Slayt 3'ün tek işi:** *"görüntü ortak, arıza da ortak, ama haberleşme yok."*

---

## SLAYT 4 — Amaç ve Literatürdeki Boşluk

### ① Niye var?
*"Bu sorunu benden önce kimse çözmemiş mi?"* sorusunu cevaplamak.
Akademide **boşluk göstermek zorundasın** — yoksa "bu zaten var" derler.

### ② Ne diyor?
Tablodaki beş satır, beş yöntem ailesi. Her birinin yapabildiği ve yapamadığı:

| Aile | Yapar | Yapamaz |
|---|---|---|
| Tespit ve takip | Nesneyi bulur | *"Gidiyor mu duruyor mu" demez* |
| İniş analizi | Düz yer bulur | *Gölgeye yanılır* |
| Görsel odometri | Yörünge çıkarır | *"Kaç metre" diyemez* |
| Referans eşleştirme | Aynı yeri bulur | *Nesnenin orada olduğunu kanıtlamaz* |
| **Risk denetimi** | **Hata oranına garanti verir** | **Hep tek göreve uygulanmış** |

İlk dördü senin **kullandığın** şeyler. Beşincisi **ödünç aldığın** matematik.

### "Risk denetimi" nedir? (tek cümle)
Düşünme yönünü ters çeviren bir yöntem:
- Normal: *eşiği seç → hatana bak*
- Risk denetimi: *"en fazla %5 hata istiyorum" de → eşiği o hesaplasın*

### ③ Nasıl anlatacaksın?
> *"Parçalar literatürde ayrı ayrı var; **birleştiren yok.**
> Hata garantisi veren yöntemler hep tek göreve uygulanmış ve
> görüntünün kendi kalitesine hiç bağlanmamış. Ben ikisini birden yapıyorum."*

---

## SLAYT 5 — Sistem Mimarisi

### ① Niye var?
*"Peki senin sistemin neye benziyor?"* — kuş bakışı resim.

### ② Ne diyor?
Üç bölge, soldan sağa:

```
SOL              ORTA                    SAĞ (yeni)        ÇIKIŞ
kamera    →   4 görev modülü      →   kanıt katmanı  →   karar
+ saat        tespit                   13 ölçüm           güvenli karar
+ GPS durumu  hareket                  eşiği seç          çekinme
              iniş
              odometri
```

### Buradaki tek yenilik
**Sağdaki turuncu kutu.** Orada eşik **sabit değil** — kareden kareye değişiyor.

### Üç çıkış
| Çıkış | Ne zaman | Anlamı |
|---|---|---|
| Karar | Kanıt iyi | *"İnişe uygun."* |
| Güven etiketiyle | Kanıt orta | *"Uygun ama görüntü puslu, dikkat."* |
| **Çekinme** | Kanıt zayıf | *"Karar vermiyorum, sen bak."* |

### ③ Nasıl anlatacaksın?
> *"Akış şöyle. **Yeni olan tek şey sağdaki kutu:** eşiği sabit tutmak yerine
> görüntünün kalitesine göre seçiyorum. Ve kanıt çok zayıfsa sistem hiç karar vermiyor."*

---

## SLAYT 6 — Kanıt Vektörü

### ① Niye var?
Slayt 5'te "kanıt" dedin ama **ne olduğunu söylemedin.** Bu slayt o boşluğu dolduruyor.

### ② Ne diyor?
13 ölçüm, üç gruba ayrılmış. Her grup **bir soruya** cevap veriyor:

| Grup | Soru | İçinde ne var |
|---|---|---|
| 🟦 **Görüntü** (3) | *Net mi?* | bulanıklık, ışık-kontrast, tespit güveni |
| 🟩 **Geometri** (6) | *Sahne tutarlı mı?* | eşleşme sayısı/oranı, izdüşüm hatası, hizalama, nokta dağılımı, hedef desteği |
| 🟥 **Kararlılık** (4) | *Takip sürüyor mu?* | iz yaşı, kimlik değişimi, odometri sağlığı, ölçek kayması |

### Geometri grubu ne demek? (en çok karıştırılan)
Sistem A karesinde belirgin noktalar bulur (bina köşesi, yol çizgisi), aynı noktaları
B karesinde arar, eşleştirir, "demek ki kamera şu kadar kaydı" der.
Bu 6 ölçüm, **o eşleştirmenin ne kadar sağlam olduğunu** söyler.

> *Nokta dağılımı neden önemli?* Masanın tek köşesinden tutup nereye kaydığını
> anlamaya çalış — zor. Dört köşesinden tut — kolay. Aynı mantık.

### İki kritik nokta

**A) 13 sayı → 3 etiket (İYİ/ORTA/ZAYIF).** Çünkü 13 sayıya bakarak karar verilmez.

**B) Karenin notu = üçünün EN KÖTÜSÜ.** Ortalama alsan, çöken takip iki iyi notun
arkasına saklanırdı. *Zincir en zayıf halkası kadar sağlamdır.*

### ③ Nasıl anlatacaksın?
> *"Bu ölçümlerin çoğunu modüller **zaten hesaplıyor**, ama kendi içinde kullanıp
> atıyor. Ben sıfırdan ölçüm icat etmiyorum — **çöpe gideni** saklayıp karara veriyorum."*

👉 Bu cümle iki soruyu birden öldürüyor: *"sistemi yavaşlatmaz mı?"* (hayır, yeni
hesap yok) ve *"yeni olan ne ki?"* (ölçümler vardı, **kullanılmıyordu**).

---

## SLAYT 7 — Özgün Katkı ⭐ *en önemli slayt*

### ① Niye var?
**Projenin kalbi.** "Senin katkın tam olarak ne?" sorusunun cevabı burada.

### ② Ne diyor?

**Soldaki turuncu kutu — bugün yapılan:** eşik deneme yanılmayla seçiliyor.
0.60 dene, 0.70 dene, hangisi iyiyse al. Çalışır **ama iki sorunu var:**
hata konusunda söz vermiyor, ve koşul değişince (sis, yükseklik, akşam) bozuluyor.

**Sağdaki mavi kutu — senin önerin, üç adım:**

1. **Kalibrasyon kümesi ayır** — veriyi üçe böl: eğitim / kalibrasyon / test.
   Kalibrasyon sadece eşik hesaplamak için, model onu hiç görmedi.
   *(Sınava kendi çalıştığın sorulardan girmek gibi olmasın diye.)*

2. **Üç gruba ayır** — Slayt 6'daki İYİ/ORTA/ZAYIF etiketini kullan.
   Her gruba **ayrı eşik.** Böylece kötü kareler iyi karelerin arkasına saklanamıyor.

3. **Eşiği hata hedefinden hesapla:**

```
Eşik 0.60 → 7 hata (%28)
Eşik 0.70 → 4 hata (%16)
Eşik 0.80 → 2 hata (%8)
Eşik 0.85 → 1 hata (%4)  ← %5'in altına ilk burada indi, bunu al
```

Eşiği sıkılaştırdıkça hata düşer. *"Hatayı %5'in altına indiren en gevşek eşik hangisi?"*
diye sorup onu alıyorsun.

### "Garanti" ne söz veriyor? (dikkat)
> **Beklenen** hata α'yı aşmaz — yani **uzun vadeli ortalama.**

*"Bu kare %95 doğrudur"* **demiyor.** Zarın beklenen değeri 3.5'tir ama hiç 3.5 atmazsın.

### Alt tablo — dört hipotez
H1 hareket, H2 iniş, H3 konum, H4 eşleşme. Dördünde de karşılaştırma
**kendi sisteminin yeniliksiz hâliyle** — çünkü aradaki tek fark senin katkın olunca,
çıkan fark da sadece ona ait olur.

### ③ Nasıl anlatacaksın?
> *"Eşiği denemeyle seçmeyi bırakıyorum. Ne kadar hata kabul ettiğimi söylüyorum,
> eşiği matematik hesaplıyor. Üstelik bunu görüntü kalitesine göre ayrı ayrı yapıyorum."*

⚠️ **Dilini dikkat et:** bu kısım henüz kodlanmadı. *"Hesaplıyorum"* değil
**"hesaplayacağım"** de.

📂 Daha derini: `anlamak_icin_slayt7.md`

---

## SLAYT 8 — Bir Uçuşta Ne Oluyor

### ① Niye var?
Slayt 7 soyuttu. Bu slayt onu **somutlaştırıyor.** "Yani pratikte ne oluyor?"

### ② Ne diyor?
Üç panelde **aynı sahne**, değişen tek şey görüntü kalitesi:

| Panel | Durum | Mevcut yaklaşım | Senin sistemin |
|---|---|---|---|
| Sol | Her şey net | "uygun" | "uygun" — *fark yok* |
| Orta | Gölge düşmüş | "uygun" | "uygun, ama şu kadar eminim" |
| Sağ | Bulanık + GPS yok | **"uygun"** ⚠️ | **"karar vermiyorum"** |

### ③ Nasıl anlatacaksın?
Sağ paneli vurgula:

> *"Mevcut yaklaşım burada **yine 'uygun' derdi** — çünkü görüntünün bozulduğunu
> bilmiyor. Benim sistemim karar vermiyor, kareyi operatöre bırakıyor."*

Sonra kapat:

> *"Çekinme bir arıza değil, bilerek tasarladığım bir davranış. Yanlış 'uygun'
> demenin bedeli, 'emin değilim' demenin bedelinden çok daha ağır."*

---

# 🏭 BÖLÜM II — ENDÜSTRİ 4.0

> **Bu bölümün mantığı:** *"Derste öğrendiklerimiz bu projede nerede?"*
> Sıra soyuttan somuta gidiyor: ne olduğu → hangi teknolojiler → hangi prensipler
> → nasıl bağlanıyor → nasıl karara dönüşüyor → katmanlı resim.

---

## SLAYT 9 — Üç Yapı

### ① Niye var?
Endüstri 4.0'ın **tanımı.** Bölümü açan slayt.

### ② Ne diyor?
| Yapı | Ne demek | Projede |
|---|---|---|
| **Nesnelerin İnterneti** | Cihazlar birbiriyle konuşur | Uçak, kamera, yer istasyonu ortak formatla haberleşiyor |
| **Hizmetlerin İnterneti** | İşlevler servis gibi sunulur | Algılama bir servis; arayüz sabit kaldıkça modeli değiştirebilirim |
| **Siber-Fiziksel Sistem** | Fiziksel şeyin sanal kopyası var, karar orada veriliyor | Uçuşun sanal kopyası var, karar uçakta |

### ③ Nasıl anlatacaksın?
> *"Derste bunları fabrika üzerinden konuştuk. **Fabrikanın yerine hava aracı
> koyunca mantık değişmiyor** — akıllı fabrikanın yerini akıllı hava aracı alıyor."*

Bu cümle bütün bölümün gerekçesi. Projen bir fabrika değil ama **aynı mantık.**

---

## SLAYT 10 — Dokuz Teknolojik Unsur

### ① Niye var?
Dersteki dokuz teknolojiye **tek tek** bakıp dürüst bir envanter çıkarmak.

### ② Ne diyor?
| Unsur | Durum | Projede nerede |
|---|---|---|
| Büyük Veri | ● | 6.471 görüntü, 38.759 etiket, kare başına 13 ölçüm |
| Otonom Robotlar | ● | Karar araç üstünde, çevrimdışı çalışıyor |
| Simülasyon | ● | Sunucu taklidi + GPS kesintisi + sentetik veri |
| Sistem Entegrasyonu | ● | Ortak kare kimliği (`schema.py`) |
| Nesnelerin İnterneti | ● | Araç–sunucu protokolü (`teknofest_client.py`) |
| Siber Güvenlik | ● | Sır yönetimi + paket doğrulama + denetim kaydı |
| Bulut Bilişim | ◐ | Eğitim bulutta, karar araçta |
| Eklemeli İmalat | — | Kapsam dışı |
| Artırılmış Gerçeklik | — | Kapsam dışı |

### ③ Nasıl anlatacaksın?
> *"Altısı doğrudan var, biri yarım, ikisi kapsam dışı. Hepsini zorla bağlamak
> yerine **olmayanı açıkça söylemeyi tercih ettim.**"*

👉 Son cümle puan kazandırır. Her kutuyu doldurmaya çalışan öğrenci değil,
neyin olmadığını bilen öğrenci ciddiye alınır.

📂 Her birinin dosya adıyla cevabı: `anlamak_icin_slayt10.md`

---

## SLAYT 11 — Altı Prensip ⭐ *bu bölümün en önemlisi*

### ① Niye var?
Slayt 10 "hangi teknolojiler var" diyordu. Bu slayt **"hangi tasarım ilkelerine
uyuyorum ve bunu nasıl ölçeceğim"** diyor. Sağ sütun bu slaytı özel yapıyor.

### ② Ne diyor?
| Prensip | Projede | Ölçtüğün sayı |
|---|---|---|
| Karşılıklı Çalışabilirlik | Modüller ortak kayıt üzerinden konuşuyor | Şemaya uygun paket oranı |
| Sanallaştırma | Kesinti senaryoları sanalda tekrarlanıyor | Senaryo tekrar sayısı |
| **Özerk Yönetim** ⭐ | **Eşik araç üstünde seçiliyor** | Araçta karar gecikmesi [ms] |
| Gerçek-Zamanlı Yetenek | Kanıt ve karar aynı karede | Kare süresi [ms] |
| Hizmet Oryantasyonu | Model değişebilir, arayüz sabit | Arayüz uyumu |
| Modülerlik | Yeni görev eskileri bozmuyor | Yeniden kalibre edilen karar sayısı |

### ③ Nasıl anlatacaksın?
Önce sağ sütunu vurgula:

> *"Her prensibin yanında **onu hangi sayıyla ölçeceğim** yazıyor.
> Prensibi sadece iddia etmiyorum, ölçülebilir hâle getiriyorum."*

Sonra turuncu satırı öne çıkar:

> *"Özerk yönetim en güçlü iddiam: eşik **uçağın üstünde** seçiliyor, yere
> sorulmuyor. Bağlantı kopsa bile sistem karar üretmeye devam ediyor."*

---

## SLAYT 12 — Üç Entegrasyon

### ① Niye var?
Endüstri 4.0'da "her şey bağlı olmalı" denir. Bu slayt **neyin neye bağlı
olduğunu** üç yönde gösteriyor.

### ② Ne diyor?
| Tür | Ne demek | Projede |
|---|---|---|
| **Dikey** | En alttaki sensörden en üstteki sisteme | Kameradan yer istasyonuna, her adım **aynı kare numarasına** bağlı |
| **Yatay** | Dış dünyayla, ekosistemle | Açık veri kümeleri, hazır model ağırlıkları, ortak ölçütler |
| **Uçtan uca** ⭐ | Sürecin başından sonuna | Ham görüntüden deney raporuna kadar **format hiç kopmuyor** |

### ③ Nasıl anlatacaksın?
Turuncu kartı (uçtan uca) vurgula, çünkü en güçlüsü o:

> *"Ham görüntüden deney raporuna kadar format kopmuyor. Bu sayede herhangi bir
> karar için sonradan **'bu karar neden böyle verildi'** sorusunu cevaplayabiliyorum."*

İzlenebilirlik — uçak indiren bir sistemde bu çok değerli.

---

## SLAYT 13 — Sanallaştırma ve Veri Analitiği

### ① Niye var?
Slayt 11'deki prensipleri **çalışır hâlde** göstermek. Dört kart, dört somut şey.

### ② Ne diyor?
| Kart | Ne |
|---|---|
| **Sanal kopya** | İrtifa, ışık, bulanıklığı istediğim gibi ayarladığım uçuş ortamı |
| **Senaryo tekrarı** | GPS kesintisini gerçekte defalarca deneyemem; sanalda 50 kez denerim |
| **Veri analitiği** | 13 ölçüm → 3 başlık, her uçuştan sonra otomatik rapor |
| **Güvenilir karar** | Eşik hedef hata oranından türetiliyor |

### ③ Nasıl anlatacaksın?
> *"GPS kesintisini gerçek uçuşta denemek hem tehlikeli hem pahalı.
> Sanalda elli kez denedim — **16.66 metrelik sonuç buradan çıktı.**"*

Somut sayıyı buraya iliştir, kartlar canlansın.

---

## SLAYT 14 — Siber-Fiziksel Katmanlar

### ① Niye var?
Bütün sistemi **katmanlı tek bir resimde** toplamak. Bölümün kapanışı.

### ② Ne diyor? (aşağıdan yukarı oku)
```
┌─ İnsan-makine iş birliği   ← operatör devreye girer
├─ Sanal ikiz                ← uçuşun sanal kopyası
├─ OTONOM KARAR ⭐           ← sistemin merkezi
├─ Karar kaydı               ← her karar izlenebilir
├─ Uç bilişim                ← hesap uçağın üstünde
└─ Fiziksel sistem           ← uçak, kamera, yer istasyonu
```

### ③ Nasıl anlatacaksın?
Aşağıdan yukarı oku, sonra **iki cümle ekle:**

> *"Bu, Lee'nin siber-fiziksel sistem mimarisine dayanıyor; ben projeye uyarlarken
> katmanları ayırdım."*

*(Bu cümle önemli — kaynakta beş katman var, sende altı. Hoca sormadan sen söyle.)*

> *"Derste gördüğümüz SCADA ile de bağlanabilir: SCADA bir fabrikayı uzaktan izleyip
> veri toplayan sistemdi; burada yer istasyonu aynı işi yapıyor — **tek fark izlenen
> şeyin havada uçması.**"*

---

## SLAYT 15 — Kaynaklar ve Kapanış

### ① Niye var?
Akademik kapanış. Ve **son izlenimi** bırakmak.

### ③ Nasıl anlatacaksın?
Kaynakları 10 saniyede geç ("solda teknik temeller, sağda Endüstri 4.0, toplam 61 kaynak"),
sonra **ezberlediğin kapanışı** söyle:

> *"Özetle: dört görev aynı görüntüden besleniyor, o görüntü bozulunca dördü birden
> bozuluyor. Ben görüntünün ne kadar güvenilir olduğunu ölçüp bu bilgiyi karar
> eşiğine bağlıyorum; kanıt zayıfsa sistem karar vermek yerine çekiniyor.
> İddiamı dört hipotezle, yeniliksiz hâliyle karşılaştırarak sınayacağım."*

> *"Dinlediğiniz için teşekkür ederim, sorularınızı alabilirim."*

---

# 🧠 HER ŞEYİ UNUTURSAN — bu altı cümle yeter

1. Dört görev aynı kameradan besleniyor, görüntü bozulunca dördü birden bozuluyor.
2. Modüller bunu birbirine söylemiyor — boşluk bu.
3. Her kareden 13 ölçüm topluyorum, üç soruya indiriyorum, en kötüsünü alıyorum.
4. Karar eşiğini bu nota göre, **hedef hata oranından geriye** hesaplıyorum.
5. Kanıt zayıfsa sistem karar vermiyor, **çekiniyor.**
6. Bu bir **araştırma önerisi**: altyapı çalışıyor, kanıt katmanı ve deneyler sırada.

⚠️ **6. maddeyi asla atlama.** Projeyi "bitti" gibi sunarsan, yapılmamış kısım
yakalandığında güvenilirliğin gider. "Öneri" dediğin an eksikler **plan** olur.

---

# 📂 Daha derin anlatım hangi dosyada?

| Slayt | Dosya |
|---|---|
| 4, 5, 6 | `anlamak_icin.md` |
| 7 (konformal risk denetimi) | `anlamak_icin_slayt7.md` |
| 10 (dokuz unsur) | `anlamak_icin_slayt10.md` |
| Soru-cevap, sayılar, tuzaklar | `savunma_notlari.md` |
| Sahnede söyleyeceğin metin | `konusma_metni.md` |
