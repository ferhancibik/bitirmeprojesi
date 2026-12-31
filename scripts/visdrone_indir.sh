#!/usr/bin/env bash
# VisDrone train + test-dev indirir (Z3). Ag kopuk kopuk oldugu icin kaldigi
# yerden devam edecek sekilde: torch indirmesinde ayni ag ~20 kez koptu.
#
# Kaynak: ultralytics'in resmi ayna surumu (ASSETS_URL). VisDrone'un kendi
# dagitimi Google Drive uzerinden, betikle cekilemiyor.
#
# Indirilen dosyalar kendi bos dizinine iniyor; depo disinda tutuluyor.
set -uo pipefail

HEDEF="${1:-/c/Users/ferhan/Desktop/visdrone-indirme}"
KOK=https://github.com/ultralytics/assets/releases/download/v0.0.0
mkdir -p "${HEDEF}"
cd "${HEDEF}"

for ad in VisDrone2019-DET-train VisDrone2019-DET-test-dev; do
  echo "=== ${ad}.zip ==="
  curl -L --fail --continue-at - --retry 40 --retry-delay 5 --retry-all-errors \
       --connect-timeout 30 --speed-limit 1000 --speed-time 120 \
       -o "${ad}.zip" "${KOK}/${ad}.zip" 2>&1 | tail -2
  if [ -f "${ad}.zip" ]; then
    echo "    inen: $(du -h "${ad}.zip" | cut -f1)"
  else
    echo "    INMEDI"
  fi
done

echo "=== INDIRME BITTI ==="
ls -la "${HEDEF}"
