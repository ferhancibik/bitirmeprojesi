# Takibin nicel ölçümü: MOTA, IDF1, kimlik değişimi

Proje durum raporunda **"7 numaralı eski kusur"** olarak geçen eksik buydu:
takip niteliksel olarak anlatılıyordu, hiç ölçülmemişti. Burada ölçüldü.

## Neden tek sayı değil, eğri

Kusursuz tespit beslenirse MOTA 1,0'a yakın çıkar ve hiçbir şey öğretmez.
Bilgi veren şey, tespit bozuldukça takibin nasıl dağıldığıdır. Bu yüzden iki
tarama var; ikisi de gerçek tespit kusurlarını taklit eder:

- **Düşme oranı**: tespit o karede hiç gelmez (kaçırma)
- **Kutu gürültüsü**: kutu kenarları piksel cinsinden kayar (yerleştirme hatası)

## Kuruluş

12 K4 uçuşu. Her uçuşa yörüngesi bilinen 8 araç yerleştiriliyor; kimlikleri ve
kutuları kuruluş gereği **kesin**. Eşleşme IoU ≥ 0,50, Macar algoritmasıyla.

Senaryo gerçek kullanıma göre: İHA bir yolu izliyor, araçlar yol boyunca
1,0–2,5 m/s hızla gidiyor, yönleri uçuş yönünün ±45° içinde.

> H1'in nesne üreteci burada **kullanılamadı** ve nedeni ölçüldü: orada
> nesneler rastgele yönde 4 m/s gidiyor ve İHA'nın ~17 m genişliğindeki ayak
> izinden ortalama **6 karede** çıkıyorlar. 6 karelik bir izi ByteTrack hiç
> onaylamaz; ölçülen şey takip değil, nesnenin kadrajdan çıkış hızı olurdu
> (ilk koşuda GT 607, FN 487 — ölçüm anlamsızdı).

Ölçütler:

- MOTA = 1 − (FN + FP + IDSW) / GT  [Bernardin ve Stiefelhagen, 2008]
- IDF1 = 2·IDTP / (2·IDTP + IDFP + IDFN)  [Ristani ve ark., 2016]

Her uçuş **ayrı** eşleştiriliyor, sayımlar toplanıyor — MOT'ta doğrusu budur.

> İlk sürüm 12 uçuşu tek dizi gibi havuzluyordu ve bu yanlıştı: gerçek
> kimlikler her uçuşta 0'dan başlar, iz kimlikleri de her uçuşta yeni bir
> takipçiden gelir. Havuzlanmış hesap uçuş sınırlarında sahte kimlik değişimi
> üretiyordu. Tutarsızlık şöyle yakalandı: kusursuz tespitte MOTA 0,983 iken
> IDF1 0,13 çıkıyordu — ikisi birlikte mümkün değil.

## Sonuç: tespit kaçırma

| Düşme oranı | MOTA | IDF1 | Kimlik değişimi |
|---|---|---|---|
| %0 | **0,990** | **0,993** | 4 |
| %10 | 0,889 | 0,937 | 6 |
| %20 | 0,795 | 0,875 | 12 |
| %30 | 0,686 | 0,807 | 18 |
| %50 | 0,475 | 0,629 | 53 |

Kaçırma MOTA'yı neredeyse doğrusal düşürüyor (kaçırılan her tespit bir FN) ama
**kimliği korumak uzun süre bozulmuyor**: %30 kaçırmada bile IDF1 0,807.
ByteTrack'in kayıp iz tamponu işini yapıyor.

## Sonuç: kutu yerleştirme gürültüsü

| Gürültü | MOTA | IDF1 | Kimlik değişimi |
|---|---|---|---|
| 0 px | **0,990** | **0,993** | 4 |
| 2 px | 0,989 | 0,992 | 18 |
| 5 px | 0,560 | 0,621 | **301** |
| 10 px | **−0,166** | 0,140 | **730** |

## Asıl bulgu

**Takipçi, kaçırılan tespitten çok kutu gürültüsüne duyarlı.** 5 piksellik
gürültüdeki MOTA (0,560), %30 tespit kaybındakinden (0,686) **daha kötü**.
Kimlik değişimi 4'ten 301'e fırlıyor.

Nedeni nesnelerin küçüklüğü: araç kutusu 46 × 24 piksel, yani 5 piksellik
kayma kutu genişliğinin **%11'i**. ByteTrack ilişkilendirmeyi IoU üzerinden
kurar; küçük kutularda IoU birkaç piksellik kaymayla çöker. 10 pikselde MOTA
**negatife** düşüyor — yani takipçinin ürettiği hata sayısı gerçek nesne
sayısını aşıyor, takip etmemek daha iyi olurdu.

Pratik karşılığı: bu sistemde takibin kalitesi **tespitin kutu hassasiyetine**
bağlı, tespit sayısına değil. İyileştirme bütçesi kutu regresyonuna
harcanmalı, eşik düşürüp daha çok tespit almaya değil.

## Duran sınırlar

- Tespit edici **kullanılmadı**; kutular kuruluş gereği biliniyor ve bozulma
  yapay olarak ekleniyor. Gerçek tespitin hata dağılımı Gauss değildir ve
  nesneyle ilintilidir (küçük nesnede daha kötü). Buradaki eğri ilişkiyi
  gösterir, saha değerini vermez.
- Nesneler kareye **bindirilmiyor**; bu betik saf geometriyle çalışır, görüntü
  okumaz. Yani görünüm temelli ilişkilendirme (ReID) sınanmıyor — ByteTrack
  zaten görünüm kullanmaz, ama BoT-SORT gibi kullananlarda sonuç farklı olurdu.
- Tek takipçi ölçüldü. ByteTrack ↔ SORT karşılaştırması (AB-8 / D1) **bilinçli olarak bırakıldı**; gerekçe [TEK_KISILIK_PLAN.md](plan/TEK_KISILIK_PLAN.md) §6.
- Okluzyon yok: araçlar birbirinin üstünden geçmiyor.

## Yeniden üretim

```
py -I scripts/experiment_takip.py --out runs/experiments/takip/sonuc.json
```
