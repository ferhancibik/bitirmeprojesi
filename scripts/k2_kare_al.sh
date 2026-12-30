#!/usr/bin/env bash
# K2 son dogrulama: kareleri Windows tarafina al, gozle bakilabilsin
set -uo pipefail
DUNYA=/mnt/c/Users/ferhan/Desktop/bitirme-projesi/sim/worlds/kamera_sinamasi.sdf
HEDEF=/mnt/c/Users/ferhan/Desktop/bitirme-projesi/sim/k2_kareler

rm -rf /tmp/gz_kamera_sinamasi && mkdir -p /tmp/gz_kamera_sinamasi
rm -rf "${HEDEF}" && mkdir -p "${HEDEF}"
cd /tmp

gz sim -s -r "${DUNYA}" > /tmp/k2_son.txt 2>&1 &
SIM=$!
( timeout 20 gz topic -e -t /asagi_kamera > /dev/null 2>&1 ) &
SUB=$!
sleep 18
kill "${SIM}" "${SUB}" 2>/dev/null || true
wait "${SIM}" 2>/dev/null || true

ADET=$(find /tmp/gz_kamera_sinamasi -name '*.png' | wc -l)
echo "uretilen kare: ${ADET}"
find /tmp/gz_kamera_sinamasi -name '*.png' | sort | head -3 | while read -r f; do
  cp "$f" "${HEDEF}/"
  echo "  kopyalandi: $(basename "$f")  $(stat -c %s "$f") bayt"
done
