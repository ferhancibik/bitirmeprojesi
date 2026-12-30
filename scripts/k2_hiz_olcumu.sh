#!/usr/bin/env bash
# Kare uretim hizi: yazilimsal cizim mi, d3d12 donanim mi?
# K4 icin 3 senaryo x ~500 kare gerekiyor; hiz buna yetiyor mu?
set -uo pipefail
DUNYA=/mnt/c/Users/ferhan/Desktop/bitirme-projesi/sim/worlds/kamera_sinamasi.sdf

olc() {
  local ad="$1"; shift
  rm -rf /tmp/gz_kamera_sinamasi && mkdir -p /tmp/gz_kamera_sinamasi
  cd /tmp
  echo "=== ${ad} ==="
  env "$@" gz sim -s -r "${DUNYA}" > "/tmp/hiz_${ad}.txt" 2>&1 &
  local pid=$!
  # aboneyi ac: gz-sensors abone yokken cizmeyebiliyor
  ( timeout 45 gz topic -e -t /asagi_kamera > /dev/null 2>&1 ) &
  local sub=$!
  sleep 40
  local adet
  adet=$(find /tmp/gz_kamera_sinamasi -name '*.png' 2>/dev/null | wc -l)
  kill "${pid}" "${sub}" 2>/dev/null || true
  wait "${pid}" 2>/dev/null || true
  echo "    40 sn'de ${adet} kare  ->  $(echo "scale=2; ${adet}/40" | bc) kare/sn"
  grep -iE "swrast|d3d12|dri2|renderer" "/tmp/hiz_${ad}.txt" | head -3
  echo
}

olc "yazilimsal" GZ_DUMMY=1
olc "d3d12" GALLIUM_DRIVER=d3d12 MESA_LOADER_DRIVER_OVERRIDE=d3d12

echo "=== WSL donanim kutuphaneleri ==="
ls /usr/lib/wsl/lib 2>/dev/null | head -8
