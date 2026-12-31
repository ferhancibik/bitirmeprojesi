#!/usr/bin/env bash
# Bir ucus kaydeder: kareler + kesin konum.
#
# Kullanim:
#   ucus_kaydet.sh <ad> <vx> <vy> <vz> <wz> <sure_sn>
# Ornek (duz ucus):  ucus_kaydet.sh duz_01 2.0 0 0 0 20
#
# K2'de ogrenilen kural: kamera konusuna abone olmazsa gz-sim hic cizim yapmaz,
# <always_on> tek basina yetmez. Bu yuzden asagida bos bir abone aciliyor.
set -uo pipefail

AD="${1:?ad gerekli}"
VX="${2:-2.0}"; VY="${3:-0}"; VZ="${4:-0}"; WZ="${5:-0}"; SURE="${6:-20}"

DUNYA=/mnt/c/Users/ferhan/Desktop/bitirme-projesi/sim/worlds/ucus.sdf
HAM=/tmp/gz_ucus
CIKTI=/mnt/c/Users/ferhan/Desktop/bitirme-projesi/sim/ucuslar/${AD}

rm -rf "${HAM}" && mkdir -p "${HAM}/kareler"
rm -rf "${CIKTI}" && mkdir -p "${CIKTI}/kareler"
cd /tmp

echo "=== ucus: ${AD}  (vx=${VX} vy=${VY} vz=${VZ} wz=${WZ}, ${SURE} sn) ==="

gz sim -s -r "${DUNYA}" > "${HAM}/sim.log" 2>&1 &
SIM=$!
sleep 8   # cizim is parcacigi hazir olsun

# 1) cizimi tetikleyen abone (ciktisi atilir)
gz topic -e -t /iha_kamera > /dev/null 2>&1 &
SUB_IMG=$!
# 2) her karenin zaman damgasi
gz topic -e -t /camera_info > "${HAM}/camera_info.txt" 2>/dev/null &
SUB_INFO=$!
# 3) kesin konum
gz topic -e -t /model/iha/odometry > "${HAM}/odom.txt" 2>/dev/null &
SUB_ODOM=$!

sleep 2
echo "    hiz komutu veriliyor"
gz topic -t /model/iha/cmd_vel -m gz.msgs.Twist \
  -p "linear: {x: ${VX}, y: ${VY}, z: ${VZ}}, angular: {z: ${WZ}}" 2>/dev/null

sleep "${SURE}"

echo "    durduruluyor"
kill "${SUB_IMG}" "${SUB_INFO}" "${SUB_ODOM}" "${SIM}" 2>/dev/null || true
wait "${SIM}" 2>/dev/null || true
sleep 1

# Kareleri temiz adla kopyala ("::" Windows'ta gecersiz)
N=0
for f in $(find "${HAM}/kareler" -name '*.png' | sort -V); do
  printf -v YENI "%s/kareler/kare_%05d.png" "${CIKTI}" "${N}"
  cp "$f" "${YENI}"
  N=$((N+1))
done

cp "${HAM}/odom.txt" "${CIKTI}/odom.txt" 2>/dev/null || true
cp "${HAM}/camera_info.txt" "${CIKTI}/camera_info.txt" 2>/dev/null || true

cat > "${CIKTI}/ucus.json" <<JSON
{
  "ad": "${AD}",
  "vx": ${VX}, "vy": ${VY}, "vz": ${VZ}, "wz": ${WZ},
  "sure_sn": ${SURE},
  "baslangic_pose": [-20, 0, 15],
  "kamera": {"genislik": 640, "yukseklik": 480, "hfov_rad": 1.047, "hz": 10},
  "yercekimi": 0,
  "kare_sayisi": ${N}
}
JSON

echo "    ${N} kare -> ${CIKTI}/kareler"
echo "    odom satiri: $(grep -c 'position' "${CIKTI}/odom.txt" 2>/dev/null || echo 0)"
if [ "${N}" -gt 0 ]; then echo "UCUS_TAMAM"; else echo "UCUS_BOS"; tail -10 "${HAM}/sim.log"; fi
