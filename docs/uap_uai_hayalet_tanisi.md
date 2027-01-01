# Hayalet iniş pistleri: tanı (1 Ocak 2027)

## Soru

Sistem gerçek görüntülerde olmayan iniş pistleri (UAP) ve iniş alanları (UAİ)
görüyor. Sınıf başına eşik bunu 26'dan 14'e düşürüyor ama **en kötüsü, güven
0,904 olan tespit, eşikten sağ çıkıyor** (`docs/sinif_basina_esik.md`). Eşik
bir yama; asıl soru *neden* çıktığı.

## Önce yanlış bir teşhis koyduk — ve nasıl çürüttük

İlk tarama `data/processed/yolo/*/labels/*` altındaki bütün etiketleri saydı ve
UAP/UAİ için **sıfır kutu** buldu. Buradan "iki başlık hiç pozitif örnek
görmedi" sonucu çıkarıldı.

**Bu yanlıştı.** Tarama yanlış dizine bakmıştı: sentetik veri
`data/processed/yolo/` altında değil, `data/processed/synthetic_uap_uai_v3/`
altında duruyor. Doğru sayım:

| Küme | Görüntü | UAP | UAİ |
|---|---|---|---|
| `synthetic_uap_uai` (v1) | 64 | 36 | 28 |
| `synthetic_uap_uai_v2` | 320 | 149 | 171 |
| `synthetic_uap_uai_v3` | 1.200 | **611** | **589** |
| `synthetic_uap_uai_v3_val` | 300 | 141 | 159 |

Yani veri var. Teşhisi düzeltmek gerekti — ve düzeltilmiş hali daha ilginç
çıktı.

## Asıl kanıt: modelin kendi ağırlıkları

`models/yolo11n_visdrone_v3.pt` içindeki sınıflandırma dalının (`Detect.cv3`)
son katmanı doğrudan okundu. Üç ölçek, dört sınıf:

| Ölçek | Ağırlık normları [Taşıt, İnsan, UAP, UAİ] | cos(UAP, UAİ) | cos(Taşıt, İnsan) |
|---|---|---|---|
| 0 (ince, küçük nesne) | 2,76 · 2,62 · 2,49 · 2,68 | +0,771 | +0,302 |
| 1 (orta) | 2,01 · 1,89 · 1,85 · 1,85 | +0,582 | +0,372 |
| 2 (kaba, büyük nesne) | 0,96 · 1,06 · **3,05 · 3,06** | **+0,998** | +0,381 |

Bias'lar da aynı şeyi söylüyor — UAP ve UAİ her ölçekte birbirinin neredeyse
aynısı, sağlıklı iki sınıf ise belirgin ayrışmış:

| Ölçek | Taşıt | İnsan | UAP | UAİ | UAP−UAİ farkı |
|---|---|---|---|---|---|
| 0 | −4,949 | −7,605 | −8,852 | −8,875 | 0,023 |
| 1 | −6,234 | −7,027 | −7,215 | −7,234 | 0,019 |
| 2 | −5,727 | −5,750 | −6,164 | −6,152 | 0,012 |

İki okuma çıkıyor:

1. **En kaba ölçekte UAP/UAİ başlıklarının ağırlığı, Taşıt/İnsan'ın üç
   katı.** Beklenen bir şey: iniş pistleri büyük nesneler, o ölçekte
   öğreniliyorlar. Sorun burada değil.
2. **O ölçekte cos(UAP, UAİ) = 0,998.** İki başlık pratikte *aynı vektör*.
   Model UAP ile UAİ'yi birbirinden ayırt etmiyor: ikisi de tek bir şeyi
   öğrenmiş. Karşılaştırma ölçütü elimizde — aynı modelde sağlıklı iki sınıf
   0,38'de duruyor.

## Mekanizma

Üçü birleşince hayalet tespit kaçınılmaz oluyor:

- **Öğrenilen şey bir doku, bir nesne değil.** Sentetik üreteç iniş işaretini
  düz zemine çiziyor; başlığın öğrendiği ayırt edici örüntü "büyük, düz,
  dikdörtgen, tekdüze alan" oluyor. Gerçek görüntüde bu örüntü her yerde:
  çatı, otopark, beton saha, tenis kortu, yol kavşağı.
- **Sınıf dengesizliği 1:55.** Sentetik eğitim kümesinde 65.864 nesnenin
  yalnız 1.200'ü (%1,8) UAP/UAİ. Bu kadar seyrek bir sınıf için başlık
  "ne DEĞİL" sorusunu yeterince öğrenemiyor.
- **UAP ve UAİ ayrışmamış.** Bir hayalet çıktığında hangi sınıf olarak
  etiketleneceği de büyük ölçüde rastgele.

## Bu, 0,896 sayısını da yeniden okutuyor

`docs/rapor_sayilari.md` UAP mAP50'yi **0,896**, UAİ'yi **0,862** diye
kaydediyor. Bu sayılar **sentetik test kümesinde** ölçüldü — yani aynı
üretecin ürettiği veride. Üreteç neyi çiziyorsa model onu buluyor; sayı
üretece olan bağlılığı ölçüyor, gerçek dünyada iniş pisti bulma yeteneğini
değil.

Gerçek veride ölçmek **mümkün değil**, çünkü gerçek UAP/UAİ etiketimiz yok.
Elimizdeki tek gerçek-dünya kanıtı hayalet sayımı: 26 → 14, en kötüsü 0,904.

Jüri "UAP başarınız ne?" diye sorarsa doğru yanıt: *"Sentetik test kümesinde
0,896. Gerçek veride ölçemiyoruz çünkü etiketimiz yok; ölçebildiğimiz tek şey
yanlış pozitif sayısı ve o da sıfır değil."*

## Ne yapılmalı (kapanmamış eksik)

1. **Gerçek UAP/UAİ etiketi.** En az birkaç yüz gerçek görüntü. Bu olmadan
   hiçbir sayı gerçek performansı temsil etmiyor.
2. **Sert negatif madenciliği.** Çatı/otopark/kort içeren gerçek görüntüleri
   UAP/UAİ etiketi *olmadan* eğitime katmak. Bu, veri toplamadan
   yapılabilecek en ucuz iyileştirme — hayaletin çıktığı yerler tam olarak
   bunlar.
3. **UAP ve UAİ'yi tek sınıfa indirmeyi düşünmek.** Model zaten ayırt
   etmiyor (cos 0,998); iki ayrı sınıf iddiası ölçümle desteklenmiyor.
4. **Demo önceden kaydedilmiş, doğrulanmış görüntüyle yapılmalı.** Bu tanı o
   kararı değiştirmiyor, güçlendiriyor.

## Nasıl yeniden üretilir

Ağırlık okuması torch'tan başka bir şey gerektirmiyor, GPU istemiyor:

```
py -c "
import torch, torch.nn.functional as F
m = torch.load('models/yolo11n_visdrone_v3.pt', map_location='cpu', weights_only=False)
det = m['model'].model[-1]
for i, dal in enumerate(det.cv3):
    d = dal[-1].weight.detach().float().flatten(1)
    print(i, [round(float(x),3) for x in d.norm(dim=1)],
          round(float(F.cosine_similarity(d[2:3], d[3:4])),3),
          round(float(F.cosine_similarity(d[0:1], d[1:2])),3))
"
```
