# Elenenler defteri — denediğimiz ve bıraktığımız yollar

**Bu belge neden var.** Jüri "ne yaptınız" kadar "neyi neden yapmadınız"
sorusunu da sorar. Denenip bırakılan yollar bu projede 17 ayrı belgeye
dağılmış durumdaydı; burada tek yerde toplanıyorlar. Bu bir **dizin**:
her madde kısa hükmü ve ölçümü verir, ayrıntı kaynağındadır.

**Okuma kuralı.** Bir yöntemin burada olması kötü olduğu anlamına gelmez.
*Bizim koşullarımızda* işe yaramadığı anlamına gelir — hangi koşul
olduğu her maddede yazılı. Bir maddenin hükmü "ölçüldü" mü yoksa
"gerekçeyle bırakıldı" mı olduğu ayrıca belirtilmiştir; ikisi aynı ağırlıkta
değildir.

---

## A. Ölçülüp elenenler (sayıyla)

### A1. Bağlama duyarlı yapıştırma — *kendi fikrimizdi, kendi ölçümümüz eledi*
Kopyala-yapıştır artırmada nesnenin "mantıklı" bir zemine düşmesini
istemiştik: yapıştırılacak yamanın çevre rengi, kaynak nesnenin çevre
rengine benzesin.

**Ölçüm:** 60 görüntü, 916 gerçek-gerçek çifti. Gerçek çiftlerde çevre
rengi farkı ortancası **19,19**; rastgele çiftlerde **30,36**. Eşik 28'de
gerçek çiftlerin %63,9'u geçiyor ama **rastgele çiftlerin de %45,4'ü
geçiyor.** Ayırt etmiyor.

**Neden:** VisDrone'da insan her yerde — yolda, çatıda, çimende, teknede.
Tek bir "insan bağlamı" yok ki rengini ölçelim.

**Sonuç:** Yetenek kodda duruyor (`baglam_esigi` parametresi) ama
**varsayılanı `None`** — yani kapalı. Şekil 12, `docs/ablasyon_veri_model.md`.

### A2. P2 başlığı — *640'ta kazandırıyor, dağıtım çözünürlüğünde kaybettiriyor*
| çözünürlük | yolo11n | yolo11n+P2 | fark |
|---|---|---|---|
| 640 | 0,4512 | 0,4714 | +0,0202 |
| 1600 | 0,5868 | 0,5778 | **−0,0090** |

Üstelik süre 23,2 ms → **42,9 ms**, yani 33 ms bütçesini de aşıyor.

**Yorum:** P2, çözünürlüğün tamamlayıcısı değil **ikamesi**. İkisi de ince
ölçek detayı ekliyor; biri varken öteki pek bir şey katmayıp bedelini
ödetiyor. `docs/secim_olcutu_onkayit.md`.

### A3. 2048 piksel çıkarım — *hem daha yavaş hem daha kötü*
1600'den hem yavaş hem val mAP50'de düşük (hem n hem s'de).
`docs/model_matrisi.md`.

### A4. yolov9t ve yolov10n — *"kazanç" gürültüymüş*
Tohum varyansını ölçtük (2 koşul × 3 tohum): havuzlanmış σ = 0,0039, iki
kol farkının σ'sı 0,0055, **2σ = 0,0111**. Bu eşiğe göre:
- yolov9t: kontrolden **−0,0072** → gürültü içinde. *(Daha önce kazanç
  sanılmıştı; bu bir düzeltmedir.)*
- yolov10n: **−0,0064** → gürültü içinde.

Şekil 11, `docs/ablasyon_veri_model.md`.

### A5. Küçük doğrulama kümesiyle eşik seçimi — *bir arıza türünü tamamen gizledi*
İlk sınıf-başına eşik taraması 109 görüntülük `visdrone_val_smoketest`
üzerinde yapıldı; orada UAİ'nin **sıfır** yanlış pozitifi görünüyordu.
O sayıya göre davransaydık yalnız UAP'nin eşiğini yükseltirdik — **yanlış
sınıfı.** Test kümesinde UAİ'nin yanlış pozitifi UAP'den *fazla* (15'e 11).

**Ders:** küçük örneklem bir arıza türünü yok göstermeye yeter.
548 görüntülük gerçek doğrulama bölmesine geçildi. `docs/sinif_basina_esik.md`.

### A6. 50 turdan fazla eğitim — *düzleşme*
Son 10 turda mAP50-95 artışı +0,001–0,002/tur. Zaman/kazanç oranı
bugünkü bütçeye uymuyor. `docs/proje_durumu.md`.

---

### A7. NWD'yi atamaya koymak (AB-18) — *gürültü içinde*
TaskAlignedAssigner'ın IoU hesabı NWD ile karıştırıldı (oran 0,5, C=18,83).
Yama tuttuğu doğrulandı: `iou_calculation` 42.589 kez çağrıldı. Sonuç
**0,5262**, kontrol 0,5234 — fark **+0,0028**, gürültü bandının (±0,0111)
içinde. Ön ölçümde yamanın 11 piksellik kutuda atama metriğini 15.000 kat
yükselttiği görülmüştü; **mekanizma çalışıyor, sonuca yansımıyor.**

### A8. NWD'yi kayba koymak (AB-8) — *gürültü içinde*
Aynı fikrin öbür yerleşimi: CIoU yerine NWD tabanlı kutu kaybı. Yama tuttu
(NWD kaybı 42.200 kez çağrıldı). Sonuç **0,5198**, fark **−0,0036**. A7 ile
arasındaki fark da gürültünün içinde. *"NWD nereye konmalı?"* sorusunun
ölçülmüş yanıtı: **fark etmiyor, ikisi de kazandırmıyor.**

### A9. Uyarlanan NWD ağırlığı (AB-20) — *tek ölçülebilir ZARAR*
NWD ağırlığını kutu boyuna göre uyarlayan kol — dörtlünün en iddialısı.
Ortalama NWD ağırlığı 0,633 ölçüldü, yani yama güçlü biçimde etkidi. Sonuç
**0,5050**, fark **−0,0184** — gürültü bandının dışında, **ters yönde.**
Gecenin tek gerçek kaybı. Agresifleştirmek yardım etmiyor, zarar veriyor.

### A10. Küçük nesne kopyala-yapıştır (AB-21) — *gürültü içinde*
Kendi yazdığımız kutu tabanlı artırma (ultralytics'inki maske istiyor, bkz.
B1). Sonuç **0,5197**, fark **−0,0037**. Örnek sayısını artırmak tek başına
yetmiyor. Artırmanın gerçekten uygulandığı ayrıca doğrulandı (bkz. D3).


## B. Teknik olarak kullanılamayanlar (kod seviyesinde engel)

### B1. Ultralytics'in kendi `copy_paste` ayarı
`apply_image`, `cv2.drawContours(..., instances2.segments[[j]], ...)`
çağırıyor — **bölütleme maskesi** istiyor. Bizim etiketlerimiz yalnız
kutu. Ultralytics'te de varsayılanı zaten 0,0.

**Sonuç:** kutu tabanlı kendi modülümüzü yazdık
(`src/uav_perception/artirma/kucuk_nesne.py`, 25 test).

### B2. Tek referanslı ret yolu (inceleme arayüzü)
Tek referansla ret yolu **hiç çalışmıyor**. `docs/inceleme_arayuzu.md`.

---

## C. Gerekçeyle bırakılanlar (ölçüm yok, karar var)

### C1. TinyPerson görüntüleri demoda ve depoda
Lisans: ticari/iş kullanımı yasak, tanınabilir kişilerin görüntüleri
tanıtımda kullanılamaz. **Hiçbir TinyPerson görüntüsü açık depoya ya da
demo sayfasına girmez.**

### C2. Blockade Labs Skybox AI örnek paketi
CC BY-NC. **Yayımlanamaz.**

### C3. Sentetik UAP/UAİ verisinin tek başına yeterliliği
UAP/UAİ yalnız sentetik veriyle eğitildi (`models/README.md` da böyle
diyor). Gerçek veriyle değiştirilmesi/birleştirilmesi gerekiyor —
**kapanmamış bir eksiktir, rapora böyle yazılacak.**
**1 Ocak 2027 güncellemesi:** artık yalnız bir şüphe değil, **teşhis edilmiş**
bir arıza. Modelin UAP ve UAİ başlıkları en kaba ölçekte birbirinin aynısı
(kosinüs benzerliği 0,998; sağlıklı iki sınıf 0,38) ve ikisi de tek bir şey
öğrenmiş: *büyük, düz, dikdörtgen alan.* Gerçek görüntüde çatı ve otopark bu
tanıma uyuyor. Ayrıca 0,896/0,862 sayıları sentetik test kümesinde ölçüldü,
yani üretece bağlılığı ölçüyor. Tam tanı ve ne yapılması gerektiği:
`docs/uap_uai_hayalet_tanisi.md`.
`docs/proje_durumu.md`, `docs/sunum/teknoloji_karar_tablosu.md`.

---

### C4. Literatürde bulunup denenmeyen yöntemler (1 Ocak 2027 taraması)
Tarama 5 son iki yılın yöntemlerini çıkardı; hepsi denenmedi ve neden
denenmediği yazıldı. Özet:

| Yöntem | Neden denenmedi |
|---|---|
| RFLA (ECCV 2022) | Atama ekseni — orada üç varyant denendi (A7, A8, A9), hiçbiri bandı aşmadı. Kuyruğun sonunda, zaman kalırsa |
| DALA (2026), CASA-Net / E-STAL (2026) | Hazır kod yok; E-STAL YOLOv26 tabanlı. Sıfırdan uygulama kalan haftaya sığmıyor |
| H2-DETR (2026) | Transformer; 6 GB GPU’ya eğitim için sığmaz, gerçek zaman hedefiyle çelişiyor |
| Wise-IoU v3 | Çözdüğü sorun gürültülü etiket; bizim etiketlerimiz VisDrone’un resmî etiketleri |
| Inner-IoU, MPDIoU | Kanıtları tek birer uygulama makalesinden; Shape-IoU varken ikinci kayıp varyantı GPU saatine değmez |

Denenmeye **seçilenler**: AB-22 SPD-Conv, AB-23 Shape-IoU ve AB-24
Soft-NMS — üçü de Tarama 5'ten. Seçim ölçütü: bizim ölçülmüş bir bulgumuzla bağlantılı olması,
donanıma sığması ve denediğimiz eksenin tekrarı olmaması.

> **Bir yan bulgu:** InterpIoU (arXiv 2507.12420) *“IoU kayıplarındaki
> geometrik ceza terimleri küçük kutularda kararsızlaşıyor”* diyor. Bu bizim
> A9 sonucumuzun (uyarlanan ağırlık −0,0184 ile zarar verdi) literatürdeki
> karşılığı. Negatif sonucumuz artık *açıklanmış* bir negatif sonuç.

### C5 — ArduPilot / PX4 SITL: DEMO için hayır, ÖLÇÜM için evet

**Bu madde 1 Ocak 2027'de DÜZELTİLDİ.** İlk hâli "simülasyon kurulmayacak"
diyordu; bu yanlıştı, çünkü iki ayrı soruyu tek soru sanmıştım.

**Soru A — jüriye göstermek için SITL kuralım mı? HAYIR.**

**Fikir:** Sistemi bir uçuş simülatörüne bağlayıp jüriye orada göstermek.

**Neden yapılmadı.** Üç sebep, en önemlisi ilki:

1. **Kanıtı zayıflatırdı.** VisDrone gerçek İHA kamerası görüntüsüdür;
   SITL + Gazebo sentetik sahne üretir. "Gerçek hava görüntüsünde
   çalışıyor"dan "simülasyonda çalışıyor"a geçmek geri adımdır.
2. **Yanlış katman.** SITL uçuş kontrolünü (otopilot, PID, MAVLink)
   simüle eder. Bu proje bir algılama projesi; SITL'in simüle ettiği
   katmanda bizim katkımız yok.
3. **Zaman ve risk.** Windows'ta WSL + Gazebo kamera eklentisi +
   MAVLink köprüsü: iyimser 2-3 gün, sunuma 7 gün kala, çalışan bir
   demoyu riske atarak.

**Soru B — odometriyi ÖLÇMEK için Gazebo kuralım mı? EVET, kurulacak.**

Bu bambaşka bir gerekçe ve hâlâ geçerli: görsel odometrinin hatasını
ölçmek için her karenin **kesin gerçek konumu** gerekiyor; gerçek İHA
videosunda o yok. Şu an odometri yalnız KITTI **araç** verisinde
ölçülmüş durumda, havada hiç ölçülmedi.

Üstelik TEKNOFEST şartnamesi pozisyon kestirimini **%40** ile
puanlıyor — en büyük kalem, ve bizim en zayıf tarafımız
([teknofest_sartname_ozeti.md](teknofest_sartname_ozeti.md)).

Plan 31 Aralık 2026'da yazıldı ([plan/GAZEBO_PLANI.md](plan/GAZEBO_PLANI.md))
ve Soru A'nın gerekçeleriyle çelişmiyor: ROS 2 atılıyor, PX4 isteğe
bağlı, yalnız **kamera + yörünge + kesin konum** kuruluyor (S1, ~1 gün).
Kritik basamak K2 (WSL'de kameranın görüntü üretmesi) ve ona **2
saatten fazla uğraşılmayacak** kuralı var.

**Yerine ne var.** TEKNOFEST istemcisi (`src/uav_perception/io/`) dış
sunucuyla konuşabildiğimizi zaten gösteriyor; yerel benzetim kipi
modülleri bağımsız koşturuyor (NFR_002). Ayrıntı ve jüriye verilecek
cevap: [juri_demo_plani.md](juri_demo_plani.md).

## D. Kontrol edilip "sorun değilmiş" çıkanlar

Bunlar elenen yöntem değil; **şüphelenip ölçtüğümüz ve temiz çıkan**
şeyler. Jüri sorarsa yanıt hazır olsun diye buradalar.

### D1. Tespit tavanı (max_det) sayılarımızı kırpıyor mu?
Şüphe yerindeydi: `predictions.json`'da 1037 görüntünün **700'ünde tam
461 tahmin** var, yani o koşuda tavan bağlayıcıydı. Ölçüldü: tavanı 1500'e
çıkarmak mAP50'yi **+0,0026** değiştiriyor — gürültü eşiğinin dörtte biri.
**Zararsız.**

Dahası: kayıtlı manşet sayı (0,6181) **tavansız** ölçümle birebir tutuyor,
yani rapordaki sayılar zaten tavan bağlamadan alınmış; `predictions.json`
başka bir koşudan geliyor. `docs/ablasyon_veri_model.md`.

### D2. Gecikme ölçümümüz dürüst mü?
İlk sürüm değildi: yalnız ham ileri geçişi ve sıfır tensörü ölçüyordu,
NMS dışarıdaydı. Düzeltildi (gerçek görüntü, uçtan uca). **Bu bizim
kendi hatamızdı ve rapora böyle yazılacak.**

---

### D3. AB-21'in artırması gerçekten uygulandı mı?
Günlük `HIC KUTU EKLENMEDI -- sonuc artirmayi yansitmiyor` yazdı ve betik 2
ile çıktı. **Yanlış alarmdı.** Artırma tek süreçte koşturuldu: 20 görüntünün
8'inde 154 kutu eklendi (`p=0,5`, beklenen davranış). Sorun sayaçta:
Windows'ta `workers=8` sekiz ayrı **süreç** açıyor, sayaç orada artıyor, ana
sürece dönmüyor. `workers > 0` iken süreç-içi sayaç kanıt değildir. AB-18/20/8
bu tuzağa düşmedi — onlar veri yükleyicide değil modelin içinde sayıyor.

**Düzeltildi (1 Ocak 2027).** Paylaşılan sayaç yerine daha sağlam bir yol
seçildi: betik artık eğitimden **önce** tek süreçte bir ön uçuş kontrolü
yapıyor (20 örnek çekip artırmanın kutu eklediğini doğruluyor) ve eklemiyorsa
eğitimi hiç başlatmıyor. İki kazancı var: `workers` ne olursa olsun çalışıyor,
ve arıza 1,5 saatlik eğitim boşa gitmeden yakalanıyor. Eğitim sonundaki sıfır
sayaç artık yanlış alarm değil, beklenen durum olarak yazdırılıyor.
`docs/ablasyon_veri_model.md`.

### D4. "Sıfır UAP/UAİ etiketi" — *yanlış teşhis, düzeltildi*
İlk tarama UAP/UAİ için sıfır kutu buldu ve "başlıklar hiç pozitif örnek
görmedi" sonucuna varıldı. Tarama yanlış dizine bakmıştı: sentetik veri
`data/processed/synthetic_uap_uai_v3/` altında, 611 UAP + 589 UAİ kutusuyla
duruyor. Düzeltilmiş teşhis daha ciddi çıktı: başlıklar örnek görmüş ama
birbirinden ayrışmamış (kosinüs benzerliği 0,998). Tam tanı:
`docs/uap_uai_hayalet_tanisi.md`.


## Bu defterin kullanımı

Rapora girerken her madde şu üç satıra indirgenir: *ne denendi, hangi
ölçüm eledi, yerine ne yapıldı.* "Denemedik" ile "denedik ve elendi"
arasındaki fark, jüri karşısında en çok işe yarayan ayrımdır.
