# H1: Taşıt hareketi — kamera telafisi gerekli mi?

Vize raporunun H1 hipotezi: *taşıt hareketi, kamera hareketi telafi edilerek
doğru sınıflandırılır.* Ana ölçüt **makro F1**, karşılaştırma tabanı raporun
kendi tanımıyla "aynı izler, kamera telafisi kapalı". Aynı zamanda AB-11
ablasyonu.

**Hipotez doğrulandı** ve bedeli de ölçüldü: telafi, nesne hızı belli bir
eşiğin altına inince işe yaramıyor. O eşik hesaplandı ve ölçümle birebir
tuttu.

## Kuruluş ve neden böyle

Makro F1 için hem HAREKETLİ hem SABİT nesne, ikisinin de **kesin** etiketiyle
gerekiyor. K4 uçuşları kamera hareketini gerçek veriyor (benzetimin kesin
konumundan), ama zemindeki her şey duruyor — tek başına yalnız "sabit" sınıfı
olurdu ve makro F1 tanımsız kalırdı.

Bu yüzden sahneye yörüngesi bilinen nesneler bindirildi: altısı dünya
konumu sabit (görüntüde yalnız kamera yüzünden kayar), altısı bilinen hızla
hareketli. Etiket kuruluş gereği kesin — tahmin edilmiyor, ölçülmüyor,
biliniyor.

Tespit edici kullanılmadı. Deneyin değişkeni telafinin kendisidir; kutular
zaten bilindiği için araya tespit hatası sokmanın anlamı yok. AB-11 de
tespiti değil telafiyi sınamak için tanımlanmıştı.

12 uçuş, hız başına ~7.900 karar.

## İzdüşüm varsayılmadı, ölçüldü

Dünya noktasını piksele taşıyan formül yanlış olsaydı sabit nesneler de
hareketli görünür, deney kendi kusurunu ölçerdi. Eksen yönleri bu yüzden
optik akışla saptandı: `duz_01`'de kamera +x yönünde 0,15 m giderken arka
planın ölçülen kayması (0, +5,58) px, büyüklüğü ise f·0,15/h = 5,54 px. Yani
sensörün 90° pitch'i görüntü eksenlerini gövde eksenlerine göre çeviriyor —
ilk yazdığım formül eksenleri ters kurmuştu.

Düzeltilmiş izdüşüm bağımsız olarak doğrulandı (her noktayı dünyaya taşıyıp
bir sonraki karede nereye düşmesi gerektiğini hesaplayıp optik akışla
karşılaştırarak):

| Uçuş | İzdüşüm–akış sapması |
|---|---|
| `duz_01` | 0,03 px |
| `yukseklik_02` | 0,15 – 0,43 px |
| `donus_01` | 0,11 – 0,13 px |
| `donus_04` | 0,07 – 0,08 px |

Ayrıca her koşuda bir geçit var: sabit nesnelerin telafi sonrası kalan yer
değiştirmesi 3 px'i aşarsa deney sonuç yazmadan durur. Bütün koşularda
**0,23–0,26 px** ölçüldü.

## Sonuç

| Nesne hızı | Telafili makro F1 | Telafisiz makro F1 | Kazanım |
|---|---|---|---|
| 0,50 m/s | 0,342 | 0,304 | +0,038 |
| 0,75 m/s | 0,379 | 0,262 | +0,117 |
| 1,00 m/s | 0,471 | 0,219 | +0,252 |
| 1,50 m/s | 0,993 | 0,214 | **+0,778** |
| 2,00 m/s | 1,000 | 0,126 | **+0,874** |
| 4,00 m/s | 1,000 | 0,117 | **+0,883** |

Telafisiz kol, duran nesnelerin **%91,5–%98,0**'ini "hareketli" sanıyor.
AB-11'in sorduğu cümle bu: *kamera hareketliyken telafisiz sistem duran
araçların ~%95'ini hareketli sanıyor; telafiyle bu oran %0'a iniyor.*

## Eşik: sistem 1,1 m/s'nin altını göremiyor

Tablodaki geçiş 1,0 ile 1,5 m/s arasında. Bu sayı önceden hesaplanabilir:
karar eşiği 4 piksel, kare hızı 10 Hz, yükseklik 15 m, odak 554 piksel →
nesne hızı başına kare başına 0,1 · 554 / 15 = **3,69 px/(m/s)**. Eşiği
aşmak için gereken hız 4 / 3,69 = **1,08 m/s**.

Ölçülen geçiş bu değerle birebir tutuyor. Yani telafi bozulmuyor; nesnenin
görüntüdeki hareketi karar eşiğinin altında kalıyor.

Pratik karşılığı, savunmada söylenmesi gereken sınırdır: **15 m irtifada,
4 piksellik eşikle sistem 1,1 m/s'den (≈4 km/sa, yürüyüş hızı) yavaş giden
taşıtı "hareketli" sayamaz.** Daha yavaşını görmek için ya eşik düşürülmeli
(yanlış alarm artar) ya da irtifa azaltılmalı.

Telafisiz kolun F1'i hız arttıkça **düşüyor** (0,304 → 0,117). Garip değil:
o kol her şeye "hareketli" dediği için HAREKETLİ sınıfında yüksek duyarlılık,
SABİT sınıfında neredeyse sıfır buluyor; hız arttıkça kendi eşiğini aşan
kamera kaynaklı kayma da arttığından SABİT sınıfı iyice eriyor.

## Duran sınırlar

- Nesneler kareye **bindirildi**: hareket bulanıklığı yok, perspektifleri
  kareyle birlikte değişmiyor. Ölçülen şey telafi mantığıdır, görüntü
  gerçekçiliği değil.
- Zemin **tam düzlem**; homografi telafisi zaten düz zemin varsayar
  (`motion_compensation.py` bunu söylüyor). Engebeli arazide telafi hata
  yapar ve bu deney o durumu kapsamıyor.
- Makro F1 = 1,000 "kusursuz sistem" demek değil: 2 m/s ve üzerinde iki
  sınıf karar eşiğinin iki yanında geniş bir boşlukla ayrıldığı için sonuç
  doygunluğa ulaşıyor. Bilgi veren kısım eşiğin yakını (0,5–1,5 m/s).

## Yeniden üretim

```
py -I scripts/experiment_h1.py --out runs/experiments/h1/sonuc.json
py -I scripts/experiment_h1.py --hiz 1.0 --out runs/experiments/h1/hiz_1.0.json
```
