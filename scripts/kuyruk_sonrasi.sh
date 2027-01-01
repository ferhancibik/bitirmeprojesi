#!/bin/sh
# Kuyruk bitince kendiliginden kosan iki is -- 1 Ocak 2027.
#
# 1) ES-GECIKME TEMIZ OLCUMU. Iki olcum de kirli cikti. Ikincisinde
#    (17:29-18:14) yolo11m 1280 pikselde 960'tan hizli gorundu ve yolo11s
#    1600'de 1280'den -- ikisi de fiziksel olarak imkansiz. Sebep: olcum
#    sirasinda makine bos degildi. Bu sefer hicbir is kosmayacak.
#    Betige artik tutarlilik bekcisi kondu: ayni model icin cozunurluk
#    artarken sure azaliyorsa cikis kodu 3 olur ve tablo rapora girmez.
#
# 2) SIGMA TARAMASI. Soft-NMS sigma=0.5'te -0,3264 ile coktu. Tek ayarda
#    olcup mahkum etmek AB-20'de yapilan hatanin aynisi; 0.5/1.0/2.0
#    olculecek. Kutu sayaci da eklendi: Soft-NMS kutu silmez skor dusurur,
#    yani cok daha fazla kutu dondurur -- cokusun sebebi tahmin degil
#    olcum olsun diye goruntu basina kutu sayisi da kaydediliyor.
#
# 3) AB-26 SERT NEGATIF EGITIMI. Madencilik 182 goruntu hasat etti ama
#    onlarla egitim kuyrukta yoktu -- hasat tek basina bir sonuc degil.
#    v3'un egitim listesine (800 goruntu) 182 sert negatif eklendi;
#    dogrulama seti v3 ile AYNI birakildi ki karsilastirma gecerli olsun.
#    Tarif de v3 ile ayni: 20 tur, 640 px, v3 agirligindan devam.
#
# 4) AB-23 SHAPE-IOU YENIDEN. Ilk kosusu 7. turda dustu:
#    "DataLoader worker exited unexpectedly". Makine o sirada paylasiliyordu
#    (test kosusu, canli boru hatti, goruntu uretimi ayni anda). Bu sefer
#    --workers 2 ile kosuyor ve makinede baska is olmayacak.
#
# SIRA: once gecikme (sessiz makine ister), sonra tarama (kisa, GPU),
# en sonda egitimler (uzun, GPU).
#
# BEKLEME KOSULU: "dosya su kadar satir oldu" gibi dolayli bir olcut degil,
# GPU'da hesap yapan surec kalmamasi. Uc ARDISIK dakika bos gorulmeli;
# egitimler arasi gecis saniyeler surdugu icin yanlis tetiklenmez.
cd /c/Users/ferhan/Desktop/bitirme-projesi || exit 1
G=runs/gece_gunlukleri
mkdir -p "$G"

gpu_surec() {
  nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | grep -c .
}

gpu_sicaklik() {
  nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader 2>/dev/null | tr -d " "
}

# SICAKLIK KAPISI. 1 Ocak 2027 gecesi AB-5 kosarken GPU 84 dereceye cikti.
# Bu throttle esiginin dibi: isinmis bir kartta surelerin uzamasi olcumu
# kirletir -- islemci paylasimi gibi, ama isidan. Gecikme olcumunden once
# kart 65 derecenin altina insin.
sogumayi_bekle() {
  esik=${1:-65}
  i=0
  while [ "$i" -lt 30 ]; do
    t=$(gpu_sicaklik)
    [ -z "$t" ] && break
    if [ "$t" -le "$esik" ]; then
      echo "  GPU $t derece, olcume hazir : $(date +%H:%M)"
      return 0
    fi
    echo "  GPU $t derece, $esik bekleniyor ($((i + 1))/30) : $(date +%H:%M)"
    sleep 60
    i=$((i + 1))
  done
  echo "  UYARI: sicaklik 30 dakikada $esik altina inmedi, yine de olculuyor"
}

echo "=== kuyrugun bitmesi bekleniyor : $(date +%H:%M) ==="
echo "su an GPU'da $(gpu_surec) surec var"

bos=0
while [ "$bos" -lt 3 ]; do
  sleep 60
  n=$(gpu_surec)
  if [ "$n" -eq 0 ]; then
    bos=$((bos + 1))
    echo "  GPU bos ($bos/3) : $(date +%H:%M)"
  else
    [ "$bos" -gt 0 ] && echo "  is basladi, sayac sifirlandi : $(date +%H:%M)"
    bos=0
  fi
done

echo "=== kuyruk bitti, makine soguyor : $(date +%H:%M) ==="
sleep 120
sogumayi_bekle 65

echo ""
echo "=== 1/4 es-gecikme TEMIZ olcumu : $(date +%H:%M) ==="
py scripts/es_gecikme.py --butce-ms 33 > "$G/es_gecikme_temiz.log" 2>&1
kod=$?
echo "cikis: $kod"
if [ "$kod" -eq 3 ]; then
  echo "  >>> BEKCI YAKALADI: olcum yine kirli, tablo rapora girmeyecek."
fi

echo ""
echo "=== 2/4 AB-24 sigma taramasi (0.5 / 1.0 / 2.0) : $(date +%H:%M) ==="
py scripts/eval_soft_nms.py --sigma 0.5,1.0,2.0 > "$G/ab24_sigma_tarama.log" 2>&1
echo "cikis: $?"

echo ""
echo "=== 3/4 AB-26 sert negatif egitimi : $(date +%H:%M) ==="
py scripts/train_detector.py   --data runs/experiments/ab26_sert_negatif/ab26.yaml   --model models/yolo11n_visdrone_v3.pt   --imgsz 640 --batch 8 --epochs 20 --device 0 --seed 42 --patience 100   --name ab26_sert_negatif > "$G/ab26_sert_negatif.log" 2>&1
echo "cikis: $?"

echo ""
echo "=== 4/4 AB-23 Shape-IoU YENIDEN (workers 2) : $(date +%H:%M) ==="
py scripts/train_shape_iou.py --olcek 0.7 --workers 2 > "$G/ab23_shapeiou2.log" 2>&1
echo "cikis: $?"

echo ""
echo "=== TAKIP ISLERI BITTI: $(date) ==="
