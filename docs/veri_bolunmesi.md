# Veri bölünmesi

Kod: `src/uav_perception/data_splits.py`, komut: `scripts/make_splits.py`.

| Küme | Kaynak | Ne için |
|---|---|---|
| train | resmî train | model eğitimi |
| val | resmî val | model seçimi, eşik ve kanıt sınırı ayarı |
| calib | test-dev dizilerinin yarısı | yalnızca konformal eşik |
| test | test-dev dizilerinin diğer yarısı | yalnızca son ölçüm |

Kurallar:

- Bölme birimi görüntü değil çekim dizisidir. Dizi kimliği dosya adının ilk alanından çıkarılır.
  Bu, dosya adına dayalı bir çıkarımdır.
- Train ya da val'de geçen bir dizi veya birebir aynı görüntü (SHA-256) calib/test'e giremez.
- Diziler calib ve test'e rastgele atanır (tohum 42). Sonuç, her dosyanın özetiyle JSON'a yazılır.
- Resmî train ve val değiştirilmez. Ortak dizi varsa komut uyarır.
- Test kümesine bakılarak hiçbir ayar yapılmaz.

## Gerçek bölme (2026-12-26, `data/splits/visdrone.json`)

| Küme | Görüntü | Dizi | En büyük dizinin payı |
|---|---|---|---|
| train | 6.471 | 208 | %6,7 |
| val | 548 | 76 | %6,4 |
| calib | 573 | 30 | %60,2 (`9999952`) |
| test | 1.037 | 31 | %49,8 (`9999938`) |

- Calib ve test, birbirleriyle ya da train/val ile hiçbir dizi veya birebir aynı görüntü paylaşmıyor.
- **Resmî train ve val 24 dizi paylaşıyor.** Val sonucu iyimser olabilir; rapora test sonucu yazılmalıdır.
- **Calib ve test dengesiz.** Örnek karelerine bakıldığında `9999952` aynı bölgenin gece, `9999938`
  çoğunlukla gündüz çekimidir. Bunlar gerçekten tek çekim grubudur, parçalanmamalıdır. Bu yüzden
  konformal eşik dizi düzeyinde hesaplanmalı (`units=dizi`) ve sonuç hem görüntü hem dizi
  ortalamasıyla verilmelidir.
- Calib'de 30 dizi var. α = 0,10 için gruba en az 9 dizi gerekir; İYİ/ORTA/ZAYIF gruplarının
  her birine yetip yetmediği ancak model çalışınca görülür.
- Tohum, sonuca bakılarak değiştirilmedi ve değiştirilmemelidir.
