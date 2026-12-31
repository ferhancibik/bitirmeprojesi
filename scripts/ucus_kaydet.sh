#!/usr/bin/env bash
# Bir ucus kaydeder: kareler + kesin konum.
#
# Kullanim:
#   ucus_kaydet.sh <ad> <vx> <vy> <vz> <wz> <sure_sn> [px] [py] [pz]
# Ornek (duz ucus):  ucus_kaydet.sh duz_01 2.0 0 0 0 20 -20 0 15
#
# Baslangic konumu neden parametre: ayni noktadan kalkan ucuslar ayni zemin
# seridini gorur, bu da onlari bagimsiz saymayi engeller. Vize raporunun
# istedigi esli bootstrap bagimsiz ucus gerektiriyor; bu yuzden her ucus
# dunyanin kendi kopyasinda, kendi baslangicindan kalkiyor.
#
# K2'de ogrenilen kural: kamera konusuna abone olmazsa gz-sim hic cizim yapmaz,
# <always_on> tek basina yetmez. Bu yuzden asagida bos bir abone aciliyor.
set -uo pipefail

AD="${1:?ad gerekli}"
VX="${2:-2.0}"; VY="${3:-0}"; VZ="${4:-0}"; WZ="${5:-0}"; SURE="${6:-20}"
PX="${7:--20}"; PY="${8:-0}"; PZ="${9:-15}"

KOK=/mnt/c/Users/ferhan/Desktop/bitirme-projesi
SABLON=${KOK}/sim/worlds/ucus.sdf
HAM=/tmp/gz_ucus
DUNYA=${HAM}/dunya.sdf
CIKTI=${KOK}/sim/ucuslar/${AD}

rm -rf "${HAM}" && mkdir -p "${HAM}/kareler"
rm -rf "${CIKTI}" && mkdir -p "${CIKTI}/kareler"
cd /tmp

# Dunyanin bu ucusa ozel kopyasi: yalniz baslangic konumu degisiyor.
sed "s|^.*<!-- IHA_BASLANGIC -->.*$|      <pose>${PX} ${PY} ${PZ} 0 0 0</pose>|" \
    "${SABLON}" > "${DUNYA}"
if ! grep -q "<pose>${PX} ${PY} ${PZ} 0 0 0</pose>" "${DUNYA}"; then
  echo "HATA: baslangic konumu dunyaya yazilamadi (IHA_BASLANGIC isareti yok mu?)"
  exit 1
fi

echo "=== ucus: ${AD}  (vx=${VX} vy=${VY} vz=${VZ} wz=${WZ}, ${SURE} sn, baslangic ${PX} ${PY} ${PZ}) ==="

# -r YOK: dunya duraklatilmis basliyor. Serbest baslatilsaydi kurulum icin
# beklenen 10 duvar saniyesinde sim saati 59 saniye ilerliyor (makine bos
# oldugu icin gercek zamanin ~6 kati kosuyor) ve kamera o sure boyunca
# duran bir sahneyi cizip duruyordu. Abone ve hiz komutu hazir olunca
# asagida elle aciliyor.
gz sim -s "${DUNYA}" > "${HAM}/sim.log" 2>&1 &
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

echo "    dunya aciliyor"
gz service -s /world/ucus/control   --reqtype gz.msgs.WorldControl --reptype gz.msgs.Boolean   --timeout 5000 -r "pause: false" > /dev/null 2>&1 || true

# Ucus SIM zamaniyla olculuyor, duvar saatiyle degil.
#
# Nedeni: makine yuku degistikce ayni 20 duvar saniyesinde 20 ile 234 saniye
# arasi sim zamani kosuyor. Duvar saatine guvenseydik yorunge nereye varacagi
# belirsiz kalir, duz ucuslar 60x60 m zeminden tasardi. Odometrinin kendi
# zaman damgasi tek kesin kaynak: ondan okuyup hedefe varinca kesiyoruz.
# (gz service multi_step denendi, dunyayi adim adim yurutmek yerine serbest
#  biraktigi icin birakildi.)
SIM_ZAMANI() { grep -oE '(^|[[:space:]])sec: [0-9]+' "${HAM}/odom.txt" 2>/dev/null | tail -1 | awk '{print $NF}'; }

# (Protobuf sifir alanlari yazmadigi icin ilk mesajda 'sec' hic yok; bu yuzden
#  bos deger normal karsilaniyor.)
BAS=""; GECEN=0; TUR=0
while [ "${TUR}" -lt 1200 ]; do
  SON=$(SIM_ZAMANI)
  if [ -n "${SON}" ]; then
    # Ilk okunan deger acilis anidir; sure ondan itibaren sayiliyor.
    [ -z "${BAS}" ] && BAS=${SON}
    GECEN=$(( SON - BAS ))
    [ "${GECEN}" -ge "${SURE}" ] && break
  fi
  sleep 0.5
  TUR=$((TUR+1))
done
echo "    ${GECEN} sn sim zamani gecti (${TUR} tur bekleme)"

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
  "baslangic_pose": [${PX}, ${PY}, ${PZ}],
  "kamera": {"genislik": 640, "yukseklik": 480, "hfov_rad": 1.047, "hz": 10},
  "yercekimi": 0,
  "kare_sayisi": ${N}
}
JSON

echo "    ${N} kare -> ${CIKTI}/kareler"
echo "    odom satiri: $(grep -c 'position' "${CIKTI}/odom.txt" 2>/dev/null || echo 0)"
if [ "${N}" -gt 0 ]; then echo "UCUS_TAMAM"; else echo "UCUS_BOS"; tail -10 "${HAM}/sim.log"; fi
