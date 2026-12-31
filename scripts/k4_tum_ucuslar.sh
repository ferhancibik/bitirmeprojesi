#!/usr/bin/env bash
# K4: vize raporunun esli bootstrap protokolunun istedigi bagimsiz ucuslari uretir.
#
# Uc senaryo, her birinde dort ucus = 12 kayit (rapor en az 10 istiyor).
# Her ucus farkli bir baslangic noktasindan kalkar, boylece zeminin farkli
# seridini gorur; ayni noktadan kalkan ucuslar bagimsiz sayilamazdi.
#
# Yerlesim: zemin 150x150 m (merkezde, +-75). Ucuslar 4 satir x 3 sutunluk bir
# izgaraya dagitildi; satirlar 37 m arayla, kamera en genis halde +-12.7 m
# gorduguden satirlar birbirine hic binmiyor. Ilk turda hepsi 60x60 m zeminde
# ucuyordu ve ayak izleri ortalama %46 ortusuyordu (bir cift %100) -- o haliyle
# vize raporunun istedigi "bagimsiz ucus" sarti karsilanmiyordu.
#
# Ayrica kayit, dunya acildiktan ~1 sn sonra basliyor: IHA kayda girmeden once
# ~2 m yol aliyor. Asagidaki baslangiclar bu kaymaya pay birakacak sekilde secildi.
set -uo pipefail

KOK=/mnt/c/Users/ferhan/Desktop/bitirme-projesi
BETIKLER=${KOK}/scripts
SURE="${SURE:-20}"

# ad          vx    vy  vz     wz     px   py   pz
UCUSLAR=(
  # --- senaryo 1: duz ucus ---
  "duz_01       1.5  0   0      0     -62  -56   15"
  "duz_02       1.5  0   0      0     -15  -56   15"
  "duz_03       1.5  0   0      0      32  -56   15"
  "duz_04       1.5  0   0      0     -62  -19   18"
  # --- senaryo 2: donus (yaricap v/wz = 6-8 m) ---
  "donus_01     1.5  0   0      0.25   -6  -19   15"
  "donus_02     1.5  0   0     -0.25   41  -19   15"
  "donus_03     2.0  0   0      0.25  -55   19   16"
  "donus_04     1.6  0   0     -0.20   -8   19   14"
  # --- senaryo 3: yukseklik degisimi ---
  "yukseklik_01 1.5  0  -0.25   0      32   19   20"
  "yukseklik_02 1.5  0   0.25   0     -62   56   12"
  "yukseklik_03 1.5  0  -0.30   0     -15   56   22"
  "yukseklik_04 1.4  0   0.20   0      32   56   13"
)

OZET=${KOK}/sim/ucuslar/k4_ozet.txt
mkdir -p "${KOK}/sim/ucuslar"
: > "${OZET}"

BASARILI=0; BASARISIZ=0
for satir in "${UCUSLAR[@]}"; do
  # shellcheck disable=SC2086
  set -- ${satir}
  AD=$1; VX=$2; VY=$3; VZ=$4; WZ=$5; PX=$6; PY=$7; PZ=$8

  if bash "${BETIKLER}/ucus_kaydet.sh" "${AD}" "${VX}" "${VY}" "${VZ}" "${WZ}" \
       "${SURE}" "${PX}" "${PY}" "${PZ}" | tee /tmp/son_ucus.log | grep -q UCUS_TAMAM
  then
    SONUC=$(python3 "${BETIKLER}/parse_sim_odom.py" "${KOK}/sim/ucuslar/${AD}" 2>&1)
    echo "${SONUC}"
    { echo "### ${AD}"; echo "${SONUC}"; echo; } >> "${OZET}"
    BASARILI=$((BASARILI+1))
  else
    echo "!!! ${AD} BOS CIKTI"
    { echo "### ${AD}: BOS CIKTI"; echo; } >> "${OZET}"
    BASARISIZ=$((BASARISIZ+1))
  fi
  echo
done

echo "=== K4 BITTI: ${BASARILI} basarili, ${BASARISIZ} basarisiz ==="
echo "ozet: ${OZET}"
