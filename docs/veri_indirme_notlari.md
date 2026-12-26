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

## VisDrone train, val ve test-dev (2026-12-26)

Uc zip ayni Ultralytics aynasindan indirildi, `testzip()` ile dogrulandi, `data/raw/` altina acildi.

| Bolum | Goruntu | Bayt | SHA-256 |
|---|---|---|---|
| train | 6.471 | 1.549.875.511 | `86a77eba93137bfc16e4993860de9245b0675c0dba0d3ab98fb458699e256f84` |
| val | 548 | 81.638.851 | `abeea063037e5d20398837deb11084e652402a34ddf4f207bdf541a6f2a35ef9` |
| test-dev | 1.610 | 311.251.787 | `b28a94b06dfd9e36ce77ff8155fb82b9d2c030f198a76105933bd56c6ea6a68d` |

Ozetler indirilen dosyalardan hesaplandi; kaynakta karsilastirilacak yayimlanmis ozet yoktu.
Etiketler 4 sinifa cevrildi: `data/processed/visdrone_{train,val,testdev}_4class/`.
Bolme: docs/veri_bolunmesi.md.

## UAP/UAI icin ILK sentetik veri seti (2026-12-15)

VisDrone/UAVDT/Mid-Air'de UAP/UAI icin KARSILIK YOKTUR (asagida). Resmi
2026 TEKNOFEST Teknik Sartnamesi (bolum 2.1.2, s. 13) bunu dogruluyor:
"Yarışmada kullanılacak olan UAP ve UAİ görüntüleri örnek veri seti
olarak yarışmacılarla paylaşılacaktır" - yani resmi ornek veri heniz
(bu oturumda, genel kullanima acik olarak) elimizde degil. Sartnamenin
PDF'i de (indirilip pypdf ile metni/gomulu gorselleri cikarilarak
incelendi) ve TEKNOFEST'in resmi protokol deposu
(github.com/TEKNOFEST-YARISMALAR/havacilikta-yapay-zeka-yarismasi)
kontrol edildi - depoda henuz ayri bir "ornek veri seti" klasoru yok
(sadece baglanti arayuzu kodu + kamera kalibrasyonu + tanitim
gif'leri var), ama bu gif'lerden ("nesne tespiti.gif") GERCEK demo
karelerinde UAP/UAI isaretlerinin (acik mavi "UAP" ve kirmizi "UAI"
daireleri) goruntude nasil gorundugu dogrulandi.

Gereksinim raporunun onerdigi yontem uygulandi ("Baslangicta 500-1.000
temsili kare hedeflenecek; gercek ve yapay eklenen ornekler AYRI
TUTULACAKTIR" - bolum 5): `scripts/generate_synthetic_uap_uai.py`,
sartnamenin Sekil 7/8 diyagramlarindan BIREBIR renk ornegi alinarak
(UAP: RGB(136,208,241) acik mavi + beyaz "UAP" yazisi; UAI: RGB(231,35,39)
kirmizi + beyaz "UAI" yazisi, her ikisi de sartnamedeki 4,5 metre
capinda daire) bir isaret sablonu olusturur ve bunu GERCEK VisDrone-val
arka plan goruntulerine rastgele konum/olcek/aciyla yapistirir.
`landing_status` (uygun/degil), sartname kuraliyla BIREBIR ayni mantikla
hesaplanir: isaretin alani VisDrone'un gercek Tasit/Insan kutularindan
biriyle kesisiyorsa 0 (uygun degil), degilse 1 (uygun).

Ilk calistirmada **80 goruntu** uretildi (64 train/16 val, 39 UAP/41 UAI,
18 uygun/62 uygun degil - VisDrone arka planlari sehir ici/yogun oldugu
icin "uygun degil" orani fazla cikti, bu beklenen bir durum).
Cikti: `data/processed/synthetic_uap_uai/` (images/labels YOLO formati +
manifest.jsonl ile landing_status GT). Ornekler: docs/ornek_sentetik_uap_uygun.jpg,
docs/ornek_sentetik_uai_uygun_degil.jpg.

**ONEMLI SINIRLAMA:** Bu veri SENTETIKTIR - gercek TEKNOFEST goruntusu
DEGILDIR (isaretlerin gercek kumas/baski dokusu, golge, perspektif
bozulmasi yoktur; sadece duz bir daire+yazi yapistirilmistir). Resmi
ornek veri seti elde edilirse (takim kaydi/organizasyon uzerinden)
BUNUNLA DEGISTIRILMELI veya birlikte kullanilmalidir - sentetik ve
gercek veri gereksinim raporu geregi AYRI etiketli tutulmalidir
(`manifest.jsonl`'deki `"synthetic": true` alani bunun icin).

## Henuz indirilmeyen / kullanici onayi bekleyen kaynaklar

| Kaynak | Yaklasik boyut (resmi depo) | Not |
|---|---|---|
| UAVDT | ~ birkac GB | Video karelerinden olusur, hareket/takim gorevleri icin |
| Mid-Air | Secilen ucus sayisina bagli, 420.000+ karelik tam kume COK BUYUK; **birkac ucus secmek yeterli ve onerilir** | midair.ulg.ac.be — odometri (FR_013/014) icin gerekli, VisDrone bunu karsilamiyor |
| LLVIP | ~ birkac GB (30.976 goruntu) | github.com/bupt-ai-cz/LLVIP |
| University-1652 | Veri talebi gerektirir (basvuru formu) | github.com/layumi/University1652-Baseline |
| UAP/UAI (inis alani) ornekleri | Ilk SENTETIK veri uretildi (80 goruntu, yukarida) - gercek TEKNOFEST ornek verisi hala YOK | Resmi veri seti takim kaydi uzerinden paylasilinca BUNUNLA DEGISTIRILMELI/BIRLESTIRILMELI |

## Onerilen siradaki sonraki adim

VisDrone-val ile ilk uctan uca tespit denemesi yapildiktan sonra:
1. Odometri/hareket gorevleri icin video/ardisik-kare veri (Mid-Air'den
   2-3 ucus VEYA UAVDT'den kucuk bir alt kume) indirilmeli - bu, VisDrone-val'in
   KARSILAMADIGI bosluk.
2. ~~`review_needed.jsonl` (7.750 bicycle/motor/tricycle kaydi) icin
   Tasit/Insan/yok sayma karari verilmeli.~~ COZULDU (yukarida) - ama
   modelin bu yeni etiketlerle YENIDEN EGITILMESI hala gerekiyor.
3. ~~UAP/UAI (inis alani) sinifi icin VisDrone/Mid-Air'de hic karsilik yok~~
   ILK SENTETIK VERI URETILDI (yukarida, 80 goruntu) - resmi TEKNOFEST
   ornek veri seti takim kaydi uzerinden paylasilinca bununla
   degistirilmeli/birlestirilmeli, ve bu sentetik set daha fazla
   goruntuyle (500-1000 hedefine dogru) genisletilebilir.
4. Her indirmeden sonra `scripts/setup_check.py` ile toplam disk
   kullanimini NFR_005'teki 50 GB hedefine karsi kontrol edin.
