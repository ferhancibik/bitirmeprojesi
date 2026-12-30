#!/usr/bin/env bash
# K2 geciti (2. deneme): sorun cizim degil, yaris kosuluydu.
# Ilk denemede sim 1500 adimi (1,5 sn) milisaniyeler icinde bitirdi;
# cizim is parcacigi daha yeni hazir olmustu (1,1 sn surdu) ve kamera
# hic tiklamadan sim durdu. Cozum: cok daha fazla yineleme.
set -uo pipefail
CIKTI=/tmp/gz_kamera_sinamasi
DUNYA=/mnt/c/Users/ferhan/Desktop/bitirme-projesi/sim/worlds/kamera_sinamasi.sdf

rm -rf "${CIKTI}" && mkdir -p "${CIKTI}"
cd /tmp

echo "=== gz sim · 20.000 yineleme = 20 sn sim zamani, 10 Hz kamera ==="
timeout 300 gz sim -s -r --iterations 20000 "${DUNYA}" > /tmp/k2_log2.txt 2>&1
echo "    cikis kodu: $?"

ADET=$(find "${CIKTI}" -name '*.png' 2>/dev/null | wc -l)
echo
echo "=== SONUC ==="
echo "PNG sayisi: ${ADET}"
if [ "${ADET}" -gt 0 ]; then
  echo "K2_GECTI"
  find "${CIKTI}" -name '*.png' | sort | head -3 | while read -r f; do
    echo "  $(basename "$f")  $(stat -c %s "$f") bayt"
  done
  # ilk kareyi Windows tarafina kopyala, gozle bakabilelim
  ILK=$(find "${CIKTI}" -name '*.png' | sort | head -1)
  cp "${ILK}" /mnt/c/Users/ferhan/Desktop/bitirme-projesi/sim/k2_ornek_kare.png
  echo "  ornek kare kopyalandi: sim/k2_ornek_kare.png"
else
  echo "K2_KALDI"
  tail -15 /tmp/k2_log2.txt
fi
