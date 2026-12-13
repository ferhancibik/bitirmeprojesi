# Veri Indirme Notlari (NFR_005: 50 GB gelistirme veri butcesi)

## Su ana kadar indirilen (kullanici onayiyla, 2026-12-11)

**VisDrone2019-DET-val** (548 goruntu + etiket, ~78 MB) indirildi.
- Kaynak: Ultralytics'in GitHub Releases aynasi
  (github.com/ultralytics/assets/releases/download/v0.0.0/VisDrone2019-DET-val.zip),
  resmi VisDrone deposundaki Google Drive linki o sirada indirme kotasini
  asmisti (cok talep gormus herkese acik link - gecici bir durum, daha
  sonra tekrar denenebilir).
- Konum: `data/raw/VisDrone2019-DET-val/` (git'e girmez, `.gitignore`'da).
- Zip butunlugu `zipfile.testzip()` ile dogrulandi, 548 goruntu/548 etiket
  dosyasi birbirine denk geldi.
- `scripts/convert_visdrone_labels.py` ile 4 sinifli semaya cevrildi:
  **31.009 dogrudan donusturulen** (pedestrian/people->Insan,
  car/van/truck/bus->Tasit), **7.750 elle inceleme gereken**
  (bicycle/tricycle/awning-tricycle/motor) `data/processed/visdrone_val_4class/`
  altinda. Toplam 38.759 kutu - VisDrone'un resmi val seti kutu sayisiyla
  (38.759) BIREBIR ORTUSUYOR, donusumde veri kaybi/cift sayim olmadigini
  dogrular.
- **ONEMLI SINIRLAMA**: VisDrone-DET statik goruntulerden olusur (video
  degil) - bu nedenle SADECE nesne tespiti (FR_005/006) icin kullanilabilir;
  hareket durumu (FR_008/009), inis alani zamansal dogrulama (FR_011) ve
  odometri (FR_013/014) gorevleri video/ardisik kare gerektirir, bu alt
  kume bunlari KARSILAMAZ. UAP/UAI sinifi icin de VisDrone'da karsilik
  yoktur (asagida).
- `review_needed.jsonl` icindeki 7.750 kayit (bicycle/motor/tricycle) icin
  karar HENUZ VERILMEDI - gereksinim raporu bu kategorilerin otomatik
  donusturulmemesini, surucu/yarisma tanimina gore elle incelenmesini
  istiyor. Bu, sizin (veya danismaninizin) karar vermesi gereken bir nokta.

## Henuz indirilmeyen / kullanici onayi bekleyen kaynaklar

| Kaynak | Yaklasik boyut (resmi depo) | Not |
|---|---|---|
| VisDrone train seti | ~1.44 GB | val'e ek olarak; gercek egitim icin gerekecek |
| UAVDT | ~ birkac GB | Video karelerinden olusur, hareket/takim gorevleri icin |
| Mid-Air | Secilen ucus sayisina bagli, 420.000+ karelik tam kume COK BUYUK; **birkac ucus secmek yeterli ve onerilir** | midair.ulg.ac.be — odometri (FR_013/014) icin gerekli, VisDrone bunu karsilamiyor |
| LLVIP | ~ birkac GB (30.976 goruntu) | github.com/bupt-ai-cz/LLVIP |
| University-1652 | Veri talebi gerektirir (basvuru formu) | github.com/layumi/University1652-Baseline |
| UAP/UAI (inis alani) ornekleri | Yok - VisDrone/Mid-Air'de karsilik yok | Resmi TEKNOFEST ornek veri seti veya elle toplanmis/etiketlenmis goruntu gerekir |

## Onerilen siradaki sonraki adim

VisDrone-val ile ilk uctan uca tespit denemesi yapildiktan sonra:
1. Odometri/hareket gorevleri icin video/ardisik-kare veri (Mid-Air'den
   2-3 ucus VEYA UAVDT'den kucuk bir alt kume) indirilmeli - bu, VisDrone-val'in
   KARSILAMADIGI bosluk.
2. `review_needed.jsonl` (7.750 bicycle/motor/tricycle kaydi) icin
   Tasit/Insan/yok sayma karari verilmeli.
3. UAP/UAI (inis alani) sinifi icin VisDrone/Mid-Air'de hic karsilik yok;
   bu resmi TEKNOFEST ornek verisi veya elle etiketleme gerektirir.
4. Her indirmeden sonra `scripts/setup_check.py` ile toplam disk
   kullanimini NFR_005'teki 50 GB hedefine karsi kontrol edin.
