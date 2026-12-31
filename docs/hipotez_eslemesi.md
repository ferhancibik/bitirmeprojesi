# Hangi "H1–H4"? — iki ayrı takım var, karıştırılmamalı

Bu belgenin tek işi bir karışıklığı bitirmek. Projede **H1–H4 etiketi iki farklı
anlamda** kullanılmış durumda ve ikisi aynı şeyler değil. Savunmada jüri iki
belgeyi yan yana koyarsa, bu sayfa olmadan hangi H3'ten söz edildiği
anlaşılmaz.

## İki takım

| | Nerede tanımlı | Ne hakkında |
|---|---|---|
| **Rapor hipotezleri (H1–H4)** | Bitirme **vize raporu** (FC-VZ-01) | Sistemin dört iddiası |
| **Güvenilirlik deneyleri (D1–D4)** | `docs/hipotez_sonuclari.md` (B5) | Bozulmaya karşı davranış |

Bundan sonra yazılan her şeyde: **H** = raporun hipotezi, **D** = güvenilirlik
deneyi. Bu ayrım bu belgeyle başlar.

## Rapor hipotezleri — ölçütü raporun kendisi söylüyor

| # | Konu | Ana ölçüt | Karşılaştırma tabanı | Durum |
|---|---|---|---|---|
| **H1** | Taşıt hareketi, kamera telafisi | Makro F1 + karışıklık matrisi | Aynı izler, telafi **kapalı** | **ölçüldü** ([h1](h1_hareket_telafisi.md)) |
| **H2** | İniş uygunluğu | Yanlış uygun oranı + alanı bulma oranı | **Yalnız** insan/taşıt tespiti | **ölçüldü** ([h2](h2_inis_uygunlugu.md)) |
| **H3** | Konum kesintisi | Kesintide Öklid hatası **+ RMSE** | Aynı odometri, ilk hizalama | **ölçüldü** ([benzetim](simulasyon_karari.md)) |
| **H4** | Referans eşleştirme | Yanlış kabul + IoU 0,25 **ve** 0,50 | Geometrik doğrulama **kapalı** | **ölçüldü** ([h4](h4_referans_esleme.md)) |

### Dördünün sonucu

| # | Taban | Tam sistem | Karar sayısı |
|---|---|---|---|
| **H1** | makro F1 **0,160** (telafi kapalı) | **1,000** | 6.366 |
| **H2** | yanlış uygun **0,749** / alanı bulma 1,000 | **0,314** / 0,448 | 12.373 |
| **H4** | hedef yokken kabul **0,0272** | **0,0039** | 1.842 |

H1 ve H4 bedelsiz kazanç. **H2 değil:** yanlış uygun oranı yarıdan aşağı
inerken alanı bulma oranı 1,000'den 0,448'e düşüyor. Yani sistem daha az
hata yapıyor ama daha çok alanı da kaçırıyor. Bu bir ayar tercihidir ve
savunmada böyle sunulmalıdır — "H2 doğrulandı" demek eksik olur.

H3'ün sayıları [simulasyon_karari.md](simulasyon_karari.md) ve
`runs/experiments/h3_sim/sonuc.json` içinde (12 bağımsız uçuş, eşli
bootstrap, %98,75 güven).

## Güvenilirlik deneyleri — eski adıyla H1–H4

`docs/hipotez_sonuclari.md` ve `docs/hipotez_kararlari.json` bunları hâlâ
H1–H4 diye adlandırıyor. **O dosyalar değiştirilmedi**, çünkü teslim edilmiş
PDF raporlar onlara o adla atıf yapıyor ve o PDF'ler değiştirilemiyor. Adı
değiştirmek, düzeltilemeyen bir belgeyle uyumsuzluk yaratırdı.

| Yeni ad | Dosyada geçen ad | Konu | Karar |
|---|---|---|---|
| **D1** | H1 | Bozulma **seviyesi** arttıkça çekinme artar | kısmen (6 türün 4'ü) |
| **D2** | H2 | Bozulma **türü** çekinmeyi değiştirir | doğrulandı (oran 5,09) |
| **D3** | H3 | GPS kesintisi uzadıkça konum hatası artar | doğrulandı (KITTI) |
| **D4** | H4 | Kalibrasyon riski düşürür | doğrulandı (0,304 → 0,073) |

## Tek çakışma: H3 ile D3

İkisi de "kesinti uzadıkça hata artar" diyor. Aynı şey değiller:

| | D3 (eski H3) | **H3 (raporun hipotezi)** |
|---|---|---|
| Veri | KITTI, **tek araç dizisi** | **12 bağımsız İHA uçuşu** (K4) |
| Parçalar | birbiriyle örtüşüyor | ortalama ikili örtüşme **%0,3** |
| Kamera | ileri bakan | **aşağı bakan (nadir)** |
| Ölçüt | Öklid hatası | Öklid hatası **+ RMSE** |
| İstatistik | betimsel | **eşli bootstrap, %98,75 GA** |
| Betik | `scripts/experiment_h3.py` | `scripts/experiment_h3_sim.py` |

D3'ün kendi betiği başlığında şunu yazıyor: *"Tek araç dizisidir ve parçalar
örtüşür; İHA uçuşu yerine geçmez."* Yani D3 raporun H3'ünü karşılamıyor, hiçbir
zaman da karşıladığı iddia edilmedi. H3'ü karşılayan K4 uçuşlarıdır.

## Savunmada soru gelirse

> **"H3'ü KITTI'de mi ölçtünüz?"**
> Hayır. KITTI koşusu (D3) bir ön çalışmaydı ve sınırını kendi betiğinde
> yazıyor. Raporun H3'ü 12 bağımsız İHA uçuşuyla ölçüldü; uçuşların ayrı
> koridorlarda olduğu ayak izi örtüşmesi hesaplanarak gösterildi (%0,3).

> **"Neden iki ayrı H1 var?"**
> Yok. Raporun H1'i kamera telafisiyle ilgili. `hipotez_sonuclari.md`'deki
> H1 güvenilirlik deneyidir, bu belgede D1 olarak adlandırıldı; adı dosyada
> değişmedi çünkü teslim edilmiş rapor ona o adla atıf yapıyor.
