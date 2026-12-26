# Konformal çekinme katmanı (Y2) ve doğrulaması

Kod: `src/uav_perception/reliability/conformal.py`. Üretim: `py scripts/validate_conformal.py`
(α = 0,10, 1.000 tekrar, tohum 42).

**Bu sayılar sentetik veriden gelir.** Yöntemin ve kodun doğru çalıştığını gösterir,
gerçek uçuş başarısı değildir.
Gerçek VisDrone sonucu: [konformal_gercek.md](konformal_gercek.md).

Kural: puan eşikten büyükse karar verilir, değilse çekinilir. Kontrol edilen risk, bütün
örnekler içinde "karar verildi ve karar yanlıştı" oranıdır.

## 1. Bağımsız örnekler

| Yöntem | Ortalama risk | Standart hata | Ortalama ≤ α | Tek koşuda α'yı aşma | Çekinme |
|---|---|---|---|---|---|
| Sabit eşik 0,5 | 0,0850 | 0,0001 | evet | %0 | %50 |
| Ayarlanmış eşik (n=30) | 0,1314 | 0,0019 | **hayır** | %66 | %41 |
| Konformal (n=30) | 0,0991 | 0,0017 | evet | %44 | %49 |
| Konformal (n=300) | 0,1008 | 0,0006 | evet | %50 | %46 |

"Ortalama ≤ α" sütunu iki standart hata payı bırakır; n=300 satırı (0,1008) bu payın içindedir.
Sabit eşik burada tutuyor, ama bu verinin seçimiyle ilgilidir: hedef α değişince eşik değişmez.

![Risk dağılımları](konformal_dogrulama.png)

## 2. Kanıt notuna göre gruplar

| Yöntem | İYİ | ORTA | ZAYIF |
|---|---|---|---|
| Tek eşik | 0,0385 | **0,1295** | **0,3000** |
| Gruba koşullu (Mondrian) | 0,0982 | 0,0971 | 0,0935 |

Tek eşik ortalamada tutsa bile ZAYIF karelerde riski hedefin üç katına çıkarıyor.
Kanıt vektörünün katmana katkısı budur.

## 3. Aynı uçuşun benzer kareleri

| Yöntem | Ortalama risk | Tek koşuda α'yı aşma |
|---|---|---|
| Kare düzeyi (600 kare bağımsız sanılır) | **0,1493** | %66 |
| Uçuş düzeyi (12 uçuş) | 0,0756 | %28 |

Kareler tek tek sayılırsa garanti bozulur. `calibrate(..., units=uçuş_kimliği)` kullanılmalıdır.
Bedeli veridir: α = 0,10 için **grup başına en az 9 uçuş**, α = 0,05 için en az 19 uçuş gerekir.
Daha azında katman her zaman çekinir.

## 4. Koşul değişirse

| Koşul | Ortalama risk |
|---|---|
| Kalibrasyonla aynı | 0,0995 |
| Bozulmuş (ör. sis) | **0,2485** |

Garanti, kalibrasyonda görülmeyen koşullara taşınmaz. Raporda bu sınır açıkça yazılmalıdır.

## Raporda doğru ifade

- Doğru: "Beklenen hatalı karar oranı en çok α."
- Yanlış: "Her uçuşta hata α'nın altında." Tek koşuların yaklaşık yarısı α'yı biraz aşar.
- Yanlış: "Verilen kararların en çok α kadarı hatalı." Bu seçici risktir ve garanti altında
  değildir. `evaluate` iki değeri ayrı raporlar.

## Hatta bağlantı

`SessionRunner(landing_threshold=Threshold.load(...))` verilirse kanıtı yetersiz "inilebilir"
kararı İNİLEMEZ'e çevrilir, çünkü resmî protokolde "karar yok" değeri yoktur. Çekinme sayısı
veritabanında ayrıca tutulur. Eşik verilmezse davranış değişmez. Gerçek iniş
verisi olmadığı için hazır iniş eşiği yoktur; `config/detection_threshold.json` yalnızca tespitler içindir.
