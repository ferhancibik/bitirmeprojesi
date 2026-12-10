# Gorsel Odometri Notlari (FR_013-015)

## Durum

Gereksinim raporunda (FC-GR-01, bolum 9.1) ana yontem **ORB-SLAM3**
olarak planlanmistir. Bu depoda su anda `odometry/visual_odometry.py`
icinde **OpenCV tabanli basit bir monokuler VO** (ozellik takibi +
Essential Matrix + `recoverPose`) bulunur. Bu, gecici bir taban surumudur,
nihai yontem degildir.

## Neden ORB-SLAM3 hemen kurulmadi

ORB-SLAM3, Windows'ta su bagimliliklarin kaynaktan derlenmesini gerektiren
bir C++ kutuphanesidir:

- Pangolin (görsellestirme; headless modda devre disi birakilabilir)
- g2o
- DBoW2 / DBoW3
- Eigen3
- OpenCV (C++ build, Python wheel'i yetmez)

Bu derleme zinciri MSVC + CMake ile saatler surebilir ve otomatik,
gozetimsiz calistirmaya uygun degildir (build hatalari genellikle elle
mudahale gerektirir).

## Onerilen yol: Docker + Linux konteyner

Bu makinede **Docker Desktop kurulu** oldugu icin en pratik yol:

1. `Dockerfile.orbslam3` ile Ubuntu tabanli bir imaj kurup ORB-SLAM3'u
   headless (Pangolin gorsellestirme KAPALI) olarak derlemek.
2. Python tarafinda ORB-SLAM3'un C++ API'sine `pybind11` sarmalayicisi
   (acik kaynak `ORB_SLAM3-PYTHON` benzeri projeler mevcuttur) ile
   erismek, veya konteyner icinde kucuk bir soket/REST servis acip
   `odometry/visual_odometry.py` ile AYNI arayuzu (process_frame ->
   TranslationEstimate) sunan bir `OrbSlam3Client` yazmak.
3. `config/default.yaml` -> `odometry.backend: "orb_slam3"` secenegine
   gecildiginde `OrbSlam3Client` kullanilir; `"baseline_opencv"` ile
   geriye donuk uyumluluk korunur (NFR_002: modulerlik).

Bu, zaman alan ve kendi basina bir is paketi olusturan bir adimdir;
bitirme planindaki "Kasim 3-4. hafta: tespit, takip ve konum" paketinin
bir parcasi olarak ayrica ele alinmalidir.

## Taban surumun bilinen zaafi

`recoverPose`, yalnizca **birim uzunlukta** bir oteleme vektoru dondurur
(monokuler olcek belirsizligi). Bu demektir ki ardisik kare ciftlerinin
GERCEK hiz farki taban surumde yansimaz; biriktirilen "olceksiz"
yorungenin SEKLI de gercek yorungeden sapabilir. `odometry/alignment.py`
(Umeyama benzerlik donusumu) bunu TAMAMEN duzeltemez - yalnizca saglikli
segmentlerdeki global olcek/donme/otelemeyi hizalar, adim-ici hiz
degiskenligini duzeltmez.

Bu nedenle kesinti deneylerinde (FR_015, H3) taban surumun hatasi ayrica
ve acikca "baseline_opencv" etiketiyle raporlanmali, ORB-SLAM3'e gecis
sonrasi sonuclar KARISTIRILMAMALIDIR.
