# Konformal katman: gerçek veri sonucu (B3)

Model `yolo11n_visdrone_v2.pt`, VisDrone test-dev. Eşik calib'den (573 görüntü, 30 dizi) türetildi,
test'te (1.037 görüntü, 31 dizi) ölçüldü. α = 0,10, güven tabanı 0,25, IoU 0,5 ve birim = çekim
dizisi, ölçümden önce sabitlendi. Aynı komut ikinci kez koşuldu, çıktı birebir aynı çıktı.

**Risk:** dizi ortalamasıyla, bütün tespitler içinde "kabul edildi ve yanlıştı" oranı.
**Seçici risk:** yalnızca kabul edilen tespitlerdeki hata oranı; garanti altında değildir.

## Temiz test

| Yöntem | Grup | Dizi | Risk | Seçici risk | Çekinme |
|---|---|---|---|---|---|
| Eşiksiz | hepsi | 31 | 0,279 | 0,261 | %0 |
| Tek eşik (0,413) | hepsi | 31 | **0,098** | 0,123 | %31 |
| | İYİ | 30 | 0,099 | 0,123 | %32 |
| | ORTA | 13 | 0,076 | 0,123 | %25 |
| | ZAYIF | 9 | 0,091 | 0,130 | %26 |
| Mondrian | hepsi | 31 | 0,091 | 0,127 | %40 |
| | İYİ (eşik 0,406) | 30 | **0,103** | 0,127 | %31 |
| | ORTA, ZAYIF | 13, 9 | 0 | yok | %100 |

- α = 0,10'da tek eşik hedefin altındadır, ama payı yoktur: %95 aralık 0,081–0,116.
- Mondrian ORTA ve ZAYIF'ta **hiç karar vermez**: calib'de bu gruplarda 5 ve 6 dizi vardır, en az 9
  gerekir. "Risk 0" başarı değil, veri yetersizliğidir. "ZAYIF grubunda garanti tutuyor" ölçütü
  gerçek veride anlamlı biçimde sınanamadı.
- Sentetik deneyde Mondrian'ın tek eşiğe açık üstünlüğü vardı; bu veride görülmedi.

## Risk–çekinme eğrisi

![Risk ve çekinme](risk_cekinme.png)

| α | Test riski | %95 aralık | Çekinme |
|---|---|---|---|
| 0,06 | 0,038 | 0,030–0,049 | %49 |
| 0,08 | 0,069 | 0,056–0,083 | %39 |
| 0,10 | 0,098 | 0,081–0,116 | %31 |
| 0,14 | **0,153** | 0,132–0,175 | %20 |
| 0,20 | **0,237** | 0,210–0,266 | %7 |

**α = 0,12 ile 0,26 arasında ölçülen risk hedefi aşıyor.** Test dizileri calib dizilerinden zor
çıktı: eşiksiz hata 0,279'a karşı 0,219 (permütasyon sınaması p ≈ 0,009). Diziler rastgele
atandığı için bu, elimizdeki tek bölmenin şanssızlığıyla açıklanabilir, fakat başka bir sebep de
dışlanmış değildir.

Yöntemin garantisi ortalama içindir. Bunu görmek için 61 dizi 1.000 kez yeniden bölündü:

| α | Ortalama risk | Hedefi aşan bölme |
|---|---|---|
| 0,05 | 0,019 | %0 |
| 0,10 | 0,071 | %0,7 |
| 0,20 | 0,175 | %9 |

Ortalamada garanti tutuyor. Bu ek inceleme ana sonuçlar görüldükten sonra yapıldı; eşik seçmek için
kullanılmadı. Bölme de sonuca bakılarak değiştirilmedi.

## Bozulmuş test (seviye 3, kalibrasyon temiz görüntüyle)

| Bozulma | Eşiksiz risk | Tek eşik risk | Tek eşik çekinme | Mondrian çekinme |
|---|---|---|---|---|
| Odak bulanıklığı | 0,195 | 0,071 | %27 | %100 |
| Hareket bulanıklığı | 0,289 | **0,113** | %32 | %100 |
| Gürültü | 0,255 | 0,056 | %38 | %100 |
| Düşük ışık | 0,238 | 0,074 | %32 | %100 |
| JPEG | 0,269 | 0,089 | %33 | %79 |
| Sis | 0,250 | 0,079 | %34 | %64 |

Tek eşik yalnızca hareket bulanıklığında hedefi aştı. **Bu, modelin bozuk görüntüde iyi çalıştığını
göstermez:** kayıp yalnızca yanlış tespiti sayar, kaçırılan nesneyi saymaz. Bozulmada tespit sayısı
32.252'den 17.301'e kadar düşer. Kaçırma, H1 deneyinde mAP ile ölçülmelidir.

## Sınırlar

- Eşik **tespit doğruluğu** içindir. `config/detection_threshold.json` iniş kararı eşiği olarak
  (`landing_threshold`) kullanılamaz; onun kaybı farklıdır ve gerçek iniş verisi yoktur.
- Sonuç bu modele aittir. Model değişirse kalibrasyon yinelenmelidir.
- Test artık bir kez kullanıldı. A3/A4 seçimleri doğrulama kümesinde yapılmalıdır.

## Yeniden üretim

```powershell
.venv\Scripts\python scripts/calibrate_detections.py --model models/yolo11n_visdrone_v2.pt --device 0 --dump data/processed/konformal_tespitler.npz --out-json docs/konformal_gercek.json --out-threshold config/detection_threshold.json
py scripts/plot_risk_curve.py --dump data/processed/konformal_tespitler.npz --out-json docs/risk_cekinme.json --out-png docs/risk_cekinme.png
```
