# Gorsel Odometri Notlari (FR_013-015)

## Gercek veriyle ilk test sonucu (2026-12-15)

Taban surum (`BaselineVisualOdometry`), su ana kadar SADECE sentetik
goruntulerle test edilmisti. KITTI odometry sequence 00'in ilk 151
karesinden olusan kucuk, acik kaynakli bir ornek (gercek goruntuler +
resmi ground-truth pozlar; kaynak: github.com/Transportation-Inspection/
visual_odometry, bkz. `scripts/eval_vo_kitti_sample.py`) ile ilk gercek
veri testi yapildi.

Senaryo: karelerin ilk %60'i (90 kare) "saglikli GPS" olarak isaretlendi
(VO her karede ground truth ile yeniden hizalandi - FR_014). Son %40'inda
(61 kare) GPS kesintisi simule edildi (ground truth VO'ya VERILMEDI,
sadece degerlendirme icin saklandi - FR_015/H3).

Sonuclar (ortalama Oklid hatasi, `evaluation/metrics.py::mean_euclidean_error`):

| Bolum | Ortalama hata | RMSE |
|---|---|---|
| Saglikli GPS (hizalaniyor) | 0.699 m | 1.001 m |
| GPS kesintisi (sadece VO) | 16.660 m | 18.055 m |

Gorsellestirme: `docs/vo_kitti_sample_trajectory.png`.

**Yorum:** Bu sayilar, asagidaki "bilinen zaaf" bolumunde teorik olarak
anlatilan monokuler olcek belirsizliginin GERCEK veride de ciddi bir
sapmaya yol actigini somut olarak gosteriyor (61 karede - KITTI 10fps'te
~6 saniye - ortalama hata 24 kat artiyor). Bu, ORB-SLAM3'e gecisin
("Onerilen yol" bolumu) neden gerekli oldugunu akademik olarak
gerekcelendiren ilk nicel kanit. Sadece 151 karelik kucuk bir ornek
oldugu icin istatistiksel genellemesi sinirli (bootstrap/Bonferroni
analizi icin daha uzun diziler - tum KITTI sequence 00 veya Mid-Air -
gerekir), ileride genisletilebilir.

## Duzeltme (2026-12-26): poz biriktirme hatasi

Yukaridaki tablo ve grafik ESKI koda aittir. Eski surum, kareler arasi donus ve otelemeyi
yanlis eksende biriktiriyordu ve kesinti karelerini de hizalamaya katiyordu. Kesin
izdusumlu sentetik 3B ucusta (`tests/test_vo_geometry.py`) kesinti hatasi:

| Kare basina sapma acisi | Eski | Yeni |
|---|---|---|
| 0 derece | 3.7 m | 0.49 m |
| 0.5 derece | 12.0 m | 0.52 m |
| 1.5 derece | 15.9 m | 0.55 m |

Duzlemsel harekette (KITTI araci gibi) sentetik testte eski ve yeni arasinda anlamli fark
cikmadi. Bu yuzden 16.66 m'nin bu hatadan kaynaklandigi SOYLENEMEZ. KITTI ornegi bu makinede
olmadigi icin olcum yenilenmedi; rapora yazilmadan once `scripts/eval_vo_kitti_sample.py`
yeniden calistirilmalidir.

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
