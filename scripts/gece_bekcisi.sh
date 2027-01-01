#!/usr/bin/env bash
# GECE BEKCISI -- kuyrugun sabaha kadar ilerlemesini guvence altina alir.
#
# NEDEN GEREKLI: Coken is kuyrugu ilerletir (betik exit kodunu alir ve bir
# sonrakine gecer), ama ASILAN is kuyrugu sonsuza kadar bekletir. 1 Ocak
# gecesi yolo26n 41. turda asildi ve elle oldurulene kadar kuyruk durdu.
# Bekciye bakan kimse yoksa, bir asilma butun geceyi yer.
#
# NE YAPAR: Her 5 dakikada en yeni egitim gunlugunun yazma zamanina bakar.
# GPU'da surec varken gunluk ESIK_DK dakikadir yazmiyorsa is asilmis sayilir;
# bekci GPU'daki python surecini oldurur, kuyruk bir sonraki ise gecer.
#
# NE YAPMAZ: Kendi kendine is baslatmaz, kuyrugu degistirmez, iki kereden
# fazla mudahale etmez (sonsuz oldurme dongusu olmasin diye). Her seyi
# gunluge yazar; sabah okunacak tek dosya odur.
#
# Kullanim: bash scripts/gece_bekcisi.sh

set -u
cd "$(dirname "$0")/.." || exit 1

ESIK_DK=20           # bu kadar dakika yazmayan egitim asilmis sayilir
ARALIK=300           # kontrol araligi (saniye)
EN_COK_MUDAHALE=2    # bundan fazla oldurme yapma
GUNLUK=runs/gece_gunlukleri/bekci.log

mkdir -p runs/gece_gunlukleri

yaz() {
  echo "[$(date +%H:%M)] $*" | tee -a "$GUNLUK"
}

gpu_surec_sayisi() {
  nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | grep -c .
}

gpu_pidler() {
  nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | tr -d " "
}

kuyruk_kosuyor() {
  ps -ef 2>/dev/null | grep -v grep \
    | grep -cE "kuyruk_sonrasi\.sh|olcum_tekrar\.sh"
}

# En son yazilan egitim/olcum gunlugu kac dakikadir sessiz?
#
# DIKKAT -- bekci KENDI gunlugunu saymaz. Ilk yazimda sayiyordu: bekci her
# 5 dakikada bekci.log'a yazdigi icin "en yeni dosya" hep kendi gunlugu
# oluyor, sessizlik hep 0 okunuyor ve ASILMA HIC TESPIT EDILMIYORDU. Bekcinin
# kendi nefesini hayat belirtisi sanmasi, bekci olmamasindan beterdir.
sessizlik_dk() {
  en_yeni=$(ls -t logs/train/*/results.csv runs/gece_gunlukleri/*.log \
    2>/dev/null | grep -v "bekci.log" | head -1)
  if [ -z "$en_yeni" ]; then
    echo 9999
    return
  fi
  simdi=$(date +%s)
  dosya=$(date -r "$en_yeni" +%s 2>/dev/null || echo "$simdi")
  echo $(((simdi - dosya) / 60))
}

# Oldurmeden once surecin gercekten bizim python surecimiz oldugunu dogrula.
# Bekci yalniz python.exe oldurur; baska hicbir surece dokunmaz.
python_mu() {
  tasklist //FI "PID eq $1" //FO CSV //NH 2>/dev/null | grep -qi '"python.exe"'
}

yaz "=== gece bekcisi basladi (esik ${ESIK_DK} dk, aralik $((ARALIK / 60)) dk) ==="

mudahale=0
while true; do
  if [ "$(kuyruk_kosuyor)" -eq 0 ]; then
    yaz "kuyruk betikleri bitmis -- bekci gorevini tamamladi"
    break
  fi

  surec=$(gpu_surec_sayisi)
  sessiz=$(sessizlik_dk)
  sicaklik=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader \
    2>/dev/null | tr -d " ")

  if [ "$surec" -gt 0 ] && [ "$sessiz" -ge "$ESIK_DK" ]; then
    if [ "$mudahale" -ge "$EN_COK_MUDAHALE" ]; then
      yaz "ASILMA SUPHESI (${sessiz} dk sessiz) ama mudahale siniri doldu -- dokunulmuyor"
    else
      mudahale=$((mudahale + 1))
      yaz "ASILMA: GPU'da $surec surec var, gunluk ${sessiz} dakikadir sessiz"
      for pid in $(gpu_pidler); do
        if python_mu "$pid"; then
          yaz "  oldurulen python sureci: $pid"
          taskkill //PID "$pid" //F > /dev/null 2>&1 \
            || yaz "  UYARI: $pid oldurulemedi"
        else
          yaz "  ATLANDI (python degil, dokunulmuyor): $pid"
        fi
      done
      yaz "  mudahale $mudahale/$EN_COK_MUDAHALE -- kuyruk sonraki ise gecmeli"
      sleep 60
    fi
  else
    yaz "saglikli: GPU ${sicaklik}C, $surec surec, gunluk ${sessiz} dk once yazdi"
  fi

  sleep "$ARALIK"
done

yaz "=== bekci bitti ==="
