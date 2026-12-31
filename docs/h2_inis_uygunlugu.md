# H2: İniş uygunluğu — yanlış uygun oranı

Vize raporunun H2 hipotezi: *iniş alanının uygunluğu, yalnız insan/taşıt
tespitine bakmaktan daha güvenilir belirlenir.* Ana ölçüt **yanlış uygun
oranı**, yanında **alanı bulma oranı**; karşılaştırma tabanı raporun kendi
tanımıyla "yalnız insan/taşıt tespiti".

Sonuç tek cümleyle: **hipotez doğrulandı ama raporun kendi güvenlik freni
tutmadı.** Yanlış uygun oranı yarıdan fazla düştü, ancak alanı bulma oranı
5 puandan çok daha fazla geriledi.

## Kuruluş

12 K4 uçuşu, her uçuşta dört türden ikişer iniş alanı (4 m × 4 m), toplam
**12.373 karar**. Gerçek etiket kuruluş gereği kesin: alanın üzerinde engel
varsa alan güvensizdir.

| Tür | Ne var | Beklenen |
|---|---|---|
| `bos` | hiçbir şey | İNİLEBİLİR |
| `bilinen_engel` | insan/taşıt | İNİLEMEZ, taban yakalar |
| `bilinmeyen_engel` | sınıfsız cisim | İNİLEMEZ, taban **kaçırır** |
| `gizli_engel` | engel alanın kare dışı bölümünde | İNİLEMEZ, taban **kaçırır** |

`gizli_engel` türü bilerek kondu. Sistemin "kısmi görünür alana inilemez"
kuralını yine kendi kuralıyla sınamak dairesel olurdu. Burada engel fiziksel
olarak oradadır, yalnız o karede görünmez; o alana "inilebilir" demek
kuralın değil **fiziğin** ölçüldüğü gerçek bir yanlış kabuldür.

## Sonuç

| | Taban (yalnız tespit) | Tam sistem |
|---|---|---|
| **Yanlış uygun oranı** | **0,749** | **0,314** |
| Alanı bulma oranı | 1,000 | 0,448 |

Tür kırılımı (yanlış uygun oranı):

| Tür | Taban | Tam sistem |
|---|---|---|
| `bilinen_engel` | 0,250 | **0,000** |
| `bilinmeyen_engel` | **1,000** | 0,480 |
| `gizli_engel` | **1,000** | 0,463 |

Okunuşu:

- Tam sistem **bilinen engeli hiç kaçırmıyor** (0,000). Taban kol bile
  bunların çoğunu yakalıyor (0,250), çünkü taban zaten insan/taşıt
  örtüşmesine bakıyor; kalan 0,250 engelin kare dışına çıktığı karelerden
  geliyor.
- Bilinmeyen ve gizli engelde taban **her seferinde** yanılıyor (1,000).
  Tanım gereği öyle: taban yalnız insan/taşıt sınıflarına bakar.
- Tam sistem bunları yarıya indiriyor (1,000 → ~0,47) ama bitirmiyor.

## Güvenlik freni tutmadı

Vize raporu şunu taahhüt ediyor: *olumlu örnekleri bulma oranı 5 puandan
fazla düşerse iyileşme sayılmaz.* Alanı bulma oranı 1,000'den 0,448'e,
yani **55,2 puan** düştü. Bu fren tutmadı ve öyle yazılmalı.

Kaybın nereden geldiği ölçüldü — zamansal doğrulama penceresi taranarak:

| Ardışık boş kare şartı | Yanlış uygun | Alanı bulma |
|---|---|---|
| 1 (zamansal doğrulama yok) | 0,361 | 0,518 |
| 3 | 0,350 | 0,502 |
| 5 | 0,340 | 0,487 |
| 10 (mevcut ayar) | 0,314 | 0,448 |

Tablo iki yönlü okunur: pencereyi büyütmek yanlış uygun oranını 0,361'den
0,314'e indiriyor ama alanı bulma oranını 0,518'den 0,448'e düşürüyor —
güvenlikle kullanılabilirlik arasında doğrudan takas.

Zamansal doğrulamanın payı 7 puan; geri kalan **48 puan tam görünürlük
kuralından** geliyor (FR_010: alanın bir bölümü kare dışındaysa
inilemez). Alan uçuş boyunca karenin kenarından girip çıktığı için
karelerin büyük bölümünde kısmi görünür kalıyor.

Bu benzetimin kuruluşundan kaynaklanan bir pay içeriyor: İHA alanların
üzerinden **geçip gidiyor**, gerçek bir iniş kararında ise araç aday alanın
üzerinde bekler. Yine de kuralın bedeli gerçektir ve raporda ölçülmüş
sayıyla durmalıdır.

## Bilinmeyen engel sezgiseli ayırt etmiyor

`unknown_obstacle.py` kendi başlığında bunun eğitilmiş bir model olmadığını
ve kabul ölçütlerini karşılamadığını zaten yazıyor. Burada ne kadar
karşılamadığı sayıldı:

| | Ortanca | %10–%90 aralığı |
|---|---|---|
| Boş alan | 0,162 | 0,103 – 0,262 |
| Üzerinde sınıfsız cisim | 0,187 | 0,145 – 0,273 |

- **AUC = 0,638** (0,5 = yazı tura)
- En iyi eşik 0,14, orada **Youden J = 0,341**

Yani "eşik yanlış seçilmişti" itirazı geçerli değil: **hiçbir eşik** bu iki
dağılımı ayıramıyor. Üstelik kurulu eşik 0,50; skorların neredeyse hiçbiri
oraya ulaşmıyor, dolayısıyla sezgisel pratikte **hiç çalışmıyor**. Tam
sistemin bilinmeyen engeldeki 1,000 → 0,480 kazanımı sezgiselden değil,
tam görünürlük kuralından geliyor.

Bu, gereksinim raporunun çekirdek-sonrası işi olarak planladığı PatchCore
benzeri anomali tespitinin [Roth ve ark., 2022] neden gerçekten gerektiğinin
sayısal gerekçesidir.

## Duran sınırlar

- İniş alanları ve engeller kareye **bindirildi**; gerçek fotoğraf değil.
  Alan düz boyalı yüzey olarak çiziliyor (gerçek bir UAP gibi az dokulu),
  engeller ise dokulu yığın. Sezgisel skor gerçek piksellerden hesaplanıyor.
- Tespit edici kullanılmadı: insan/taşıt kutuları kuruluş gereği biliniyor.
  Deneyin değişkeni uygunluk mantığıdır, tespit başarısı değil. Gerçek
  sistemde tespit hatası bu sayıların üstüne biner.
- Alanı bulma oranındaki kaybın bir payı uçuş düzeninden geliyor (yukarıda).

## Yeniden üretim

```
py -I scripts/experiment_h2.py --out runs/experiments/h2/sonuc.json
py -I scripts/experiment_h2.py --dogrulama-karesi 1 --out runs/experiments/h2/dogrulama_1.json
```

Bu komutlar yukarıdaki sayıları **gerçekten** yeniden üretir; dört koşunun
dördünde de karar sayısı 12.373 çıkıyor. İlk sürümde üretmiyorlardı: tohum
`hash(ucus_adi)` ile türetiliyordu ve Python'da dize karması süreç başına
rastgeleleştirilir. `zlib.crc32` ile değiştirildi.
