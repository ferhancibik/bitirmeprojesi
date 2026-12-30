# İnsan tespitini iyileştirme (A3)

Hedef: İnsan mAP50 ≥ 0,55. Ayar **doğrulama kümesinde** seçildi, test yalnızca sonunda ölçüldü.
Ölçüm aracı `scripts/evaluate_inference.py`, ham sayılar `docs/insan_deneyleri.json`.

## Denemeler (doğrulama, 548 görüntü, mAP50)

| # | Model | Çıkarım | Kutu sınırı | Taşıt | İnsan |
|---|---|---|---|---|---|
| 0 | v2 (640 eğitim) | 640 | 300 | 0,682 | 0,392 |
| 1 | v2 | 960 | 300 | 0,758 | 0,507 |
| 2 | v2 | 1280 | 300 | 0,782 | 0,547 |
| 3 | v2 | 1600 | 300 | 0,778 | 0,549 |
| 4 | v2 | 1920 | 300 | 0,759 | 0,531 |
| 5 | v2 | 640, 2×2 parça | 300 | 0,777 | 0,546 |
| 6 | v2 | 640, 3×2 parça | 300 | 0,788 | 0,563 |
| 7 | v2 | 960, 2×2 parça | 300 | 0,799 | 0,574 |
| 8 | v2 | 1280 | 1000 | 0,792 | 0,562 |
| 9 | v2 | 1600 | 1000 | 0,788 | 0,564 |
| 10 | v2 | 640, 3×2 parça | 1000 | 0,796 | 0,576 |
| 11 | v2 | 960, 2×2 parça | 1000 | 0,806 | 0,588 |
| 12 | 960 eğitim | 640 | 1000 | 0,675 | 0,393 |
| 13 | 960 eğitim | 960 | 1000 | 0,768 | 0,528 |
| 14 | 960 eğitim | 1280 | 1000 | 0,802 | 0,589 |
| 15 | 960 eğitim | 1600 | 1000 | 0,809 | 0,612 |
| 16 | 960 eğitim | 1920 | 1000 | 0,806 | 0,602 |
| 17 | 960 eğitim | 960, 2×2 parça | 1000 | 0,823 | 0,625 |
| 18 | v3 (960 + sentetik v3) | 960 | 1000 | 0,774 | 0,535 |
| 19 | v3 | 1280 | 1000 | 0,809 | 0,602 |
| **20** | **v3** | **1600** | **1000** | **0,821** | **0,629** |

"960 eğitim": v2'den başlayıp 960 pikselde 32 tur (erken durdu). "v3": onun üstüne, gerçekçi sentetik
UAP/UAİ ile 20 tur daha.

- **Kazancın çoğu çıkarım çözünürlüğünden gelir**; yeniden eğitim 1600'de buna yaklaşık 0,05 ekler (9 → 15).
- 18–20 ile 13–15 arasındaki fark yalnız sentetik veriden değildir: v3 aynı gerçek veriyi 20 tur daha gördü.
- Parçalı çıkarım biraz daha iyidir, ama GPU'da birkaç kat yavaştır. Hatta hazırdır (`tile_inference`), kapalıdır.
- 1920 işe yaramadı.

## Test sonucu (1.037 görüntü, `scripts/measure_model.py`, `docs/model_olcum_v3.json`)

| mAP50 | v2, 640 | v3, 1600 |
|---|---|---|
| Taşıt | 0,722 | **0,838** |
| İnsan | 0,214 | **0,398** |
| İnsan, `9999938` dizisi | 0,074 | 0,231 |
| İnsan, kalan 30 dizi | 0,381 | **0,601** |
| Ortalama mAP50-95 | 0,257 | 0,346 |

**Hedef test kümesinin bütününde tutmadı (0,398 < 0,55).** Neden: test görüntülerinin yarısı olan
`9999938` dizisinde yayaların ortanca boyutu 640 ölçeğinde 3,5 piksel; 1600 pikselde de yaklaşık 9
pikseldir, modelin en ince ızgarası 8 pikseldir. Kalan 30 dizide 0,601 ile hedef aşılır. Bu ayrım ilk
test ölçümünden beri raporlanıyor, sonuca göre seçilmedi. Rapora iki sayı birlikte yazılmalıdır.

## Bedel

Kare süresi bu bilgisayarda işlemciyle 640'ta 41 ms, 1600'de 182 ms (yalnız çıkarım, 12 görüntü);
RTX 3050'de 1600'de 24 ms. Gerçek zamanlı kullanım GPU ister.

## Denenmeyenler

HERIDAL indirilip hazırlandı ama eğitimde henüz kullanılmadı ([AB-5](ablasyon_veri_model.md)). TinyPerson ve
SeaDronesSee indirilmedi (lisansları önce incelenmeli). P2 başlığı ve
copy-paste artırma denenmedi. En küçük yayalar için sıradaki en mantıklı adım P2 başlığıdır.
