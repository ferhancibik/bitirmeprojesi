# Proje Durumu (guncelleme: 2026-12-15)

Bu dosya, hoca sunumu/kontrolu oncesi hizli bir ozet olarak tutulur.
Detaylar icin README.md (mimari + kurulum) ve docs/ altindaki diger
notlara bakin.

## Ozet - su an ne CALISIYOR

- **Butun mimari kodlanmis ve test edilmis**: schema/db/quality/io/
  detection/tracking/landing/odometry/reference_matching/pipeline/
  evaluation katmanlari, hepsi gereksinim raporunun FR_001-021/
  NFR_001-010 maddelerine docstring'lerle atifli.
- **70+ birim testi** `python -m pytest` ile geciyor (torch/ultralytics
  gerektirmeyen, hizli calisan testler).
- **Uctan uca pipeline calisiyor**: sentetik demo oturumunda (30 kare,
  kamera hareketi + GPS kesintisi senaryosu) `session_runner.py` tum
  moduller arasinda dogru sekilde veri akitiyor.
- **Gercek veri indirildi**: VisDrone2019-DET (548 val + 6471 train
  goruntu), 4 sinifli semaya (Tasit/Insan) cevrildi - detaylar
  docs/veri_indirme_notlari.md.
- **Gercek, buyuk olcekli model egitildi** (Colab, T4 GPU, YOLO11n,
  VisDrone'un resmi train+val ayrimi - 6471 train + 548 val goruntu,
  50 epoch, ~1.8 saat, patience=10 ile early-stop acik ama tetiklenmedi
  cunku son epoch'lara kadar hala az da olsa iyilesiyordu). Sonuclar
  (val seti uzerinde, IoU=0.5): **mAP50=0.589, mAP50-95=0.326**;
  sinif bazinda Tasit mAP50=0.766/mAP50-95=0.496 (guclu), Insan
  mAP50=0.412/mAP50-95=0.156 (VisDrone'da kucuk/yogun insan tespiti
  zaten zor bir alt problem - bilinen bir sinirlama olarak sunulabilir).
  Model `models/yolov10n.pt` olarak yerel pipeline'a entegre edildi,
  70/70 test ve gercek dedektorle uctan uca pipeline calismasi (30 kare,
  0 hata) bu modelle tekrar dogrulandi.
- **Kod GitHub'da**: github.com/ferhancibik/bitirmeprojesi (git gecmisi,
  commit mesajlari ile ilerleme izlenebilir).

## Su an EKSIK / devam eden

| Konu | Durum | Not |
|---|---|---|
| Daha fazla egitim (fine-tune, daha buyuk imgsz) | Bilincli olarak ertelendi | Son 10 epoch'ta mAP50-95 artisi duzlesti (+0.001-0.002/epoch) - zaman/kazanc orani bugun icin uygun degil |
| UAP/UAI (inis alani) veri | YOK | VisDrone/Mid-Air'de karsilik yok, ayri kaynak/etiketleme gerekli |
| bicycle/motor/tricycle siniflandirma karari | BEKLIYOR | review_needed.jsonl, 7750 kayit - danisman karari gerekli |
| Odometri icin video verisi (Mid-Air/UAVDT) | Indirilmedi | FR_013-015 icin gercek VO testi su an sadece sentetik veriyle |
| ORB-SLAM3 (nihai odometri yontemi) | Baslanmadi | Su an OpenCV tabanli basit VO (olcek belirsizligi var), bkz. docs/odometry_notes.md |
| TEKNOFEST canli sunucu testi | Yapilamaz | Takim bilgisi/sunucu adresi yarisma gununde verilir |
| GPU'lu yerel egitim | Yapilmadi | Yerel baglantı cok yavas/kesintili (RTX 3050 var ama CUDA kurulumu saatler surer); egitim Colab'da |

## Hocaya gosterilebilecekler (onerilen sira)

1. **GitHub reposu** - commit gecmisi, FR/NFR atifli kod, test sayisi.
2. **`python -m pytest`** canli calistirip 70+ testin gectigini gostermek.
3. **`python scripts/run_local_session.py --session demo --detector real`**
   (veya `--detector none`) ile uctan uca pipeline ciktisini (`logs/session_demo.jsonl`)
   gostermek - tespit + kamera telafisi + inis uygunlugu + odometri + referans
   eslestirme hepsi bir arada calisiyor.
4. **Egitilen model** ve VisDrone val seti uzerindeki sonuclar
   (mAP50=0.589, Tasit mAP50=0.766, Insan mAP50=0.412 - yukarida) ve
   `docs/ornek_tespit_sonucu.jpg` ornek tespit goruntusu.
5. Yukaridaki "eksik/devam eden" tabloyu acik acik sunmak - bu bir
   akademik projede "ne yapildi, ne bilincli olarak ertelendi, neden"
   seklinde SEFFAFLIK olarak degerlendirilir, eksiklik degil.

## Sonraki adimlar (bu donem icin onerilen sira)

1. review_needed.jsonl karari (danismanla) verilsin.
2. Mid-Air'den 2-3 ucus indirilip odometri gercek veriyle test edilsin.
3. UAP/UAI veri kaynagi belirlensin (TEKNOFEST ornek verisi veya elle toplama).
4. Istege bagli: daha uzun egitim / daha buyuk imgsz ile fine-tune
   (Insan sinifi recall'unu artirmak icin) - zaman kalirsa.
5. ORB-SLAM3/Docker entegrasyonu (zaman ayrilabilirse, bagimsiz bir is paketi).
