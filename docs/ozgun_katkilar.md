# Özgün katkı: ne iddia ediyoruz, ne iddia etmiyoruz

Bu belge jüri sorusu içindir: *"Bu projenin özgün değeri ne?"* Abartmak
zarar verir, o yüzden üç kategoriye ayırdık: **özgün katkı**, **iyi bilimsel
uygulama** (değerli ama özgün değil) ve **açıkça bizim olmayan** şeyler.

---

## A. Özgün katkı iddiamız

### A1. Eş-gecikme çerçevesi — sorunun kendisini değiştirmek

Literatürde model karşılaştırması neredeyse her zaman **sabit çözünürlükte**
yapılır: "A modeli B'den 2 puan iyi." Ama gerçek bir İHA'da kısıt model değil
**kare bütçesi**: 30 FPS istiyorsak 33 ms.

Biz soruyu değiştirdik: *"hangi model?"* değil, **"33 ms'ye hangi (model,
çözünürlük) çifti sığıyor?"** 16 çiftin tamamını tek makinede, uçtan uca
(ön işleme + çıkarım + NMS), aynı boru hattıyla ölçtük.

**Bunun bir boşluğa denk geldiğini taramada gördük.** Yayımlanan gecikme
sayıları donanıma, kuantizasyona ve çözme ayarına göre karşılaştırılamaz
hâlde — bir model kartında aynı modelin bir NPU ayarında 72,9 ms, başka
birinde 602,8 ms ölçüldüğü görülüyor. Bir 2026 çalışması UAV kenar tespitinin
*"dağıtım odaklı, başarımı donanım maliyetine bağlayan"* analiz gerektirdiğini
yazıyor. Yaptığımız tam olarak bu.

`docs/es_gecikme.md`, şekil 14.

### A2. Bütçe seçimi, yöntem seçiminden önemli

Çerçevenin verdiği somut bulgu, 30 FPS (33 ms) bütçesinde:

| | süre | mAP50 |
|---|---|---|
| yolo11n @1600 | **23,1 ms** | **0,5868** |
| yolo11n+P2 @1280 | 23,9 ms | 0,5794 |

Küçük model yüksek çözünürlükte, bütçeye sığan her şeyi yeniyor.

**Ama asıl bulgu 1 Ocak 2027'de çıktı.** TEKNOFEST şartnamesi okununca
yarışmanın bambaşka bir bütçe varsaydığı görüldü: *"saniyede 1 görüntü
karesi yeterli, algoritmanın çalışma hızı bir puanlandırma kriteri
değildir"* (madde 7). Yani **1000 ms** — otuz kat gevşek.

| bütçe | kazanan | mAP50 |
|---|---|---|
| 33 ms (gerçek İHA) | yolo11s @1280 | 0,6201 |
| 1000 ms (şartname) | yolo11m @1600 | **0,6530** |

Aradaki **+0,0329**, gürültü tabanının yaklaşık üç katı ve denediğimiz bütün
müdahalelerin toplamından büyük. Hiçbir kol bandı yukarı aşamadı; bütçeyi
değiştirmek tek hamlede üç sigma kazandırıyor.

> Bu tablo 2 Ocak 2027'de düzeltildi: 33 ms kazananı yolo11n @1600 (0,5868)
> sanılıyordu, fark da +0,0662 yazılmıştı. Kirli bir gecikme ölçümü gerçek
> kazananı (yolo11s @1280) bütçe dışı göstermişti. `docs/es_gecikme.md` H5.

**Katkı iddiası bu:** küçük nesne tespitinde yöntem karşılaştırmaları
bütçeyi söylemeden yapılıyor. Oysa bütçe, karşılaştırılan yöntemlerden
daha belirleyici. Şekil 17 aynı 16 ölçümün iki bütçe altında iki farklı
kazanan verdiğini gösteriyor.

> Bu tablodaki `yolo11m` süresi henüz kirli ölçümden geliyor; temiz ölçüm
> kuyrukta. Sayı değişebilir, ama 1000 ms'ye sığmayacak kadar değil.

### A3. P2 başlığı çözünürlüğün tamamlayıcısı değil, İKAMESİ

P2 640'ta **+0,0202** kazandırıyor, 1600'de **−0,0090** kaybettiriyor — üstelik
bütçeyi de aşıyor (42,9 ms). İkisi aynı işi yapıyor: ince ayrıntıyı korumak.
Birini yaptıysan diğeri bedel. Literatürde P2 genellikle koşulsuz bir
iyileştirme olarak sunulur; bizim ölçümümüz koşulu gösteriyor.

### A4. Negatif sonucu literatürle eşleştirmek

AB-20'de NWD ağırlığını kutu boyuna göre uyarlamak **zarar verdi** (−0,0184).
Tek başına bu "bir şey denedik, olmadı" olurdu. InterpIoU (arXiv 2507.12420)
bunun nedenini söylüyor: *geometrik ceza terimleri küçük kutularda
kararsızlaşıyor.* Negatif sonucumuz böylece **açıklanmış** bir negatif sonuca
dönüştü — ve bir sonraki kolu (AB-23 Shape-IoU, cezaları `exp(-ω)` ile
doyumlu) bu açıklama seçtirdi.

### A5. Metrik seçiminin müdahaleden önemli olabileceği — kendi örneğimizle

AB-5 (HERIDAL ek verisi) **aynı ağırlıklarla**:

| ölçüldüğü küme | fark |
|---|---|
| VisDrone val (şehir) | −0,0023 → "etkisi yok" |
| HERIDAL test (dağ/kır) | **+0,4607 → 3,3 kat** |

Veri kümesinin kattığı şeyi, katmadığı ortamda ölçüyorduk. Bir gecelik GPU işi
yanlış metrik yüzünden çöpe gidecekti. Şekil 16 bunu anlatıyor.

### A6. Hayalet tespiti eşikle örtmek yerine ağırlık düzeyinde teşhis etmek

Hayalet iniş pistleri için alışılmış çare eşik yükseltmek — bizde de 26'yı
14'e düşürdü ama en kötüsü (0,904) eşikten sağ çıkıyor. Modelin
sınıflandırma başlığını doğrudan okuduk: en kaba ölçekte **cos(UAP, UAİ) =
0,998** (sağlıklı iki sınıf 0,38). İki başlık aynı şeyi öğrenmiş: *büyük, düz,
dikdörtgen alan.* Gerçek görüntüde çatı ve otopark buna uyuyor.

Teşhis, çareyi de değiştirdi: eşik değil **sert negatif madenciliği**, ve
"UAP ile UAİ gerçekten iki ayrı sınıf mı?" sorusu.
`docs/uap_uai_hayalet_tanisi.md`.

---

## B. İyi bilimsel uygulama (değerli, ama özgün değil)

Bunlar alanın zaten bilmesi gereken şeyler; biz uyguladık diye icat etmiş
olmuyoruz. Jüri sorarsa **"özgün katkı" diye sunmuyoruz**, "disiplin" diye
sunuyoruz.

- **Ön kayıt.** Seçim ölçütü koşulardan **önce** yazıldı
  (`docs/secim_olcutu_onkayit.md`). Kol kazansaydı aynı ölçütle kazanacaktı.
- **Gürültü tabanı.** Üç tohumla 2σ = **0,0111** kestirildi; altındaki fark
  sonuç sayılmıyor. Dördüncü bağımsız koşu (AB-21) 0,0048 sapmayla bunu
  doğruladı.
- **Sessiz başarısızlık korumaları.** Her dış yama çağrı sayacı tutuyor ve
  tutmadıysa betik hata ile çıkıyor. Bir kez de **bekçinin kendisi yanlış
  alarm verdi** (AB-21) — onu da yakalayıp düzelttik.
- **Negatif sonuçların ve elenen yolların kaydı.**
  `docs/elenenler_defteri.md`: ölçülüp elenenler, teknik olarak
  kullanılamayanlar, gerekçeyle bırakılanlar, şüphelenip temiz çıkanlar.
- **Tek kaynak.** Rapora girecek her sayı `docs/rapor_sayilari.md`'de, kaynağı
  ve ölçüm tarihiyle.
- **Kendi hatalarımızın kaydı.** İşlemci kirlenmesi yüzünden bozulan gecikme
  ölçümü, yanlış dizine bakıp "sıfır etiket" sanmak, 1600 px sonucunu kapalı
  sanmak. Hepsi belgelerde duruyor.

---

## C. Bize ait olmayanlar

Açıkça söylüyoruz, çünkü karıştırılırsa güven kaybı olur:

- **YOLO11 / YOLO12 / YOLO26 mimarileri** ve ultralytics altyapısı
- **NWD** (arXiv 2110.13389), **SPD-Conv** (ECML PKDD 2022), **Shape-IoU**
  (arXiv 2312.17663), **Soft-NMS** (ICCV 2017), **konformal risk kontrolü**
  (Angelopoulos vd., ICLR 2024), **SAHI** dilimleme
- **VisDrone**, **HERIDAL**, **TinyPerson**, **KITTI** veri kümeleri
- Bizim yaptığımız: bunları **bu donanımda, bu bütçe altında, bu veri üzerinde
  karşılaştırmalı olarak ölçmek** ve hangisinin neden işe yaradığını/
  yaramadığını göstermek.

---

## Tek cümlelik yanıt

Jüri "özgün katkı nedir" derse:

> *"Küçük nesne tespitinde yöntemleri sabit çözünürlükte değil, gerçek bir
> 33 ms kare bütçesi altında karşılaştırdık. Bu çerçevede kapasiteye harcanan
> her milisaniyenin çözünürlüğe harcanandan daha kötü bir yatırım olduğunu
> ölçtük, P2 başlığının çözünürlüğün tamamlayıcısı değil ikamesi olduğunu
> gösterdik, ve denediğimiz yöntemlerin hangisinin neden işe yaramadığını
> literatürdeki açıklamalarla eşleştirdik."*
