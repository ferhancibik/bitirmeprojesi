# Savunma Notları — İrdeleyen Hocaya Karşı Hazırlık

> **Sayilarin tek kaynagi: [`docs/rapor_sayilari.md`](../rapor_sayilari.md).** Buradaki bir sayiyi degistirmeden once oraya bak; ikisi ayrilirsa o belge dogrudur.


> Bu belge sunumda okunmaz. Sunumdan önce okunur, soru gelince kullanılır.
> **En kritik bölüm 2'dir** — oradaki tabloyu ezberle.

---

# 0. Ezberlenecek 60 saniye

Panik anında bu paragrafa dön. Her soruyu buraya bağlayabilirsin.

> Dört görev — ne var, hareket ediyor mu, inilebilir mi, neredeyim — aynı kameradan besleniyor.
> Görüntü bozulunca dördü birden bozuluyor, ama bugün modüller bunu birbirine söylemiyor.
> Ben her kareden **13 ölçüm** topluyorum, bunları **iyi/orta/zayıf** diye etiketliyorum,
> ve karar eşiğini **hedef hata oranından geriye doğru** hesaplıyorum (konformal risk denetimi).
> Kanıt zayıfsa sistem karar vermiyor, **çekiniyor**.
> Bu bir **araştırma önerisi**: iskelet kodlandı ve ölçüldü. *(1 Ocak 2027: Y1–Y2 katmanı da artık **yazıldı** ve 40 testi geçiyor; sırada kalan, slaytlardaki H1–H4 deneylerinin tamamı ve gerçek UAP/UAİ verisi.)*

**Son cümleyi asla atlama.** Projeyi "bitmiş" gibi sunarsan, yapılmamış kısımlar
yakalandığında güvenilirliğin gider. "Öneri" dediğin an, eksikler plan olur.

---

# 1. Bu sunum ne? (Soru gelmeden netleştir)

Slayt 1'de **"ARAŞTIRMA ÖNERİSİ"** yazıyor. Yani bu bir *bitmiş iş raporu* değil,
*ne yapacağımın ve neden yapacağımın* savunması. Ama arkasında gerçek kod ve
gerçek ölçüm var — bu ikisini birbirine karıştırmadan anlat.

| Soru | Kısa cevap |
|---|---|
| "Bu proje bitti mi?" | Hayır, bu araştırma önerisi. Altyapı çalışıyor, önerdiğim katman sırada. |
| "O zaman elinde ne var?" | Dört modül kodlandı, 70 test geçiyor, model eğitildi, odometri gerçek veriyle ölçüldü. |
| "Yeni olan ne?" | Kanıtın modüller arası paylaşılması (Y1) ve eşiğin hata hedefinden türetilmesi (Y2). |

---

# 2. ⭐ ŞU AN HANGİ AŞAMADAYIZ — slayt iddiası ↔ koddaki gerçek

**Bu tablo bu belgenin en değerli kısmı.** Hoca "bunu yaptın mı?" diye sorarsa
tereddüt etmeden cevap verebilmelisin. Tereddüt, yapılmamış işten daha kötü görünür.

| # | Slaytta iddia edilen | Gerçek durum | Kanıt |
|---|---|---|---|
| 1 | Dört görev modülü + referans eşleştirme | ✅ **Kodlandı, çalışıyor** | `src/uav_perception/` 10 alt modül; **285** birim testi geçiyor |
| 2 | Uçtan uca akış (Şekil 1) | ✅ **Çalışıyor** | `run_local_session.py`, 30 karelik oturum 0 hata |
| 3 | Nesne tespiti | ✅ **Gerçek model eğitildi** | VisDrone 6471 train + 548 val + **1037 test-dev**; resmî test kümesinde mAP50 **0,6181** |
| 4 | İniş alanı (UAP/UAİ) | ⚠️ **Kısmi** | Resmî veri YOK; sentetik veri üretildi, ince ayar sonrası UAP **0.896** / UAİ **0.862** |
| 5 | Hareket analizi / kamera telafisi | ⚠️ **Kod var, deney yok** | `motion_compensation.py` yazıldı; **H1 deneyi koşulmadı** |
| 6 | Odometri | ⚠️ **Taban yöntem ölçüldü** | KITTI 151 kare: sağlıklı **0.70 m**, kesintide **16.66 m**. ORB-SLAM3 **başlanmadı** |
| 7 | Referans eşleştirme | ✅ **Çalışıyor** | SIFT + RANSAC, geometrik doğrulama dahil |
| 8 | **Y1 — 13 göstergelik kanıt vektörü** | ✅ **Yazıldı** | `reliability/evidence.py`: 13 gösterge, 3 grup (3 görüntü + 6 geometri + 4 takip). Grup puanı = gruptaki **en kötü** ölçüm; iyi ölçümler çökmüş bir ölçümü gizleyemez. "Ölçülemedi" ile "başarısız" ayrı tutuluyor |
| 9 | **Y2 — konformal risk denetimi** | ✅ **Yazıldı** | `reliability/conformal.py`: Angelopoulos vd. **ICLR 2024**, E[L] ≤ α. Üç sınırı da belgede: marjinaldir, payda bütün örneklerdir, değiştirilebilirlik ister (`units` ile dizi düzeyinde kalibre edilir) |
| 10 | **H1–H4 deneyleri** | ❌ **Sunumdaki H1–H4 koşulmadı** | İş planındaki farklı H1, H2, H4 koşuldu: `docs/hipotez_sonuclari.md` |

> **GÜNCELLEME (1 Ocak 2027) — 8. ve 9. satırlar ESKİYDİ, kendini eksik gösterme.**
> Bu tablo 16 Aralık'ta yazıldığında Y1'i toplayan katman ve Y2 gerçekten yoktu.
> **İkisi de artık yazıldı** ve dört test dosyasıyla **40 test** geçiyor
> (`test_evidence.py`, `test_evidence_limits.py`, `test_conformal.py`,
> `test_detection_risk.py`). Slaytların kalbi olan katman **duruyor** — jüriye
> "yazılmadı" deme. Ölçülmüş sonuçlar: `docs/konformal_gercek.md`,
> `docs/kanit_vektoru.md`, `docs/hipotez_sonuclari.md`.

### Bunu nasıl söyleyeceksin (ezberle)

> "Altyapı ayakta: dört modül de çalışıyor, model eğitildi, odometriyi gerçek veriyle ölçtüm.
> Kanıt göstergelerinin çoğu modüllerin içinde **zaten hesaplanıyor** — benim yapacağım şey
> onları tek bir kayıtta toplamak ve eşiğe bağlamak. Risk denetimi katmanı ve dört hipotez
> deneyi bu dönemin iş paketi."

### Eğer "13 göstergenin kaçı hazır?" derse
Modüllerde hâlihazırda hesaplanan: bulanıklık (Laplacian varyansı), tespit güveni,
eşleşme sayısı/oranı, izdüşüm hatası, hizalama hatası, nokta dağılımı, iz yaşı,
kimlik değişimi, odometri sağlığı, ölçek kayması. **Eksik olan:** ışık-kontrast
sapması ölçümü ve hepsini birleştiren kayıt katmanı.

---

# 3. Her sayının kaynağı (yanlış sayı söylemek en kötü hata)

| Sayı | Ne demek | Nereden geldi |
|---|---|---|
| **0,6181** | mAP50, genel | **resmî test-dev** (1037 görüntü, 49.503 kutu), v3, 1600 piksel |
| *(0,7295)* | aynı model, doğrulamada | Aradaki fark **seçim yanlılığının büyüklüğü** — saklamıyoruz |
| **0,3463** | mAP50-95, genel | Aynı koşu |
| **0,8380** | Taşıt mAP50 | Güçlü sınıf |
| **0,3982** | İnsan mAP50 | Zayıf — VisDrone'da küçük/yoğun insan bilinen zor alt problem. *Doğrulamada 0,633* |
| **0.70 m** | VO ortalama konum hatası, sağlıklı | KITTI odometry, 151 kare, resmî ground-truth |
| **16.66 m** | VO hatası, GPS kesintisi simüle edilince | Aynı dizi — monoküler ölçek belirsizliğinin kanıtı |
| **6471 / 548** | train / val görüntü sayısı | VisDrone2019-DET resmî ayrım |
| **285** | geçen birim testi | `py -m pytest` (1 Ocak 2027; eskiden 70'ti) |
| **13** | kanıt göstergesi | 3 görüntü + 6 geometri + 4 kararlılık |
| **61** | kaynak sayısı | Rapor EK-1 |
| **0.896 / 0.862** | UAP / UAİ mAP50, ince ayar sonrası | Sentetik veriyle; **öncesi 0.000'dı** |

> **GUNCELLENDI (1 Ocak 2027) — artik 0.589 DEME.** O sayi eski `yolov10n`
> modelinindi ve asildi. Guncel sistem modeli (`yolo11n_visdrone_v3.pt`,
> 1600 piksel) **resmi test-dev kumesinde**:
>
> | olcut | deger |
> |---|---|
> | mAP50 (genel) | **0,6181** |
> | mAP50-95 | 0,3463 |
> | Tasit mAP50 | 0,8380 |
> | Insan mAP50 | 0,3982 |
>
> Bu sayilar 1 Ocak 2027'de bagimsiz olarak **yeniden uretilip dogrulandi**
> (`runs/degerlendirme/max_det_etkisi.json`).
>
> **Slayt 0.589 yaziyorsa** (slaytlar degistirilemiyor): "slayttaki deger ara
> bir olcumdu; modeli sonra yeniden egittik ve **resmi test kumesinde 0,6181**
> olctuk" de. Bu bir zayiflik degil, ilerleme.
>
> 0.676 ile de karistirma: o, UAP/UAI sentetik veriyle ince ayar yapilmis
> AYRI bir modelin dort siniflik skoru, farkli bir degerlendirme.

---

# 4. Terim sözlüğü — "bu ne demek?" diye sorarsa

Hoca slaytta geçen herhangi bir kelimeyi işaret edip sorabilir. Hepsini **bir cümlede** açıklayabilmelisin.

**mAP50** — Modelin bulduğu kutuların doğru kabul edilme oranının ortalaması; "50", kutunun gerçek kutuyla en az %50 örtüşmesi gerektiği anlamına gelir.
**mAP50-95** — Aynı ölçüm, örtüşme şartı %50'den %95'e kadar kademeli sıkılaştırılıp ortalanmış hâli. Daha zorlu, daha gerçekçi.
**IoU** — İki kutunun kesişiminin birleşimlerine oranı; örtüşme ölçüsü.
**Makro F1** — Her sınıf için ayrı F1 hesaplanıp **ağırlıksız** ortalanması. H1'de bunu seçtim çünkü sahnede duran nesneler hareketlilerden çok daha fazla; ağırlıklı ortalama azınlık sınıfı gizlerdi.
**Görsel odometri (VO)** — Ardışık kamera karelerinden kameranın nasıl hareket ettiğini kestirme.
**Monoküler ölçek belirsizliği** — Tek kamerayla hareketin *yönü* bulunur ama *kaç metre* olduğu bulunamaz; bu yüzden hata zamanla birikir. 16.66 m tam olarak budur.
**SIFT** — Görüntüdeki ayırt edici noktaları bulup tarif eden klasik yöntem; ölçek ve dönmeye dayanıklı.
**RANSAC** — Eşleşmelerin içindeki hatalıları eleyen yöntem: rastgele küçük bir alt küme seçip geometriye uyanları sayar, en çok uyum alan modeli kabul eder.
**İzdüşüm hatası (reprojection error)** — Eşleşen noktayı tahmin edilen geometriyle karşı görüntüye taşıdığında, gerçek konumundan kaç piksel saptığı.
**Homografi** — İki düzlem görüntüsü arasındaki dönüşüm matrisi.
**Ölçek kayması (scale drift)** — VO'nun ürettiği ölçeğin zamanla gerçekten uzaklaşması.
**Kimlik değişimi (ID switch)** — Takipte iki nesnenin numaralarının yanlışlıkla yer değiştirmesi.
**İz yaşı (track age)** — Bir nesnenin kaç karedir kesintisiz takip edildiği; kısa iz = güvenilmez takip.
**Konformal tahmin** — Bir modelin çıktısına, dağılımdan bağımsız ve **sonlu örnekle geçerli** bir güvence ekleyen istatistiksel çerçeve.
**Konformal risk denetimi** — Konformal tahminin genellemesi: sadece "doğru cevabı kaçırma oranını" değil, **seçtiğin herhangi bir monoton kayıp fonksiyonunun beklenen değerini** hedef bir α'nın altında tutar. (Angelopoulos vd., ICLR 2024 — kaynak [3])
**Kalibrasyon kümesi** — Eğitimde ve testte kullanılmayan, **sadece eşik hesaplamak için** ayrılmış veri.
**Çekinme (abstention)** — Sistemin "karar vermiyorum" deyip kararı insana bırakması.
**ORB-SLAM3** — Döngü kapatma ve harita yeniden kullanımı olan görsel SLAM sistemi; VO'dan farkı, aynı yere döndüğünü anlayıp birikmiş hatayı düzeltmesi. (kaynak [32])
**Sanal ikiz (digital twin)** — Fiziksel sistemin, veriyle beslenen ve üstünde deney yapılabilen sanal kopyası.

---

# 5. ⭐ En çok soru gelecek yer: Y2 / konformal risk denetimi

Hoca akademik olarak irdeliyorsa **en çok buraya yüklenir**, çünkü slayt
"matematiksel garanti" diyor. Garanti sözü verdiğin anda varsayımları sorulur.

### Ne söz veriyorsun (tam olarak)
Kalibrasyon verisi ve test verisi **değiştirilebilir (exchangeable)** olduğu sürece,
seçilen eşiğin **beklenen kaybı** hedef α'yı aşmaz: `E[L] ≤ α`.

### Üç nüansı mutlaka bil
1. **Marjinaldir, bireysel değil.** Ortalamada geçerlidir; "şu kare kesin doğrudur" demez.
2. **Değiştirilebilirlik varsayımına dayanır.** Varsayım bozulursa garanti de bozulur.
3. **Sonlu örnekte geçerlidir** — asimptotik değil. Bu güçlü yanı; az kalibrasyon verisiyle de çalışır.

### 🔴 EN TEHLİKELİ SORU
> **"Uçuşta ardışık kareler birbirine çok benzer. Bunlar bağımsız/değiştirilebilir değil.
> O zaman garantin geçersiz değil mi?"**

**Bu meşru ve ciddi bir itiraz. Savunma:**

> "Haklısınız, ardışık kareler değiştirilebilir değil — zamansal korelasyon var.
> Bu yüzden kalibrasyonu kare düzeyinde değil **uçuş/dizi düzeyinde** yapmayı planlıyorum:
> kalibrasyon ve test **farklı dizilerden** seçiliyor, aynı dizinin kareleri ikiye bölünmüyor.
> Ayrıca kareleri iyi/orta/zayıf gruplarına ayırmam tam da bunun için — bu
> **gruba koşullu (Mondrian) kalibrasyon**, heterojenliği azaltıyor.
> Yine de dağılım kayması kalırsa garanti zayıflar; bunu projenin **bilinen sınırı**
> olarak raporladım ve H1–H4 deneylerinde farklı dizilerde sınayacağım."

Bu cevap seni kurtarır çünkü: itirazı kabul ediyor, teknik bir önlem sunuyor
(dizi düzeyi + Mondrian), ve kalan riski gizlemiyor.

### Diğer olası sorular
**"α'yı kaç seçeceksin?"** → Göreve göre. İniş kararında yanlış "uygun" demenin bedeli ağır, orada α düşük (örn. 0.05). Tespitte daha gevşek olabilir. Bunu deneyde parametre olarak tarayacağım.
**"Kalibrasyon kümesi ne kadar olacak?"** → Konformal yöntemlerde pratik kural birkaç yüz örnek; grup başına ayrı eşik hesapladığım için **her grupta** yeterli örnek olmalı. Zayıf grup doğal olarak az örnekli olacak, bu bir risk; gerekirse gruplar birleştirilir.
**"Çekinme oranı çok yükselirse sistem işe yaramaz hâle gelmez mi?"** → Evet, bu gerçek bir ödünleşim. Bu yüzden çekinme oranını **ayrı bir ölçüt olarak raporlayacağım**; "hata düştü ama sistem hiç karar vermiyor" durumu başarı sayılmaz.

---

# 6. Endüstri 4.0 bölümü — kanon bilgisi

Sunumun ikinci yarısı ders hocasının alanı. Burada **kaynak sahiplerini** bilmek şart.

| Kavram | Kimden | İçerik |
|---|---|---|
| Üç yapı (IoT, IoS, CPS) | **Kagermann vd., acatech 2013** [55] | Endüstri 4.0'ı tanımlayan kurucu rapor |
| Dokuz teknolojik unsur | **Rüßmann vd., BCG 2015** [56] | Büyük veri, otonom robot, simülasyon, sistem entegrasyonu, IIoT, siber güvenlik, bulut, eklemeli imalat, artırılmış gerçeklik |
| Tasarım prensipleri | **Hermann, Pentek, Otto** [58] | ⚠️ aşağıdaki tuzağa bak |
| 5C / CPS mimarisi | **Lee, Bagheri, Kao 2015** [57] | ⚠️ aşağıdaki tuzağa bak |

## 🔴 TUZAK 1 — "Hermann'da kaç prensip var?"

Slaytta **altı** prensip var (karşılıklı çalışabilirlik, sanallaştırma, özerk yönetim,
gerçek-zamanlı yetenek, hizmet oryantasyonu, modülerlik).

Ama literatürde iki farklı liste dolaşır:
- Hermann vd.'nin **2015 çalışma raporunda altı** prensip,
- **2016 HICSS** makalesinde (senin [58] numaralı kaynağın) **dört** prensip:
  *interconnection, information transparency, decentralized decisions, technical assistance*.

**Hoca "ama Hermann'da dört prensip var" derse:**

> "Doğru — 2016 HICSS makalesi dörde indirgiyor. Ben ders notlarında ve 2015
> çalışma raporunda geçen altı prensipli sürümü kullandım, çünkü sanallaştırma,
> hizmet oryantasyonu ve modülerlik benim mimarimde doğrudan karşılığı olan
> ayrımlar. İsterseniz dört prensiple de eşleyebilirim:
> karşılıklı çalışabilirlik → interconnection, kanıt kaydı → information transparency,
> uçakta eşik seçimi → decentralized decisions, çekinme → technical assistance."

**Sunumdan önce ders notlarını kontrol et** — hoca kendi notundaki sayıyı bekler.

## 🔴 TUZAK 2 — "Lee'nin 5C mimarisi beşti, sen altı katman göstermişsin"

Slayt 14 altı katman gösteriyor ama kaynak [57] Lee vd.'nin **5C** makalesi:
*Connection → Conversion → Cyber → Cognition → Configuration*.

**Cevap:**

> "5C'yi temel aldım ama projeye uyarlarken ayırdım. Eşlemesi şöyle:
> fiziksel sistem + uç bilişim → **Connection**; kanıt kaydı → **Conversion**;
> sanal ikiz → **Cyber**; otonom karar → **Cognition**; insan-makine iş birliği
> ve eşiğin yeniden ayarlanması → **Configuration**."

Bu eşlemeyi ezberle. Sorulmasa bile Slayt 14'te söylersen çok güçlü durur.

## Diğer Endüstri 4.0 soruları

**"Siber güvenliği nasıl uyguluyorsun? Bu iddia boş değil mi?"**
> En zayıf halkam bu, dürüstçe söyleyeyim: şu an somut karşılığı veri bütünlüğü —
> her karenin kimliği ve kanıt kaydı değiştirilemez şekilde tutuluyor, yani bir karar
> sonradan izlenebiliyor. Şifreleme ve kimlik doğrulama katmanı kapsam dışı.
> İddiayı bu kadarla sınırlıyorum.

**"Büyük veri diyorsun ama 6500 görüntü büyük veri mi?"**
> Hacim olarak değil, **üretim hızı ve sürekliliği** anlamında. Saniyede 30 kare,
> her kareden 13 gösterge — bir uçuşta on binlerce kayıt. Endüstri 4.0'daki büyük veri
> vurgusu da hacimden çok **sürekli akan sensör verisinden karar üretmek** üzerine.

**"Otonom robot diyorsun ama İHA'yı sen mi uçuruyorsun?"**
> Uçuş kontrolü benim kapsamımda değil; benim otonom olan kısmım **algılama ve karar**.
> Eşik seçimi yerden komut beklemeden araç üstünde yapılıyor — özerk yönetim iddiam bu.

**"Bulut bilişim neden yarım?"**
> Eğitim bulutta (Colab, T4 GPU), **çıkarım ve karar araç üstünde**. Bilerek böyle:
> bağlantı koptuğunda sistemin durmaması gerekiyor. Yani bulut var ama kritik yolda değil.

**"Dijital ikizin gerçekten var mı?"**
> Tam ölçekli bir ikiz değil — **sentetik uçuş ortamı** var: irtifa, ışık ve bulanıklığı
> kontrollü değiştirip GPS kesintisini defalarca oynatabiliyorum. İkizin "deney yapılabilir
> sanal kopya" işlevini karşılıyor, ama gerçek uçuştan canlı veriyle beslenmiyor.
> Bu farkı belirtmek isterim.

---

# 7. Zayıf noktalar ve dürüst cevapları

> **Kural: eksiği önce sen söyle.** Hoca bulursa açık, sen söylersen farkındalık olur.

| Zayıf nokta | Dürüst cevap |
|---|---|
| **İnsan mAP50 sadece 0,3982** | VisDrone'da insan çok küçük ve yoğun; literatürde de en zor sınıf. Çözüm yönüm: daha büyük girdi çözünürlüğü ve kaydırmalı pencere. Ölçek taramasında girdi 512'den 800'e çıkınca tespit edilen insan sayısı üç katına çıktı — yani problem modelin değil, ölçeğin. |
| **UAP/UAİ verisi sentetik** | Resmî TEKNOFEST veri seti takım kaydıyla paylaşılıyor, henüz elimde yok. Sentetik veriyi resmî şartnamedeki görsel özelliklerden (açık mavi/kırmızı daire, beyaz yazı, 4,5 m çap) üretip **gerçek VisDrone arka planlarına** yerleştirdim. Sentetik olduğunu raporda açıkça belirttim; resmî veri gelince değiştirilecek. |
| **Odometri testi KITTI'de, yani kara aracında** | Evet, bu bir sınırlama. KITTI'yi ilk kanıt olarak kullandım çünkü resmî ground-truth'u var. UAV'ye özgü doğrulama için Mid-Air veri kümesi planlı (kaynak [54]). |
| **ORB-SLAM3 başlanmadı** | Taban yöntemin yetersizliğini **önce ölçtüm** (16.66 m). Yani ORB-SLAM3'e geçiş gerekçesi artık varsayım değil, ölçüm. Bağımsız bir iş paketi olarak planlı. |
| **Hiçbir hipotez deneyi koşulmadı** | Bu bir araştırma önerisi; hipotezler ve ölçütleri tanımlı, karşılaştırma tasarımı (yeniliksiz hâle karşı) hazır. Altyapı çalıştığı için deneyler doğrudan koşulabilir durumda. |
| **13 gösterge nasıl 3 puana iniyor?** | Henüz kesinleşmedi — şu an için her göstergeyi kendi eşiğine göre normalize edip sütun içinde en kötüsünü almayı planlıyorum (karenin genel durumunu seçerken de aynı mantık). Alternatif, ağırlıkları kalibrasyon verisinden öğrenmek. Bunu deneyle seçeceğim. |
| **Gerçek bir İHA uçuşu yok** | Doğru. Açık veri kümeleri ve sentetik uçuş ortamı kullanıyorum. Gerçek uçuş hem izin hem güvenlik gerektiriyor, bu projenin kapsamı dışında. |

---

# 8. Muhtemel sorular — hızlı cevap listesi

### Problem ve motivasyon
**"Neden dört görevi birleştiriyorsun? Ayrı ayrı daha iyi olmaz mı?"**
> Ayrı ayrı zaten iyi çalışıyorlar — benim katkım onları birleştirmek değil,
> **aynı kareden gelen kalite bilgisini paylaştırmak**. Modüller ayrı kalıyor,
> paylaşılan şey kanıt.

**"Bu problem gerçekten var mı, yoksa teorik mi?"**
> Ölçtüm: GPS kesildiğinde konum hatası 0.70 m'den 16.66 m'ye çıkıyor.
> Sistem bunu fark etmiyor ve aynı güvenle karar vermeye devam ediyor. Problem gerçek.

### Mimari
**"Kanıt vektörü gecikme yaratmaz mı? Gerçek zamanlı kalır mı?"**
> Göstergelerin neredeyse tamamı modüllerin **zaten hesapladığı** ara değerler —
> yeni hesap yapmıyorum, atılanı topluyorum. Ek maliyet toplama ve karşılaştırma,
> yani ihmal edilebilir. Yine de kare süresini (ms) Slayt 11'de ölçülen gösterge
> olarak koydum, iddiayı ölçeceğim.

**"En kötüsünü almak fazla muhafazakâr değil mi? Ortalama alsan?"**
> Bilinçli bir güvenlik tercihi. Ortalama alırsam tek bir ciddi sorun
> (örneğin takibin tamamen kopması) iyi ölçümlerin arkasına saklanır.
> İniş kararında bunun bedeli ağır. Ama bu bir tasarım parametresi —
> deneyde ortalama ve en kötü varyantlarını karşılaştırabilirim.

### Deney tasarımı
**"Başarıyı neyle ölçeceksin?"**
> Her hipotezin kendi ölçütü var: H1 makro F1, H2 yanlış uygun oranı,
> H3 metre cinsinden konum hatası, H4 yanlış kabul oranı.
> Hepsinde karşılaştırma **aynı sistemin yeniliksiz hâli** (ablation).

**"Yeniliksiz hâl ne demek tam olarak?"**
> Aynı modüller, aynı veri, aynı model — tek fark eşiğin sabit/deneme-yanılmayla
> seçilmesi ve kanıtın paylaşılmaması. Böylece ölçtüğüm fark **sadece benim katkımdan** geliyor.

**"Veri setini nasıl böleceksin?"**
> Üçe: eğitim, kalibrasyon, test. Kalibrasyon sadece eşik için, test hiç görülmemiş.
> Ve bölme **dizi düzeyinde** — aynı uçuşun kareleri farklı kümelere dağılmıyor.

### Genel / sinsi sorular
**"Bu yöntem başka bir alanda da işe yarar mı?"**
> Evet, ve bu yöntemin güçlü yanı. Kanıt vektörü + hedef hata oranından eşik türetme
> fikri görüntüye özgü değil. Tıbbi görüntüleme, otonom araç, endüstriyel muayene —
> "kararın ne kadar güvenilir olduğunu ölçüp eşiğe bağlamak" her yerde geçerli.

**"Neden YOLO? Neden transformer tabanlı bir model değil?"**
> Araç üstünde, gerçek zamanlı ve sınırlı güçte çalışması gerekiyor. YOLO ailesi
> bu kısıtta en olgun seçenek. Ayrıca benim katkım modelin kendisi değil — model
> değiştirilebilir, arayüz sabit (hizmet oryantasyonu prensibi tam da bu).

**"Çekinme çok olursa operatör boğulmaz mı?"**
> Haklı bir endişe. Çekinme oranını ayrı raporlayacağım ve α ile ayarlanabilir
> bir parametre olarak bırakıyorum. Amaç operatörü her kareye çağırmak değil,
> **sadece gerçekten belirsiz karelerde** çağırmak.

**"Bu kadar işi bu dönemde bitirebilir misin?"**
> Altyapı bitti, bu en uzun kısımdı. Kalan iş: kanıt kaydının birleştirilmesi,
> kalibrasyon katmanı ve dört deney. Deneyler aynı altyapı üzerinde koşacağı için
> asıl maliyet kodlama değil, koşu süresi.

---

# 9. Söyleme / söyle

| ❌ Söyleme | ✅ Bunu söyle |
|---|---|
| "Sistem çalışıyor, bitti" | "Altyapı çalışıyor, önerdiğim katman sırada" |
| "Garanti veriyorum" (çıplak) | "Değiştirilebilirlik varsayımı altında, ortalamada garanti" |
| "Bilmiyorum" (sadece) | "Şu an ölçmedim; şöyle ölçerim" |
| "Herhalde / sanırım öyle" | "Raporda şu bölümde, isterseniz açayım" |
| Sayıyı yuvarlayıp uydurmak | Emin değilsen sayıyı söyleme, "raporda var" de |

**Bilmediğin bir soru gelirse formül:**
> "Bunu şu an ölçmedim. Ama ölçmek için yapmam gereken şu olurdu: [bir cümle].
> Not alıyorum, raporun deney bölümüne eklerim."

Bu cevap neredeyse her soruda işe yarar ve zayıflık değil, yöntem bilgisi gösterir.

---

# 10. Sunumdan önce 10 dakikalık son kontrol

- [ ] Bölüm 0'daki 60 saniyeyi sesli tekrarla
- [ ] Bölüm 2'deki tabloyu oku — özellikle ❌ olan üç satırı
- [ ] Şu beş sayıyı ezberden söyle: **0,6181 · 0,8380 · 0,3982 · 0,70 m · 16,66 m**
      *(1 Ocak 2027'de güncellendi. Eski üçlü 0.589/0.766/0.412 ESKİ modelindi ve
      doğrulama kümesindeydi; yenisi resmî test kümesinde. Slayt eskisini
      yazıyorsa bölüm 3'teki hazır yanıtı kullan.)*
- [ ] "Konformal risk denetimi nedir?" sorusunu tek cümleyle cevapla
- [ ] Hermann 4/6 ve Lee 5C eşlemesini bir kez oku
- [ ] Ders notlarından prensip sayısını teyit et
- [ ] Slayt 7'de yavaşlayacağını hatırla

**Yedekte duran kozun:** Projenin çalışan bir demo sayfası var (3B İHA, gerçek
tespit kareleri, odometri grafiği, kokpit görünümü). Hoca "çalışan bir şey var mı"
derse açabilirsin. Sunumun parçası değil, ama elinde olduğunu bil.
