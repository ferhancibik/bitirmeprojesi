# Kanıt vektörü (Y1)

Kod: `src/uav_perception/reliability/evidence.py`. Kayıt: `kanit_vektoru` tablosu.

Her kare için 13 gösterge ölçülür. Her gösterge 0 (kötü) ile 1 (iyi) arasında puana çevrilir.
Grup puanı gruptaki en kötü puandır, karenin notu da üç grubun en kötüsüdür:
en az 2/3 ise İYİ, en az 1/3 ise ORTA, altı ZAYIF.

| Grup | Gösterge | Kaynak | Puan 0 | Puan 1 |
|---|---|---|---|---|
| Görüntü | `netlik` | Laplacian varyansı | 0 | 0,01 |
| Görüntü | `isik_kontrast_sapmasi` | ortalama parlaklık ve standart sapma | 1,0 | 0,3 |
| Görüntü | `tespit_guveni` | karedeki ortalama güven | 0,25 | 0,6 |
| Geometri | `eslesme_sayisi` | ORB eşleşmesi | 15 | 100 |
| Geometri | `eslesme_orani` | RANSAC iç nokta oranı | 0,2 | 0,6 |
| Geometri | `izdusum_hatasi_px` | homografi izdüşüm hatası | 3 | 1 |
| Geometri | `hizalama_hatasi` | taşınan önceki kare ile parlaklık farkı | 0,2 | 0,05 |
| Geometri | `nokta_dagilimi` | iç noktaların kapladığı 4×4 hücre oranı | 0,1 | 0,6 |
| Geometri | `hedef_destegi` | bulunan referansların en düşük destek oranı | 0,1 | 0,5 |
| Takip | `iz_yasi` | medyan iz yaşı (kare) | 0 | 10 |
| Takip | `kimlik_degisimi_orani` | aynı yerde kimlik değiştiren iz oranı | 0,5 | 0 |
| Takip | `odometri_sagligi` | Essential Matrix iç nokta oranı | 0,2 | 0,7 |
| Takip | `olcek_kaymasi` | son 10 sağlıklı karede ölçek değişimi | 0,3 | 0,05 |

## Eksik değerler

- **Uygulanamaz** (taşıt yok, referans yok, ilk kare): `eksik_json` içinde yazılır, nota girmez.
- **Başarısız** (ölçüm denendi, sonuç çıkmadı): en kötü değer yazılır, notu düşürür.
- Ölçülebilir göstergesi kalmayan grup ORTA sayılır.

## Bilinen sınırlar

1. **Eşikler başlangıç değeridir.** Gerçek veriyle ayarlanmadı. Demo oturumundaki 30 karenin
   30'u da ZAYIF çıkıyor, çünkü sentetik kareler çok düz ve netlikleri 0,002. Eşikler
   train/val verisinde ayarlanmalı ve konformal kalibrasyondan önce sabitlenmelidir.
2. **Gürültü ve JPEG bozulması görülmüyor.** `scripts/degradation_grid.py` çıktısında bu iki
   türün görüntü puanı en ağır seviyede bile 1,00 kalıyor. Gürültü, Laplacian varyansını
   artırdığı için kare "net" görünüyor. Bir gürültü göstergesi eklemek ekip kararıdır, çünkü
   sunumdaki 13 gösterge listesini değiştirir.
3. **Kimlik değişimi vekil ölçüdür.** Etiket olmadan gerçek kimlik değişimi bilinemez.
4. VisDrone-DET tek tek fotoğraflardan oluşur. Geometri ve takip göstergeleri için video gerekir.
