## 1. Tek cümlede

Aşağı bakan İHA kamerasından gelen görüntü akışını işleyip aynı anda beş görevi
yürüten bir algılama ve konum kestirim sistemi: nesne tespiti, taşıt hareketi
analizi, iniş alanı uygunluğu, GPS kesildiğinde görsel konum kestirimi ve
referans nesne eşleştirme.

Isparta Uygulamalı Bilimler Üniversitesi, Bilgisayar Mühendisliği bitirme
projesi. Teknik kapsam TEKNOFEST Havacılıkta Yapay Zekâ Yarışması görevlerine
dayanıyor. Sunum: 8 Ocak 2027.

## 2. Bağlam ve kısıtlar

- Dört sınıf: **İnsan, Taşıt, UAP** (Uygun Ayrılma Alanı), **UAİ** (Uygun
  olmayan Ayrılma Alanı). UAP/UAİ, sahaya serilen 4,5 m çapında dairesel
  işaretlerdir — UAP açık mavi, UAİ kırmızı.
- Donanım hedefi mütevazı: ölçümler **CPU** üzerinde yapılıyor, GPU eğitim için
  kullanılıyor. Bu yüzden hız/doğruluk dengesi projenin merkezinde.
- Gereksinimler FR_001–021 / NFR_001–010 olarak numaralı ve her modülün
  docstring'i ilgili ID'ye atıf yapıyor.
- Lisans AGPL-3.0 (ultralytics bağımlılığı AGPL olduğu için zorunlu).

## 3. Mimari

`src/uav_perception/` altında, hepsi tek bir `session_runner.py` içinde birleşen
modüller:

| Modül | Görev | Yöntem |
|---|---|---|
| `detection/detector.py` | FR_005 nesne tespiti | YOLO11n, 4 sınıf |
| `tracking/tracker.py` | FR_007 takip | ByteTrack, yalnız Taşıt |
| `tracking/motion_compensation.py` | FR_008 kamera hareketi telafisi | ORB + RANSAC homografi |
| `tracking/motion_status.py` | FR_009 hareket durumu | telafili yer değiştirme |
| `landing/suitability.py` | FR_010–012 iniş uygunluğu | görünürlük + engel + zamansal tutarlılık |
| `odometry/visual_odometry.py` | FR_013–015 görsel odometri | taban sürüm + Umeyama hizalama |
| `reference_matching/sift_matcher.py` | FR_016–018 referans eşleştirme | SIFT + RANSAC, reddetme dâhil |
| `quality.py` | FR_004 görüntü kalite kontrolü | bulanıklık, tekrar, hata yönetimi |

Veri tabanı SQLite; şema Oturum / Kare / Gözlem / Konum / Referans / Eşleşme /
Deney tablolarından oluşuyor. Çıktı, resmî TEKNOFEST protokolüne göre
doğrulanıyor (`pipeline/output_schema.py`).

Test durumu: **225 test geçiyor**, CI GitHub Actions üzerinde yeşil.

## 4. Veri

| Küme | Ne | Büyüklük |
|---|---|---|
| VisDrone (4 sınıfa indirgenmiş) | gerçek İHA görüntüleri, eğitim | 7.019 görüntü |
| VisDrone test | ölçümlerin tamamı burada | 1.037 görüntü / 49.503 kutu |
| Sentetik UAP/UAİ | kendi üretecimiz, üç sürüm | 4.130 görüntü |
| HERIDAL | arama-kurtarma, insan sınıfı | indiriliyor (~%93) |
| KITTI örneği | odometri doğrulaması | — |

Sentetik üreteç üç sürüm geçirdi: v1 düz yapıştırma, v2 iyileştirilmiş, **v3**
perspektif dönüşümü + gölge + örtülme + zemin dokusu çeşitliliği. Bu üç sürüm
arasındaki fark AB-7 deneyinin konusu (aşağıda) ve projenin en öğretici bulgusu.

Etiket sağlığı tarandı: VisDrone'un kendi etiketlerinde **1 dejenere kutu**
(yüksekliği sıfır) ve **8 birebir kopya kutu** bulundu, temizlendi; test kümesi
etkilenmedi, dolayısıyla önceki bütün ölçümler geçerli kaldı.

## 5. Ölçülen sonuçlar

Sistem modeli (`yolo11n_visdrone_v3.pt`, 1600 piksel), VisDrone test kümesinde:

| Sınıf | Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|---|
| Tümü | 0,731 | 0,570 | **0,615** | 0,345 |
| Taşıt | 0,841 | 0,782 | 0,835 | 0,535 |
| İnsan | 0,622 | **0,359** | 0,396 | 0,156 |

**İnsan recall'u 0,359 projenin en zayıf noktası** ve bunu saklamıyoruz. Sebebi
ölçüldü: en zor dizide yayalar 640 pikselde ortanca **3,5 piksel** boyutunda.

İşlemci süresi (kare başına, CPU, 30 kare ortancası):

| Ayar | Süre | Test mAP50 |
|---|---|---|
| YOLO11n @640 | 32 ms | 0,451 |
| YOLO11n + P2 @640 | 47 ms | 0,471 |
| YOLO11n @1280 | 85 ms | 0,576 |
| YOLO11n + P2 @1280 | 143 ms | 0,579 |
| YOLO11m @640 | 159 ms | 0,553 |
| YOLO11n @1600 | 273 ms | 0,587 |

## 6. Yedi ablasyon deneyi

| # | Soru | Bulgu |
|---|---|---|
| AB-1 | Etiket düzeltmesi işe yaradı mı? | Evet, ölçüldü |
| AB-2 | Neden YOLO11? | **İddia doğrulanmadı.** v8n→11n farkı 0,003; boyut değiştirmek (11n→11s) 0,060. Sürüm seçimi bakım gerekçesiyle savunulmalı, doğrulukla değil |
| AB-3 | Model boyutu ne kazandırıyor? | n 0,451 / s 0,511 / m 0,553 — azalan getiri |
| AB-4 | Bozulmaya dayanıklılık | 6 bozulma türü × 6 seviye ızgarası |
| AB-5 | Ek veri işe yarıyor mu? | HERIDAL eğitimi bekliyor |
| AB-6 | Konformal tahmin kalibre mi? | α = 0,10 hedefi, ampirik 0,1008 (n=300) |
| AB-7 | Sentetik çeşitlilik işe yarıyor mu? | **Evet, ama tepe skor olarak değil** (aşağıda) |

### AB-7 ayrıntısı — projenin en iyi bulgusu

İki üreteçle (v2 düz, v3 çeşitli) eğitilen modeller, iki ayrı sınavda, üç
tohumla:

| Eğitim verisi | v2 sınavında | v3 sınavında | Üreteç değişince |
|---|---|---|---|
| v2 (düz) | **0,735** ± 0,002 | 0,429 ± 0,006 | **−0,306** |
| v3 (çeşitli) | 0,492 ± 0,011 | 0,495 ± 0,009 | **+0,003** |

v2 ile eğitilen model kendi sınavında parlıyor ama üreteç değişince çöküyor —
yani üretecin kendi imzasını ezberlemiş. v3 ile eğitilen hiç düşmüyor.
**Çeşitlilik tepe skoru değil, genellemeyi satın alıyor.**

Dürüstlük notu: ortak doğrulama kümesi v3 üretecinden geldiği için checkpoint
seçiminde v3 koluna küçük bir avantaj var, ve iki sınav da sentetik.

## 7. Tasarım kararlarının gerekçesi

Bu projede savunulabilirliğin ölçüye dayanmasına özen gösterildi; birkaç
tahminimiz ölçünce yanlış çıktı ve belgeye öyle yazıldı.

- **Neden nano model?** Doğruluktan değil, hızdan. AB-3 medium'un daha doğru
  olduğunu gösteriyor; nano seçiminin bedeli artık sayıyla belli.
- **Neden 1600 piksel?** Ölçüm, hesabı kapasiteye değil çözünürlüğe harcamanın
  daha verimli olduğunu gösterdi: nano@1280, medium@640'ı hem daha hızlı hem
  daha doğru geçiyor. Sistem ayarı (`config/default.yaml: imgsz 1600`) bu
  bulguyla uyumlu çıktı.
- **P2 başlığı (stride 4) eklendi mi?** Denendi: @640'ta +0,020, @1280'de
  yalnızca +0,003 kazandırıyor ama süreyi 85→143 ms'ye çıkarıyor. Beklentimiz
  daha yüksekti; belgeye "tahminim yanlış çıktı" diye yazıldı.
- **RT-DETR neden bırakıldı?** Çözünürlük bulgusu, aynı bütçenin nano+yüksek
  çözünürlükte daha iyi döndüğünü gösterdiği için.

## 8. Demo yüzeyleri

İki ayrı sunum arayüzü var:

**(a) İnteraktif web sitesi** — sergi için hazırlanan tek sayfalık demo:
https://claude.ai/artifact/Pafbbq3Wdygz5HG5iVscbZ

Koyu kokpit temalı; sol tarafta beş görev modülü, içinde canlı tespit
oynatıcı, mAP grafikleri, KITTI odometri sonucu, UAP/UAİ örnekleri ve
animasyonlu SIFT referans eşleştirme görselleştiricisi var. Hero bölümünde
Three.js ile yüklenen gerçek bir **Bayraktar TB2** modeli fareyle 360°
döndürülebiliyor (Sketchfab, TheDevilsEye, CC BY 4.0 — künye sayfada).

Önemli bir tasarım kararı: referans mockup'taki sahte telemetri (irtifa, hız,
GPS koordinatı) **bilinçli olarak eklenmedi**; sağ panelde hep gerçek proje
verileri gösteriliyor. Akademik dürüstlük kaygısıyla.

**(b) Kokpit ekranı** — `kokpit.html`, ayrı ve tamamlanmış bir HUD arayüzü
(58 KB). Sitedeki "06 Kokpit" bölümünün dolu hâli.

## 9. Bilinen zayıf yanlar

Bunlar gizlenmiyor, belgelerde yazılı:

1. **İnsan recall 0,359.** En zor dizide yayalar 3,5 piksel; hiçbir ayar
   yeterli gelmiyor (en iyisi 0,218).
2. **Gerçek İHA uçuşunda hiç ölçülmedi.** EuRoC MAV veri kümesi bu boşluğu
   kapatmak için indirilecek (iç mekân ve aşağı bakmıyor, yani kısmî çözüm).
3. **Gerçek UAP/UAİ fotoğrafı yok.** İşaretler basılıp fotoğraflanacak
   (60 fotoğraflık çekim listesi hazır); şu an yalnız sentetik veri var.
4. **AB-5 (HERIDAL) eğitimi henüz yapılmadı.**
5. Depodaki iki örnek kare VisDrone türevi ve depo açık — veri kartının
   "yeniden dağıtmayın" tutumuyla çelişiyor, açık madde olarak kayıtlı.
6. Mid-Air görsel odometri kümesi erişilemediği için bırakıldı.

## 10. Şu an koşan işler

- Dört YOLO sürümünün (v9t, v10n, v12n, **YOLO26n**) aynı tarifle eğitimi —
  AB-2'yi genişletip "sürüm değil boyut önemli" bulgusunu sınamak için.
- HERIDAL indirmesi (~%93) → ardından AB-5.
- Rapor şekilleri üretiliyor (renk körlüğü denetiminden geçmiş palet, hepsi
  ölçüm dosyalarından otomatik çiziliyor).

## 11. Fikir almak istediğim konular

Bu brifingi okuyan bir modele sorulabilecek, gerçekten açık olan sorular:

1. İnsan recall'unu 0,36'dan yukarı çekmek için, CPU bütçesini çok
   büyütmeden ne denenebilir? (dilimli çıkarım / SAHI? kayıp fonksiyonu
   değişikliği? sınıf dengeleme?)
2. Sentetik–gerçek alan farkını kapatmak için hangi yöntem bu ölçekte
   makul? (alan rastgeleleştirme zaten var; stil aktarımı değer mi?)
3. AB-7'deki "ortak doğrulama kümesi v3'ten geliyor" yanlılığını, yeniden
   eğitim yapmadan nasıl raporlamalı?
4. Bitirme raporunda bu kadar çok "tahminim yanlış çıktı" bulgusu olması
   lehte mi aleyhte mi okunur, nasıl çerçevelenmeli?
