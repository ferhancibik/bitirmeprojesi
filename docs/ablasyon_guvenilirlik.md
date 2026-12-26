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
