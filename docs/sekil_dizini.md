# Şekil dizini — hangi şekil hangi iddiayı taşıyor

Üretim: `py scripts/rapor_sekilleri.py`. Çıktı: `docs/sekiller/`.
Açıklamalar şekillerin kendi üretici belgelerinden alındı.

| # | dosya | taşıdığı iddia | ayrıntı |
|---|---|---|---|
| 1 | `sekil1_cozunurluk_kapasite.png` | Hesabı kapasiteye mi çözünürlüğe mi harcamalı? Tek bakışta cevap | `model_matrisi.md` |
| 2 | `sekil2_en_zor_dizi_insan.png` | En zor dizide (yayalar ~3,5 piksel) İnsan başarımı | `insan_tespiti_deneyleri.md` |
| 3 | `sekil3_ab7_genelleme.png` | AB-7: çeşitlilik tepe skoru değil **genelleme** satın alıyor | `ablasyon_veri_model.md` |
| 4 | `sekil4_model_boyutu_azalan_getiri.png` | Model büyütmenin azalan getirisi | `model_matrisi.md` |
| 5 | `sekil5_boyut_kirilimi.png` | **Asıl sorun "insan" değil, KÜÇÜK insan.** Üretici kod bunu *"raporun en önemli şekli"* diye işaretliyor | `insan_tespiti_deneyleri.md` |
| 6 | `sekil6_guven_esigi.png` | Güven eşiği seçimi: precision ile recall arasındaki takas | `insan_tespiti_deneyleri.md` |
| 7 | `sekil7_dilimleme_takasi.png` | Dilimleme işe yarıyor; çözünürlüğü büyütmek yaramıyor (taban, SAHI'nin iki ayarı, kendi kodumuz) | `insan_tespiti_deneyleri.md` |
| 8 | `sekil8_vo_kesinti.png` | Taban VO quadrotorda **çalışmıyor**: adım yönü rastgele | `hipotez_sonuclari.md` |
| 9 | `sekil9_imu_destekli_vo.png` | AB-17: jiroskop yönelimi + bilinen-dönüş çözücüsüyle VO artık çalışıyor (4,7 kat) | `hipotez_sonuclari.md` |
| 10 | `sekil10_atayici_mekanizmasi.png` | Küçük nesne neden öğrenilemiyor: atayıcı ölçütünün **IoU⁶ çöküşü**. AB-18'in gerekçesi | `literatur_kucuk_nesne.md` Tarama 3 |
| 11 | `sekil11_gurultu_tabani.png` | Hangi fark gerçek, hangisi koşu gürültüsü. **2σ = 0,0111** | `ablasyon_veri_model.md` |
| 12 | `sekil12_baglam_elendi.png` | Denenip **elenen** yöntem: bağlam duyarlı kopyala-yapıştır | `elenenler_defteri.md` A1 |
| 13 | `sekil13_esik_takasi.png` | UAP/UAİ eşik takası: recall'den ne verip yanlış pozitiften ne alıyoruz | `sinif_basina_esik.md` |
| 14 | `sekil14_es_gecikme.png` | Doğru soru "hangi model" değil, **"bütçede hangi çift"** | `es_gecikme.md` |
| 15 | `sekil15_gece_ablasyonlari.png` | Dört müdahale denendi; **tek ölçülebilir fark bir kayıp** | `ablasyon_veri_model.md` |
| 16 | `sekil16_ab5_metrik_secimi.png` | Aynı kol, iki test kümesi: **metriği yanlış seçmek kolu gömüyordu** | `ablasyon_veri_model.md`, AB-5 |
| 17 | `sekil17_iki_butce.png` | Ayni 16 kol, iki gecikme butcesi: 33 ms'de yolo11n@1600, 1000 ms'de yolo11m@1600 kazaniyor | es_gecikme.md, teknofest_sartname_ozeti.md |

## Anlatı sırası önerisi

Şekiller rapora bu sırayla girerse bir **argüman** kurarlar, galeri değil:

1. **Sorun nerede** → 5 (küçük insan), 2 (en zor dizi)
2. **Kolay çareler neden yetmiyor** → 1 ve 4 (kapasite), 14 (bütçe duvarı)
3. **Ne işe yaradı** → 7 (dilimleme), 3 (çeşitlilik), 9 (jiroskop)
4. **Neden işe yaradığını biliyoruz** → 10 (atayıcı mekanizması), 11 (gürültü tabanı)
5. **Neyi eledik** → 12 (bağlam), 6 ve 13 (eşikler), **15** (gece ablasyonları)
6. **Neyi yanlış yaptık ve nasıl yakaladık** → **16** (metrik seçimi)

Sıranın mantığı: jüri "sorunu anladınız mı" → "kolay yolu denediniz mi" →
"ne yaptınız" → "neden işe yaradığını biliyor musunuz" → "neyi elediniz"
sırasıyla sorar. Şekiller bu sırayı izlerse her soru bir şekille karşılanır.
