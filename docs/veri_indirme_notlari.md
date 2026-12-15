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
  **38.759 etiketin tamami Tasit/Insan'a donusturuldu**
  (pedestrian/people->Insan; car/van/truck/bus/bicycle/motor/tricycle/
  awning-tricycle->Tasit - bicycle/motor/tricycle/awning-tricycle'in
  Tasit'e dahil edilmesi 2026-12-15'te resmi 2026 TEKNOFEST Teknik
  Sartnamesi 2.1.1 okunarak KESINLESTIRILDI, asagiya bakin)
  `data/processed/visdrone_val_4class/labels_4class.json` altinda.
  Toplam 38.759 kutu - VisDrone'un resmi val seti kutu sayisiyla
  (38.759) BIREBIR ORTUSUYOR, donusumde veri kaybi/cift sayim olmadigini
  dogrular.
- **ONEMLI SINIRLAMA**: VisDrone-DET statik goruntulerden olusur (video
  degil) - bu nedenle SADECE nesne tespiti (FR_005/006) icin kullanilabilir;
  hareket durumu (FR_008/009), inis alani zamansal dogrulama (FR_011) ve
  odometri (FR_013/014) gorevleri video/ardisik kare gerektirir, bu alt
  kume bunlari KARSILAMAZ. UAP/UAI sinifi icin de VisDrone'da karsilik
  yoktur (asagida).
- **COZULDU (2026-12-15):** bicycle/motor/tricycle/awning-tricycle
  (eskiden `review_needed.jsonl`'de bekleyen 7.750 kayit) icin karar
  resmi kaynaktan verildi. 2026 TEKNOFEST Havacilikta Yapay Zeka
  Yarismasi Teknik Sartnamesi, bolum 2.1.1 ("Taşıt ve İnsan Tespiti"),
  s. 11-12:
  > "Bisiklet ve motosiklet sürücüleri 'insan' olarak etiketlenmemelidir.
  > Taşıt ve sürücüsü bir bütün olarak sadece 'taşıt' etiketi ile
  > etiketlenmelidir."

  Ayrica "Motosikletler" sartnamede acikca "motorlu karayolu taşıtları"
  altinda Tasit olarak listeleniyor. Sartname tricycle/awning-tricycle'i
  ayri adlandirmaz, ama 4 sinif semasi (Tasit/Insan/UAP/UAI) tam
  kapsayici oldugundan ve bir tricycle acikca Insan/UAP/UAI olamayacagindan,
  ayni ilke (surucu+arac=tek "taşıt" etiketi) geregi tricycle/awning-tricycle
  de Tasit kabul edildi. Kaynak PDF:
  https://cdn.teknofest.org/media/upload/userFormUpload/2026_HAVACILIKTA_YAPAY_ZEKA_TEKNIK_SARTNAME_TR_v1_2026_04_20_QotGO.pdf
  `scripts/convert_visdrone_labels.py` buna gore guncellendi,
  `review_needed.jsonl` artik uretilmiyor (tum etiketler dogrudan
  `labels_4class.json`'da).

  **ONEMLI - henuz yapilmadi:** Su anda yerel pipeline'da kullanilan
  egitilmis model (`models/yolov10n.pt`, Colab'da train+val ile egitildi)
  bu duzeltmeden ONCE hazirlanan etiketlerle egitildi - yani bicycle/
  motor/tricycle/awning-tricycle kutulari o egitimde HIC YOKTU (ne Tasit
  ne baska bir sinif olarak). Model bu nesne turlerini muhtemelen hic
  gormedi/ogrenmedi. Dogru/tam bir model icin VisDrone train+val
  Colab'da bu YENI script ile yeniden donusturulup egitim TEKRARLANMALIDIR
  (bkz. docs/proje_durumu.md "Sonraki adimlar").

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
2. ~~`review_needed.jsonl` (7.750 bicycle/motor/tricycle kaydi) icin
   Tasit/Insan/yok sayma karari verilmeli.~~ COZULDU (yukarida) - ama
   modelin bu yeni etiketlerle YENIDEN EGITILMESI hala gerekiyor.
3. UAP/UAI (inis alani) sinifi icin VisDrone/Mid-Air'de hic karsilik yok;
   bu resmi TEKNOFEST ornek verisi veya elle etiketleme gerektirir.
4. Her indirmeden sonra `scripts/setup_check.py` ile toplam disk
   kullanimini NFR_005'teki 50 GB hedefine karsi kontrol edin.
