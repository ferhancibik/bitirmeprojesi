# Odometri v2: bilinen yükseklikten ölçek (B6, AB-16)

**KITTI örneğinde GPS kesintisindeki ortalama hata 15,14 m'den 1,70 m'ye indi.** Tek, kısa bir araç
dizisidir (151 kare).

**Sonradan not (31 Aralık 2026):** "İHA uçuşunda ölçülmedi" ifadesi artık
eksiktir. Odometri, 12 bağımsız Gazebo uçuşunda nadir kamerayla ölçüldü
(H3, [simulasyon_karari.md](simulasyon_karari.md)). Hâlâ ölçülmemiş olan
şey **gerçek** bir İHA uçuşudur; benzetimde uçuş dinamiği yok, yerçekimi
kapalı ve zemin tam düzlem.

## KITTI sonucu

İlk 90 karede GPS var, son 61 karede yok. Kamera yüksekliği 1,65 m (KITTI'nin sabit montajı).

| Yöntem | GPS varken | Kesintide ortalama | Kesintide RMSE |
|---|---|---|---|
| Aralık 15 raporu (eski kod) | 0,70 m | 16,66 m | 18,06 m |
| Taban (poz düzeltmesinden sonra) | 0,63 m | **15,14 m** | 16,25 m |
| Yükseklikten ölçek | 0,33 m | **1,70 m** | 2,01 m |

![Ölçekli yörünge](vo_kitti_sample_trajectory_olcekli.png)

Araç kesintide dönerken yavaşlar; taban sürüm her adımı eşit saydığı için burada kayar.

**Zemin noktaları ayrı aranmalıdır.** İlk denemede hata 9,96 m çıktı, ama 150 adımın 143'ünde zemin
bulunamamıştı; bu sayı geçersizdir. Güçlü köşeler bina ve araçlardaydı (269 noktanın yaklaşık 2'si
zeminde). Görüntünün alt orta bölgesinde (`ground_roi`) ayrı takip eklenince başarısız adım 2'ye indi.
Bu düzeltme yalnızca GPS'li ilk 90 kareye bakılarak seçildi, sonra kesinti ölçüldü.

Sonuç görüldükten sonra yapılan sağlamlık kontrolü (ayar seçmek için kullanılmadı):

| Kesinti başlangıcı | Taban | Yükseklikten ölçek |
|---|---|---|
| 60. kare | 12,12 m | 3,14 m |
| 75. kare | 13,86 m | 1,69 m |
| 105. kare | 14,35 m | 2,04 m |
| 120. kare | 12,34 m | 2,14 m |

Üç farklı zemin bölgesinde 90. kare sonucu 1,20–1,66 m arasında kaldı.

## Sorun ve yöntem

Tek kamera adımın yönünü verir, uzunluğunu vermez. Taban sürüm her adımı eşit sayar; GPS varken
hizalama bunu gizler, kesintide araç hızlanırsa konum kayar. `odometry/ground_scale.py` eşleşen
noktaları üçgenler, zemin düzlemini RANSAC ile bulur ve adım = bilinen yükseklik / düzlem uzaklığı der.
Düzlem bulunamazsa son adım uzunluğu kullanılır ve `ground_scale_failures` artar.

Varsayılan **kapalıdır** (`VisualOdometryConfig.camera_height_m = None`): veri şemasında yükseklik alanı
yoktur. Uçuşta yükseklik değişiyorsa `camera_height_m` her kareden önce güncellenmelidir.

## Sentetik sonuç

Aşağı bakan kamera, 40 m yükseklik, 100 kare; ilk 60 karede GPS var (adım yaklaşık 2 m), son 40 karede
yok ve araç 5 m adıma hızlanıyor. Kesintideki ortalama hata, 3 tohum:

| Koşul | Taban | Yükseklikten ölçek |
|---|---|---|
| Gürültü 0,1 piksel | 53,2 m | **2,1 m** |
| Gürültü 0,5 piksel | 52,6 m | **9,4 m** |
| Gürültü 1,0 piksel | 52,8 m | **5,0 m** |
| Noktaların yarısı bina | 53,2 m | **2,1 m** |
| Kesintide yükseklik %10 yanlış | 53,2 m | **9,9 m** |

- Senaryo tabanın zayıf noktasını **bilerek** zorlar. Hız sabit kalsaydı fark çok daha küçük olurdu.
- Nokta takibi hatasızdır; gerçek görüntüde sonuç daha kötü olacaktır.
- 0,5 pikselin 1,0'dan kötü çıkması beklenmez; 3 tohumla dağılım geniştir, gürültü sırası okunmamalıdır.
- Yükseklik hatası doğrudan ölçeğe geçer: %10 hata, kesintide yol uzunluğunda yaklaşık %10 hata demektir.

## Eksikler

- Araçta yükseklik sabittir. İHA'da her karede ölçülmesi gerekir ve zemin düz olmayabilir.
- Tek dizi olduğu için güven aralığı verilmedi.
- **Mid-Air** indirilemedi. Yerine **EuRoC V1_01_easy** kullanıldı ve VO ilk kez
  gerçek İHA uçuşunda sınandı ve ÇALIŞMADIĞI ölçüldü: adım yönü hatası 91,8°,
  yani kestirim rastgele. Eksik olan ölçek değil yönelim.
  Ayrıntı ve şekil: [hipotez_sonuclari.md](hipotez_sonuclari.md). Açık kalan:
  AB-16'nın IMU kolu (EuRoC'ta IMU var, henüz kullanılmadı) ve H3'ün süre
  taramasının İHA verisinde tekrarı.
- ORB-SLAM3 WSL2'de denenmedi.

## Yeniden üretim

KITTI örneği: github.com/Transportation-Inspection/visual_odometry, commit `a27d0b43`, `src/KITTI_sample`
(`data/raw/kitti_vo_sample`, git'te yok; KITTI lisansı CC BY-NC-SA 3.0).

```powershell
py scripts/eval_vo_kitti_sample.py
py scripts/eval_vo_kitti_sample.py --camera-height 1.65
py scripts/ablation_scale.py --out runs/ablation/ab16_olcek/sonuc.json
```
