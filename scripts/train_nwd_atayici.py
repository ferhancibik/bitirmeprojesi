"""AB-18: NWD'yi KAYIP FONKSIYONUNA degil ETIKET ATAYICISINA koymak.

Neden bu deney: AB-8 NWD'yi bbox kaybina ekliyor, yani kutu ZATEN pozitif
ornek secildikten SONRA devreye giriyor. Literatur (Xia ve ark. ISPRS 2022
NWD-RKA; CASA-Net 2026; DroneScan-YOLO) darbogazin daha yukarida, ATAMADA
oldugunu soyluyor: kucuk nesne hic pozitif ornek alamazsa hicbir kayip
fonksiyonu onu kurtaramaz.

Mekanizma kodda dogrulandi. YOLO11'in TaskAlignedAssigner'i su olcutu
kullaniyor (ultralytics 8.4.239, utils/tal.py):

    align_metric = skor^alpha * IoU^beta,   alpha = 0.5,  beta = 6.0

IoU ALTINCI KUVVETTE. Kucuk bir insanda IoU 0,3 ise 0,3^6 = 0,0007, yani
pratikte sifir; o aday top-k secimini buyuk nesnelere kaptirir. Olctugumuz
tablo bunu dogruluyor: Insan kucuk kovada recall 0,284, orta kovada 0,697.

Bu betik iou_calculation'i CIoU ile NWD'nin agirlikli karisimiyla degistirir.
Tek mudahale noktasidir ve pair_overlaps oradan geciyor.

C SABITI OLCULDU, tahmin edilmedi: atayiciya kutular PIKSEL biriminde gelir
(assigner cagrisinda pred_bboxes * stride_tensor), bbox kaybindaki stride
biriminden farklidir. 640 pikselde egitim kumesi kutularinin sqrt(w*h)
ortalamasi: tumu 18,83; Insan 11,29; Tasit 22,22. NWD makalesi C'yi veri
kumesinin ortalama nesne boyutu olarak aliyor, biz de oyle yapiyoruz.

Sessiz basarisizliga karsi: yama tutmazsa betik 2 koduyla DURUR, sahte bir
"NWD sonucu" uretmez. Bu gece bir kez yasandi, bir daha yasanmasin.

Kullanim:
    py scripts/train_nwd_atayici.py --oran 0.5 --C 18.83
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import ultralytics.utils.loss as ul
from ultralytics import YOLO
from ultralytics.utils.metrics import bbox_iou
from ultralytics.utils.tal import TaskAlignedAssigner

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "scripts"))
from train_nwd import nwd  # noqa: E402  ayni NWD tanimi, tek kaynak

SAYAC = {"cagri": 0}


def nwd_atayici_sinifi(temel, oran: float, C: float):
    """TaskAlignedAssigner'i NWD karisimi benzerlikle genisletir."""

    class NWDTaskAlignedAssigner(temel):
        def iou_calculation(self, gt_bboxes, pd_bboxes):
            SAYAC["cagri"] += 1
            ciou = bbox_iou(gt_bboxes, pd_bboxes, xywh=False, CIoU=True).squeeze(-1).clamp_(0)
            n = nwd(gt_bboxes, pd_bboxes, C)
            return ((1.0 - oran) * ciou + oran * n).clamp_(0)

    NWDTaskAlignedAssigner.__name__ = "NWDTaskAlignedAssigner"
    return NWDTaskAlignedAssigner


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--data", default=str(KOK / "data/processed/yolo/visdrone_4sinif/dataset.yaml"))
    a.add_argument("--model", default="yolo11n.pt")
    a.add_argument("--epochs", type=int, default=50)
    a.add_argument("--imgsz", type=int, default=640)
    a.add_argument("--batch", type=int, default=8)
    a.add_argument("--seed", type=int, default=42)
    a.add_argument("--device", default="0")
    a.add_argument("--oran", type=float, default=0.5, help="NWD agirligi (0 = saf CIoU)")
    a.add_argument("--C", type=float, default=18.83, help="olculdu: 640 pikselde ortalama kutu boyu")
    a.add_argument("--name", default=None)
    ns = a.parse_args()

    # Yama MODEL KURULMADAN once: v8DetectionLoss.__init__ modul-global adi okur.
    ul.TaskAlignedAssigner = nwd_atayici_sinifi(TaskAlignedAssigner, ns.oran, ns.C)
    print(f"atayici yamasi kuruldu: oran={ns.oran} C={ns.C}")

    ad = ns.name or f"ab18_nwdatayici_o{ns.oran}_C{ns.C:g}"
    model = YOLO(ns.model)

    # Yama gercekten devrede mi? Egitimden ONCE dogrula.
    kriter = model.model.init_criterion() if hasattr(model.model, "init_criterion") else None
    if kriter is not None:
        tip = type(kriter.assigner).__name__
        print(f"atayici sinifi: {tip}")
        if tip != "NWDTaskAlignedAssigner":
            print("YAMA TUTMADI -- sahte sonuc uretmemek icin duruluyor", file=sys.stderr)
            return 2
        print("YAMA TUTTU")

    model.train(data=ns.data, epochs=ns.epochs, imgsz=ns.imgsz, batch=ns.batch,
                seed=ns.seed, device=ns.device, name=ad,
                project=str(KOK / "logs" / "train"))

    if SAYAC["cagri"] == 0:
        print("UYARI: iou_calculation hic cagrilmadi, sonuc NWD'yi yansitmiyor",
              file=sys.stderr)
        return 2
    print(f"iou_calculation {SAYAC['cagri']} kez cagrildi")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
