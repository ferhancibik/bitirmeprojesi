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
# SIRA: once gecikme (sessiz makine ister), sonra tarama (GPU kullanir).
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

echo "=== kuyruk bitti, makine sogumaya birakiliyor (3 dk) : $(date +%H:%M) ==="
sleep 180

echo ""
echo "=== 1/2 es-gecikme TEMIZ olcumu : $(date +%H:%M) ==="
py scripts/es_gecikme.py --butce-ms 33 > "$G/es_gecikme_temiz.log" 2>&1
kod=$?
echo "cikis: $kod"
if [ "$kod" -eq 3 ]; then
  echo "  >>> BEKCI YAKALADI: olcum yine kirli, tablo rapora girmeyecek."
fi

echo ""
echo "=== 2/2 AB-24 sigma taramasi (0.5 / 1.0 / 2.0) : $(date +%H:%M) ==="
py scripts/eval_soft_nms.py --sigma 0.5,1.0,2.0 > "$G/ab24_sigma_tarama.log" 2>&1
echo "cikis: $?"

echo ""
echo "=== TAKIP ISLERI BITTI: $(date) ==="
