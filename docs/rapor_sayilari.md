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

| | süre | mAP50 |
|---|---|---|
| **sistem ayarı** (yolo11n @1600) | **23,2 ms** | 0,5868 |
| bütçe | 33 ms (30 FPS) | — |
| en iyi doğruluk, bütçe dışı (yolo11m @1600) | ~156 ms | 0,6530 |

> **33 ms kısıtının bedeli: ~0,066 mAP50.** Elde edilebilir en yüksek doğruluk
> 0,6530 ama bütçenin 4,7 katında. Bu bir kayıp değil bir *seçim*; sayısını
> bilmek onu savunulabilir kılıyor.
>
> `yolo11s` ve `yolo11m` satırlarının **süreleri güvenilmez** (ölçüm sırasında
> makinede başka iş vardı); doğruluk değerleri güvenilir. `docs/es_gecikme.md` H2.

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

> **Dürüstlük notu:** yalnız sentetik veriyle eğitildi. En kötü hayalet tespit
> (güven 0,904) eşikten **sağ çıkıyor.** Demo önceden kaydedilmiş, doğrulanmış
> görüntüyle yapılmalı. `docs/sinif_basina_esik.md`.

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
