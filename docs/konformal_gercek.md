# Konformal katman: gerçek veri sonucu (B3)

Model `yolo11n_visdrone_v3.pt`, 1600 piksel, VisDrone test-dev. Eşik calib'den (573 görüntü, 30 dizi)
türetildi, test'te (1.037 görüntü, 31 dizi) ölçüldü. α = 0,10, güven tabanı 0,25, IoU 0,5 ve birim =
çekim dizisi, ilk ölçümden (v2) önce sabitlendi ve v3'te değiştirilmedi.

**Risk:** dizi ortalamasıyla, bütün tespitler içinde "kabul edildi ve yanlıştı" oranı.
**Seçici risk:** yalnızca kabul edilen tespitlerdeki hata oranı; garanti altında değildir.

## Temiz test

| Yöntem | Grup | Dizi | Risk | Seçici risk | Çekinme |
|---|---|---|---|---|---|
| Eşiksiz | hepsi | 31 | 0,304 | 0,258 | %0 |
| Tek eşik (0,480) | hepsi | 31 | **0,073** | 0,091 | %38 |
| | İYİ | 30 | 0,073 | 0,088 | %38 |
| | ORTA | 13 | 0,064 | 0,099 | %36 |
| | ZAYIF | 9 | 0,093 | 0,113 | %32 |
| Mondrian | hepsi | 31 | 0,069 | 0,093 | %45 |
| | İYİ (eşik 0,469) | 30 | **0,077** | 0,093 | %37 |
| | ORTA, ZAYIF | 13, 9 | 0 | yok | %100 |

- α = 0,10'da tek eşik hedefin altındadır; %95 aralık 0,060–0,088 da hedefin altında kalır.
- Mondrian ORTA ve ZAYIF'ta **hiç karar vermez**: calib'de bu gruplarda 5 ve 6 dizi vardır, en az 9
  gerekir. "Risk 0" başarı değil, veri yetersizliğidir. "ZAYIF grubunda garanti tutuyor" ölçütü
  gerçek veride anlamlı biçimde sınanamadı.
- Sentetik deneyde Mondrian'ın tek eşiğe açık üstünlüğü vardı; bu veride görülmedi.

## Risk–çekinme eğrisi

![Risk ve çekinme](risk_cekinme.png)

| α | Test riski | %95 aralık | Çekinme |
|---|---|---|---|
| 0,06 | 0,033 | 0,024–0,043 | %51 |
| 0,08 | 0,052 | 0,040–0,064 | %44 |
| 0,10 | 0,073 | 0,060–0,088 | %38 |
| 0,14 | 0,116 | 0,101–0,133 | %28 |
| 0,20 | 0,182 | 0,161–0,204 | %17 |

α = 0,24'e kadar risk hedefin altındadır; 0,26, 0,28 ve 0,30'da en çok 0,004 aşar.

Yöntemin garantisi ortalama içindir. Bunu görmek için 61 dizi 1.000 kez yeniden bölündü:

| α | Ortalama risk | Hedefi aşan bölme |
|---|---|---|
| 0,05 | 0,019 | %0 |
| 0,10 | 0,071 | %0,5 |
| 0,20 | 0,174 | %11 |

Bu ek inceleme yalnızca yöntemi doğrular; eşik seçmek için kullanılmadı.

## Önceki model (v2, 640 piksel) ile fark

v2'de tek eşik 0,413, test riski 0,098, çekinme %31 idi ve α = 0,12–0,26 arasında risk hedefi aşıyordu.
Orada test dizileri calib'den zor çıkmıştı (eşiksiz risk 0,279'a karşı 0,219, p ≈ 0,009). v3'te fark
küçüldü (0,304'e karşı 0,276, p ≈ 0,34) ve aşma neredeyse kayboldu. v2 dosyaları git geçmişindedir.

## Bozulmuş test (seviye 3, kalibrasyon temiz görüntüyle)

| Bozulma | Eşiksiz risk | Tek eşik risk | Tek eşik çekinme | Mondrian çekinme |
|---|---|---|---|---|
| Odak bulanıklığı | 0,293 | 0,052 | %48 | %100 |
| Hareket bulanıklığı | 0,436 | 0,092 | %54 | %100 |
| Gürültü | 0,176 | 0,024 | %43 | %100 |
| Düşük ışık | 0,253 | 0,059 | %38 | %100 |
| JPEG | 0,313 | 0,061 | %43 | %81 |
| Sis | 0,330 | 0,071 | %43 | %68 |

Seviye 3'te hiçbir tür hedefi aşmadı, ama 4. ve 5. seviye hareket bulanıklığında risk 0,149 ve 0,173
oldu ([hipotez_sonuclari.md](hipotez_sonuclari.md)). **Düşük risk, modelin bozuk görüntüde iyi çalıştığını
göstermez:** kayıp yalnızca yanlış tespiti sayar, kaçırılan nesneyi saymaz. Seviye 3'te tespit sayısı
41.616'dan 15.734'e kadar düşer.

## Sınırlar

- Eşik **tespit doğruluğu** içindir. `config/detection_threshold.json` iniş kararı eşiği olarak
  (`landing_threshold`) kullanılamaz; onun kaybı farklıdır ve gerçek iniş verisi yoktur.
- Sonuç bu modele ve 1600 piksele aittir. Biri değişirse kalibrasyon yinelenmelidir.
- Aynı test kümesi v2 ve v3 için birer kez kullanıldı. Model ve ayar seçimi doğrulama kümesinde yapıldı.

## Yeniden üretim

```powershell
.venv\Scripts\python scripts/calibrate_detections.py --from-experiment runs/experiments/h1_h2_h4/tespitler.npz --dump data/processed/konformal_tespitler.npz --out-json docs/konformal_gercek.json --out-threshold config/detection_threshold.json
py scripts/plot_risk_curve.py --dump data/processed/konformal_tespitler.npz --out-json docs/risk_cekinme.json --out-png docs/risk_cekinme.png
```
