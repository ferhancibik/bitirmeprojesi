# Odometri v2: bilinen yükseklikten ölçek (B6, AB-16)

**Durum: yöntem yazıldı, yalnızca sentetik uçuşta ölçüldü.** Gerçek veriyle sonuç yoktur; KITTI'deki
16,66 m değerinin düştüğü **söylenemez**.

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

- **KITTI örneği** bu makinede yok (152 görüntü, 40 MB). Taban, 2026-12-26'daki poz düzeltmesinden sonra
  hiç ölçülmedi; tabanla yeni yöntem aynı komutla karşılaştırılmalı: `scripts/eval_vo_kitti_sample.py`
  ve `--camera-height 1.65`.
- **Mid-Air** (İHA uçuşu, IMU) indirilmedi; AB-16'nın IMU kolu ve H3 buna bağlıdır.
- ORB-SLAM3 WSL2'de denenmedi.

## Yeniden üretim

```powershell
py scripts/ablation_scale.py --out runs/ablation/ab16_olcek/sonuc.json
```
