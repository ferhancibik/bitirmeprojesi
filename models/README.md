# Model Agirliklari

Bu klasor git'e dahil edilmez (buyuk ikili dosyalar). Hattin kullandigi dosya
`config/default.yaml` icindeki `detection.model_path` ayaridir:

| Dosya | Ne |
|---|---|
| `yolo11n_visdrone_v3.pt` | **Guncel** model: 960 piksel + sentetik v3 egitimi; 1600 pikselde kullanilir. SHA-256: `0e0ba0118db97c1bd1899a3e38bc264000fde26f5e96602cc00aa28a28c61932` |
| `yolo11n_visdrone_v2.pt` | Onceki 4 sinifli model (640 piksel, sentetik v2). SHA-256: `4096034f41fbf25463c84bb5e0c4c4f6749e141dfc01eaae67c89077c8297e7a` |
| `yolo11s_visdrone.pt` | A4 karsilastirmasi icin (640 piksel, v2 ile ayni egitim); sistemde kullanilmaz. SHA-256: `b4f4dca1b900811334f158d4dbf3a63f54a3135241c3256a55144b694f816e40` |
| `yolov8n.pt` | COCO on-egitimli, yalniz AB-2 icin (ultralytics v8.4.0). SHA-256: `f59b3d833e2ff32e194b5bb8e08d211dc7c5bdf144b90d2c8412c47ccfc83b36` |
| `yolo11n.pt` | COCO on-egitimli baslangic agirligi |

Dosya sende yoksa ekipten iste ya da `scripts/train_detector.py` ile yeniden egit.
Sonuclar ve sinirlar: `docs/model_karsilastirma.md`. UAP/UAI yalnizca sentetik veriyle
egitildi; gercek sahadaki basarisi olculmedi.
