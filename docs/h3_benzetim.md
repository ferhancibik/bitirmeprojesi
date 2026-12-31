# H3: Konum kesintisi — 12 bağımsız İHA uçuşu

Vize raporunun H3 hipotezi: *konum bilgisi kesildiğinde hata kesinti süresiyle
birlikte artar.* Raporun istediği ölçüt kesintide **ortalama Öklid hatası +
RMSE**, istediği istatistik ise **eşli bootstrap**.

Bu koşu o şartları karşılıyor. Önceki KITTI koşusu (`experiment_h3.py`,
bu belgede **D3**; bkz. [hipotez_eslemesi.md](hipotez_eslemesi.md)) tek bir
araç dizisinde yapılmıştı ve betiği kendi başlığında *"İHA uçuşu yerine
geçmez"* diyordu.

| | D3 (KITTI) | **H3 (bu koşu)** |
|---|---|---|
| Veri | tek araç dizisi | **12 bağımsız İHA uçuşu** (K4) |
| Örtüşme | parçalar örtüşüyor | ortalama ikili **%0,3** |
| Kamera | ileri bakan | aşağı bakan (nadir) |
| İstatistik | betimsel | eşli bootstrap, **%98,75 GA** |

Kurulum: 12 uçuş × 5 kesinti başlangıcı × 3 kol. Her uçuşun kendi değeri, o
uçuştaki beş kesintinin ortancası; tablodaki değer 12 uçuşun ortancası.
Güven düzeyi %98,75, çünkü dört hipotez için Bonferroni düzeltmesi
(α = 0,05/4 = 0,0125) raporun taahhüdü.

## Sonuç

| Kesinti | Taban (Essential) | Yükseklikten ölçek | **Düzlemsel (homografi)** |
|---|---|---|---|
| 1 sn | 4,66 | 4,75 | **0,33** |
| 2 sn | 7,08 | 6,84 | **0,56** |
| 3 sn | 9,17 | 7,90 | **0,75** |
| 4 sn | 10,87 | 9,99 | **1,10** |
| 5 sn | 11,52 | 12,38 | **1,50** |
| 6 sn | 13,27 | 13,70 | **1,73** |

Birim: metre, ortanca Öklid hatası. RMSE değerleri
`runs/experiments/h3_sim/sonuc.json` içinde kol başına ayrı duruyor.
Grafik: `docs/hipotez_h3_sim.png`.

**H3 doğrulandı.** Üç kolun üçünde de Spearman(süre, hata) = 1,0 — hata
kesinti süresiyle tek yönlü artıyor.

## Eşli bootstrap (n = 12, %98,75 GA, 5.000 tekrar)

| Karşılaştırma | 6 sn'de fark | %98,75 GA | Anlamlı |
|---|---|---|---|
| Taban − Yükseklikten ölçek | −3,94 m | [−13,04, +1,37] | **hayır** |
| Yükseklikten ölçek − Düzlemsel | +13,56 m | [+7,33, +22,20] | evet |
| Taban − Düzlemsel | +9,62 m | [+6,53, +12,81] | evet |

## Üç bulgu

**1. Düzlemsel yöntem 6 saniyelik kesintide hatayı 13,3 m'den 1,73 m'ye
indiriyor** — %87 azalma, 12 bağımsız uçuşta Bonferroni düzeltmeli %98,75
düzeyinde anlamlı. Hipotezin kendisi değil ama projenin en güçlü sayısal
sonucu bu.

**2. Projenin mevcut ölçek kurtarma kolu nadir veride işe yaramıyor.**
Taban ile "yükseklikten ölçek" arasındaki fark anlamlı değil; güven aralığı
sıfırı içeriyor ([−13,04, +1,37]) ve 5–6 saniyede yön bile değiştiriyor.
Bu rahatsız edici bir sonuç, çünkü o kol KITTI'de işe yarıyordu. Nedeni
3. maddede.

**3. Nedeni: Essential Matrix düz arazide dejenere.** Ölçüldü:
homografi iç nokta oranı %99,4–%99,9 (sahne tek düzlem) ve İHA sabit hızla
düz uçarken tahmin edilen hareket yönü kareden kareye ortanca **81 derece**
oynuyor. Bütün noktalar tek düzlemdeyken Essential Matrix tek çözüm vermez
(Hartley & Zisserman, 11.9). KITTI'de çalışması normaldir — orada bina,
direk, ağaç vardır. Ölçek kurtarma o bozuk yöne uygulandığı için düzeltmiyor,
sadece yanlış yönü ölçekliyor.

Ayrıntı: [planar_odometry.py](../src/uav_perception/odometry/planar_odometry.py)

## Duran sınırlar

- **Benzetim**, gerçek uçuş değil. Zemin dokusu gerçek VisDrone karelerinden,
  ama kareler eğik çekim; doku görünüm gerçekçiliği sağlar, **geometrik
  gerçekçilik iddiası taşımaz**.
- Yerçekimi kapalı, uçuş dinamiği benzetilmiyor; gövde hız komutuyla sürülüyor.
- Zemin **tam düzlem**. Gerçek arazide eğim ve yükselti vardır; düzlemsel
  yöntemin üstünlüğü orada bu kadar büyük olmayabilir. Tersi de doğru: taban
  yöntem orada bu kadar kötü olmayabilir.
- Yükseklik, kesintinin **başladığı andaki** değerden alınıyor. Gerçek sistemde
  de VO kesinti anında bilinen son yüksekliği kullanır; kesinti sırasında
  yükseklik değişirse ölçek kayar. Yükseklik değişimi senaryosundaki dört uçuş
  bu etkiyi içeriyor.

## Yeniden üretim

```
py -I scripts/experiment_h3_sim.py --config config/experiments/h3_sim.yaml \
    --out runs/experiments/h3_sim/sonuc.json --plot docs/hipotez_h3_sim.png
```

Uçuş kayıtları depoda değil (~1,2 GB); `scripts/k4_tum_ucuslar.sh` ile
yeniden üretiliyor. Her uçuşun `gercek_konum.csv`, `kamera.json` ve
`ucus.json` dosyaları depoda.
