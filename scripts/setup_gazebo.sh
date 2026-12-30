#!/usr/bin/env bash
# Gazebo Jetty kurulumu (WSL2 / Ubuntu 26.04 "resolute")
# Calistirma:  wsl -d Ubuntu -- bash /mnt/c/Users/ferhan/Desktop/bitirme-projesi/scripts/setup_gazebo.sh
# Sudo sifresi bir kez sorulur; sonrasi 15 dakika onbellekte kalir.
set -euo pipefail

# root isek sudo gerekmez; degilsek sudo kullanilir (sifre sorar).
if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo"; fi

echo "=== 1/5 · Dagitim kontrolu ==="
. /etc/os-release
echo "    ${PRETTY_NAME} (${VERSION_CODENAME})"
if [ "${VERSION_CODENAME}" != "resolute" ]; then
  echo "    UYARI: beklenen 'resolute', bulunan '${VERSION_CODENAME}'. Yine de denenecek."
fi

echo "=== 2/5 · On gereksinimler ==="
${SUDO} apt-get update -qq
${SUDO} apt-get install -y -qq curl lsb-release gnupg ca-certificates

echo "=== 3/5 · Gazebo deposu ekleniyor ==="
${SUDO} curl -fsSL https://packages.osrfoundation.org/gazebo.gpg \
  --output /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
ARCH="$(dpkg --print-architecture)"
CODENAME="$(lsb_release -cs)"
printf 'deb [arch=%s signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable %s main\n' \
  "${ARCH}" "${CODENAME}" | ${SUDO} tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null
echo "    /etc/apt/sources.list.d/gazebo-stable.list yazildi"

echo "=== 4/5 · Paket listesi yenileniyor ==="
${SUDO} apt-get update -qq

echo "=== 5/5 · gz-jetty kuruluyor (birkac yuz MB) ==="
${SUDO} apt-get install -y gz-jetty

echo
echo "=== KURULUM BITTI ==="
gz sim --versions 2>/dev/null || true
echo "gz surumu: $(gz --version 2>/dev/null | head -1 || echo bilinmiyor)"
echo "KURULUM_BASARILI"
