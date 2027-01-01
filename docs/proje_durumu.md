# Proje Durumu (guncelleme: 2026-12-27)

> **GÜNCEL SAYILAR BURADA DEĞİL (1 Ocak 2027).** Aşağıdaki
> `mAP50=0.589 / Taşıt 0.766 / İnsan 0.412` üçlüsü **eski** `yolov10n`
> modelinin **doğrulama** kümesindeki sonucudur ve tarihsel kayıt olarak
> duruyor. Güncel sistem modeli `yolo11n_visdrone_v3.pt`, **resmî test-dev**
> kümesinde (1037 görüntü, 49.503 kutu): **mAP50 0,6181 · Taşıt 0,8380 ·
> İnsan 0,3982** (doğrulamada 0,7295). Kaynak: `docs/model_olcum_v3.json`,
> 1 Ocak 2027'de bağımsız olarak yeniden üretildi. Test sayısı da 70 değil
> **285**. Sunumda kullanılacak sayılar için `docs/sunum/savunma_notlari.md`,
> hepsinin tek kaynağı için [`docs/rapor_sayilari.md`](rapor_sayilari.md).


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
- **Odometri ilk kez gercek veriyle test edildi** (KITTI odometry'den
  151 karelik acik kaynakli bir ornek + resmi ground-truth pozlar).
  Sonuc: saglikli GPS/hizalama bolumunde ortalama hata 0.699 m, simule
  edilmis GPS kesintisinde 16.660 m'ye cikiyor - monokuler olcek
  belirsizliginin gercek veride de ciddi bir sapmaya yol actigini
  SAYISAL olarak kanitliyor, bkz. docs/odometry_notes.md ve
  docs/vo_kitti_sample_trajectory.png.
- **bicycle/motor/tricycle siniflandirma karari COZULDU** (2026-12-15):
  resmi 2026 TEKNOFEST Teknik Sartnamesi (bolum 2.1.1) okunarak bu dort
  kategorinin de Tasit sayildigi netlesti ("Bisiklet ve motosiklet
  sürücüleri 'insan' olarak etiketlenmemeli, taşıt olarak etiketlenmeli").
  `convert_visdrone_labels.py` guncellendi, val setindeki 38.759 etiketin
  TAMAMI artik Tasit/Insan'a donusuyor (oncesinde 7.750'si "bekliyor"
  durumundaydi). Detaylar: docs/veri_indirme_notlari.md. **Not:** mevcut
  egitilmis model bu duzeltmeden ONCE egitildi, yani bu nesne turlerini
  hic gormedi - dogru sonuc icin yeniden egitim GEREKIYOR (asagida).
- **UAP/UAI icin ILK veri seti uretildi** (sentetik, 80 goruntu): resmi
  2026 TEKNOFEST sartnamesi (bolum 2.1.2) ve protokol deposu incelenerek
  UAP/UAI'nin gercek gorsel ozellikleri (acik mavi/kirmizi daire +
  beyaz yazi, 4,5m cap) birebir dogrulandi, sonra bu tasarim GERCEK
  VisDrone arka planlarina sentetik olarak yapistirilarak ilk egitim
  verisi uretildi (`scripts/generate_synthetic_uap_uai.py`,
  `data/processed/synthetic_uap_uai/`). landing_status (uygun/degil)
  gercek Tasit/Insan kutularla kesisime gore otomatik hesaplaniyor.
  Oncesinde UAP/UAI icin 0 ornek vardi. Ornekler: docs/ornek_sentetik_uap_uygun.jpg,
  docs/ornek_sentetik_uai_uygun_degil.jpg. SENTETIK oldugu acikca
  belgelendi, resmi veri setiyle degistirilmesi/birlestirilmesi gerekiyor.

## Su an EKSIK / devam eden

| Konu | Durum | Not |
|---|---|---|
| Daha fazla egitim (fine-tune, daha buyuk imgsz) | Bilincli olarak ertelendi | Son 10 epoch'ta mAP50-95 artisi duzlesti (+0.001-0.002/epoch) - zaman/kazanc orani bugun icin uygun degil |
| UAP/UAI (inis alani) resmi veri | YOK (ilk SENTETIK veri var, yukarida) | Resmi TEKNOFEST ornek veri seti takim kaydi uzerinden paylasilinca entegre edilmeli |
| Model, bicycle/motor/tricycle + UAP/UAI (sentetik) ile yeniden egitim | YAPILDI (2026-12-26) | `models/yolo11n_visdrone_v3.pt`, 1600 piksel; test kumesinde Tasit mAP50 0.838, Insan 0.398 (hedef 0.55 tutmadi). Insan icin tek sayi yaniltici: test goruntulerinin %49,8'i tek dizidendir (9999938, 516/1037) ve Insan mAP50 o dizide 0,231, kalan 30 dizide 0,601. Bkz. docs/insan_tespiti_deneyleri.md |
| Odometri - nadir kamerali UAV dizileriyle genis test | YAPILDI (2026-12-31, BENZETIMDE) | 12 bagimsiz Gazebo ucusu, nadir kamera, esli bootstrap %98,75 guven (H3). GERCEK ucus hala yok: benzetimde ucus dinamigi, ruzgar ve titresim modellenmiyor, zemin tam duzlem. Bkz. docs/simulasyon_karari.md |
| ORB-SLAM3 (nihai odometri yontemi) | Baslanmadi | Gercek veride de hata buyuk oldugu simdi KANITLANDI (yukarida) - bu bir sonraki is paketi icin daha da gerekceli, bkz. docs/odometry_notes.md |
| TEKNOFEST canli sunucu testi | Yapilamaz | Takim bilgisi/sunucu adresi yarisma gununde verilir |
| GPU'lu yerel egitim | YAPILDI (2026-12-26) | RTX 3050, `.venv` icinde CUDA'li PyTorch; 100 tur 2 sa 57 dk |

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
5. **Odometri gercek veri testi** (`docs/vo_kitti_sample_trajectory.png`) -
   taban yontemin GPS kesintisinde neden yetersiz kaldigini sayisal olarak
   gosterir, ORB-SLAM3 planinin akademik gerekcesidir.
6. **bicycle/motor/tricycle karari** - resmi sartname alintisiyla cozuldu
   (yukarida), akademik olarak saglam bir kaynak gosterimi ornegi.
7. **UAP/UAI ilk sentetik veri seti** (`docs/ornek_sentetik_uap_uygun.jpg`,
   `docs/ornek_sentetik_uai_uygun_degil.jpg`) - 0 ornekten ilk calisan
   egitim verisine gecis, metodoloji (resmi sartname gorsel ozellikleri +
   gercek arka plan + otomatik uygunluk etiketleme) sunulabilir.
8. Yukaridaki "eksik/devam eden" tabloyu acik acik sunmak - bu bir
   akademik projede "ne yapildi, ne bilincli olarak ertelendi, neden"
   seklinde SEFFAFLIK olarak degerlendirilir, eksiklik degil.

## Sonraki adimlar (bu donem icin onerilen sira)

1. Modeli, duzeltilmis etiketlerle (bicycle/motor/tricycle + sentetik
   UAP/UAI dahil) Colab'da YENIDEN EGIT (prepare_yolo_dataset_real.py'yi
   guncel convert_visdrone_labels.py ciktisiyla ve
   data/processed/synthetic_uap_uai/ ile BIRLESTIRIP ayni egitim
   komutuyla tekrarla).
2. Mid-Air/UAVDT'den gercek UAV ucus verisi indirilip odometri testi
   daha uzun ve UAV-spesifik dizilerle tekrarlansin (KITTI ornegi ilk
   kanit niteligindeydi, kucuk olcekliydi).
3. UAP/UAI icin resmi TEKNOFEST ornek veri seti takim kaydi uzerinden
   takip edilsin; gelince sentetik veriyle degistirilsin/birlestirilsin,
   sentetik set de daha fazla goruntuyle (500-1000 hedefine dogru)
   genisletilebilir (`scripts/generate_synthetic_uap_uai.py --n`).
4. Istege bagli: daha uzun egitim / daha buyuk imgsz ile fine-tune
   (Insan sinifi recall'unu artirmak icin) - zaman kalirsa.
5. ORB-SLAM3/Docker entegrasyonu (zaman ayrilabilirse, bagimsiz bir is paketi).

## Elenenler defteri

Denenip bırakılan yollar tek belgede toplandı:
**[docs/elenenler_defteri.md](elenenler_defteri.md)** — ölçülüp elenenler
(sayıyla), teknik olarak kullanılamayanlar, gerekçeyle bırakılanlar ve
"şüphelenip ölçtük, temiz çıktı" maddeleri. Rapordaki "yapamadıklarımız"
bölümünün kaynağı budur.
