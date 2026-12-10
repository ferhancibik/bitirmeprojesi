# Model Agirliklari

Bu klasor git'e dahil edilmez (buyuk ikili dosyalar). `detection/detector.py`
burada `yolov10n.pt` (veya config/default.yaml'da belirtilen baska bir ad)
bekler.

Heniz egitilmis bir 4 sinifli (Tasit, Insan, UAP, UAI) model YOKTUR.
Egitim icin once veri (bkz. docs/veri_indirme_notlari.md) hazirlanmali,
sonra bir egitim betigi (planlanan: scripts/train_detector.py) ile
Ultralytics YOLO egitimi baslatilmalidir.

Gecici bir GORSEL duman testi (smoke test) icin, COCO on-egitimli genel
bir YOLO agirligi (orn. yolov8n.pt) buraya indirip DetectorConfig.class_name_map'i
COCO siniflarina gore (person->Insan, car/truck/bus->Tasit) ayarlayarak
pipeline'in GORSEL olarak calistigini (henuz dogru siniflandirma
olmadan) gorebilirsiniz; bu NIHAI model degildir.
