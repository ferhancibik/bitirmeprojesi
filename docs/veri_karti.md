# Veri kartı ve lisans envanteri (A7, NFR_010)

Lisanslar 27 Aralık 2026'da kaynağın kendi sayfasından ya da paketin kendi kaydından okundu.
Sayılar diskteki etiket dosyalarından sayıldı. Hukukî görüş değildir.

## Açık konular (önce bunlar)

1. **VisDrone için yazılı bir lisans bulunamadı.** Resmî GitHub deposunda lisans dosyası yok, resmî
   sitenin ana, indirme ve yarışma sayfalarında kullanım şartı metni bulunamadı. "Akademik kullanıma
   açık" ifadesi yaygındır ama kaynağından doğrulanamadı. Görüntüler yeniden dağıtılmamalı, raporda
   kaynak gösterilmeli, gerekirse veri sahibine yazılmalıdır.
2. **Ultralytics AGPL-3.0'dır.** Ultralytics bu lisansı yazılım ve modelleri için kullanıyor.
   ✅ **Karara bağlandı (1 Ocak 2027):** depo AGPL-3.0 ile lisanslandı (`LICENSE`), gerekçesi
   `README.md` içinde. Seçim serbest değildi — AGPL'li bir kütüphaneyi kullanan ve dağıtılan
   çalışma da AGPL uyumlu olmak zorundadır.
3. **KITTI ticarî kullanıma kapalıdır** (CC BY-NC-SA 3.0).
4. ~~**Herkese açık depoda VisDrone türevi görüntü var.**~~ ✅ **Kapandı (1 Ocak 2027):**
   `sim/ornek/k3_ucus_karesi.png` ve `k4_ucus_karesi.png` izlemeden çıkarıldı ve
   `.gitignore`'a eklendi; dosyalar yalnız yerel diskte duruyor. `sim/ucuslar/*/kareler/`
   ve `sim/materials/*.png` zaten dışarıdaydı, bu iki örnek gözden kaçmıştı.

   **Dürüstlük notu:** bu, dosyaları HEAD'den çıkarır ama **git geçmişinden çıkarmaz**;
   eski commit'lerden hâlâ indirilebilirler. Geçmişi yeniden yazmak (`filter-repo`)
   yayımlanmış tarihi bozacağı için yapılmadı. Yeni klon yapan biri bu görüntüleri
   almaz; geçmişi kasten tarayan biri alır. Bu bilinçli bir takastır.
5. ~~**Deponun kendi lisans dosyası yok.**~~ ✅ **Kapandı (1 Ocak 2027):** `LICENSE` eklendi
   (AGPL-3.0). Veri kümeleri bu lisansın dışındadır, kendi koşulları geçerlidir.

## Veri kümeleri

### VisDrone2019-DET

| Alan | Değer |
|---|---|
| Kaynak | Tianjin Üniversitesi, github.com/VisDrone/VisDrone-Dataset; dosyalar Ultralytics aynasından |
| Lisans | **Belirtilmemiş** (yukarıda) |
| Kullanım | eğitim, doğrulama, kalibrasyon, test |
| Sentetik mi | Hayır |

| Bölüm | Görüntü | Kutu | Taşıt | İnsan |
|---|---|---|---|---|
| train | 6.471 | 343.205 | %69,0 | %31,0 |
| val | 548 | 38.759 | %64,0 | %36,0 |
| test-dev | 1.610 | 75.102 | %63,5 | %36,5 |

- **Sınıf eşlemesi:** `pedestrian`, `people` → İnsan. `car`, `van`, `truck`, `bus`, `bicycle`, `motor`,
  `tricycle`, `awning-tricycle` → Taşıt (TEKNOFEST 2026 şartnamesi 2.1.1). `ignored-regions` ve
  `others` kullanılmaz.
- **Bölünme:** [veri_bolunmesi.md](veri_bolunmesi.md). test-dev, çekim dizisi bazında calib (573) ve
  test (1.037) olarak ayrıldı.
- **Bilinen yanlılıklar:** Çin'de, ağırlıkla kentsel çekim. Taşıtın içinde otomobil baskın (train'de
  %61). Calib'in %60'ı tek gece dizisi, test'in %50'si tek dizi. Test'teki o dizide yayalar 640
  piksel ölçekte ortanca 3,5 pikseldir. Resmî train ve val 24 dizi paylaşır.
- Fotoğraf kümesidir; takip, hareket ve odometri için kullanılamaz.

### Sentetik UAP/UAİ

| Alan | Değer |
|---|---|
| Kaynak | Ekip üretimi, `scripts/generate_synthetic_uap_uai_v2.py` |
| Lisans | Arka planlar VisDrone görüntüsüdür, onun belirsizliğini taşır |
| Sentetik mi | **EVET. Gerçek UAP/UAİ görüntüsü sayısı sıfırdır.** |
| Görüntü | train 800, val 100, test 200 (her birinde 1 işaret) |
| Bölünme | Her bölümün arka planı yalnız kendi VisDrone bölümünden |

İşaretler düz bir çizimin yapıştırılmasıdır: gölge, kumaş dokusu ve örtülme yoktur. Eğitim ve test
aynı üreteçten çıkar. Sonuçları gerçek başarı olarak sunulamaz.

### HERIDAL (yalnız AB-5 deneyi için)

| Alan | Değer |
|---|---|
| Kaynak | Zenodo 5662351, "HERIDAL dataset in keras-retinanet PASCAL VOC format" |
| Lisans | CC BY 3.0 (Zenodo kaydından) |
| Kullanım | **hazırlama betiği** yazıldı ve test edildi (`scripts/prepare_heridal.py`); veri bu kopyada yoktu, 31 Aralık 2026'da indirildi; hiçbir modelin eğitiminde henüz kullanılmadı |
| İndirme | 8,31 GB tek zip (Zenodo 5662351) |
| Görüntü | listelerde 1.546 eğitim+doğrulama, 101 test (4000×3000) |
| Sınıf eşlemesi | `person` → İnsan; taşıtlar etiketli değildir |
| Bilinen sorun | Test görüntülerinin 75'i eğitimde de var; 168 eğitim görüntüsü bu yüzden atıldı |

### Gazebo benzetim uçuşları (kendi ürettiğimiz)

| Alan | Değer |
|---|---|
| Kaynak | Bu proje üretti: `scripts/ucus_kaydet.sh`, Gazebo (gz-jetty, Apache-2.0) |
| Boyut | 12 uçuş × ~205 kare ≈ 2.500 kare, 1,4 GB |
| Kullanım | Yalnız H3 (konum kesintisinde odometri hatası) |
| **Türetildiği veri** | **Zemin dokusu gerçek VisDrone karelerinden kurulmuş mozaiktir** (`scripts/make_sim_ground.py`) |
| Lisans | Zincirleme VisDrone'a bağlı — aşağıya bakınız |

**Lisans zinciri.** Zemin dokusu VisDrone karelerinden üretildiği için her
benzetim karesi VisDrone türevi piksel taşır. VisDrone'un yazılı lisansı
bulunamadığından (yukarıdaki açık konu 1), benzetim kareleri de
**yeniden dağıtılmamalıdır**. Bu yüzden `.gitignore`:

- `sim/ucuslar/*/kareler/` — uçuş kareleri depoya girmez
- `sim/materials/*.png` — doku depoya girmez (yeniden üretilebilir)

Depoya yalnız ölçüm çıktıları girer: `gercek_konum.csv`, `kamera.json`,
`ucus.json`. Bunlar sayıdır, görüntü değildir; H3'ün yeniden üretilebilmesi
için gereklidir.

⚠️ **Açık konu:** `sim/ornek/` altındaki 4 örnek PNG izlenmektedir ve bunların
ikisi (`k3_ucus_karesi.png`, `k4_ucus_karesi.png`) VisDrone türevi zemini
tanınabilir biçimde göstermektedir. Depo herkese açıktır. Karar verilmelidir
(bkz. açık konu 4).

### KITTI Odometry örneği

| Alan | Değer |
|---|---|
| Kaynak | KITTI sequence 00'ın ilk 151 karesi, github.com/Transportation-Inspection/visual_odometry üzerinden |
| Lisans | KITTI verisi: CC BY-NC-SA 3.0. Aracı deponun MIT lisansı veriyi kapsamaz |
| Kullanım | odometri ölçümleri (B6, H3) |
| Bilinen yanlılık | Yerdeki otomobil kamerası, İHA değil |

### COCO (dolaylı)

Eğitim `yolo11n.pt` ağırlığıyla başladı; bu ağırlık COCO ile ön eğitimlidir. COCO verisi indirilmedi.
COCO etiketleri CC BY 4.0'dır; görüntülerin telifi COCO'ya ait değildir ve Flickr koşullarına tabidir.
Ağırlık dosyası Ultralytics'in AGPL-3.0 lisansı altındadır.

### Kullanılmayanlar

TinyPerson, SeaDronesSee, UAVDT ve Mid-Air indirilmedi. İndirilmeden önce lisansları
kaynağından okunup buraya eklenmelidir.

## Yazılım lisansları

| Paket | Sürüm (`.venv`) | Lisans |
|---|---|---|
| ultralytics | 8.4.260 | **AGPL-3.0** |
| torch, torchvision | 2.11.0, 0.26.0 | BSD |
| supervision | 0.24.0 | MIT |
| OpenCV | 5.1.0 | Apache 2.0 |
| numpy, scipy, pandas | | BSD |
| SQLAlchemy, pydantic, PyYAML, pytest | | MIT |
| requests | | Apache 2.0 |
| tqdm | 4.70.2 | MPL-2.0 ve MIT |
| matplotlib | | PSF tabanlı |
| Gazebo (gz-jetty) | benzetim, WSL2 | Apache-2.0 |

## Kaynaklar

- VisDrone: https://github.com/VisDrone/VisDrone-Dataset , https://aiskyeye.com
- KITTI: https://www.cvlibs.net/datasets/kitti/
- COCO: https://github.com/cocodataset/cocodataset.github.io (`dataset/termsofuse.htm`)
- Ultralytics: https://github.com/ultralytics/ultralytics
- Gazebo: https://gazebosim.org

---

## KUSUR-1 — etiket sağlık taraması (1 Ocak 2027)

**Bulgu: VisDrone'un kendi etiketlerinde bozuk kutular var ve bizim
dönüştürücümüz onları süzmeden geçiriyordu.**

`scripts/etiket_saglik_taramasi.py` yazıldı ve `visdrone_4sinif` kümesinin
7.019 etiket dosyası tarandı. Aranan: biçim hataları, dejenere kutular,
kare sınırını aşan kutular, birebir kopyalar, kare alanının %90'ından büyük
kutular, boş dosyalar.

| Bulunan | Adet |
|---|---|
| Birebir kopya kutu | 8 |
| Dejenere kutu (sıfır en ya da boy) | 1 |

Dejenere örnek: `9999985_00000_d_0000020`, kaynaktaki satır
`611,158,4,0,1,4,0,0` — **yükseklik sıfır**. Kusur VisDrone'da; biz onu
aynen aktarmışız.

**Neden önemli:** sıfır alanlı kutu eğitimde tanımsız IoU üretir; birebir
kopya kutu ise o nesneye iki kat ağırlık verir. İkisi de sessiz bozulmadır —
hata vermez, sadece sonucu azıcık kaydırır.

### Ne yapıldı

1. **Dönüştürücü sertleştirildi.** `scripts/prepare_yolo_dataset_real.py`
   artık dejenere ve kopya kutuları yazmıyor, kaç tane süzdüğünü bildiriyor.
   Asıl düzeltme budur: elle temizlik tekrarlanamaz, kuralın üretim
   noktasında olması gerekir.
2. **Diskteki etiketler aynı kuralla temizlendi** (9 dosya). Tarama tekrar
   koşuldu: *hiçbir sorun bulunamadı*.

### Dürüst sınır

Modeller bu düzeltmeden **önce** eğitildi. Etkisi 38.759 kutuda 9 kutudur
(**%0,023**); ölçülebilir bir fark yaratmaz, bu yüzden yeniden eğitilmedi.

Temizlik yalnız `visdrone_4sinif` içinde kutu buldu (1 + 8 = 9, toplamla
birebir aynı). **Test kümesine dokunulmadı**, dolayısıyla bu belgedeki ve
ablasyon belgesindeki bütün test ölçümleri geçerliliğini korur.

Sentetik kümeler (`synth_train`, `synth3_train`, `synthetic_uap_uai_v3`) ve
`visdrone_test` ayrıca tarandı: **temiz**.
