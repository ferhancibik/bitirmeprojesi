#!/usr/bin/env bash
# Temiz es-gecikme olcumunu yeniden kosar.
#
# NEDEN AYRI BETIK: kuyruk_sonrasi.sh koserken degistirilemez -- bash betigi
# diskten satir satir okur, calisan dosyayi duzenlemek akisi bozar. Bu yuzden
# 2 Ocak gecesi cöken olcum buraya alindi.
#
# COKME NEDENI: "DataLoader worker exited unexpectedly". Ayni hata AB-23
# egitimini de dusurmustu. Ortak kosul: olcum sirasinda makinede baska bir
# Python sureci calisiyordu (ilkinde testler, ikincisinde rapor ureteci).
# 15 GB RAM paylasilirken worker surecleri oluyor. Cozum es_gecikme.py
# icinde: val(workers=0) -- veri yukleme ana surecte.
#
# Kullanim: bash scripts/olcum_tekrar.sh

set -u
cd "$(dirname "$0")/.." || exit 1

GUNLUK=runs/gece_gunlukleri
mkdir -p "$GUNLUK"

gpu_surec() {
  nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | grep -c .
}

gpu_sicaklik() {
  nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader 2>/dev/null | tr -d " "
}

# Kuyruk betigi hala calisiyor mu? GPU'ya bakmak tek basina yetmez: isler
# arasinda gecis sirasinda (veri hazirligi, agirlik yukleme) GPU dakikalarca
# bos gorunebilir ve bu betik yanlis anda baslayip olcumu yine kirletir.
kuyruk_kosuyor() {
  ps -ef 2>/dev/null | grep -v grep | grep -c "kuyruk_sonrasi.sh"
}

echo "=== kuyruk betiginin bitmesi bekleniyor : $(date +%H:%M) ==="
while [ "$(kuyruk_kosuyor)" -gt 0 ]; do
  echo "  kuyruk_sonrasi.sh hala calisiyor : $(date +%H:%M)"
  sleep 300
done
echo "  kuyruk betigi bitti : $(date +%H:%M)"

echo "=== GPU'nun bosalmasi bekleniyor : $(date +%H:%M) ==="
bos=0
while [ "$bos" -lt 3 ]; do
  if [ "$(gpu_surec)" -eq 0 ]; then
    bos=$((bos + 1))
    echo "  GPU bos ($bos/3) : $(date +%H:%M)"
  else
    bos=0
  fi
  sleep 60
done

echo "=== makine soguyor : $(date +%H:%M) ==="
sleep 120
i=0
while [ "$i" -lt 30 ]; do
  t=$(gpu_sicaklik)
  [ -z "$t" ] && break
  if [ "$t" -le 65 ]; then
    echo "  GPU $t derece, olcume hazir : $(date +%H:%M)"
    break
  fi
  echo "  GPU $t derece, 65 bekleniyor ($((i + 1))/30) : $(date +%H:%M)"
  sleep 60
  i=$((i + 1))
done

echo ""
echo "=== 1/2 es-gecikme TEMIZ olcumu (workers=0) : $(date +%H:%M) ==="
py scripts/es_gecikme.py --butce-ms 33 > "$GUNLUK/es_gecikme_temiz2.log" 2>&1
kod=$?
echo "cikis: $kod"
if [ "$kod" -eq 3 ]; then
  echo "  TUTARLILIK BEKCISI OLCUMU REDDETTI -- tablo rapora girmemeli"
elif [ "$kod" -ne 0 ]; then
  echo "  HATA -- gunluge bak: $GUNLUK/es_gecikme_temiz2.log"
  tail -5 "$GUNLUK/es_gecikme_temiz2.log"
fi

# Sigma taramasi 2 Ocak gecesi sigma=0,5 kolundan sonra worker cokmesiyle
# dustu; 1,0 ve 2,0 olculemedi. Ucunu de AYNI parametrelerle yeniden
# olcuyoruz, cunku 0,5 kolu farkli bir max_det ile kaydedilmisti ve
# karsilastirilabilir olmasi icin uc kolun ayni kosuda uretilmesi gerekir.
echo ""
echo "=== 2/2 AB-24 sigma taramasi (0.5 / 1.0 / 2.0) : $(date +%H:%M) ==="
py scripts/eval_soft_nms.py --sigma 0.5,1.0,2.0 \
  > "$GUNLUK/ab24_sigma_tarama2.log" 2>&1
kod=$?
echo "cikis: $kod"
if [ "$kod" -ne 0 ]; then
  echo "  HATA -- gunluge bak: $GUNLUK/ab24_sigma_tarama2.log"
  tail -5 "$GUNLUK/ab24_sigma_tarama2.log"
fi

echo ""
echo "=== bitti : $(date +%H:%M) ==="
