# Hipotez sonuçları (B5)

Model `yolo11n_visdrone_v3.pt`, 1600 piksel, VisDrone test-dev: calib 573 görüntü / 30 dizi, test
1.037 görüntü / 31 dizi. H3 ayrı veridedir (KITTI). H1, H2 ve H4 ölçütleri
koşudan **önce** `config/experiments/h1_h2_h4.yaml`'a yazıldı ve
sonradan değiştirilmedi. H1, H2 ve H4 kararlarını `scripts/plot_hypotheses.py` verir (`docs/hipotez_kararlari.json`).

| Hipotez (iş planındaki) | Karar | Sayı |
|---|---|---|
| **H1** Bozulma arttıkça mAP düşer, sistem daha çok çekinir | **Kısmen doğrulandı** | mAP 6/6 türde, çekinme 4/6 türde ölçütü geçti |
| **H2** Bozulmanın türü fark eder | **Doğrulandı** | En zararlı tür en zararsızın 5,1 katı (ölçüt: 2 kat) |
| **H3** GPS kesintisi uzadıkça konum hatası | **Araç verisinde doğrulandı**, İHA'da sınanmadı | 1 sn'de 1,5 m, 6 sn'de 17,5 m (ortanca) |
| **H4** Kalibrasyon hedef riski tutturur | **Doğrulandı** | α = 0,10'da risk 0,073; kalibrasyonsuz 0,304 |

> **Ekip kararı gerekiyor:** Sunumdaki H1–H4 bunlardan farklıdır (`docs/sunum/anlamak_icin_slayt7.md`):
> kamera hareketi telafisi, kalite bilgisiyle iniş kararı, kesintide odometri, geometrik doğrulama.
> Buradaki sonuçlar sunumdaki H1, H2 ve H4'ü **sınamaz**. Raporda hangi kümenin geçerli olduğu
> seçilmeli ya da numaralar ayrılmalıdır.

## H1: Bozulma seviyesi

![H1](hipotez_h1.png)

Ölçüt: her türde Spearman(seviye, mAP50) ≤ −0,9 ve Spearman(seviye, Mondrian çekinme) ≥ 0,9.

| Tür | mAP50, seviye 0 → 5 | ρ mAP50 | ρ çekinme | Sonuç |
|---|---|---|---|---|
| Hareket bulanıklığı | 0,616 → 0,043 | −1,00 | 1,00 | geçti |
| Sis | 0,616 → 0,385 | −1,00 | 0,94 | geçti |
| Düşük ışık | 0,616 → 0,416 | −1,00 | 0,94 | geçti |
| JPEG | 0,616 → 0,185 | −1,00 | 0,93 | geçti |
| Odak bulanıklığı | 0,616 → 0,047 | −1,00 | 0,85 | **geçmedi** |
| Gürültü | 0,616 → 0,021 | −1,00 | 0,76 | **geçmedi** |

- **Odak bulanıklığı** 2. seviyede %100 çekinmeye ulaştığı için kaldı: eşit değerler katsayıyı düşürür.
  Çekinme hiçbir seviyede azalmadı.
- **Gürültüde gerçek bir zayıflık var.** 2. seviyede mAP50 0,616'dan 0,539'a iner, ama çekinme %45'ten
  %43'e düşer. Tespitlerin %91'i hâlâ "İYİ" görüntüden sayılır; kanıt vektörü hafif gürültüyü fark etmez.
- **Çekinme artışının çoğu veri azlığından gelir.** Mondrian ORTA ve ZAYIF görüntüde hiç karar vermez,
  çünkü calib'de bu gruplarda 5 ve 6 dizi vardır (en az 9 gerekir). Turuncu eğri bu nedenle "görüntü
  İYİ sayılmadı" oranını izler, ölçülmüş bir belirsizliği değil.
- Düşük ışıkta sistem gereğinden temkinlidir: 3. seviyede mAP50 yalnızca %6 düşer, çekinme %100 olur.

## H2: Bozulma türü

![H2](hipotez_h2.png)

En zararlısı hareket bulanıklığı (%57 kayıp), en zararsızı düşük ışıktır (%11). İnsan sınıfı daha
kırılgandır: 3. seviye hareket bulanıklığında Taşıt mAP50 0,835'ten 0,388'e, İnsan 0,397'den 0,060'a iner.

**Sınır:** "Seviye 3 sis" ile "seviye 3 bulanıklık" eşit şiddette olmak zorunda değildir. Sıralama
`docs/bozulma_katalogu.md`'deki seviye tanımlarına bağlıdır, doğadaki genel sıralama olarak okunmamalıdır.

## H3: GPS kesintisinin süresi

![H3](hipotez_h3.png)

KITTI örneğinde (araç, 151 kare, 10 Hz) kesinti 7 farklı karede başlatıldı. Ölçüt: tabanda
Spearman(süre, ortanca hata) ≥ 0,9; bu koşudan önce `config/experiments/h3_kitti.yaml`'a yazıldı.

| Kesinti süresi | 1 sn | 2 sn | 3 sn | 4 sn | 5 sn | 6 sn | ρ |
|---|---|---|---|---|---|---|---|
| Taban, ortanca hata | 1,5 m | 2,8 m | 4,0 m | 8,4 m | 13,5 m | 17,5 m | 1,00 |
| Yükseklikten ölçek, ortanca hata | 0,6 m | 0,9 m | 1,3 m | 1,8 m | 2,2 m | 3,1 m | 1,00 |

- Hata iki yöntemde de süreyle artar; bilinen yükseklik 6. saniyedeki hatayı yaklaşık altıda birine indirir.
- **Her tek kesintide artış düzenli değildir.** 30. karede başlayan kesintide tabanın hatası 4. saniyede
  4,4 m, 6. saniyede 2,0 m'dir: ölçek hatası yön değişince kısmen geri kapanabilir.
- **Sınır:** tek araç dizisidir, 7 parça birbiriyle örtüşür ve bağımsız sayılmaz. Ölçüt kör değildir: aynı
  dizide başka kesinti ortalamaları önceden görülmüştü.

### İHA uçuşunda sınama (1 Ocak 2027 eklendi)

Yukarıdaki her şey **otomobil** verisidir. Mid-Air indirilemedi; yerine **EuRoC
V1_01_easy** kullanıldı (ETH Zurich, DOI 10.3929/ethz-b-000690084): gerçek bir
quadrotor uçuşu, 2.871 kare, 200 Hz Vicon yer gerçeği. Senaryo KITTI ile birebir
aynı tutuldu (%60 sağlıklı GPS, %40 kesinti).

| | KITTI (otomobil) | EuRoC (quadrotor) |
|---|---|---|
| Kesinti karesi | 61 | 1.149 |
| Kesinti yolu | 30,1 m | 27,1 m |
| Sağlıklı bölüm, ortalama hata | 0,628 m | 1,110 m |
| Kesinti bölümü, ortalama hata | 15,14 m | 5,38 m |
| **Yola oranlı sürüklenme** | **%50,3** | **%19,9** |

![VO kesinti](sekiller/sekil8_vo_kesinti.png)

**İlk yorumumuz yanlıştı ve aynı gece düzeltildi.** Bu tabloya bakıp
"quadrotor otomobilden iyi, çünkü dönüşleri bol paralaks veriyor" yazmıştık.
Yanlış. Toplam hata yanıltıcı bir ölçüttür; ardışık adımların **yönü**
ölçülünce tablo tersine döndü.

### Hata nereden geliyor? (`scripts/vo_teshis.py`)

Ölçüt, ardışık kareler arası yer değiştirme vektörüdür: tahmin edilen adımla
gerçek adım arasındaki açı. 0° = yön doğru, 90° = tahmin gerçekle **ilişkisiz**.

| | Adım yönü hatası (ortanca) | 90°'den kötü adım | Uzunluk oranı | Gerçek adım |
|---|---|---|---|---|
| KITTI, sağlıklı | 1,6° | %0,0 | 1,01 | 91,4 cm |
| KITTI, kesinti | 2,5° | %0,0 | 2,06 | 45,3 cm |
| EuRoC, sağlıklı | 84,3° | %45,4 | 3,25 | 1,8 cm |
| EuRoC, kesinti | **91,8°** | **%51,1** | 2,35 | 2,4 cm |

![VO teşhis](sekiller/sekil8_vo_kesinti.png)

Otomobilde VO **çalışıyor**: yön neredeyse kusursuz (1,6°), bütün kesinti
hatası ölçekten geliyor (uzunluk oranı 2,06) — ve bu zaten yükseklikten ölçek
koluyla 5,6 kat düzeliyor. Quadrotorda VO **çalışmıyor**: yön rastgele.
EuRoC'un düşük görünen %19,9 sürüklenmesi bir başarı değil; drone küçük bir
odada kaldığı için rastgele yürüyüşün sınırlı kalmasının sonucu.

### Üç hipotez, ikisi ölçümle çürütüldü

1. **Paralaks yetersizliği?** 20 Hz'de kare başına hareket 2 cm; monoküler esas
   matrisin yön kestirmesi için az. Kare atlayıp adımı 48,9 cm'e çıkardık
   (KITTI'nin 45,3 cm'iyle eşit). Toplam hata 5,38 → 3,19 m düştü **ama yön
   87,2° kaldı.** Hata, tahminler düzeldiği için değil biriken rastgele adım
   azaldığı için düşmüştü. ÇÜRÜTÜLDÜ.
2. **Ölçek bilinmiyor?** Gerçek adım uzunluğu yer gerçeğinden okunup VO'ya
   verildi (`scripts/vo_olcek_tavani.py`, oracle — sonuç değil üst sınır).
   Yön 91,8° → 92,3°, yani hiç düzelmedi. **Stereo yazmak boşa emek olurdu.**
   ÇÜRÜTÜLDÜ.
3. **Dönüş kayması?** VO dönüşü biriktiriyor (`_global_R`). Yer gerçeği
   kuaterniyonlarıyla karşılaştırıldı: takip hiç kopmuyor (900 karede 0 kayıp),
   ama biriken dönüş **100. karede 155° sapmış** — gerçek toplam dönüşten
   (106°) büyük. Beş saniyede yön tamamen kayboluyor. **DOĞRULANDI.**

Kök neden budur: `_metric_step` yükseklik verilmediğinde her kare için 1.0
döndürür, yani VO her karede aynı mesafenin kat edildiğini varsayar. Otomobilde
hız neredeyse sabit (std/ortalama 0,31; duran kare yok) ve varsayım tutar.
Quadrotorda tutmaz (std/ortalama 0,51; karelerin %5,1'i neredeyse duruyor):
drone asılı dururken `recoverPose`'un döndürdüğü yön gürültüdür ve VO o
gürültüye tam boy bir adım çarpar. Bu adımlar hem konumu hem biriken dönüşü
bozar.

### Ne kapandı, ne kapanmadı

- **Kapandı:** "VO İHA uçuşunda hiç sınanmadı." Sınandı ve çalışmadığı,
  *nedeniyle birlikte* gösterildi.
- **Kapanmadı:** H3'ün kendisi. H3 "hata kesinti süresiyle tekdüze artar" der;
  EuRoC'ta süre taraması yapılmadı. Zaten yön rastgeleyken böyle bir tarama
  anlamlı olmazdı.
- **Çözüm yönü:** Eksik olan ölçek değil **yönelimdi** — ve bu ölçümden sonra
  uygulandı; aşağıya bakınız.

### AB-17: jiroskop destekli yönelim (1 Ocak 2027)

EuRoC'un 200 Hz IMU'su kullanılmıyordu. Eklendi
(`src/uav_perception/odometry/gyro_orientation.py`, 17 birim testi). Sapma
dizinin ilk 2 saniyesinden kestirildi; betik bunun geçerli olması için aracın
o sırada durduğunu yer gerçeği hızından **doğrular** ve sağlanmazsa durur
(ölçülen: ilk 2 sn'de en hızlı 2,25 cm/s, dizi ortalaması 40,8 cm/s).

Jiroskop yönelimi yer gerçeğine karşı doğrulandı: **120 saniyede 6,56° hata**.
Görsel biriktirme 5 saniyede 155° sapıyordu.

| Kol | Konum hatası (kesinti) | Adım yönü hatası | 90°'den kötü adım |
|---|---|---|---|
| Taban, her şey görsel | 5,38 m | 91,8° | %51,1 |
| + jiroskop yönelim | 2,89 m | 94,0° | %56,0 |
| **+ bilinen-dönüş öteleme (RANSAC'lı)** | **1,15 m** | **19,9°** | **%9,0** |
| *(tavan: ölçek bilinseydi)* | *0,68 m* | *19,3°* | *%9,3* |

![AB-17](sekiller/sekil9_imu_destekli_vo.png)

**Jiroskop tek başına yetmedi, ve bu öğreticidir.** Yönelim neredeyse kusursuz
hale geldiği halde adım yönü rastgele kaldı (94°). Demek ki suçlu dönüş değil,
`cv2.recoverPose`'un ürettiği **ötelemenin kendisiydi**. Esas matris
E = [t]×R'dir; kareler arası öteleme sahne derinliğine göre çok küçükse
(quadrotorda ~2 cm, derinlik metrelerce) E sıfıra yaklaşır ve ayrışımın t
kısmı gürültüye döner. Dönüş bileşeni bu durumda hâlâ kurtarılabilir — bu
yüzden görsel R "yerel olarak idare eder ama birikince kayar".

Dönüş dışarıdan bilindiğinde öteleme **doğrusallaşır**: epipolar kısıt
p₂·(t × R p₁) = 0 her eşleşme için t'de doğrusaldır. t'nin yalnız iki
serbestlik derecesi (yön) olduğu için **iki eşleşme yeter**, bu da RANSAC'ı
çok ucuzlatır. Çözücü sentetik veride 5 cm ötelemeyle 0,0000° hata veriyor;
`recoverPose`'un çuvalladığı bölge tam orası.

### Ölçülüp reddedilen bir "iyileştirme"

`findEssentialMat` zaten bir RANSAC koşup iç nokta maskesi üretiyor. Onu
çözücüye vermek bedava bir kazanç gibi görünür. Ölçüldü ve **zarar verdiği**
görüldü:

| Çözücüye verilen | Sağlıklı | Kesinti | Yön |
|---|---|---|---|
| Bütün noktalar, RANSAC yok | 0,66 m | 1,22 m | 24,1° |
| Esas matris iç noktaları + RANSAC | 1,17 m | 1,73 m | 23,4° |
| **Bütün noktalar + RANSAC** | **0,56 m** | **1,15 m** | **19,9°** |

Sebebi tutarlı: öteleme minicikken esas matrisin uzlaşısı zaten anlamsızdır
(E ≈ 0 iken hemen her E verileri "açıklar"), dolayısıyla "iç nokta" dediği
küme keyfidir ve iyi eşleşmeleri atar. Sezgi yanıldı, ölçüm düzeltti.

### Son kullanma tarihi geçen bir sonuç

Daha önce oracle deneyiyle "ölçeği bilmek yön hatasını düzeltmiyor, o yüzden
stereo yazmak boşa emek" sonucuna varmıştık. O sonuç **o anda doğruydu**: yön
rastgeleyken doğru ölçek, rastgele yöne daha doğru uzunlukta adım atmaktan
başka bir işe yaramaz. Yön çalışmaya başlayınca ölçek değer kazandı; tavan
yeniden ölçüldü ve **1,7 kat** kazanç kaldığı görüldü (1,15 → 0,68 m).

Bu, raporun kendisi için bir not: ölçülmüş bir sonuç, etrafındaki sistem
değişince geçerliliğini yitirebilir. Karar günlüğünde tarih ve koşul bu
yüzden yazılıdır.

**Dürüstlük notu.** 19,9° hâlâ iyi bir sayı değildir ve 1,15 m hata 27 metrelik
bir yolda %4,3 sürüklenmedir — gerçek seyrüsefer için yetersiz. Ayrıca bu
ölçüm **tek dizide** yapılmıştır; V1_02 ve V1_03 (orta ve zor) koşulmamıştır.
Ve konum hâlâ görseldir: ivmeölçerden konum tümlenmemiştir, yani bu tam bir
görsel-ataletsel odometri değil, yönelimi dışarıdan alan bir görsel
odometridir.

## H4: Kalibrasyon

![H4](hipotez_h4.png)

| Yöntem | α = 0,05 | α = 0,10 | α = 0,20 |
|---|---|---|---|
| Kalibrasyonsuz (güven > 0,25) | **0,304** | **0,304** | **0,304** |
| Sabit 0,5 | **0,064** | 0,064 | 0,064 |
| Doğrulama kümesinde ayarlı | **0,083** | **0,139** | **0,250** |
| Konformal | 0,025 | 0,073 | 0,182 |

Kalın = hedef aşıldı. Üç hedefi de tutan tek yöntem konformaldir. **Bedeli çekinmedir:** α = 0,10'da
tespitlerin %38'i reddedilir. Sabit 0,5 eşiği α = 0,10'da hedefi tutar ve benzer oranda (%40) çekinir;
farkı, hedef değişince uyum sağlamaması ve bunu önceden söyleyememesidir. Ayrıntı:
[ablasyon_guvenilirlik.md](ablasyon_guvenilirlik.md) (AB-12).

## Sınırlar

- Risk yalnızca **yanlış tespiti** sayar, kaçırılan nesneyi saymaz. Kaçırma mAP'te görünür.
- Konformal garanti bozulmuş görüntüde geçerli değildir. Tek eşiğin riski 4. ve 5. seviye hareket
  bulanıklığında 0,149 ve 0,173'e çıkarak hedefi aştı; diğer 28 bozuk koşulda aşmadı.
- Bozulmalar yapaydır ve teker teker uygulanmıştır.
- mAP değerleri tek koşudandır, güven aralığı hesaplanmadı. Test görüntülerinin yarısı tek dizidendir.
- Temiz mAP50 burada 0,616, `docs/model_olcum_v3.json`'da 0,618'dir; iki ölçüm aracı farklıdır.

## Yeniden üretim

Ayar, tohum (42), model ve kod kimliği: `runs/experiments/h1_h2_h4/kimlik.json`. Aynı komut 12 görüntüyle
iki kez koşuldu ve çıktı birebir aynıydı; tam koşu (99 dakika) yinelenmedi.

```powershell
.venv\Scripts\python scripts/run_experiment.py --config config/experiments/h1_h2_h4.yaml --device 0
py scripts/experiment_h3.py --config config/experiments/h3_kitti.yaml --out runs/experiments/h3_kitti/sonuc.json --plot docs/hipotez_h3.png
py scripts/plot_hypotheses.py --results runs/experiments/h1_h2_h4/sonuc.jsonl --out-dir docs
```
