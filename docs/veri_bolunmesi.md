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

**Durum:** kod küçük yapay klasörlerle test edildi. VisDrone bu makinede olmadığı için gerçek
bölme henüz üretilmedi.
