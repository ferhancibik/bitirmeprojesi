# Slayt 4, 5, 6 — Sıfırdan Anlama Rehberi

> **🧭 Nereden başlamalı?** Bütün sunumun mantığını baştan sona anlatan ana belge:
> **`butun_sunumun_mantigi.md`**. Bu dosya onun 4-5-6 bölümünün derinleştirilmiş hâli.

> Bu belge sunum metni değil. **Sen anla diye** yazıldı.
> Bir kere oku, sonra konuşma metnine dön — her cümlenin neden orada olduğunu göreceksin.

---

# 0. Önce şu tek fikri otur ve anla — üçü de buna bağlı

Bir röntgen düşün. Doktor bakıyor, diyor ki: **"burada kırık var, %80 eminim."**

Şimdi soru: **röntgen bulanıksa ne olacak?**

İyi doktor der ki: *"bu film berbat çekilmiş, ben buna bakıp karar vermem, tekrar çekin."*
Kötü sistem ise filmin kalitesine hiç bakmaz, yine **"%80 eminim"** der. Çünkü
sadece görüntünün **içine** bakar, görüntünün **kendisine** bakmaz.

İşte senin projen tam olarak bu.

- Dört modülün var. Hepsi aynı röntgene bakan dört ayrı doktor gibi.
- Hiçbiri "acaba bu görüntü güvenilir mi?" diye sormuyor.
- Ve birbirleriyle konuşmuyorlar.

**Senin yaptığın:** görüntünün kendisine bir not ver, bu notu dört modüle birden
dağıt, ve not düşükse sistemin kararını sıkılaştır ya da hiç karar verdirme.

Bu kadar. Geri kalan her şey bunun detayı.

---

# 1. Her şeyin kilidi: "eşik" ne demek?

Bunu anlamazsan 4, 5 ve 6 anlaşılmaz. O yüzden en baştan.

**Model sana "evet/hayır" demez. Sayı der.**

Mesela iniş modülü bir yere bakar ve der ki: **"uygunluk puanı 0.73"**

0.73 tek başına bir karar değil. Karar şurada doğuyor:

| Eşiği kaça koyarsan | 0.73 ne olur |
|---|---|
| 0.70 | **uygun** ✅ |
| 0.80 | **uygun değil** ❌ |

Aynı görüntü. Aynı model. Aynı 0.73. **Ama cevap değişti.**
Yani kararı veren model değil, **senin seçtiğin eşik.**

İşte bütün proje bu eşiğin nasıl seçileceği üzerine.

### Bugün eşik nasıl seçiliyor? (Slayt 7'deki "turuncu kutu")

Deneme yanılma. 0.60 dene, 0.65 dene, 0.70 dene — elindeki veride hangisi en iyi
skoru veriyorsa onu al.

**Sorunu şu:** o 0.70 sayısı, **o verinin** sayısıdır.
- Hava sisli olunca puanlar kayar.
- Daha yüksekten uçunca nesneler küçülür, puanlar kayar.
- Akşam olunca kayar.

Ve en önemlisi: **o 0.70 sana hata konusunda hiçbir söz vermiyor.**
"Bu eşikle hatam en fazla şu kadar olur" diyemiyorsun. Sadece "denedim, iyi gibiydi" diyorsun.

### Senin önerin

**Tek bir sabit eşik kullanma.** Görüntünün ne kadar güvenilir olduğunu ölç, ona göre eşiği değiştir:

| Görüntü nasıl | Eşik |
|---|---|
| Net, temiz | 0.70 — normal |
| Puslu, gölgeli | 0.85 — daha sıkı, zor ikna ol |
| Bulanık + GPS yok | Karar verme, operatöre sor |

Ve bu 0.70 / 0.85 sayılarını da **gözüne göre değil**, matematikle seçiyorsun.
Nasıl seçtiğin Slayt 7'nin konusu (aşağıda bölüm 5'te var).

---

# 2. SLAYT 4 — "Literatürdeki boşluk" ne demek?

Bu slayt şunu söylüyor: *"benden önce insanlar ne yapmış, ne yapmamış?"*

## Tablodaki beş satır ne anlatıyor?

Her satır bir **yöntem ailesi** — yani bir iş kolunda çalışan insanlar.
Her birinin **yapabildiği** ve **yapamadığı** var:

| Yöntem ailesi | Ne yapar | Ne yapamaz | Günlük dille |
|---|---|---|---|
| Tespit ve takip | Nesneyi bulur | Hareket ediyor mu bilmez | *"Araba var" der ama "park hâlinde mi gidiyor mu" demez* |
| İniş alanı analizi | Düz yer bulur | Gölgeye yanılır | *Yerdeki koyu gölgeyi çukur sanabilir* |
| Görsel odometri | Kameranın yörüngesini çıkarır | Tek kamerada mesafeyi bilemez | *"İleri gittim" der, "kaç metre" diyemez* |
| Referans eşleştirme | İki görüntünün aynı yer olduğunu bulur | Nesnenin orada olduğunu kanıtlamaz | *Arka plan tuttu diye aradığın şey orada demek değil* |
| **Risk denetimi** | **Hata oranına garanti verir** | **Hep tek göreve uygulanmış** | *Bu senin ödünç aldığın matematik* |

## Son satır neden "en önemlisi"?

Çünkü ilk dört satır senin **kullandığın** şeyler. Beşinci satır senin **ödünç aldığın** şey.

**"Risk denetimi" nedir?** Düşünme yönünü ters çeviren bir istatistik yöntemi:

- **Normal yol:** eşiği seç → ne kadar hata yaptığına bak.
- **Risk denetimi:** *"en fazla %5 hata istiyorum"* de → yöntem sana o eşiği **hesaplar.**

Yani hatayı sonuç olarak görmüyorsun, **girdi olarak veriyorsun.**
Ve bu bir temenni değil, ispatlanmış bir matematik sonucu.

## Peki "boşluk" tam olarak ne?

Bu risk denetimi matematiği literatürde **var.** Sen icat etmiyorsun. Ama bugüne kadar:

1. Hep **tek bir göreve** uygulanmış — mesela sadece görüntü sınıflandırmaya.
2. Ve **görüntünün kendi kalitesine hiç bağlanmamış.**

Senin iddian: *"ben bunu hem ortak bir görüntü kanıtına bağlayacağım,
hem de dört göreve birden uygulayacağım. Bu daha önce yapılmadı."*

👉 **Slayt 4'ü tek cümleyle anlatman gerekirse:**
> "Parçalar literatürde ayrı ayrı var; **birleştiren yok.** Ben birleştiriyorum."

---

# 3. SLAYT 5 — Şemayı okumak

Bu slayt sadece "sistem nasıl çalışıyor"u gösteriyor. Üç bölge var.

### 🔹 Sol: girdi
Kamera saniyede onlarca kare üretiyor. Her karenin yanında iki bilgi daha geliyor:
- **zaman damgası** (kaçıncı saniye — hangi karenin hangisi olduğunu bilmek için)
- **GPS çalışıyor mu** (evet/hayır)

### 🔹 Orta: dört modül
Tespit, hareket analizi, iniş alanı, odometri. Dördü de aynı kareyi alıyor,
kendi işini yapıyor, bir puan üretiyor.

**Şu an bunlar birbirinden habersiz.** Odometri "ben kayboldum" dese bile,
iniş modülü bunu duymuyor ve iniş kararını aynı rahatlıkla veriyor. **Problem bu.**

### 🔸 Sağ: turuncu kutu — SENİN KATKIN
Burada iki iş oluyor:

1. **Topla:** her kareden 13 ölçüm al (ne olduğu Slayt 6'da).
2. **Eşiği seç:** bu 13 ölçüme bakıp o kare için eşiği belirle.

Dikkat: **eşik artık sabit değil, kareden kareye değişiyor.** Bütün yenilik bu.

### 🔹 En sağ: üç çıkış
| Çıkış | Ne zaman | Anlamı |
|---|---|---|
| Karar | Kanıt iyi | "İnişe uygun." |
| Güven etiketiyle karar | Kanıt orta | "İnişe uygun ama görüntü puslu, dikkat." |
| **Çekinme** | Kanıt zayıf | "Karar vermiyorum, sen bak." |

Üçüncüsü projenin en çarpıcı kısmı. Normal bir sistem **her zaman** bir cevap verir —
emin olmasa bile. Seninki **"bilmiyorum" diyebiliyor.**

Ve bu bir arıza değil: iniş kararında yanlış "uygun" demenin bedeli (uçak düşer)
"emin değilim" demenin bedelinden (operatör bakar) kat kat ağır.

👉 **Slayt 5'i tek cümleyle:**
> "Kameradan karara kadar akış şöyle; **yeni olan tek şey sağdaki kutu**:
> eşiği sabit tutmak yerine görüntünün kalitesine göre seçiyorum."

---

# 4. SLAYT 6 — 13 ölçüm tam olarak ne?

Slayt 5'te "kanıt" dedin ama ne olduğunu söylemedin. Bu slayt onu açıyor.

13 sayı var, üç gruba ayrılmış. Her grup **bir soruya** cevap veriyor.

## 🟦 Grup 1 — "Görüntü net mi?" (3 ölçüm)

| Ölçüm | Ne bakıyor | Nasıl |
|---|---|---|
| Bulanıklık | Görüntü keskin mi | Keskin görüntüde çok sayıda **keskin kenar** vardır. Kenarları sayan bir matematik (Laplacian varyansı) uygularsın: **yüksek = net, düşük = bulanık** |
| Işık-kontrast sapması | Çok karanlık / çok parlak / soluk mu | Piksellerin parlaklık dağılımına bakılır |
| Tespit güveni | Modelin kendi özgüveni | Model zaten söylüyor |

## 🟩 Grup 2 — "Sahne tutarlı mı?" (6 ölçüm)

Bu grup biraz daha zor, ama mantığı basit. **Amaç: kameranın nasıl hareket ettiğini
ne kadar güvenilir hesaplayabildiğimi ölçmek.**

Sistem şunu yapar: A karesinde belirgin noktalar bulur (bina köşesi, yol çizgisi,
çatı ucu gibi), aynı noktaları B karesinde arar, eşleştirir. Sonra bu eşleşmelere bakıp
"demek ki kamera şu kadar sağa kaydı" der.

İşte bu eşleştirmenin **ne kadar sağlam** olduğunu ölçen 6 sayı:

| Ölçüm | Günlük dille |
|---|---|
| Eşleşme sayısı | *Kaç tane nokta tuttu? 10 tane tuttuysa güvenme, 400 tuttuysa güven* |
| Eşleşme oranı | *Tutanların yüzde kaçı mantıklı? Çoğu saçmaysa sahne karışık demektir* |
| İzdüşüm hatası | *Hesapladığım hareketle noktayı taşıyınca, gerçek yerinden kaç piksel sapıyor? Az sapma = hesabım doğru* |
| Hizalama hatası | *İki kareyi üst üste koyunca ne kadar oturuyor* |
| Nokta dağılımı | *Noktalar resme yayılmış mı, yoksa hep bir köşede mi? Hep bir köşedeyse hesap güvenilmez* |
| Hedef desteği | *Aradığım nesnenin olduğu bölgede de eşleşme var mı, yoksa sadece arka plan mı tuttu* |

> **"Nokta dağılımı" neden önemli?** Elini masanın tek bir köşesine koyup masanın
> nereye kaydığını anlamaya çalış — zor. Dört köşesinden tut — kolay. Aynı mantık.

## 🟥 Grup 3 — "Takip sürüyor mu?" (4 ölçüm)

| Ölçüm | Günlük dille |
|---|---|
| İz yaşı | *Bu arabayı kaç karedir takip ediyorum? 2 karedir ise güvenme, 50 karedir ise güven* |
| Kimlik değişimi | *İki arabanın numarası yer değiştirdi mi? Olduysa takip şaşırmış demektir* |
| Odometri sağlığı | *Kendi konumumu hâlâ hesaplayabiliyor muyum* |
| Ölçek kayması | *"Kaç metre gittim" hesabım gerçekten sapıyor mu* |

---

## Neden 13 sayıyı 3 etikete indiriyorsun?

Çünkü **13 sayıya bakarak karar verilmez.** Kafa karışır.

Her grubu tek bir kelimeye indiriyorsun: **İYİ / ORTA / ZAYIF.**
Artık elinde 13 sayı değil, 3 kelime var. Bununla iş yapılır.

## Neden "üçünün en kötüsü"? (bu soru kesin gelir)

Slayttaki örnek:

| Grup | Durum |
|---|---|
| Görüntü | **İYİ** |
| Geometri | ORTA |
| Takip | **ZAYIF** |
| **Sonuç** | **ZAYIF** |

**Ortalama alsaydın** → "iyi-orta civarı" çıkardı ve takibin çökmüş olduğu
**kaybolurdu.** İki iyi not, bir sıfırı örtbas ederdi.

Ama takibin çökmesi tek başına iniş kararını mahveder. O yüzden en kötüsünü alıyorsun.

👉 **Mantığı:** *zincir en zayıf halkası kadar sağlamdır.*
Uçakta hidrolik, motor ve iniş takımı var; ikisi mükemmel çalışsa da üçüncüsü
bozuksa uçak sağlam değildir.

## "Modüller zaten hesaplıyor" neden bu kadar önemli?

Bu cümle sunumun en değerli cümlelerinden biri, çünkü **iki soruyu birden öldürüyor.**

Düşün: izdüşüm hatası zaten hesaplanıyor — eşleştirme yapılırken ortaya çıkıyor,
kullanılıyor ve **atılıyor.** İz yaşı zaten tutuluyor. Tespit güveni zaten yazılıyor.

Sen yeni bir hesap eklemiyorsun. **Yere düşeni topluyorsun.**

| Hoca sorarsa | Cevabın |
|---|---|
| "Bu 13 ölçüm sistemi yavaşlatmaz mı? Gerçek zamanlı kalır mı?" | "Hayır, çünkü yeni hesap yapmıyorum — zaten hesaplanıp atılan değerleri topluyorum. Maliyet sadece saklamak." |
| "Yeni olan ne ki? Ölçümler zaten varmış." | "Ölçümler vardı ama **kullanılmıyordu.** Yeni olan onları karara bağlamam." |

👉 **Slayt 6'yı tek cümleyle:**
> "Kanıt dediğim şey bu: modüllerin zaten hesaplayıp çöpe attığı 13 gösterge.
> Üç soruya indiriyorum, en kötüsünü alıyorum, kareye not veriyorum."

---

# 5. Üçü birden — hikâye olarak

Sunumun ilk yarısını bir hikâye gibi oku, çünkü öyle kurgulanmış:

| Slayt | Hikâyede rolü |
|---|---|
| **3** | *"Bir sorun var: dört karar aynı görüntüye bağlı, görüntü bozulunca dördü birden bozuluyor."* |
| **4** | *"Çözmek için gereken parçalar literatürde var ama kimse birleştirmemiş."* |
| **5** | *"Benim sistemim şöyle: araya bir kanıt katmanı koyuyorum."* |
| **6** | *"O kanıt tam olarak şu: 13 ölçüm, 3 soru, 1 not."* |
| **7** | *"Eşiği o nota göre, hedef hata oranından hesaplıyorum."* |
| **8** | *"Pratikte şöyle görünüyor: aynı sahne, üç farklı davranış."* |

Yani 4 **neden**, 5 **nasıl**, 6 **neyle**. Sırayı aklında tut, metni unutsan bile
konuşmayı bu sırayla kurabilirsin.

---

# 6. Kendini sına — bakmadan cevapla

Metne bakmadan cevaplayabiliyorsan anlamışsındır. Takıldığın varsa o bölümü tekrar oku.

1. "Eşik" nedir? Bir sayı örneğiyle anlat.
2. Bugün eşik nasıl seçiliyor ve bunun **iki** sakıncası ne?
3. "Risk denetimi" normal yöntemden hangi yönüyle ters çalışıyor?
4. Literatürdeki boşluk tam olarak ne? (iki madde)
5. Sistem mimarisinde **senin eklediğin** kutu hangisi, ne yapıyor?
6. Üç çıkış ne, "çekinme" neden arıza değil?
7. 13 ölçüm hangi üç soruya ayrılıyor?
8. "Nokta dağılımı" neyi ölçüyor, neden önemli?
9. Neden ortalama değil de **en kötü** alınıyor?
10. "Modüller zaten hesaplıyor" cümlesi hangi iki soruya karşı seni koruyor?

---

**Sırada ne var:** Slayt 7 bunun üstüne kuruluyor — orada tek yeni şey,
eşiği "deneyerek" değil **"en fazla %5 hata istiyorum"** diyerek hesaplaman.
Ayrı dosyada anlattım: **`anlamak_icin_slayt7.md`**.

> Not: Slayt 6'daki **İYİ / ORTA / ZAYIF** etiketi süs değil — Slayt 7'de
> kalibrasyonu gruplara ayırmak için **tam olarak o etiket** kullanılıyor.
> İki slayt birbirine bağlı, bunu bilerek anlat.
