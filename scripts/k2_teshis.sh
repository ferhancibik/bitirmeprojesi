#!/usr/bin/env bash
# K2 teshis (duzeltilmis): /mnt taranmiyor, sadece sistem yollari
set -uo pipefail
DUNYA=/mnt/c/Users/ferhan/Desktop/bitirme-projesi/sim/worlds/kamera_sinamasi.sdf

echo "=== 1 · render motoru eklentileri ==="
ls /usr/lib/x86_64-linux-gnu/gz-rendering-*/engine-plugins/ 2>/dev/null || echo "(bulunamadi)"

echo
echo "=== 2 · ayrintili kosu (en fazla 200 sn) ==="
cd /tmp
rm -rf /tmp/gz_kamera_sinamasi && mkdir -p /tmp/gz_kamera_sinamasi
timeout 200 gz sim -s -r --iterations 1500 --verbose 4 "${DUNYA}" > /tmp/k2_log.txt 2>&1
echo "    gz cikis kodu: $?"
echo "    log satiri: $(wc -l < /tmp/k2_log.txt)"

echo
echo "=== 3 · sensor / kamera / render satirlari ==="
grep -inE "sensor|camera|asagi_kamera|render|ogre|save" /tmp/k2_log.txt | head -25

echo
echo "=== 4 · hata ve uyarilar ==="
grep -inE "error|err\]|exception|fail|cannot|unable" /tmp/k2_log.txt | head -15

echo
echo "=== 5 · uretilen dosya ==="
echo "adet: $(find /tmp/gz_kamera_sinamasi -type f 2>/dev/null | wc -l)"
find /tmp/gz_kamera_sinamasi -type f 2>/dev/null | head -5

echo
echo "=== 6 · logun ilk 20 satiri ==="
head -20 /tmp/k2_log.txt
