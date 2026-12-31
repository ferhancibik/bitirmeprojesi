# ⚠️ SENTETİK VERİ: UAP/UAİ veri kartı (A6)

# BU VERİDE GERÇEK UAP/UAİ GÖRÜNTÜSÜ YOKTUR. SONUÇLARI GERÇEK SAHA BAŞARISI DEĞİLDİR.

Üretici: `scripts/generate_synthetic_uap_uai_v3.py`, tohumlar 42 / 43 / 44.

| Küme | Görüntü | UAP | UAİ | Farklı arka plan | Arka plan kaynağı |
|---|---|---|---|---|---|
| train | 2.000 | 1.009 | 991 | 1.703 | VisDrone train |
| val | 200 | 98 | 102 | 171 | VisDrone val |
| test | 300 | 144 | 156 | 253 | yalnız projenin test dizileri |

![Örnekler](ornek_sentetik_v3.jpg)

## Çeşitlilik (train)

| Özellik | Dağılım |
|---|---|
| Boyut | ortanca 60 piksel, %90'ı 20–183 piksel arası |
| Boyut kaynağı | 1.775 görüntüde karedeki otomobillere göre (4,5 m işaret ≈ otomobil boyu), 225'inde rastgele |
| Perspektif | basıklık 0,4–1,0, uzak kenarda %25'e kadar daralma |
| Gölge | 817 görüntü |
| Örtülme | 547 nesne, 415 zemin/bitki parçası, 1.038 açık |
| Hava ve kalite | 764 görüntüde hafif bozulma (6 tür, seviye 1–2) |
| İniş durumu | 1.038 uygun, 962 uygun değil |

v2'ye göre en önemli fark boyuttur: v2 işaretleri görüntü genişliğinin %6–20'siydi, karedeki
araçlardan çoğu kez kat kat büyüktü. v2 modelinin sentetik testteki yüksek sonucu kısmen buradan gelir.

## Sonuç (yalnız sentetik test, mAP50)

| Model, çıkarım | v2 testi UAP / UAİ | v3 testi UAP / UAİ |
|---|---|---|
| v2, 640 | 0,970 / 0,990 | **0,361 / 0,377** |
| v3, 1600 | ölçülmedi | 0,895 / 0,962 |

v2 modelinin çok yüksek görünen başarısı daha gerçekçi işaretlerde çöktü. Alt satırda hem eğitim
verisi hem çözünürlük değişti; iyileşmenin ne kadarının veriden geldiği ayrılmadı (AB-7).

## Bilinen eksikler

- Zemin türü (asfalt, çim, toprak) etiketlenmedi; yalnız ortalama zemin rengi kayıtlıdır.
- İşaret çatıya, duvara ya da suya da denk gelebilir; sahne anlamı denetlenmez.
- Gölge, nesneden değil rastgele şeritten gelir. Kumaş kırışığı ve kirlenme yoktur.
- Eğitim ve test aynı üreteçten çıkar.

## Gerçek çekim

**Henüz yapılmadı, ama artık hazır.** Yöntem ve gereçler
[cekim_talimati.md](cekim_talimati.md) içinde.

Buradaki eski öneri ("A0 boyutunda iki işaret bastırıp yüksek bir binadan")
**gereksiz pahalı ve zordu.** Önemli olan işaretin metre cinsinden boyu değil,
kameraya düşen **açısal** boyudur: 4,5 m'lik işaret 24 m'den nasıl görünüyorsa,
19 cm'lik bir baskı 1 m'den aynı görünür. Yani A4 baskı ve yerden bir metre
yeter; yüksek bina ya da drone gerekmiyor.

Gereçler: `docs/baski/uap_uai_isaretleri.pdf` (A4, 4 farklı çap),
ekrandan çekim için `ekran_uap.png` / `ekran_uai.png`, ve etiketlemeyi
otomatik yapan `scripts/etiketle_isaret_fotograflari.py`.
