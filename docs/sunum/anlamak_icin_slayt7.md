# Slayt 7 — Sıfırdan Anlama Rehberi (Özgün Katkı: Y1 ve Y2)

> **🧭 Nereden başlamalı?** Bütün sunumun mantığını baştan sona anlatan ana belge:
> **`butun_sunumun_mantigi.md`**. Bu dosya onun 7 bölümünün derinleştirilmiş hâli.

> Devamı: `anlamak_icin.md`. Orada **eşik** kavramını anladıysan burası oturur.
> Anlamadıysan önce oraya dön — bu slayt tamamen eşik üzerine.

---

# 0. Slayt 7 aslında tek bir cümle

> **"Eşiği denemeyle seçmeyi bırak. Ne kadar hata kabul ettiğini söyle, eşiği matematik hesaplasın."**

Hepsi bu. Geri kalan her şey bunun nasıl yapıldığı.

---

# 1. Önce soldaki turuncu kutu — bugün ne yapılıyor?

Elinde etiketli veri var (hangi yerin gerçekten inişe uygun olduğunu biliyorsun).
Eşiği bulmak için şunu yaparsın:

```
0.50 dene  →  skor: 0.71
0.60 dene  →  skor: 0.78
0.70 dene  →  skor: 0.83   ← en iyi, bunu al
0.80 dene  →  skor: 0.79
```

Eşik 0.70. Sistem çalışıyor. **Peki sorun ne?**

### Sorun 1 — Bu sayı "söz" vermiyor

0.70'i seçtin. Şimdi sana sorsam: *"bu eşikle kaç hata yapacaksın?"*
Cevabın: **"bilmiyorum, denediğim veride iyiydi."**

Bu mühendislikte zayıf bir cümle. Özellikle **uçak indiren** bir sistemde.

### Sorun 2 — Bu sayı o verinin sayısı

0.70, denediğin verideki koşullarda en iyiydi. Ama:

| Koşul değişirse | Ne olur |
|---|---|
| Sis bastı | Bütün puanlar aşağı kayar, 0.70 artık fazla sıkı — hiçbir şeye "uygun" demez |
| Daha yüksekten uçtun | Nesneler küçülür, puanlar kayar |
| Akşam oldu | Kontrast düşer, puanlar kayar |

Yani **sabit bir sayıyı değişen bir dünyada kullanıyorsun.**

👉 Turuncu kutuyu anlatırken vurgulaman gereken: *"çalışıyor ama bir garantisi yok
ve koşul değişince bozuluyor."*

---

# 2. Şimdi sağdaki mavi kutu — senin önerin

Üç adım var. Teker teker, yavaş.

## 🔹 Adım 1 — Kalibrasyon kümesi ayır

Veriyi **üçe** böl (normalde ikiye bölünür, sen üçe bölüyorsun):

| Küme | Ne işe yarar | Model görür mü |
|---|---|---|
| **Eğitim** | Model bununla öğrenir | Evet |
| **Kalibrasyon** | **Sadece eşik hesaplamak için** | Hayır — model bunu hiç görmedi |
| **Test** | Son ölçüm | Hayır |

**Kalibrasyon kümesi neden şart?** Çünkü eşiği modelin ezberlediği veride seçersen
kendini kandırırsın. Model o kareleri zaten biliyor, puanları şişkin çıkar,
seçtiğin eşik gerçek dünyada tutmaz.

> Sınava kendi çalıştığın sorulardan girip "ben bu dersi biliyorum" demek gibi.
> Kalibrasyon kümesi = hiç görmediğin deneme sınavı.

## 🔹 Adım 2 — Kareleri üç gruba ayır

Slayt 6'daki **İYİ / ORTA / ZAYIF** etiketi hatırlıyor musun? İşte tam burada kullanılıyor.

Kalibrasyon kümesindeki kareleri bu etikete göre üç kümeye ayırıyorsun:

```
KALİBRASYON (200 kare)
   ├── İYİ   kareler (120)  →  bunlara ayrı bir eşik
   ├── ORTA  kareler (55)   →  bunlara ayrı bir eşik
   └── ZAYIF kareler (25)   →  bunlara ayrı bir eşik
```

**Neden gruplara ayırıyorsun?** Tek eşik kullansaydın o eşik bir **ortalama** olurdu:
iyi kareler için gereğinden sıkı, kötü kareler için gereğinden gevşek.
Ve en kötüsü — **hataların neredeyse hepsi kötü karelerde toplanırdı**, ama ortalamaya
bakınca bu görünmezdi.

Gruplara ayırınca her grup **kendi garantisini** taşıyor. Kötü kareler iyi karelerin
arkasına saklanamıyor.

> Bu fikrin literatürdeki adı **Mondrian / gruba koşullu kalibrasyon.** Hoca sorarsa bu ismi söyle.
> Ve dikkat: Slayt 6'daki o etiket burada işe yarıyor. **İki slayt birbirine bağlı.**

## 🔹 Adım 3 — Eşiği hata hedefinden geriye hesapla

**İşte asıl fikir bu.** Yönü tersine çeviriyorsun.

| | Normal yol | Senin yolun |
|---|---|---|
| Başlangıç | Eşiği seç | **Kabul edilebilir hatayı seç** (α = %5) |
| Sonuç | Hatana bak, umut et | **Eşik hesaplanır** |

Nasıl hesaplanıyor? Mantığı şaşırtıcı derecede basit:

Bir grup aldın, diyelim ZAYIF kareler (25 tane). Her birinin puanı ve gerçek cevabı elinde.

```
Eşik 0.60 olsaydı → bu 25 karede 7 hata olurdu  (%28)
Eşik 0.70 olsaydı → 4 hata                      (%16)
Eşik 0.80 olsaydı → 2 hata                      (%8)
Eşik 0.85 olsaydı → 1 hata                      (%4)  ← %5'in altına ilk burada indi
Eşik 0.90 olsaydı → 1 hata                      (%4)
```

**Eşiği sıkılaştırdıkça hata düşüyor** — bu her zaman böyle, monoton bir ilişki.
O zaman "hatayı %5'in altına indiren en gevşek eşik hangisi?" diye sorup onu alıyorsun: **0.85.**

Gevşek olanı seçiyorsun çünkü gereksiz sıkı eşik = gereksiz çok "hayır" = işe yaramaz sistem.

## 🔸 Ve işin püf noktası: "hayali bir kötü örnek" eklemek

Yukarıdaki hesabı aynen yaparsan küçük bir hile yapmış olursun: eşiği **bu 25 karede**
%4 hata verecek şekilde seçtin. Yeni bir kare gelince tam %4 tutacağının garantisi yok —
25 kare az, şansın yaver gitmiş olabilir.

Yöntemin çözümü çok zarif: hesaba **n+1'inci bir hayali örnek** ekler ve onu
**mümkün olan en kötü örnek** sayar. Yani "ya bir sonraki kare felaketse?" diye
baştan hesaba katar.

Bu seni bir tık **temkinli** yapar — ve işte garantiyi satın alan şey tam olarak bu temkin.
Küçük kalibrasyon kümelerinde daha temkinli, büyüdükçe etkisi azalır.

---

# 3. "Garanti" meselesi — en baştan, yavaş yavaş

Burası herkesin takıldığı yer. Acele etme, sırayla git.

## 3.1 Önce şu tuhaflığı fark et

Sen 200 kare üzerinde ölçüm yaptın. **O 200 karede** ne kadar hata yaptığını
kesin olarak biliyorsun.

Yarın **hiç görmediğin** yeni bir kare gelecek.

Soru: *görmediğin bir kare hakkında nasıl söz verebilirsin?*

Normalde veremezsin. Ama **tek bir şartla** verebilirsin:

> **Yeni karenin, o 200 kareyle "aynı cinsten" olması.**

İşte bütün olay bu. Garanti sihir değil, bir **takas**:
*"Bana 'yeni kare eskiler gibidir' varsayımını ver, sana bir sayı vereyim."*

Varsayım tutarsa sayı geçerli. Varsayım tutmazsa sayı hiçbir şey ifade etmez.

## 3.2 Torba benzetmesi — ama bu sefer neden işe yaradığıyla

Torbada **201** misket var. (200 değil, 201 — birazdan anlayacaksın neden.)

- 200 tanesini çekip tek tek ölçtün → **10 tanesi kusurlu çıktı**
- 1 tanesi torbada kaldı → **bu senin yeni karen**

Soru: torbada kalan sonuncusunun kusurlu olma ihtimali nedir?

Düşün: sen o 201 misketi **karıştırdın** ve rastgele çektin.
Hangisinin sona kalacağı tamamen tesadüf. Yani **her misketin sona kalma şansı eşitti.**

O hâlde 201 misketten 10'u kusurluysa, sona kalanın kusurlu olma ihtimali:

```
10 / 201  ≈  %5
```

**İşte garanti bu.** Ekstra bir matematik yok — sadece **simetri.**
Sonuncunun özel bir tarafı yok; sadece sırayla sona denk gelmiş bir tanesi.

> **"201" neden?** Çünkü hesaba yeni kareyi de **dahil ediyorsun.**
> Bölüm 2'deki "hayali kötü örnek" tam olarak buydu. Şimdi anlamı oturdu mu?

## 3.3 "Sıranın önemi yok" = değiştirilebilirlik

Yukarıdaki akıl yürütmenin dayandığı tek şey şuydu:
**hangi misketin hangi sırada çekildiği önemli değil.**

Listeyi karıştırsan hiçbir şey değişmez. 3. sıradaki ile 87. sıradaki arasında
"cins" farkı yok.

İşte buna **değiştirilebilirlik (exchangeability)** deniyor. Tek anlamı bu:
**sıra önemsiz, hepsi aynı havuzdan.**

Bağımsızlıktan biraz daha gevşek bir şart ama ruhu aynı: *hepsi aynı torbadan.*

## 3.4 "Beklenen hata" ne demek? (burası çok karıştırılır)

Garanti şöyle: **"beklenen hata %5'i aşmaz."**

Bu cümle şunları **söylemiyor:**

| ❌ Sanılan | Neden yanlış |
|---|---|
| "Bu kare %95 ihtimalle doğrudur" | Tek bir kare hakkında hiçbir söz yok |
| "Her uçuşta tam %5 hata olur" | Bir uçuşta %2, başkasında %9 olabilir |
| "En fazla 5 kare yanlış olacak" | Sayı değil, oran — ve ortalama |

Söylediği tek şey şu:

> ✅ **"Bu sistemi defalarca çalıştırırsan, uzun vadede ortalama hata oranın en fazla %5 olur."**

### Zar benzetmesi
Bir zarın **beklenen değeri 3.5**'tir. Ama sen hayatında bir kere bile 3.5 atmazsın.
Zar ya 1 ya 2 ya 3... atar. 3.5, bin kere attığında **ortalaman.**

"Beklenen" kelimesi tam olarak bu demek: **uzun vadeli ortalama**, tek seferlik tahmin değil.

👉 Hoca *"bu karenin doğru olduğunu garanti edebilir misin?"* derse cevabın
**net bir "hayır"** olmalı: *"Garanti tek kare için değil, ortalama hata oranı için."*
Bunu bilerek söylemen seni güçlü gösterir, zayıf değil.

## 3.5 Diğer iki kelime

| Kelime | Ne demek | Neden iyi bir şey |
|---|---|---|
| **Sonlu örnekle geçerli** | 200 kareyle de çalışır | Çoğu istatistik yöntemi "veri çoğaldıkça doğruya yaklaşır" der. Bu yöntem az veride **de** geçerli. |
| **Dağılımdan bağımsız** | Veri hakkında şekil varsayımı yok | "Normal dağılmış olsun" gibi bir şart yok. Ne gelirse gelsin çalışır. |

---

# 4. 🔴 Şimdi açığı gör — hocanın soracağı soru

Yukarıdaki her şey **tek bir şarta** dayanıyordu: *hepsi aynı torbadan.*

Peki video kareleri gerçekten aynı torbadan mı?

## 4.1 Problem — iki ayrı sorun var

### Sorun A: Ardışık kareler neredeyse aynı

100. kare ile 101. kare arasında **saniyenin 30'da biri** var.
Aynı ışık, aynı sahne, aynı araçlar. Neredeyse aynı fotoğraf.

Şimdi düşün: kalibrasyon kümen 200 kare ama hepsi **tek bir uçuştan.**
Elinde 200 ölçüm var gibi görünüyor — ama gerçekte kaç **farklı** durum gördün? Belki 5.

> **Anket benzetmesi:** 200 kişiye anket yaptın, ama hepsi aynı aileden.
> Elinde 200 cevap var, ama 200 **görüş** yok. Torban şişkin görünüyor, aslında küçük.

### Sorun B: Yeni uçuş farklı torbadan olabilir

Kalibrasyonu güneşli bir öğleden sonra, tek bir mahallede yaptın.
Sonra bulutlu bir akşam, başka bir şehirde uçuyorsun.

O kare **o torbadan değil.** Başka bir torbadan. Garantin onun hakkında **hiçbir şey söylemiyor.**

## 4.2 Çözüm — torbayı değiştir

Fikir şu: **torbanın içindeki birim "kare" olmasın, "uçuş" olsun.**

### ❌ Yanlış yol
```
Bütün kareler karıştırılır → %70 kalibrasyon / %30 test

Sonuç: aynı uçuşun 100. karesi kalibrasyonda,
       101. karesi testte.
       Test verisi "yeni" değil, kalibrasyonun kopyası.
       → Kendini kandırıyorsun, sonuç olduğundan iyi çıkıyor.
```

### ✅ Doğru yol
```
Elinde 10 uçuş var.

Uçuş 1-7   → kalibrasyon  (bütün kareleriyle birlikte)
Uçuş 8-10  → test         (bütün kareleriyle birlikte)

Hiçbir uçuş ikiye bölünmüyor.
→ Test uçuşu gerçekten yeni bir uçuş.
```

Artık torbada kareler değil **uçuşlar** var ve sen yeni bir **uçuş** çekiyorsun.

Ve "uçuşlar birbirinin aynısı değildir" varsayımı, "kareler birbirinin aynısı değildir"
varsayımından **çok daha inandırıcı.** Problemi tamamen çözmez ama savunulabilir hâle getirir.

## 4.3 Gruplama neden ayrıca yardım ediyor?

İYİ / ORTA / ZAYIF ayrımı burada ikinci bir işe yarıyor.

Şunu düşün: **A uçuşunun zayıf karesi** ile **B uçuşunun zayıf karesi**,
aynı uçuşun iyi ve zayıf karelerinden **birbirine daha çok benzer.**

Yani gruplara ayırınca her torbanın içi **daha türdeş** oluyor —
misketleri ölçmeden önce cinsine göre ayırmak gibi.

Dağılım kaymasını tamamen bitirmez ama belirgin şekilde azaltır.

## 4.4 Hocaya verilecek cevap — üç hamle

> "Haklısınız — ardışık kareler değiştirilebilir değil, aralarında güçlü zamansal
> korelasyon var. **(1)** Bu yüzden kalibrasyonu kare düzeyinde değil
> **uçuş/dizi düzeyinde** yapmayı planlıyorum: kalibrasyon ve test farklı dizilerden
> seçiliyor, aynı uçuşun kareleri ikiye bölünmüyor — yani 'torba' artık kare değil,
> uçuş oluyor. **(2)** Kareleri iyi/orta/zayıf gruplarına ayırmam da buna yardım ediyor;
> gruba koşullu kalibrasyon her grubun içini daha türdeş yapıyor.
> **(3)** Yine de uçuşlar arası dağılım kayması kalırsa garanti zayıflar;
> bunu projenin **bilinen sınırı** olarak raporladım."

### Bu cevap neden iyi?

| Hamle | Ne yapıyor | Neden işe yarıyor |
|---|---|---|
| **1. Kabul et** | "Haklısınız" | Savunmaya geçersen tartışma büyür. Kabul edersen soru biter. |
| **2. Çözüm sun** | Dizi düzeyi + gruplama | Problemi bildiğini **ve** üzerine düşündüğünü gösterir |
| **3. Kalanı söyle** | "Tamamen çözülmüyor" | ⭐ En önemlisi |

**Üçüncüsü neden en önemli?** Çünkü bu soruyu soran hoca **cevabı zaten biliyor.**
Sen "çözdüm" dersen blöf yaptığını anlar. "Şurası hâlâ sınır" dersen,
yöntemi gerçekten anladığını anlar.

> Akademide bir yöntemin **sınırını** bilmek, yöntemi bilmenin parçasıdır.

---

# 5. Alttaki tablo — dört hipotez

Slaytın alt yarısı. Dört iddian var ve **her birini nasıl sınayacağını** baştan söylüyorsun.

| | İddia | Ölçüt | Günlük dille |
|---|---|---|---|
| **H1** | Kamera hareketi telafisi, taşıt hareketi hatasını azaltır | Makro F1 | *Kameranın kendi hareketini çıkarırsam "bu araba gidiyor mu duruyor mu" sorusunu daha az yanlış cevaplarım* |
| **H2** | Kalite bilgisi, yanlış "inişe uygun" kararlarını azaltır | Yanlış uygun oranı | *Görüntünün kötü olduğunu bilirsem, olmayan yere "in" deme sayım düşer* |
| **H3** | Kalite izlemeli odometri, kesintide konum hatasını azaltır | Konum hatası [m] | *GPS kesilince kaç metre saptığım azalır* |
| **H4** | Geometrik doğrulama, nesne yokken yanlış eşleşmeyi azaltır | Yanlış kabul oranı | *Aradığım şey orada yokken "buldum" deme sayım düşer* |

### "Makro F1" neden? (H1'de sorulabilir)
Sahnede duran nesneler hareketlilerden **çok** daha fazla. Normal ortalama alsan
büyük sınıf sonucu domine eder, azınlık sınıfındaki başarısızlık görünmez.
Makro F1 her sınıfı **eşit ağırlıkta** sayar, o yüzden dürüst ölçüttür.

### 🔑 "Yeniliksiz hâliyle karşılaştırma" — bunu mutlaka anla

Dört hipotezde de karşılaştırman **başkasının sistemi değil, kendi sisteminin
yeniliksiz hâli.** Buna literatürde **ablasyon (ablation)** denir.

```
A: Tam sistem        → kanıt paylaşımı VAR, eşik hesaplanıyor
B: Yeniliksiz hâli   → aynı kod, aynı veri, aynı model,
                       sadece kanıt paylaşılmıyor ve eşik sabit
```

**Neden böyle?** Başkasının yayınlanmış sistemiyle karşılaştırsaydın ve senin
sonucun daha iyi çıksaydı, şunu bilemezdin: iyileşme senin **fikrinden** mi geldi,
yoksa senin daha iyi verin/modelin/kodun olduğundan mı?

İki taraf arasındaki **tek fark senin katkın** olunca, çıkan fark da **sadece ona ait** olur.
Bilimsel olarak doğru karşılaştırma budur.

> Hoca "neden state-of-the-art ile karşılaştırmıyorsun?" derse cevabın bu.

---

# 6. Sorulabilecek diğer sorular

**"α'yı kaç seçeceksin?"**
> Göreve göre değişir. İniş kararında yanlış "uygun" demenin bedeli ağır, orada α düşük
> (örn. 0.05). Tespitte daha gevşek olabilir. Deneyde parametre olarak tarayacağım.

**"Kalibrasyon kümesi ne kadar olmalı?"**
> Pratikte birkaç yüz örnek yeterli. Ama ben **grup başına** ayrı eşik hesapladığım için
> **her grupta** yeterli örnek olmalı. ZAYIF grup doğal olarak az örnekli olacak —
> bu gerçek bir risk, gerekirse gruplar birleştirilir.

**"Sistem sürekli çekinirse işe yaramaz hâle gelmez mi?"**
> Evet, bu gerçek bir ödünleşim. O yüzden **çekinme oranını ayrı bir ölçüt olarak**
> raporlayacağım. "Hata düştü ama sistem hiç karar vermiyor" başarı sayılmaz.

**"Bu yöntemi sen mi buldun?"**
> Hayır, konformal risk denetimi literatürde var (kaynak [3], ICLR 2024).
> Benim katkım onu **ortak bir görüntü kanıtına bağlamak ve dört göreve birden uygulamak.**
> Bunu kimse yapmamış.

---

# 7. ⚠️ Söylerken dikkat — bu kısım henüz KODLANMADI

Slayt 7 projenin **önerdiğin** kısmı. Kodda şu an yok:
kanıt vektörünü toplayan katman (Y1) yazılmadı, kalibrasyon katmanı (Y2) hiç başlanmadı,
dört hipotez deneyinin hiçbiri koşulmadı.

Bu **sorun değil** — slayt 1'de "ARAŞTIRMA ÖNERİSİ" yazıyor, öneri yapılmamış olur.
Ama **dilini buna göre kur:**

| ❌ Deme | ✅ De |
|---|---|
| "Eşiği hata hedefinden hesaplıyorum" | "hesapla**yacağım**" |
| "Hata oranım %5'in altında" | "Hedefim hatayı %5'in altında tutmak" |
| "Dört hipotezi doğruladım" | "Dört hipotezi **şu ölçütlerle sınayacağım**" |

Altyapının hazır olduğunu söylemeyi de unutma: dört modül çalışıyor, model eğitildi,
odometri gerçek veriyle ölçüldü. **Yani öneri havada değil.**

---

# 8. Kendini sına — bakmadan cevapla

1. Bugün eşik nasıl seçiliyor, iki sakıncası ne?
2. Kalibrasyon kümesi neden eğitim verisinden ayrı olmak zorunda?
3. Kareleri neden üç gruba ayırıyorsun? Tek eşik kullansan ne kaybederdin?
4. Eşik hata hedefinden nasıl hesaplanıyor? (tablo mantığını anlat)
5. "Hayali kötü örnek" neden ekleniyor?
6. Torbada neden 200 değil **201** misket var? 201'inci kim?
7. "Beklenen hata %5" ne demek, ne demek **değil**? (zar benzetmesi)
8. Video karelerinde torba benzetmesi **iki** yerden bozuluyor — ikisi ne?
9. "Uçuş düzeyinde kalibrasyon" ne demek, yanlış yoldan farkı ne?
10. Hoca "ardışık kareler bağımsız değil" derse hangi **üç** hamleyi yapacaksın?
    Üçüncüsü neden en önemlisi?
11. "Yeniliksiz hâliyle karşılaştırma" neden doğru yöntem?
12. H2'nin ölçütü ne ve neden o ölçüt?

---

**Bir cümlelik özet — aklında bu kalsın:**

> *Eşiği deneyerek seçmek yerine, "en fazla şu kadar hata istiyorum" deyip
> eşiği oradan hesaplıyorum; üstelik bunu görüntü kalitesine göre ayrı ayrı yapıyorum,
> böylece kötü kareler iyi karelerin arkasına saklanamıyor.*
