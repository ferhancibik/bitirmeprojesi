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
`docs/proje_durumu.md`, `docs/sunum/teknoloji_karar_tablosu.md`.

---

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

## Bu defterin kullanımı

Rapora girerken her madde şu üç satıra indirgenir: *ne denendi, hangi
ölçüm eledi, yerine ne yapıldı.* "Denemedik" ile "denedik ve elendi"
arasındaki fark, jüri karşısında en çok işe yarayan ayrımdır.
