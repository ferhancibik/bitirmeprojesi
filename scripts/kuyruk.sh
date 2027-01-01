#!/bin/sh
# Yeni yontem kuyrugu -- 1 Ocak 2027.
#
# SIRA NEDEN BOYLE:
#  1) es-gecikme SESSIZ MAKINE ister (paylasilan islemcide sure olcumu
#     anlamsiz; bkz. docs/es_gecikme.md H2), o yuzden en basta.
#  2-3) Egitim istemeyen kisa isler: sonuc dakikalar icinde gelsin.
#  4-6) Uzun egitimler.
#
# NEDEN TERMINAL SEKMESINDE KOSUYOR: bu kuyruk daha once Claude'un arka plan
# gorevi olarak kosuyordu; gorev oldurulunce yolo26n close_mosaic aninda veri
# yukleyiciyi yeniden kurarken kilitlendi ve 64 dakika GPU'yu bos tuttu.
# Terminal sekmesi Claude oturumundan bagimsizdir.
cd /c/Users/ferhan/Desktop/bitirme-projesi || exit 1
G=runs/gece_gunlukleri
mkdir -p "$G"

ad() { echo ""; echo "=== $1 : $(date +%H:%M) ==="; }

ad "1/6 es-gecikme yeniden olcumu (yolo11s ve yolo11m satirlari)"
py scripts/es_gecikme.py --butce-ms 33 > "$G/es_gecikme2.log" 2>&1
echo "cikis: $?"

ad "2/6 AB-24 Soft-NMS (egitim yok)"
py scripts/eval_soft_nms.py --sigma 0.5 > "$G/ab24_softnms.log" 2>&1
echo "cikis: $?"

ad "3/6 AB-25 sert negatif madenciligi"
py scripts/sert_negatif_madenciligi.py --en-fazla 600 > "$G/ab25_madencilik.log" 2>&1
echo "cikis: $?"

ad "4/6 AB-22 SPD-Conv egitimi"
py scripts/train_spd.py --katmanlar 0,1,3 > "$G/ab22_spd.log" 2>&1
echo "cikis: $?"

ad "5/6 AB-23 Shape-IoU egitimi"
py scripts/train_shape_iou.py --olcek 0.7 > "$G/ab23_shapeiou.log" 2>&1
echo "cikis: $?"

# AB-5 dagitim tarifi: 960'ta egitim, 1600'de olcum (on kayit sarti).
# batch 4 cunku 6 GB bellek 960 pikselde 8'i kaldirmiyor; bu sapma rapora
# yazilacak.
ad "6/6 AB-5 dagitim tarifi (960 px)"
py scripts/train_detector.py \
  --data data/processed/yolo/heridal/ab5_visdrone4_heridal.yaml \
  --imgsz 960 --batch 4 --epochs 50 --device 0 --seed 42 --patience 100 \
  --name ab5_dagitim_960 > "$G/ab5_dagitim.log" 2>&1
echo "cikis: $?"

echo ""
echo "=== KUYRUK BITTI: $(date) ==="
