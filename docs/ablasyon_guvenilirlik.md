# Güvenilirlik ablasyonları (B7)

Tohum 42, ölçüm test kümesinde, her deneyde tek değişken.

## AB-14: Neden Laplacian varyansı?

Değişken yalnızca bulanıklık ölçütüdür. 31 test dizisinden en çok 10'ar görüntü alındı (194 görüntü).
AUC 0,5 yazı tura, 1,0 kusursuz ayrım demektir. Komut: `scripts/ablation_blur_metric.py`,
ham sonuç ve %95 aralıklar: `runs/ablation/ab14_bulaniklik/sonuc.json`.

| Durum | Laplacian | Tenengrad | Brenner | FFT |
|---|---|---|---|---|
| Hafif odak (1) | **0,957** | 0,797 | 0,820 | 0,829 |
| Odak (2) | **1,000** | 0,943 | 0,943 | 0,979 |
| Odak (3) | **1,000** | 0,989 | 0,986 | 0,997 |
| Hafif hareket (1) | **0,947** | 0,837 | 0,852 | 0,868 |
| Hareket (2) | **0,983** | 0,925 | 0,923 | 0,940 |
| Hareket (3) | **0,995** | 0,966 | 0,963 | 0,966 |
| Odak (2) + hafif gürültü | 0,854 | 0,932 | 0,915 | **0,944** |

- **Laplacian seçimi gürültüsüz görüntüde doğrulandı.** Fark en çok hafif bulanıklıkta.
- **Gürültü varsa Laplacian en kötüsüdür.** Gürültüyü keskinlik sanar. Kanıt vektöründeki
  `effective_sharpness` düzeltmesi bu zayıflık içindir; kalite ön denetimi (`is_blurry`) ise ham
  Laplacian kullanır ve bu zayıflığı taşır. Aralıklar geniştir ve örtüşür, sıralama kesin değildir.
- **"Üstelik en ucuz" iddiası doğrulanmadı.** Brenner daha hızlı ölçüldü (11 ms'ye karşı 26 ms). Süreler
  eğitim sürerken alındı, yalnızca kaba sıralama olarak okunmalıdır.
- Bulanıklık yapaydır; gerçek kamera bulanıklığında ölçülmedi.

## AB-12: Neden konformal?

Değişken yalnızca eşiğin nasıl seçildiğidir; model (v3), tespitler ve test aynıdır. Komut:
`scripts/ablation_conformal.py`, ham sonuç: `runs/ablation/ab12_konformal/sonuc.json`.

| α = 0,10 hedefi | Eşik | Test riski | Çekinme | 200 bölmede ortalama risk | Hedefi aşan bölme |
|---|---|---|---|---|---|
| Sabit 0,5 | 0,500 | 0,064 | %40 | 0,063 | %0 |
| Val'de ayarlı | 0,372 | **0,139** | %24 | ölçülmedi | ölçülmedi |
| Calib'de ayarlı, düzeltmesiz | 0,426 | **0,103** | %31 | 0,101 | **%52** |
| **Konformal** | 0,480 | 0,073 | %38 | 0,072 | %2,5 |

- **Hedef %10 istendiğinde val'de ayarlı eşik %13,9 verdi, konformal %7,3.** Bu farkın bir kısmı val
  kümesinin test'ten farklı olmasındandır. Aynı calib verisiyle düzeltmesiz ayar, konformal düzeltmenin
  kendi etkisini gösterir: düzeltme olmadan bölmelerin yarısında hedef aşılır.
- **"Sabit 0,5 hedefi tutturamaz" beklentisi α = 0,10'da doğrulanmadı.** Sabit eşik burada şans eseri
  uygun yerdedir; α = 0,05'te bütün bölmelerde hedefi aşar (0,064), α = 0,20'de gereksiz çekinir.
- **MC-dropout kolu koşulmadı.** YOLO11 algılama ağında dropout katmanı yoktur; eklemek modeli yeniden
  eğitmeyi gerektirir ve karşılaştırmayı tek değişkenli olmaktan çıkarır.
- Düzeltmesiz calib kolu ve yeniden bölme, ana sonuçlar görüldükten sonra eklendi. "3 tekrar" yerine
  yeniden bölme kullanıldı, çünkü eşik seçimi rastgelelik içermez ve tekrar aynı sayıyı verir.

## AB-13: Mondrian gruplama gerekli mi?

**Gerçek veride kanıtlanamadı.** Beklenti, tek eşiğin ZAYIF görüntüde hedefi aşmasıydı; ölçülen risk
0,093 ile hedefin (0,10) hemen altında kaldı (9 dizi). Mondrian ise ORTA ve ZAYIF'ta calib verisi
yetmediği için hiç karar vermedi, yani çekinmeyi %38'den %45'e çıkardı ve ölçülebilir bir kazanç
göstermedi. Gruplamanın yararı şimdilik yalnızca sentetik deneyde gösterildi
(`docs/konformal_dogrulama.md`). Sınamak için calib'de grup başına en az 9 dizi gerekir. Sayılar:
[konformal_gercek.md](konformal_gercek.md).

## AB-16: Ölçek kurtarma ne kadar işe yarıyor?

| Kol | KITTI örneğinde kesinti hatası |
|---|---|
| A: taban, ölçek yok | 15,14 m |
| B: bilinen yükseklikten ölçek | **1,70 m** |
| C: IMU tümleştirme | koşulmadı, IMU verisi yok |

Tek araç dizisi, 151 kare; ayrıntı ve sağlamlık kontrolü: [odometri_v2.md](odometri_v2.md).

## AB-15: Kanıt vektörü bilgi taşıyor mu? (kısmi)

**Bu veride ek bilgi gösterilemedi.** Tek tek fotoğrafta 13 göstergeden yalnızca üçü ölçülebilir: netlik,
ışık/kontrast ve ortalama tespit güveni. Geometri ve takip göstergelerinin (10 adet) sınanması için
etiketli video gerekir; onlar hakkında bu deney **hiçbir şey söylemez**.

Her görüntüye tohumla bir koşul atandı (temiz ya da 6 bozulmadan biri, seviye 1–3). Aynı lojistik
regresyon calib'de eğitildi, test'te (31 dizi) ölçüldü. Ölçüt koşudan önce
`scripts/ablation_evidence.py` içine yazıldı: B − A farkının %95 aralığı sıfırın üstünde olmalı.

| Girdi | Tespit yanlış mı? AUC | A'dan fark (%95) | Kare kötü mü? AUC | A'dan fark (%95) |
|---|---|---|---|---|
| A: yalnız model güveni | **0,865** | | **0,796** | |
| B: güven + görüntü göstergeleri | 0,853 | −0,012 (−0,023; −0,008) | 0,767 | −0,030 (−0,059; 0,010) |
| C: güven + tek görüntü puanı | 0,863 | −0,002 (−0,003; −0,001) | 0,756 | −0,040 (−0,079; 0,043) |

"Kare kötü" = karenin F1'i calib medyanının altında. B'de netlik, gürültü ve blok izi ayrı ayrı verildi.

- Tespit düzeyinde göstergeler sonucu az da olsa **kötüleştirdi**. Kare düzeyinde fark belirsizdir.
- Olası açıklama: model bozuk görüntüde zaten daha düşük güven veriyor; 30 dizilik calib'den öğrenilen
  ek ilişkiler de yeni dizilere taşınmıyor. Bu açıklama ayrıca sınanmadı.
- Sonuç bu sınıflandırıcı, bu model ve seviye 1–3 yapay bozulma içindir. Göstergelerin hiçbir koşulda
  işe yaramadığını kanıtlamaz, ama raporda "kanıt vektörü hatayı daha iyi kestirir" **denemez**.
- AB-13 ile aynı yöne işaret eder: görüntü notuna göre gruplamanın gerçek veride yararı gösterilemedi.
