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

**Tahminimiz yanlış çıktı.** Quadrotorun altı serbestlik dereceli, hızlı dönüşlü
hareketinin otomobilin düzlemsel hareketinden *daha zor* olmasını bekliyorduk;
tersi oldu. En olası açıklama, otomobilin ileri hareketinin monoküler esas
matris için **dejenere yakını** bir durum olmasıdır: kaçış noktasına yakın
noktalar az paralaks üretir. Quadrotor ise bol dönüş ve yanal hareketle iyi
paralaks veriyor, üstelik iç mekânda dokulu yüzeyler yakında.

**Ne kapandı, ne kapanmadı.** VO artık kendi görev profilinde — gerçek İHA
uçuşunda — sınanmıştır; bu açık konu kapandı. Ama **H3'ün kendisi EuRoC'ta
süpürülmedi**: burada tek bir kesinti noktası ölçüldü, KITTI'deki gibi 1-6
saniyelik süre taraması yapılmadı. H3'ün "hata süreyle tekdüze artar" iddiası
hâlâ yalnız araç verisinde sınanmıştır.

**Ve %19,9 iyi bir sayı değildir.** 27 metre yol sonunda 5,4 metre hata,
seyrüsefer için kullanılamaz. Bulgu şudur: baseline VO, GPS kesintisinde
konumu *kabaca* tutar, ama tek başına yeterli değildir.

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
