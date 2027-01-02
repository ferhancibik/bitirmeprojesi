# Rapora girecek sayılar — tek kaynak

**Bu belge neden var.** 1 Ocak 2027'de savunma notlarının, konuşma metninin,
proje durumunun ve demo sayfasının **hepsi aynı eskimiş sayıyı** taşıdığı
görüldü (`mAP50 = 0.589`, eski `yolov10n`'ın doğrulama sonucu). Savunma notu
kullanıcıya açıkça *"Sunumda 0.589 de"* diyordu. Sebep: aynı sayı altı yere
elle kopyalanmıştı ve model değişince biri güncellenmedi.

**Kural: rapora, sunuma veya demoya bir sayı yazmadan önce buraya bak.**
Burada olmayan bir sayı rapora girmez; buradaki bir sayı değişirse **önce
burası** güncellenir, sonra kullanıldığı yerler.

---

## 1. Tespit — sistem modeli

Model: `models/yolo11n_visdrone_v3.pt`, çıkarım 1600 piksel.
Kaynak: `docs/model_olcum_v3.json`. **1 Ocak 2027'de bağımsız olarak yeniden
üretildi** (`runs/degerlendirme/max_det_etkisi.json`), dört hanesine kadar tuttu.

| ölçüt | **resmî test-dev** (1037 görüntü, 49.503 kutu) | doğrulama (548 görüntü) |
|---|---|---|
| mAP50 | **0,6181** | 0,7295 |
| mAP50-95 | **0,3463** | 0,4108 |
| Taşıt mAP50 | **0,8380** | 0,826 |
| İnsan mAP50 | **0,3982** | 0,633 |

> **Hangisini söyle:** **test-dev** olanı. Doğrulama sayısı model seçiminin
> yapıldığı küme üzerinde, yani iyimser yanlı. Aradaki fark (0,7295 → 0,6181)
> yanlılığın büyüklüğüdür ve **söylenmesi güçlü durur.**

**Literatürdeki yeri:** İnsan sınıfı 0,3982 düşük görünür ama beklenen
aralıkta. SF-YOLO (IET Image Processing 2025) YOLOv8n tabanını VisDrone'da
pedestrian %24,1 / People %13,7 veriyor; bizim İnsan sınıfımız o ikisinin
birleşimi. `docs/literatur_kucuk_nesne.md` Tarama 4.

## 2. Gecikme

Uçtan uca (ön işleme + çıkarım + NMS), gerçek test görüntüleri, ısınma atılmış,
`max_det=1000`. Kaynak: `runs/degerlendirme/es_gecikme.json`, `docs/es_gecikme.md`.

**Kesin ölçüm: 2 Ocak 2027, 05:43.** Her kol kendi sürecinde, aralarında
65 °C soğuma kapısı, süreçteki ilk ölçüm için uzatılmış ısınma. Kaynak:
`runs/degerlendirme/es_gecikme_*_kesin.json`.
**Dikkat:** `runs/degerlendirme/es_gecikme.json` artik 2 Ocak 04:00'taki
KIRLI 16 satirlik kosuyu tutuyor; o dosya gecersizdir, `_kesin` dosyalari
kullanilacak.

| | süre | mAP50 |
|---|---|---|
| **33 ms bütçesinin kazananı** (yolo11s @1280) | **26,8 ms** | **0,6201** |
| sistem ayarı (yolo11n @1600) | 23,1 ms | 0,5868 |
| bütçe | 33 ms (30 FPS) | — |
| en iyi doğruluk, bütçe dışı (yolo11m @1600) | 91–133 ms | 0,6530 |

> **33 ms kısıtının bedeli: 0,0329 mAP50.** Bandın (0,0111) yaklaşık üç katı,
> yani gerçek. Bu bir kayıp değil bir *seçim*; sayısını bilmek onu
> savunulabilir kılıyor.
>
> **Sistem ayarı 33 ms'de en iyi DEĞİL.** yolo11s @1280, yolo11n @1600'ü
> +0,0333 ile geçiyor — bandın dışında. Önceki taslaktaki "şu anki seçimimiz
> zaten en iyisi" bulgusu, 16 satırı tek süreçte ölçen kirli bir tablodan
> geliyordu. Düzeltme: `docs/es_gecikme.md` H4–H5.
>
> **yolo11m @1600 süresi tekrarlanmıyor:** üç okuma 140,6 / 91,5 / 133,0 ms.
> 6 GB kartta bu en büyük yapılandırma; bellek baskısı altında zamanlama
> oynuyor. Hiçbir yargı buna dayanmıyor (üç okuma da 1000 ms'nin çok
> altında), ama tek sayı olarak yazılmayacak.

> `docs/es_gecikme.md` tablosundaki mAP50 değerleri **640'ta eğitilmiş kontrol
> kollarıyla** ölçüldü; bölüm 1'deki 0,6181 sistem modelinindir. İkisini
> karıştırma.

## 3. Odometri

| | değer |
|---|---|
| KITTI, sağlıklı | **0,70 m** |
| KITTI, GPS kesintisi | **16,66 m** |
| bilinen yükseklikle ölçek (AB-16 kol B) | 15,14 m → **1,70 m** (8,9×) |

## 4. UAP / UAİ

| | değer |
|---|---|
| UAP mAP50, ince ayar sonrası | **0,896** (öncesi 0,000) |
| UAİ mAP50, ince ayar sonrası | **0,862** (öncesi 0,000) |
| sınıf başına güven eşiği | **0,45** (genel eşik 0,25) |
| eşiğin etkisi: hayalet tespit | 26 → **14** (görüntü 25 → 13) |

> **Dürüstlük notu — bu iki sayı neyi ölçüyor.** 0,896 ve 0,862 **sentetik**
> test kümesinde ölçüldü, yani aynı üretecin ürettiği veride. Üreteç neyi
> çiziyorsa model onu buluyor; sayı üretece bağlılığı ölçüyor, gerçek dünyada
> iniş pisti bulma yeteneğini değil. Gerçek veride ölçmek **mümkün değil** —
> gerçek UAP/UAİ etiketimiz yok.
>
> En kötü hayalet tespit (güven 0,904) eşikten **sağ çıkıyor.** Demo önceden
> kaydedilmiş, doğrulanmış görüntüyle yapılmalı.
> `docs/sinif_basina_esik.md`, `docs/uap_uai_hayalet_tanisi.md`.
>
> **Nedeni 1 Ocak 2027de teşhis edildi:** modelin UAP ve UAİ başlıkları en kaba
> ölçekte birbirinin aynısı (kosinüs benzerliği **0,998**; sağlıklı iki sınıf
> 0,38). İkisi de tek bir şeyi öğrenmiş: *büyük, düz, dikdörtgen alan* — ki bu
> gerçek görüntüde çatı, otopark ve beton sahaya birebir uyuyor. Sentetik
> eğitimde sınıf dengesizliği de 1:55 (65.864 nesnenin yalnız %1,8i UAP/UAİ).

## 5. Güvenilirlik katmanı

| | değer |
|---|---|
| Y1 kanıt vektörü | **13 gösterge**, 3 grup (3 görüntü + 6 geometri + 4 takip) |
| Y2 | konformal risk kontrolü, E[L] ≤ α (Angelopoulos vd. ICLR 2024) |
| güvenilirlik testi | **40** (dört dosya) |

## 6. Kod ve süreç

| | değer |
|---|---|
| geçen birim testi | **285** |
| CI'da koşan (ağır paketsiz) | 269 geçiyor, 12 atlanıyor, **0 hata** |
| kaynak sayısı | 61 (Rapor EK-1) |
| ölçülen gürültü eşiği (2σ) | **0,0111** — bundan küçük fark **sonuç değildir** |

> **0,0111 kuralı.** İki kol arasındaki fark bu eşiğin altındaysa "kazanç"
> denmez. Bu kural uygulandığında yolov9t (−0,0072) ve yolov10n (−0,0064)
> gürültü çıktı; daha önce kazanç sanılıyordu. `docs/ablasyon_veri_model.md`.

---

## 7. Gece ablasyonları (1 Ocak 2027)

Hepsi aynı kontrolde: `ab3_yolo11n_50`, `visdrone_4sinif`, yolo11n.pt, 50 tur,
batch 8, 640 piksel, tohum 42. Doğrulama VisDrone val (548 görüntü).
**Gürültü bandı ±0,0111** (2σ) — altı iyileştirme sayılmaz.

| Kol | mAP50 (son tur) | Kontrolden fark | Yargı |
|---|---|---|---|
| **Kontrol** | **0,5234** | — | — |
| yolo12n | 0,5310 | +0,0076 | gürültü içinde |
| AB-18 NWD → atama | 0,5262 | +0,0028 | gürültü içinde |
| AB-5 (+HERIDAL) | 0,5211 | −0,0023 | gürültü içinde |
| AB-8 NWD → kayıp | 0,5198 | −0,0036 | gürültü içinde |
| AB-21 kopyala-yapıştır | 0,5197 | −0,0037 | gürültü içinde |
| AB-20 uyarlanan ağırlık | 0,5050 | **−0,0184** | **gerçek kayıp** |

> Tablo "son tur" kuralıyla. "En iyi tur" kuralı da aynı yargıyı veriyor
> (kontrol 0,5244; AB-20 −0,0186). Kuralın sonuca göre seçilmediğini
> göstermek için ikisi de `docs/ablasyon_veri_model.md` içinde duruyor.

### Ek veri: gecenin tek kazanan kolu

| HERIDAL test (dağ/kır, 909 parça) | mAP50 | mAP50-95 |
|---|---|---|
| Kontrol (yalnız VisDrone) | 0,1992 | 0,1138 |
| **AB-5 (VisDrone + HERIDAL)** | **0,6599** | **0,3704** |

**+0,4607 — 3,3 kat.** Üstelik VisDrone'daki bedeli sıfır (−0,0023, gürültüde).

> **Bunu söylerken koşulu da söyle:** HERIDAL'in bu sürümünde eğitim/test
> ayrıklığı sonradan sağlandı (benzeyen 168 eğitim görüntüsü atıldı). Sayı o
> temizliğin doğruluğuna bağlı. `docs/ablasyon_veri_model.md`, AB-5.

> **Yöntem notu:** aynı kol VisDrone doğrulamasında −0,0023 ("etkisi yok"),
> HERIDAL testinde +0,4607 ("3,3 kat"). Fark müdahalede değil, **metrik
> seçiminde.** Rapora bu örnekle yazılacak.

Kaynak: `runs/degerlendirme/ab5_heridal_test.json`, her kolun
`logs/train/<ad>/results.csv`.



### AB-5b — dağıtım tarifi (960 px eğitim), 2 Ocak 2027

| Kol | Eğitim çözünürlüğü | Yığın | Son tur | En iyi tur |
|---|---|---|---|---|
| AB-5 | 640 px | 8 | 0,5211 | — |
| **AB-5b** | **960 px** | **4** | **0,6382** | **0,6388** (49. tur) |

Fark +0,1171 (10,5σ). **Uyarı:** iki değişken birden değişti (çözünürlük ve
yığın boyutu); yığın 6 GB bellek kısıtı yüzünden düşürüldü. Değerlendirme
960 pikselde yapıldı; 1600 pikseldeki ölçüm henüz yok.
Kaynak: `logs/train/ab5_dagitim_960/results.csv`.



### AB-23 — Shape-IoU kaybı, 2 Ocak 2027

| Kol | Son tur | En iyi tur |
|---|---|---|
| Kontrol (AB-3 yolo11n) | 0,5234 | 0,5244 |
| **AB-23 Shape-IoU (ω=0,7)** | **0,5251** | **0,5251** (50. tur) |

Fark **+0,0007** (0,06σ) — gürültü bandının (2σ = 0,0111) çok içinde.
**Sonuç kabul edilmiyor:** Shape-IoU bu kurulumda etkisiz. Kayıp fonksiyonunun
gerçekten devreye girdiği doğrulandı (42 200 çağrı sayıldı), yani sonuç
"uygulanmadı" değil, "uygulandı ve fark etmedi" demek.
İkinci deneme: ilk koşu tam 7. turda çökmüştü (bkz. `docs/es_gecikme.md` H3);
aynı tohum ve ayarlarla yeniden başlatılıp 50/50 tamamlandı.
Kaynak: `logs/train/ab23_shapeiou_o0.7-3/results.csv`.


### AB-24 — Soft-NMS sigma taraması, 2 Ocak 2027

| Kol | mAP50 | fark | kutu/görüntü |
|---|---|---|---|
| Sert NMS (kontrol) | 0,6181 | — | 832 |
| σ = 0,5 | 0,2861 | −0,3320 | 571 |
| σ = 1,0 | 0,1944 | −0,4237 | 807 |
| σ = 2,0 | 0,1386 | −0,4795 | 1086 |

Üç σ da yıkıcı; σ büyüdükçe monoton kötüleşiyor. Fark gürültü bandının
(±0,0111) otuz katı. Yama doğrulandı: 1246 çağrı.
Kaynak: `runs/gece_gunlukleri/ab24_sigma_tarama2.log`.

**Dikkat:** 2 Ocak gecesinin ilk, çöken koşusundaki σ=0,5 okuması (0,16615)
`max_det 1500` ile alınmıştı ve buradaki tabloyla **kıyaslanabilir değildir**;
kullanılmayacak.

## Bakım

Bir sayı değiştiğinde güncellenecek yerler:
1. **burası** (önce)
2. `docs/sunum/savunma_notlari.md` — ölçüt tablosu + ezber listesi
3. `docs/sunum/konusma_metni.md` — sahnede söylenen değer
4. `docs/proje_durumu.md` — baştaki uyarı bloğu
5. demo sayfası (`edit_version`) **ve** yerel kopyası
   `C:\Users\ferhan\Desktop\algin-demo\index.html`
6. rapor

Slaytlar (`.pptx`) **değiştirilemiyor**; slayt eski sayıyı gösteriyorsa
savunma notundaki hazır yanıt kullanılır.
