#!/usr/bin/env bash
# Kamera gercekten yayin yapiyor mu? ("save" etiketi ayri bir konu)
set -uo pipefail
DUNYA=/mnt/c/Users/ferhan/Desktop/bitirme-projesi/sim/worlds/kamera_sinamasi.sdf
cd /tmp

echo "=== sim arka planda baslatiliyor ==="
gz sim -s -r "${DUNYA}" > /tmp/k2_topic_log.txt 2>&1 &
SIM_PID=$!
echo "    pid: ${SIM_PID}"

sleep 25

echo
echo "=== konu listesi ==="
timeout 15 gz topic -l 2>/dev/null | head -20

echo
echo "=== kamera konusu bilgisi ==="
timeout 15 gz topic -i -t /asagi_kamera 2>&1 | head -10
timeout 15 gz topic -i -t asagi_kamera 2>&1 | head -6

echo
echo "=== tek bir goruntu mesaji gelecek mi (15 sn) ==="
timeout 15 gz topic -e -t /asagi_kamera -n 1 2>&1 | head -12

echo
echo "=== sim durduruluyor ==="
kill "${SIM_PID}" 2>/dev/null || true
wait "${SIM_PID}" 2>/dev/null || true

echo
echo "=== PNG uretildi mi ==="
echo "adet: $(find /tmp/gz_kamera_sinamasi -name '*.png' 2>/dev/null | wc -l)"
