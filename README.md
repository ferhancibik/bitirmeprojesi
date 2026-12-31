# Hava Araci Goruntulerinden Cok Gorevli Algilama ve Konum Kestirimi

[![testler](https://github.com/ferhancibik/bitirmeprojesi/actions/workflows/test.yml/badge.svg)](https://github.com/ferhancibik/bitirmeprojesi/actions/workflows/test.yml)

Isparta Uygulamali Bilimler Universitesi, Bilgisayar Muhendisligi
Bitirme Projesi - Ferhan Cibik (2312721038), 2026-2027 Guz Donemi.
Danisman: Dr. Ogr. Uyesi Gamzepelin Aksoy.

Teknik kapsam, **TEKNOFEST Havacilikta Yapay Zeka Yarismasi** gorevlerine
dayanir: asagi bakan kamera goruntulerinden (1) nesne tespiti [Insan,
Tasit, UAP, UAI], (2) tasit hareketi analizi, (3) inis alani uygunlugu,
(4) konum kesintisinde gorsel konum kestirimi, (5) referans nesne
eslestirme. Gereksinimler `ferhancibik_2312721038_bitirme_gereksinim_raporu.pdf`
(FC-GR-01) dosyasindaki FR_001-021 / NFR_001-010 ile birebir izlenebilirdir;
asagidaki her modulun docstring'i ilgili gereksinim ID'sine atif yapar.

## Mimari

```
src/uav_perception/
  schema.py            Ortak veri yapisi + resmi protokol (pydantic)
  db.py                 SQLite semasi (Oturum/Kare/Gozlem/Konum/Referans/Eslesme/Deney)
  quality.py            FR_004 goruntu kontrolu (bulaniklik, tekrar, hata yonetimi)
  io/
    local_reader.py      FR_002-003 yerel kare okuyucu
    session_simulator.py Yerel sunucu benzetimi (gercek sunucu kurallariyla)
    teknofest_client.py  Resmi TEKNOFEST protokolu (auth/frames/translation/
                          reference/prediction) - kod uzerinden dogrulandi
  detection/
    detector.py           FR_005 YOLO sarmalayici (4 sinif) - agirlik GEREKIR
  tracking/
    tracker.py            FR_007 ByteTrack (supervision) - sadece Tasit
    motion_compensation.py FR_008 arka plan homografisi (ORB+RANSAC)
    motion_status.py       FR_009 hareket durumu (telafili yer degistirme)
  landing/
    suitability.py         FR_010-012 gorunurluk + engel + zamansal tutarlilik
  odometry/
    visual_odometry.py     FR_013-015 TABAN SURUM (bkz. docs/odometry_notes.md)
    alignment.py            FR_014 Umeyama benzerlik hizalamasi
  reference_matching/
    sift_matcher.py         FR_016-018 SIFT+RANSAC eslestirme/reddetme
  pipeline/
    output_schema.py        FR_019 protokol dogrulamasi
    session_runner.py        Butun moduller BURADA birlesir
  evaluation/
    metrics.py               mAP, makro F1, Oklid hatasi, bootstrap+Bonferroni
    experiment_log.py        FR_020 deney/katki kaydi
```

## Kurulum

```powershell
# Python 3.12 (bu oturumda winget ile kuruldu) + torch (CPU, yerel GPU kurulumu
# yavas/kesintili baglantida saatler surebiliyor - egitim zaten Colab'da yapiliyor)
C:\Users\ferhan\AppData\Local\Programs\Python\Python312\python.exe -m pip install torch torchvision
C:\Users\ferhan\AppData\Local\Programs\Python\Python312\python.exe -m pip install -r requirements.txt

# Kurulumu dogrula (NFR_001/005/009)
python scripts/setup_check.py
```

## Veri ve model egitimi

VisDrone2019-DET (548 val + 6471 train goruntu) indirildi ve 4 sinifli
semaya (`Tasit`, `Insan`) cevrildi - ayrintilar `docs/veri_indirme_notlari.md`.
Egitim, yerel baglantinin kararsizligi nedeniyle **Google Colab** (ucretsiz
T4 GPU) uzerinde yapiliyor:

1. `scripts/convert_visdrone_labels.py` - VisDrone etiketlerini 4 sinifa cevirir
2. `scripts/prepare_yolo_dataset_real.py` - resmi train/val ayrimini koruyarak
   YOLO egitim formatina (`images/`, `labels/`, `dataset.yaml`) cevirir
3. `!yolo detect train data=.../dataset.yaml model=yolo11n.pt ...` - Colab'da egitim
4. Egitilen `best.pt` indirilip `models/yolov10n.pt` olarak yerlestirilir

Guncel model (2026-12-26) yerel GPU'da `scripts/train_detector.py` ile egitildi:
`models/yolo11n_visdrone_v3.pt`, 1600 piksel. Sonuclar: `docs/insan_tespiti_deneyleri.md`.

`scripts/prepare_yolo_dataset.py` (tek VisDrone-val alt kumesinden kendi
ic train/val ayrimini yapan kucuk "smoke test" versiyonu) ilk boru hattini
dogrulamak icin kullanildi; gercek egitim icin `_real` sonekli script
kullanilir.

## Hemen Deneme (gercek veri OLMADAN)

```powershell
python scripts/make_demo_session.py          # sentetik 30 karelik oturum uretir
python scripts/run_local_session.py --session demo --detector none
```

Bu, tespit modeli olmadan (bos tespit donen sahte detektorle) kamera
telafisi, inis uygunlugu iskeletini, odometriyi ve cikti dogrulamasini
uctan uca calistirir; `logs/session_demo.jsonl` uretir.

## Testler

```powershell
python -m pytest
```

Yazilan testler (tests/) torch/ultralytics GEREKTIRMEZ (yalnizca opencv,
numpy, pydantic, sqlalchemy) - bu yuzden agir ML kurulumu tamamlanmadan
da calistirilabilir ve calistirilmalidir.

## Bu oturumda tamamlanan (calisan, test edilmis kod)

- Ortak veri semasi + resmi TEKNOFEST protokol modelleri (`schema.py`)
- SQLite veritabani semasi (`db.py`)
- FR_004 goruntu kontrolu + hata yonetimi (`quality.py`)
- FR_002-003 yerel okuyucu + yerel sunucu benzetimi
- Resmi TEKNOFEST istemcisi (`teknofest_client.py`) - **gercek sunucuya
  karsi henuz test EDILEMEDI** (takim bilgisi/sunucu adresi yarisma
  gununde verilir)
- FR_008 kamera hareketi telafisi (ORB + RANSAC homografi)
- FR_009 hareket durumu siniflandirma + H1 karsilastirma tabani
- FR_010-012 inis alani uygunlugu (gorunurluk + engel + zamansal) + H2 taban
- FR_013-015 gorsel odometri **TABAN SURUM** (bkz. asagi, bilinen sinirlama)
- FR_014 Umeyama hizalama
- FR_016-018 SIFT+RANSAC referans eslestirme + H4 taban
- FR_019 cikti semasi dogrulama
- FR_020 deney kaydi
- Butunlestirme hatti (`session_runner.py`) - sahte bilesenlerle test edildi
- Degerlendirme metrikleri (mAP, makro F1, Oklid hatasi/RMSE, bootstrap+Bonferroni)
- Asama basina sure olcumu ve oturumun veritabanina yazilmasi (`timing.py`,
  `pipeline/persistence.py`, `scripts/timing_report.py`)
- Y1 kanit vektoru, 13 gosterge (`docs/kanit_vektoru.md`)
- Y2 konformal cekinme katmani: sentetik (`docs/konformal_dogrulama.md`) ve gercek veride
  olculdu (`docs/konformal_gercek.md`); ORTA/ZAYIF gruplari icin kalibrasyon verisi yetersiz
- Is planindaki H1-H4 deneyleri (`docs/hipotez_sonuclari.md`); H3 yalniz KITTI arac verisinde
- Sizintisiz train/val/calib/test bolme (`docs/veri_bolunmesi.md`)
- 6 tur x 5 siddet bozulma uretici (`docs/bozulma_katalogu.md`)

## Bu oturumda YAPILAMAYAN / sizin yapmaniz veya onaylamaniz gereken

Asagidakiler bu ortamda (zaman, veri indirme boyutu, donanim egitimi,
yarisma kimlik bilgisi gibi nedenlerle) tamamlanamadi. Sohbetin sonundaki
mesajda bunlar ayrica ve acikca listelenmistir.

## Lisans

Bu proje **GNU AGPL-3.0** ile lisanslanmistir (`LICENSE`).

Telif hakki (c) 2026-2027 Ferhan Cibik.

Secim serbest degildi: proje `ultralytics` (YOLO11) kullaniyor ve o da
AGPL-3.0. AGPL'li bir kutuphaneyi kullanan ve dagitilan bir calisma da
AGPL-3.0 uyumlu olmak zorundadir. Lisans dosyasi olmayan acik bir depo ise
varsayilan olarak "tum haklari sakli" sayilir; bu, AGPL'in yukumlulukleriyle
celisir. Yani lisanssiz birakmak bir secenek degil, bir hataydi.

AGPL haklari guclu sekilde korur: bu kodu kullanan herkes -- yalnizca
dagitirken degil, **ag uzerinden hizmet olarak sunarken de** -- kendi kaynak
kodunu ayni lisansla acmak zorundadir. Kapali kaynak bir urune sessizce
alinamaz.

**Veri kumeleri bu lisansin disindadir.** VisDrone, HERIDAL ve digerlerinin
kendi kosullari vardir; lisans envanteri `docs/veri_karti.md` icindedir.
Depodaki VisDrone turevi ornek goruntuler yeniden dagitima acik degildir.

### Atif

Akademik calismada kullanirsaniz lutfen atif yapin:

> Cibik, F. (2027). *Hava Araci Goruntulerinden Cok Gorevli Algilama ve Konum
> Kestirimi.* Bitirme Projesi, Isparta Uygulamali Bilimler Universitesi,
> Bilgisayar Muhendisligi.
