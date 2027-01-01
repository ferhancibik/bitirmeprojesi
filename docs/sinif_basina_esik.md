# UAP/UAİ için sınıf başına güven eşiği

## Sorun, ölçülerek

Sistem modeli VisDrone test-dev'de, kümede **hiç gerçek UAP/UAİ kutusu
olmamasına rağmen**, 0,25 eşiğinde iniş pisti "buluyor":

| | 0,25 eşiğinde |
|---|---|
| Yanlış pozitif | 26 |
| Etkilenen kare | 25 / 1037 (%2,4) |
| En yüksek güven | **0,904** |

Sebep `models/README.md`'de zaten yazılıydı: *"UAP/UAI yalnizca sentetik
veriyle egitildi; gercek sahadaki basarisi olculmedi."* Bu bir sim-to-real
genelleme başarısızlığı — ve canlı gösterimde en utandırıcı hata tipi,
çünkü jüri ekranda gerçekte var olmayan bir iniş pisti görür.

## Neden yeniden eğitim değil

Zor-negatif madenciliği + yeniden eğitim 2,3 GPU saati ve belirsiz getiri.
Sınıf başına eşik saniyeler sürüyor, projenin kendi ilkesine uyuyor
(FR_009: eşikler yalnız doğrulama verisinde seçilir) ve etkisi doğrudan
ölçülebiliyor. Önce ucuz ve ölçülebilir olanı yaptık.

## Protokol

Eşik **doğrulamadan** seçildi, test'e bakılmadan:

- **recall** → `synth3_val` (150 görüntü; UAP 85, UAİ 65 gerçek kutu)
- **yanlış pozitif** → VisDrone **doğrulama** bölmesi (548 gerçek kare;
  UAP/UAİ yok, dolayısıyla her tespit tanımı gereği yanlış)

### Bir hata ve düzeltilmesi

İlk ölçümde 109 görüntülük `visdrone_val_smoketest` kullanıldı ve **yanılttı**:
orada UAİ hiç yanlış pozitif vermedi, UAP verdi. Ona bakıp yalnız UAP'nin
eşiğini yükseltseydik yanlış sınıfı düzeltmiş olacaktık — çünkü test
kümesinde UAİ'nin yanlış pozitifi (15) UAP'ninkinden (11) **fazla**.
548 görüntülük asıl doğrulama bölmesine geçilince iki sınıfta da sorun
göründü. Ders: küçük örnek bir arıza kipini tamamen gizleyebiliyor.

## Tarama (1600 piksel, dağıtım çözünürlüğü)

| eşik | UAP recall | UAİ recall | toplam YP / 1000 kare | önceki adımdan verim |
|---|---|---|---|---|
| 0,25 | 0,906 | 0,954 | 32,8 | |
| 0,35 | 0,859 | 0,923 | 20,1 | 326 YP / birim recall |
| **0,45** | **0,824** | **0,908** | **11,0** | **359 YP / birim recall** |
| 0,55 | 0,800 | 0,862 | 7,2 | 109 |
| 0,65 | 0,765 | 0,831 | 7,2 | 0 |
| 0,75 | 0,729 | 0,769 | 3,6 | 74 |
| 0,85 | 0,612 | 0,692 | 0,0 | 37 |

**Seçim: 0,45.** Diz noktası orada: 0,45'e kadar her birim recall kaybı
~350 yanlış pozitif eliyor, sonrasında verim 109'a ve 74'e düşüyor — üçte
bire. Taşıt ve İnsan eşikleri değişmiyor, o sınıflar etkilenmiyor.

## Test'te bir kez ölçülen etki

| | mevcut (0,25) | önerilen (0,45) |
|---|---|---|
| Yanlış pozitif | 26 | **14** |
| Etkilenen kare | 25 (%2,4) | **13 (%1,3)** |
| En yüksek güven | 0,904 | **0,904** |

**Yarıya indi ama çözülmedi.** Son satır önemli: en yüksek güvenli hata
0,904 ile eşiğin üstünde, yani **elenmiyor**. Eşik yaygın hatayı kesiyor,
en kötü hatayı kesmiyor.

### Bunun demo için anlamı

Canlı gösterimde önceden izlenmiş, doğrulanmış görüntü kullanılmalı.
Eşik riski azaltır, ortadan kaldırmaz. Gerçek çözüm UAP/UAİ için **gerçek**
eğitim verisi toplamaktır; bu bütçede yapılamadı ve rapora böyle yazılacak.

## Uygulama

- `DetectorConfig.class_conf_thresholds` (sınıf → eşik)
- Küresel tabanın **altında** bir değer `ValueError` verir: model o adayları
  zaten döndürmediği için ayar sessizce etkisiz kalır ve biz "koruma var"
  sanırdık.
- Yapılandırmada bilinmeyen sınıf adı da `ValueError` verir; yazım hatası
  yüzünden korumanın kapalı kalmasını istemiyoruz.
- `config/default.yaml` → `detection.class_conf_thresholds`
- Testler: `tests/test_sinif_basina_esik.py` (6 test)
- Ölçüm: `scripts/sinif_basina_esik.py`, çıktı
  `runs/degerlendirme/sinif_basina_esik.json`
