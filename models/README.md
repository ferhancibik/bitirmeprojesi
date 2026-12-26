# Model Agirliklari

Bu klasor git'e dahil edilmez (buyuk ikili dosyalar). Hattin kullandigi dosya
`config/default.yaml` icindeki `detection.model_path` ayaridir:

| Dosya | Ne |
|---|---|
| `yolo11n_visdrone_v2.pt` | Guncel 4 sinifli model (Tasit, Insan, UAP, UAI). SHA-256: `4096034f41fbf25463c84bb5e0c4c4f6749e141dfc01eaae67c89077c8297e7a` |
| `yolo11n.pt` | COCO on-egitimli baslangic agirligi |

Dosya sende yoksa ekipten iste ya da `scripts/train_detector.py` ile yeniden egit.
Sonuclar ve sinirlar: `docs/model_karsilastirma.md`. UAP/UAI yalnizca sentetik veriyle
egitildi; gercek sahadaki basarisi olculmedi.
