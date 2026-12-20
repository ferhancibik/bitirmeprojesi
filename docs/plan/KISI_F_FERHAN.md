# FERHAN — Proje Sahibi
## Görev Dosyası

**Proje:** Hava Aracı Görüntülerinden Çok Görevli Algılama ve Konum Kestirimi
**Depo:** https://github.com/ferhancibik/bitirmeprojesi
**Rolün:** Rapor, sunum, arayüz, yöntem ablasyonları, kalite kapıları, koordinasyon
**Takım:** **F (sen)** · A (veri ve model) · B (sistem ve güvenilirlik)

---

# 0. Rolünün Mantığı

İki ana işin var: **rapor** ve **sunum**. Bunlar hafif işler değil.

Teknik görevlerin bilinçli olarak şöyle seçildi:

> **Sunumda anlatacağın şeyleri sen yapacaksın.**

- **İnceleme arayüzü** → demoda gösterilecek olan şey
- **Yöntem ablasyonları** → *"neden ByteTrack?"* sorusunun sayısal cevabı
- **CI ve kalite kapıları** → *"mühendislik disiplini"* iddianın kanıtı
- **Lisans envanteri** → hazır bileşen sorularının cevabı

Böylece savunmada anlattığın her şeyin arkasında **kendi yaptığın iş** olacak.

---

# 1. GÖREVLERİN

---

## F1 · Rapor *(ana iş, sürekli)*

### Ritim
A ve B'den çıkan her `docs/*.md` **o hafta** rapora aktarılacak. **Sona bırakma** —
son hafta entegrasyon krizi bu projenin en büyük riski.

### Rapora mutlaka girecek dürüstlük maddeleri

- [ ] **Etiket hatası bulundu ve düzeltildi** (A1) — bu bir zafiyet değil, **güç göstergesi**:
      *"şemada hata bulduk, kaynağından doğruladık, düzelttik, farkı ölçtük"*
- [ ] UAP/UAI verisi **%100 sentetik**, gerçek örnek sayısı açıkça yazılı
- [ ] Hangi hipotezler doğrulandı, hangileri **reddedildi**
- [ ] ORB-SLAM3 neden kullanılamadı
- [ ] Simülasyon NO-GO olduysa gerekçesi
- [ ] Test setinin ne zaman ayrıldığı ve **eğitimde hiç kullanılmadığı**
- [ ] Ablasyonlardaki **negatif sonuçlar** (işe yaramayan denemeler)

> 🔑 Bu maddeler raporu **zayıflatmaz, güçlendirir.** Sınırını bilen bir mühendis,
> sınırı olmadığını iddia edenden daha güvenilirdir.

---

## F2 · Sunum *(ana iş)*

`docs/sunum/` altında hazır belgeler:

| Dosya | İçerik |
|---|---|
| `konusma_metni.md` | Slayt slayt konuşma metni, süre etiketli |
| `savunma_notlari.md` | Hocanın sorabileceği her şey + cevaplar |
| `butun_sunumun_mantigi.md` | 15 slaydın her birinin mantığı |
| `teknoloji_karar_tablosu.md` | Neden bu teknoloji — alternatifleriyle |
| `kalkinma_plani_uyumu.md` | 12. Kalkınma Planı maddeleriyle eşleşme |
| `anlamak_icin*.md` | Zor kavramların sıfırdan anlatımı |

### Güncellenmesi gerekecek
Yeniden eğitim sonrası **bütün sayılar değişecek**. Ablasyonlar bitince
`teknoloji_karar_tablosu.md`'deki her "neden bu" satırının arkasına **sayı** gelecek.

---

## 🔬 F3 · Yöntem Ablasyonları — Takip ve Eşleştirme
**Öncelik: Yüksek · Tahmini: 4-5 gün · Sprint 3**

### Neden sen?
Çünkü savunmada bu soruları **sen** cevaplayacaksın. Kendi ölçtüğün sayıyı
savunmak, başkasının tablosunu okumaktan çok farklı.

### Ortak protokol
Tohum **42** · test setinde ölç · tek değişken · `runs/ablation/` · 3 tekrar

---

### AB-8 · Neden ByteTrack? (SORT değil) ⭐ en önemli ablasyonun

Bu, projenin **anlatısının tam merkezi.** İddian şu:

> *"ByteTrack düşük skorlu kutuları atmıyor, ikinci turda eşleştiriyor —
> bu yüzden bulanık ve kalabalık karelerde kimlik korunuyor."*

Bu bir **iddia**. Şimdi ölçeceksin.

| Kol | Takipçi |
|---|---|
| A | SORT |
| B | **ByteTrack** (mevcut) |

**Kritik tasarım:** A'nın bozulma modülünü (`degradation.py`) kullan.
Aynı videoyu **bozulma seviyesi 0'dan 5'e** kadar işle.

**Ölçülecek:** kimlik değişimi sayısı (ID switches), takip kaybı, MOTA/IDF1

**Beklenen grafik:**
```
Kimlik değişimi
    │           SORT ╱
    │              ╱
    │           ╱
    │      ╱ ByteTrack
    │ ──────────────
    └─────────────────── Bozulma seviyesi
      0  1  2  3  4  5
```

Yani: **temiz karede ikisi benzer, bozulma arttıkça SORT çöker, ByteTrack dayanır.**

✅ **Çıktı:** *"Bozulma seviyesi 4'te SORT X kimlik değiştirirken ByteTrack Y yaptı.
Düşük skorlu kutuları saklamanın faydası bu."*

> Bu grafik sunumda **tek başına bir slayt** olmayı hak ediyor.

---

### AB-9 · Neden SIFT? (ORB değil)

İddia: *"SIFT ölçek ve döndürmeye dayanıklı; İHA'nın yüksekliği sürekli değişiyor."*

| Kol | Özellik çıkarıcı |
|---|---|
| A | ORB (hızlı) |
| B | **SIFT** (mevcut) |
| C | AKAZE |

**Test:** referans görüntüyü **ölçekle** (0,5× … 2,0×) ve **döndür** (0° … 180°),
her durumda doğru eşleşme oranını ve RANSAC iç-nokta oranını ölç.

Ayrıca **süreyi** de ölç — ORB'un hızlı olduğu doğru, bedeli ne?

✅ **Çıktı:** *"2× ölçek değişiminde ORB iç-nokta oranı %X'e düşerken SIFT %Y'de kaldı;
SIFT Z ms daha yavaş ama kullanılabilir sınırda."*

---

### AB-10 · RANSAC gerekli mi?

| Kol | Aykırı eleme |
|---|---|
| A | Yok (ham eşleşmeler) |
| B | Lowe oran testi |
| C | **Lowe + RANSAC** (mevcut) |

**Ölçülecek:** yanlış kabul oranı — *farklı* bir sahne verildiğinde
"eşleşme var" diyor mu? (yanlış pozitif)

✅ **Çıktı:** RANSAC'ın eklediği güvenliğin sayısı.

---

### AB-11 · Homografi telafisi gerçekten gerekli mi? ⭐

İddia: *"Kamera hareket ederken duran nesne de hareketli görünür; homografi
bunu telafi ediyor."*

| Kol | Hareket sınıflandırma |
|---|---|
| A | Ham piksel hareketi (telafi yok) |
| B | **Homografi telafili** (mevcut) |

**Test:** kameranın hareket ettiği, nesnelerin durduğu sahne.

**Beklenen:** A her şeye "hareketli" diyecek, B doğru ayıracak.

✅ **Çıktı:** *"Kamera hareketliyken telafisiz sistem duran araçların %X'ini
'hareketli' sanıyor; telafiyle bu oran %Y'ye iniyor."*

> ⚠️ Homografinin sınırını da yaz: **düz zemin varsayıyor.** Engebeli arazide hata yapar.

---

### ✅ F3 Kabul kriteri
- [ ] 4 ablasyon koşuldu (AB-8 … AB-11)
- [ ] `docs/ablasyon_yontem.md`: tablo + grafikler + yorum
- [ ] AB-8 için bozulma–kimlik değişimi grafiği çizildi
- [ ] Sonuçlar `docs/sunum/teknoloji_karar_tablosu.md`'ye **işlendi**
- [ ] Negatif sonuçlar da yazıldı

---

## F4 · İnceleme Arayüzü (FR_021)
**Öncelik: Orta-Yüksek · Tahmini: 1 hafta · Sprint 3-4**

### Gereksinim metni
> *"Kaydedilmiş oturumda kare, kutu, hareket/iniş kararı, konum ve referans ret
> gerekçesi gösterilecektir. En az bir örnek oturum baştan sona incelenecek;
> **arayüz kapalıyken çekirdek işlem sürdürülebilecektir.**"*

### Neden sen?
Demoyu sen yapacaksın. Zaten `algin-demo` sayfasını da sen yönetiyorsun —
bu onun devamı.

### Dosya
`src/uav_perception/review/`

### Gösterilecekler
| Alan | Kaynak |
|---|---|
| Kare görüntüsü + kutular | DB `Kare`, `Gozlem` |
| Hareket kararı (hareketli/duran) | `motion_status` |
| İniş kararı (UAP/UAI/karar yok) | `landing` |
| Konum kestirimi | `Konum` |
| **Referans ret gerekçesi** | `Eslesme` — *neden* reddedildi |
| **Kanıt vektörü + İYİ/ORTA/ZAYIF** | B2'nin tablosu |
| **Karar / çekinme** | B3'ün çıktısı |

### ⚠️ Gereksinimin iki açık şartı
1. **Arayüz kapalıyken çekirdek işlem sürmeli** — arayüz bir *eklenti*, bağımlılık değil.
   Bunu test et: arayüzü hiç başlatmadan `session_runner` çalışmalı.
2. **NFR_008:** kararlar **yalnız renkle değil, metinle de** gösterilecek
   (renk körlüğü erişilebilirliği). Yeşil kutu yetmez, yanında "UYGUN" yazmalı.

### ✅ Kabul kriteri
- [ ] Bir oturum **baştan sona** gezilebiliyor (ileri/geri kare)
- [ ] Yedi alanın hepsi gösteriliyor
- [ ] Arayüz kapalıyken çekirdek çalışıyor — **test edildi**
- [ ] Kararlar metinle de yazılı (NFR_008)
- [ ] `docs/inceleme_arayuzu.md`: ekran görüntüleri

---

## F5 · CI ve Kalite Kapıları
**Öncelik: Orta · Tahmini: 2 gün · Sprint 1**

### Neden erken?
Bir kez kurulur, **projeyi sonuna kadar korur.** A ve B paralel çalışacak;
testleri kıran bir birleştirme fark edilmezse günler kaybedilir.

### Dosya
`.github/workflows/ci.yml`

```yaml
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install -r requirements.txt
      - run: ruff check src tests
      - run: mypy src/uav_perception/schema.py src/uav_perception/db.py
      - run: pytest tests -q
```

### ✅ Kabul kriteri
- [ ] Her PR'da otomatik çalışıyor
- [ ] `ruff` temiz
- [ ] `mypy` en az `schema.py`, `db.py` ve `reliability/` için temiz
- [ ] README'ye **durum rozeti** eklendi
- [ ] **Testler kırmızıyken PR birleştirilemiyor** (branch protection)
- [ ] A ve B'ye kural bildirildi

---

## F6 · Lisans Envanteri (NFR_010)
**Öncelik: Orta · Tahmini: 1 gün · Sprint 1**

### Dosya
`docs/lisans_envanteri.md`

| Bileşen | Tür | Lisans | Not |
|---|---|---|---|
| **ultralytics** | kütüphane | **AGPL-3.0** | ⚠️ Yayılgan lisans |
| YOLO11n ağırlıkları | model | AGPL-3.0 | ⚠️ |
| OpenCV (contrib) | kütüphane | Apache-2.0 | ✅ |
| PyTorch | kütüphane | BSD-3 | ✅ |
| supervision | kütüphane | MIT | ✅ |
| SQLAlchemy | kütüphane | MIT | ✅ |
| pydantic | kütüphane | MIT | ✅ |
| VisDrone | veri | *doğrula* | Akademik |
| KITTI | veri | CC BY-NC-SA | ❌ ticari değil |
| Mid-Air | veri | Akademik; ticari için izin | ❌ |
| Bayraktar TB2 (3B) | varlık | **CC BY 4.0** | ✅ **atıf zorunlu** |
| A'nın ekleyeceği veriler | veri | A bildirecek | — |

### ⚠️ ultralytics AGPL-3.0 — bunu bil
AGPL **yayılgan** bir lisans: türev çalışmayı dağıtırsan kaynak kodu açmak
zorundasın. Akademik bitirme projesi için **sorun değil**, ama *"bu ürünleşir mi?"*
sorusu gelirse bu bir kısıt.

> Bunu **bilmek ve söylemek artı puandır.** Çoğu öğrenci farkında değildir.

### ✅ Kabul kriteri
- [ ] Her bileşenin lisansı **kaynağından** doğrulandı (tahmin değil)
- [ ] Atıf gerektirenler listelendi ve **atıflar yapıldı**
- [ ] AGPL etkisi bir paragrafla açıklandı

---

## F7 · Kararlar *(sürekli, hafif ama kritik)*

A ve B bu kararları **senden bekliyor**. Geciktirirsen onlar bloke olur.

| # | Karar | Kime lazım | Ne zaman |
|---|---|---|---|
| 1 | Hedef risk **α** kaç olacak? *(öneri: 0,10)* | B | Sprint 1 |
| 2 | İnsan mAP hedefi? *(öneri: 0,55)* | A | Sprint 1 |
| 3 | Bölünme oranı 70/15/15 uygun mu? | A | Sprint 1 |
| 4 | Hangi ek veri kümeleri alınacak? | A | Sprint 2 |
| 5 | Son model hangisi? | A | A4 bitince |
| 6 | Simülasyon NO-GO olursa onay | B | 5. iş günü |

---

## F8 · Demo ve Sergi Paketi *(hafif)*

Demo kalıcı klasörde: `C:\Users\ferhan\Desktop\algin-demo`

```powershell
py -m http.server 8777 --directory C:/Users/ferhan/Desktop/algin-demo
```
→ http://localhost:8777

> **Sergide yerel çalıştır** — internet ve giriş gerektirmez, çok daha güvenli.

### Yapılacaklar
- [ ] Yeni sayılar geldikçe güncelle (yeniden eğitim sonrası hepsi değişecek)
- [ ] F3'ün ablasyon grafiklerini ekle
- [ ] F4'ün inceleme arayüzünü bağla
- [ ] Sergi öncesi **başka bir makinede** dene

---

## F9 · Haftalık Entegrasyon Kontrolü *(~1 saat/hafta)*

Her hafta sonu:

- [ ] `master`'da **bütün testler geçiyor** mu?
- [ ] A ve B'nin dalları birleşti mi? (bekleyen PR var mı)
- [ ] Bu haftanın kabul kriterleri sağlandı mı?
- [ ] Yeni çıkan `docs/*.md` rapora aktarıldı mı?
- [ ] Kimse bloke mi? (bekleyen karar/teslim var mı)

> Bu bir saatlik iş, projeyi son hafta krizinden kurtarır.

---

# 2. Zaman Planı

| Sprint | Görevlerin |
|---|---|
| **Sprint 1** | **F5** (CI) · **F6** (lisans) · **F7** kararları ver · rapor iskeleti |
| **Sprint 2** | Rapor: yöntem bölümü · demo güncelle · F9 |
| **Sprint 3** | **F3** (ablasyonlar) · **F4** başla · rapor: bulgular |
| **Sprint 4** | **F4** bitir · rapor bitir · sunum provası · sergi paketi |

---

# 3. Kontrol Listesi

- [ ] F1 — Rapor bitti
- [ ] F2 — Sunum hazır, prova yapıldı
- [ ] F3 — 4 yöntem ablasyonu bitti, karar tablosuna işlendi
- [ ] F4 — İnceleme arayüzü çalışıyor (FR_021)
- [ ] F5 — CI yeşil, kalite kapıları aktif
- [ ] F6 — Lisans envanteri bitti (NFR_010)
- [ ] F7 — Bütün kararlar verildi
- [ ] F8 — Demo güncel, sergi paketi hazır
- [ ] F9 — Haftalık kontroller aksatılmadı

---

**Son not:** Senin işin "az teknik" değil — **farklı teknik.** A modeli,
B güvenilirlik katmanını kuruyor; sen projenin **anlatılabilir ve savunulabilir**
olmasını sağlıyorsun. Ablasyonlar ve arayüz olmadan proje çalışır ama
**savunulamaz.**
