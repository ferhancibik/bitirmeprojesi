# H4: Referans eşleme — yanlış kabul, IoU 0,25 ve 0,50 ayrı

Vize raporunun H4 hipotezi: *referans görüntüsüyle eşleme, geometrik
doğrulama eklendiğinde daha güvenilir olur.* Ana ölçüt **yanlış kabul
oranı**, raporun istediği gibi iki IoU eşiğinde **ayrı**; karşılaştırma
tabanı raporun kendi tanımıyla "aynı özellikler, geometrik doğrulama
kapalı". Aynı zamanda AB-10 (RANSAC) ve AB-9 (SIFT/ORB) ablasyonları.

**Hipotez doğrulandı ve bedeli yok.** H2'den farklı olarak burada raporun
güvenlik freni tuttu: yanlış kabul düşerken hedefi bulma oranı **düşmedi,
arttı**.

## Kuruluş: sentetik nesne yok

Referans görüntüsü, zemin dokusunun bilinen bir dünya noktasındaki **gerçek
kırpıntısıdır** — gerçek sistemde de referans, hedefin havadan çekilmiş
fotoğrafıdır. Hedef, İHA uçarken görüntüye kendiliğinden girip çıkıyor;
hangi karede ne kadar görünür olduğu benzetimin kesin konumundan biliniyor.
Yani hem olumlu hem olumsuz örnekler ve her ikisinin kesin kutusu, hiçbir şey
bindirilmeden elde ediliyor.

12 uçuş, uçuş başına 3 hedef (6 m × 6 m), **1.842 karar**:

| Kategori | Karar | Tanım |
|---|---|---|
| Hedef var | 497 | ayak izinin **≥%90**'ı karede |
| Hedef yok | 515 | ayak izi tamamen kare dışında |
| Kısmi | 830 | arada — iki paydadan da **çıkarıldı** |

> Kısmi kategorisi ilk sürümde yoktu ve bu bir kusurdu: yarı görünür hedef
> "yok" sayılıyordu, oysa hedef oradadır ve onu eşleştirmek doğru
> davranıştır. O hâliyle bütün kollar %63–85 "yanlış kabul" veriyordu; ölçülen
> şey hipotez değil, kategori hatasıydı.

Tabana gerçek bir kutu verildi. Kodda `baseline_similarity_only_match`, kutu
yerine (0,0,1,1) yer tutucusu döndürüyor; öyle bir kutu IoU ile puanlanamaz,
her kabul peşinen yanlış çıkardı. Bu yüzden taban kolun kutusu, **RANSAC'tan
önceki** Lowe oranlı eşleşmelerin çevreleyen kutusu olarak hesaplanıyor —
raporun tanımı zaten bu: özellikler ve eşleşmeler var, yalnız doğrulama yok.

## Sonuç

| Kol | IoU 0,25 yanlış kabul | IoU 0,50 yanlış kabul | IoU 0,50 bulma | Hedef yokken kabul |
|---|---|---|---|---|
| Taban (doğrulama yok) | 0,063 | **0,260** | 0,761 | 0,027 |
| **SIFT + RANSAC** | **0,004** | **0,040** | **0,964** | 0,004 |
| ORB + RANSAC | 0,035 | 0,119 | 0,817 | **0,000** |

## Üç okuma

**1. Geometrik doğrulama yanlış kabulü 6,5 kat azaltıyor** — IoU 0,50'de
0,260'tan 0,040'a. Üstelik hedefi bulma oranı da 0,761'den **0,964'e
çıkıyor**. Yani bu bir takas değil: doğrulama hem yanlışı eliyor hem doğruyu
daha iyi yerleştiriyor. Raporun "olumlu örnekleri bulma oranı 5 puandan fazla
düşmesin" freni burada rahatça tutuyor.

**2. İki eşiği ayrı istemek boşuna değilmiş.** Taban kolda eşiği 0,25'ten
0,50'ye çıkarmak yanlış kabulü 0,063'ten 0,260'a, yani **4 katına** çıkarıyor;
SIFT kolunda ise 0,004'ten 0,040'a. Anlamı şu: taban kol hedefi çoğu zaman
"buluyor" ama **gevşek yerleştiriyor** — tek eşikle bakılsa bu kusur
görünmezdi. Raporun iki eşik istemesinin sayısal gerekçesi budur.

**3. SIFT, ORB'den bu veride açıkça daha iyi (AB-9).** ORB hem daha çok yanlış
kabul ediyor (0,119 ≫ 0,040) hem daha az buluyor (0,817 < 0,964). Tek
üstünlüğü hedef hiç yokken **hiç** kabul etmemesi (0,000). Kısmi görünür
hedeflerde ise aşırı çekingen: taban %84, SIFT %80 kabul ederken ORB yalnız
%43 — hedef gerçekte orada olduğu için bu bir erdem değil, duyarlılık kaybı.

## Duran sınırlar

- `orb` kolu **üretim kod yolu değildir**. `SiftReferenceMatcher` SIFT'e
  bağlıdır; ORB karşılaştırması deney betiğinde ayrıca kuruldu (aynı Lowe
  oranı, aynı RANSAC eşiği). Üretimde ORB'ye geçilecekse yeniden ölçülmelidir.
- Zemin dokusu 64 VisDrone karesinden üretildi. Aynı karo içinde kendine
  benzeyen bölgeler, "hedef yokken kabul" oranının bir bölümünü açıklayabilir;
  gerçek arazide bu oran farklı çıkar.
- Hedef **düz zeminde** ve kamera nadir. Eğik bakış ve engebe, homografi
  varsayımını zorlar.
- Tek ölçek: hedef 6 m. 12 m denendi ve bırakıldı — 15 m irtifada 443 piksele
  denk geliyor, 480 piksellik karede zar zor sığıyor, alçak uçuşlarda hiç
  sığmıyordu.

## Yeniden üretim

```
py -I scripts/experiment_h4.py --hedef 3 --out runs/experiments/h4/sonuc.json
```

Bu komut yukarıdaki sayıları **gerçekten** yeniden üretir. İlk sürümde
üretmiyordu: tohum `hash(ucus_adi)` ile türetiliyordu ve Python'da dize
karması süreç başına rastgeleleştirilir. `zlib.crc32` ile değiştirildi.
