# TEK KİŞİLİK PLAN — Projeyi Kendimiz Bitiriyoruz

**Tarih:** 31 Aralık 2026
**Değişen:** Arkadaşlardan artık iş istenmeyecek. Kalan her şey Ferhan + Claude.
**Kabul:** Colab kullanılabilir, bilgisayar günlerce açık kalabilir.

---

# 0. ÖNCE EN ÖNEMLİ HABER

## Bilgisayarında ekran kartı zaten var

```
NVIDIA GeForce RTX 3050 6GB Laptop GPU   ·   surucu 610.91   ·   6144 MiB
```

Geçen sefer "eğitim yapamazsın" dedim çünkü `torch` **CPU sürümü** kurulu:

```
torch 2.15.0+cpu   ·   cuda False
```

Yani sorun donanım değil, **yanlış paket.** Doğru paket kurulunca kartın açılır.

| | Şu an | CUDA kurulunca |
|---|---|---|
| 1 kare çıkarım | ~6 saniye | ~0,04 saniye |
| 20 epoch eğitim | ~3 gün | **~2,5 saat** |
| YOLO11m eğitimi | imkânsız | bir gece |

> **Colab'a gerek yok.** Arkadaşının makinesi 3050 Ti, seninki 3050 6GB — neredeyse aynı.
> Colab yalnızca yedek plan olarak kalsın (12 saat oturum sınırı, veri yükleme derdi var).

---

# 1. ELİNDE NE VAR, NE EKSİK

## ✅ Elinde olan

| Ne | Durum |
|---|---|
| Kod | 33 commit, 29 modül, 205 test — hepsi geçiyor |
| Eğitilmiş model | `yolo11n_visdrone_v3.pt`, 4 sınıf, çalışıyor (denedim) |
| Bölünme kaydı | `data/splits/visdrone.json` — hangi dosya hangi kümede, SHA-256'sıyla |
| Bütün üretim betikleri | Veri hazırlama, eğitim, ölçüm, ablasyon — hepsi depoda |
| Ekran kartı | RTX 3050 6GB |
| Disk | 93 GB boş |

## ❌ Eksik olan

| Ne | Nasıl kapanır | Süre |
|---|---|---|
| CUDA'lı `torch` | tek komut | 10 dk |
| VisDrone **train** (6.471 görüntü) | indirme, 1.478 MB | ~20 dk |
| VisDrone **test-dev** (test+calib kaynağı) | indirme, 296 MB | ~5 dk |
| İşlenmiş veri klasörleri | betikler yeniden üretir | ~30 dk |

> İndirme bağlantılarını doğruladım, ikisi de çalışıyor (HTTP 200). Toplam ~1,8 GB.
> Veri `.gitignore`'da olduğu için bundle'dan gelmedi — ama **nasıl üretildiği** kayıtlı,
> yani birebir aynısını kurabiliriz.

---

# 2. İŞ BÖLÜMÜ — ÜÇ "KİŞİ" VAR

Artık ekip üç kişi değil; **sen, ben ve makine.**

| Kim | Ne yapar | Neden |
|---|---|---|
| **Makine** (gece) | Bütün eğitimler | Uyurken koşar, senin saatini yemez |
| **Ben** | Ablasyon kodu, arayüz, demo, belgeler, boru hattı | Kod yazmak ve koşturmak bende |
| **Sen** | Kararlar, gerçek çekim, rapor, sunum | Yerine kimse yapamaz |

> **Kritik ayrım:** "15 saat eğitim" artık **senin 15 saatin değil.** Makine koşar.
> Senin asıl kıt kaynağın **oturup çalıştığın saatler** — plan onu koruyacak şekilde kuruldu.

---

# 3. KADEME 1 — ZORUNLU (bunlar olmazsa savunma çöker)

| # | İş | Kim | İnsan saati | Makine |
|---|---|---|---|---|
| Z1 | Dalı birleştir + GitHub'a gönder | ben | 15 dk | — |
| Z2 | **CUDA'lı torch kur**, GPU'yu doğrula | ben | 15 dk | — |
| Z3 | VisDrone train + test-dev indir | ben | 10 dk | 25 dk bekleme |
| Z4 | Veriyi yeniden üret (etiket, bölünme, sentetik) | ben | 20 dk | 30 dk |
| Z5 | ✅ **Slayt H1** = AB-11 homografi telafisi (Makro F1) | ben | bitti | [h1_hareket_telafisi.md](../h1_hareket_telafisi.md) |
| Z6 | ✅ **Slayt H4** = AB-10 RANSAC + AB-9 SIFT/ORB | ben | bitti | [h4_referans_esleme.md](../h4_referans_esleme.md) — yanlış kabul 0,260 → 0,040, bulma 0,761 → 0,964 |
| Z7 | ✅ **Slayt H2** = yanlış "inişe uygun" oranı | ben | bitti | [h2_inis_uygunlugu.md](../h2_inis_uygunlugu.md) — güvenlik freni tutmadı |
| Z8 | ✅ **Slayt H3** = 12 bağımsız İHA uçuşu, eşli bootstrap | ben | bitti | [h3_benzetim.md](../h3_benzetim.md) — KITTI yerine gerçek uçuş |
| Z9 | ✅ İki ayrı H1–H4 karışıklığı giderildi | ben | bitti | [hipotez_eslemesi.md](../hipotez_eslemesi.md) — dosyadaki adlar teslim edilmiş PDF'lere atıf olduğu için değiştirilmedi |
| Z10 | Demoyu güncelle | ben | yerel dosya bitti | 4 bayat sayı düzeltildi; **yayındaki artifact bekliyor** (senin onayınla) |
| Z11 | ✅ İnsan mAP'ı dizi aralığıyla raporlandı | ben | bitti | baskın dizide 0,231 / kalan 30 dizide 0,601 |
| Z12 | **Rapor** | **sen** | 3–4 gün | — |
| Z13 | **Sunum provası** + savunma notları | **sen** | 1 gün | — |

**Toplam: benden ~3 gün, senden ~5 gün.**

> Z5–Z8 niye zorunlu: slaytların H1, H2, H3, H4 diye dört iddiası var ve **üçü hiç ölçülmedi.**
> Slayt değişemediği için ölçümü biz yapacağız. Bu dört madde projenin bilimsel omurgası.

---

# 4. KADEME 2 — ÇOK DEĞERLİ, MAKUL MALİYET

| # | İş | Kim | İnsan saati | Makine |
|---|---|---|---|---|
| D1 | **AB-8** ByteTrack vs SORT, bozulmaya göre kimlik değişimi | ben | 6 saat | — |
| D2 | **UAP/UAİ gerçek çekim** — A4 çıktı + telefon, 50+ kare | **sen** | 2 saat | — |
| D3 | Gerçek çekimle ince ayar ve ölçüm | ben + makine | 1 saat | 1 saat |
| D4 | **Etiketli video** — 1 dk çek, 100 kare elle etiketle | **sen** | 3 saat | — |
| D5 | ✅ Takip nicel ölçümü (MOTA / IDF1) | ben | bitti | [takip_olcumu.md](../takip_olcumu.md) — kutu gürültüsü tespit kaybından beter |
| D6 | **FR_021 inceleme arayüzü** | ✅ bitti | — | [inceleme_arayuzu.md](../inceleme_arayuzu.md) |
| D7 | CI'ya ruff + mypy | ✅ bitti | — | `.github/workflows/test.yml`: ruff + iki işletim sisteminde pytest + uçtan uca demo koşusu. **mypy bilerek yok**, gerekçesi dosyanın içinde |
| D8 | ✅ `docs/simulasyon_karari.md` | ben | bitti | neden gerekti / nasıl yapıldı / neyi karşılamıyor |
| D9 | ✅ Veri kartına 24 dizi ortaklığı işlendi | ben | zaten yapılmış | `veri_karti.md:41`, `veri_bolunmesi.md:31` |

**Toplam: benden ~2,5 gün, senden ~5 saat.**

> D2 ve D4 fiziksel iş — telefonla çekim. Yerine kimse yapamaz ama kısa.
> D2 projenin **en zayıf noktasını** kapatıyor: UAP/UAİ'de gerçek örnek sayısı şu an **sıfır.**

---

# 5. KADEME 3 — MAKİNE GECE KOŞAR (senin saatini yemez)

GPU açıldıktan sonra bunlar ucuzluyor. Akşam başlat, sabah bak.

| # | İş | Makine | Değeri |
|---|---|---|---|
| M1 | AB-7 kalan 3 eğitim | ⛔ engelli | temel ağırlık ve sentetik kümeler bu kopyada yok; 30 dk tahmini geçersiz, önce ~1,5 saatlik temel eğitim gerekiyor |
| M2 | AB-2 / AB-3: **YOLO11s** | ✅ bitti (1,9 saat) | test mAP50 0,511; n ile fark 0,060 → [ablasyon_veri_model.md](../ablasyon_veri_model.md) |
| M3 | **AB-5 HERIDAL** eğitimi | ~1,5 saat + indirme | alan kayması gerekçesi |
| M4 | AB-3: **YOLO11m** | ✅ bitti | test mAP50 0,553; n ile fark 0,102. En zor dizide İnsan yalnız 0,131 → [ablasyon_veri_model.md](../ablasyon_veri_model.md) |
| M5 | İnsan için P2 başlığı denemesi | ✅ bitti | P2 yardım ediyor (+0,020) ama s'yi geçmiyor; parametre başına 18 kat verimli. Tahminim yanlış çıktı, [ablasyon_veri_model.md](../ablasyon_veri_model.md) |

**Toplam ~10 saat makine, 2 gece.** İnsan saati: başlat ve bak, ~1 saat.

---

# 6. BIRAKILANLAR — GEREKÇESİYLE

| Ne | Neden bırakıldı | Raporda ne yazılacak |
|---|---|---|
| ~~Gazebo simülasyonu~~ → **yapıldı** | H3 ölçülemediği için zorunlu hâle geldi; PX4/ROS'suz kısa yoldan kuruldu (gz-jetty, betikli hız komutu) | 12 bağımsız uçuş, H3 ölçüldü; sınırlar `docs/simulasyon_karari.md` |
| **PX4 SITL uçuş dinamiği** | Benzetim PX4'süz yapıldı: yerçekimi kapalı, gövde hız komutuyla sürülüyor | "Uçuş dinamiği modellenmedi; rüzgâr/titreşim/gaz tepkisi kapsam dışı" |
| **Mid-Air veri seti** | Başvuru + onay dış tarafa bağlı, süresi belirsiz | Başvuru yapılır; gelirse bonus, gelmezse H3 araç verisiyle savunulur |
| **ORB-SLAM3** | Derlemesi günler alır, kapsamda değildi | "Karşılaştırma yapılmadı; ölçek kurtarma ile 1,70 m'ye inildi" |
| **IMU tümleştirme (AB-16 B kolu)** | Mid-Air'e bağlı | "Veri bulunamadı" |
| **AB-8 / D1: ByteTrack ↔ SORT** | Yöntem gerekçesi, aşağıda | "Karşılaştırma yapılmadı; gerekçe bu tabloda" |
| **RIFT / termal–RGB (LLVIP)** | İkinci bir sensör ve yeni kalibrasyon zinciri gerektirir; sistem tek RGB kamera varsayar | "Termal kol kapsam dışı; görünür bantta SIFT eşlemesi H4'te ölçüldü" |
| **UAVDT** | Aday olarak incelendi; VisDrone aynı görevi daha yoğun etiketle karşılıyor, yeni bir alan katmıyor | "İncelendi, kullanılmadı — gerekçe veri kartında" |
| **RT-DETR** | Koşulluydu ("çekirdek tamamlanırsa"); çekirdek bütçeyi doldurdu. Ayrıca AB-3 kapasite eksenini zaten ölçtü ve darboğazın çözünürlük tarafında olduğu çıktı | "Mimari ailesi karşılaştırması yapılmadı; kapasite ekseni AB-3'te, çözünürlük ekseni ablasyon belgesinde ölçüldü" |

> Bırakmak ayıp değil — **sessizce bırakmak** ayıp. Her biri için gerekçe yazılacak.

### RT-DETR neden bırakıldı (1 Ocak 2027)

Rapor bunu "çekirdek tamamlanırsa sınırlı karşılaştırma" diye **koşullu**
yazmıştı; koşul gerçekleşmedi, çekirdek bütçeyi doldurdu. Ama asıl gerekçe
bütçe değil, **ölçülmüş bir bulgu**:

RT-DETR'ın vaadi daha iyi bir mimari. Oysa AB-3 kapasite eksenini n/s/m ile
ölçtü ve en zor dizide İnsan 7,7 kat parametreye rağmen 0,131'de kaldı. Sonra
çözünürlük ekseni ölçüldü: aynı nano 1600 pikselde 0,2176 yapıyor — yani
**mimari değiştirmeden, sadece girdiyi büyüterek m'nin bir buçuk katı.**

Bu rejimde bir mimari karşılaştırmasının getirisi, çözünürlük çalışmasının
getirisinin yanında küçük kalıyordu. Kaynak oraya harcandı.
Ayrıntı: [ablasyon_veri_model.md](../ablasyon_veri_model.md).

### AB-8 neden bırakıldı (31 Aralık 2026)

Kurulu `supervision` 0.24.0 yalnız **ByteTrack** içeriyor; SORT için `filterpy`
gerekiyor ve kurulu değil. Geriye SORT'u kendim yazmak kalıyordu.

Bırakma gerekçesi teknik değil, **yöntemsel**: kendi yazdığım, kendi
ayarladığım bir SORT'u kütüphane olgunluğundaki bir ByteTrack'le
karşılaştırmak adil bir karşılaştırma olmaz. Üstelik asimetri bizim **zaten
kullandığımız** takipçinin lehine çalışır — yani çıkacak sonuç, kendi
seçimimizi doğrulayan bir sonuç olurdu. Böyle bir sayıyı rapora koymak,
hiç ölçmemekten daha kötüdür.

Takip zaten ölçülmemiş değil: [takip_olcumu.md](../takip_olcumu.md) ByteTrack'i
MOTA/IDF1 ile iki bozulma taramasında ölçüyor (12 uçuş, uçuş başına 8 araç,
kimlikler kuruluş gereği kesin). Eksik olan tek şey ikinci bir takipçiyle
karşılaştırmadır.
> Jüri "niye yapmadınız" diye sorduğunda cevabın hazır olacak.

---

# 7. GÜN GÜN

```
GUN 1   Z1 yedek · Z2 GPU · Z3 indirme · Z4 veri        [ben]
        aksam:  M1 + M2 egitimleri basla                 [makine gece]
        sen:    D2 UAP/UAI cekimi (2 saat, telefon)

GUN 2   Z5 slayt H1 (homografi)                          [ben]
        Z10 demo sayilarini duzelt
        aksam:  M3 + M4 egitimleri                       [makine gece]
        sen:    D4 etiketli video (3 saat)

GUN 3   Z6 slayt H4 (RANSAC + SIFT)                      [ben]
        D3 gercek cekimle ince ayar

GUN 4   Z7 slayt H2 (kalite -> yanlis inis)              [ben]
        Z8 + Z9 + Z11  hipotez duzeni ve raporlama

GUN 5   D1 AB-8 ByteTrack vs SORT                        [ben]
        D5 takip nicel olcumu

GUN 6   D6 FR_021 inceleme arayuzu                       [ben]
        D7 + D8 + D9

GUN 7+  sen: RAPOR  (3-4 gun)                            [sen]
        ben: rapora sekil, tablo, grafik uretimi

SON 1   sen: SUNUM PROVASI                               [sen]
```

**Takvim:** benim kısmım ~6 gün, seninki ~5 gün ve **çakışabilir** — ben deneyleri koşarken
sen rapora başlayabilirsin. Toplam **2 hafta**, rahat çalışırsan 3.

> Finale kaç hafta kaldığını hâlâ bilmiyorum. Söylersen günleri ona göre sıkıştırırım.

---

# 8. İLK ÜÇ KOMUT — ŞİMDİ

### 1 · Ekran kartını aç

```
py -m pip install --index-url https://download.pytorch.org/whl/cu130 "torch==2.14.1+cu130" "torchvision==0.29.1+cu130"
```

`torch 2.15.0+cpu` → `2.14.1+cu130`. ultralytics `torch>=1.8.0` istiyor, **uyumlu**.
Sürücün 610.91, CUDA 13'ü destekliyor.

### 2 · Doğrula

```
py -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

`True` ve `NVIDIA GeForce RTX 3050 6GB Laptop GPU` görmeliyiz.

### 3 · Veriyi indir

İkisi birden ~1,8 GB, bağlantıları doğruladım. Komutları ben kurarım.

---

# 9. RİSK

| Risk | Olasılık | Ne yapılacak |
|---|---|---|
| 33 commit tek bilgisayarda, yedeksiz | **yüksek** | **Z1, bugün** |
| CUDA kurulumu `torch`'u bozar | düşük | Sürüm numaraları sabit; bozulursa `+cpu`'ya dönülür |
| 6 GB bellek YOLO11m'e yetmez | ✅ gerçekleşmedi | m 640 pikselde ve `--batch 8` ile 4,94 GB kullandı; tarif bozulmadan sığdı |
| Rapor deneyler bitmeden yazılamaz | **kesin** | Z5–Z8 ilk 4 güne alındı, sen 7. günde başlarsın |
| Gerçek UAP/UAİ çekimi atlanır | orta | D2 sadece 2 saat — **atlama** |
| Tek kişiyiz, hastalanırsın | orta | Kademe 1 bitince proje zaten savunulabilir |

---

# 10. "BİTTİ" NE DEMEK

### Kademe 1 bitince proje **savunulabilir:**
- [ ] İş GitHub'da, yedekli
- [ ] Slaytın H1, H2, H3, H4'ünün **dördü de** sayıyla ölçülmüş
- [ ] B'nin deneyleri D1–D4 diye kanıt olarak yazılmış
- [ ] Demo ve artifact yeni sayıları gösteriyor
- [ ] İnsan mAP dizi aralığıyla veriliyor
- [ ] Rapor yazıldı, sunum prova edildi

### Kademe 2 bitince proje **iyi:**
- [ ] ByteTrack seçimi ölçümle gerekçeli
- [ ] Takip nicel ölçüldü
- [ ] UAP/UAİ'de gerçek örnek var
- [ ] FR_021 arayüzü çalışıyor
- [ ] CI yeşil (pytest + ruff + mypy)
- [ ] Bırakılan her iş gerekçesiyle yazılı

---

# 11. SON SÖZ

Arkadaşların gitti ama **işi bitmiş halde bıraktı** — özgün katkı kodda, ölçülmüş,
dürüstçe yazılmış. Senin devraldığın şey yarım bir proje değil.

Kalan boşluk şu: slaytların dört hipotez vaat ediyor, üçü ölçülmemiş. Onları ölçeriz.
Ekran kartın açılınca eğitim derdi de biter.

> **Bugün iki şey:** yedek al, ekran kartını aç. Gerisi sırayla gelir.
