#!/bin/sh
# Es-gecikme tablosunu KOL KOL, her kolu AYRI SURECTE olcer.
#
# NEDEN: 2 Ocak 04:00'taki 16 satirlik tek-surec olcumunde yolo11m kolunun
# DORT satiri da sisti (640: 31,5 -> 17,8 ms; 960: 91,9 -> 34,1 ms). Ayni
# kol tek basina olculunce sayilar duzeldi ve cozunurluk-sure siralamasi
# dogru cikti. mAP50 degerleri iki olcumde birebir ayni, yani bozulan sey
# DOGRULUK degil SURE. Tek sureste 16 model arka arkaya yuklenince olcum
# kayiyor; kolun kacinci sirada olculdugu sonuca giriyor.
#
# Bu betik o degiskeni kaldirir: her kol kendi surecinde, kendi JSON'una.
# Kollar arasinda GPU'nun toparlanmasi icin bekleme var.
set -u
cd "$(dirname "$0")/.." || exit 1

GUNLUK_DIZIN=runs/gece_gunlukleri
CIKTI_DIZIN=runs/degerlendirme
mkdir -p "$GUNLUK_DIZIN" "$CIKTI_DIZIN"

gpu_sicaklik() {
  nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader 2>/dev/null \
    | head -1 | tr -d " "
}

sogumayi_bekle() {
  esik=$1
  i=0
  while [ "$i" -lt 20 ]; do
    s=$(gpu_sicaklik)
    case "$s" in
      ''|*[!0-9]*) return 0 ;;
    esac
    [ "$s" -le "$esik" ] && return 0
    echo "  GPU ${s}C, ${esik}C bekleniyor..."
    sleep 30
    i=$((i + 1))
  done
  echo "  UYARI: ${esik}C'ye inmedi, yine de devam ediliyor"
}

for kol in yolo11n yolo11n+P2 yolo11s yolo11m; do
  # Dosya adinda + olmasin
  ad=$(echo "$kol" | tr -d '+' | tr 'A-Z' 'a-z')
  echo "=== $kol -- $(date +%H:%M) ==="
  sogumayi_bekle 65
  py scripts/es_gecikme.py \
     --kol "$kol" \
     --cikti "$CIKTI_DIZIN/es_gecikme_${ad}_kesin.json" \
     > "$GUNLUK_DIZIN/es_gecikme_${ad}_kesin.log" 2>&1
  echo "    cikis kodu: $?"
done

echo "=== BITTI $(date +%H:%M) ==="
