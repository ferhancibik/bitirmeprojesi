# Jüriye "çalışıyor" nasıl kanıtlanır

Jüri iddia dinlemez, **çalışırken görmek** ister. Elimizdeki kanıt üç
katmanlı: canlı koşu, kayıtlı görsel, ölçüm defteri. Üçü birbirinin yedeği.

---

## Katman 1 — CANLI KOŞU (en güçlü, provası yapıldı)

Gerçek boru hattı, gerçek modelle, jürinin gözü önünde:

```
py scripts/run_local_session.py --session visdrone_0000289 --detector real
```

**1 Ocak 2027 provası:** 35 kare işlendi, **hata sayısı 0**, süre **1 dk 33 sn**
— üstelik makine o sırada bir eğitimle meşguldü. Boşta daha hızlı.

Ne görülüyor:

| | |
|---|---|
| kare | 35 |
| toplam tespit | **2 193** (kare başına 62,7) |
| çıktı biçimi | TEKNOFEST şeması: `cls`, `landing_status`, `moving_status`, kutu köşeleri |
| yan çıktı | `data/processed/session.sqlite3` — süre ve kanıt kayıtları |

**Ve tekrarlanabilir.** Koşuyu iki kez çalıştırıp çıktıların sha256'sını
karşılaştırdık: `30f56dd7e2e2a861` → `30f56dd7e2e2a861`, **birebir aynı**.
Jüri "sonuçlarınız tesadüf mü" derse cevabı bu: aynı girdi, aynı çıktı.

Bu tek komut beş modülü birden çalıştırıyor: tespit, takip (homografi
telafisiyle), iniş uygunluğu, görsel odometri, referans eşleştirme.

### Canlı demo kuralları
1. **Komutu sunumdan önce bir kez koştur.** Model ağırlığı belleğe girsin.
2. **Makinede başka iş koşmasın.** Eğitim açıkken 1,5 dakika sürüyor.
3. **Terminali büyüt.** Jüri "Hata sayısı: 0" satırını okuyabilmeli.
4. Çökerse panik yok → Katman 2'ye geç, sebebini sonra açıkla. Bir demo
   çökmesi, hazırlıksızlık gibi görünmediği sürece affedilir.

### Kutulu kare görselleri (üretildi)

`py scripts/kutulu_kare_uret.py` → `runs/degerlendirme/kutulu_kareler/`

35 karenin her birine tespit kutuları çizildi, üstlerine sayım şeridi
kondu (kare no, Taşıt, İnsan, hareketli, toplam) ve altı kareden bir
**montaj** üretildi: tek görselle jüriye "çalışıyor" göstermek için.

Renkler proje paletinden: Taşıt mavi, İnsan turuncu. Hareketli taşıtlar
kalın çerçeve + beyaz nokta — TEKNOFEST şemasında insanlar için hareket
durumu uygulanmıyor (-1), o yüzden onlarda işaret yok.

Montaj kareleri **düzenli aralıkla** seçildi (1, 8, 15, 22, 29, 35), en
iyiler ayıklanmadı. Kare 1'de 40, kare 22'de 94 tespit var; fark modelden
değil sahneden — kare 1'in sol yarısını ağaçlar kaplıyor.

**Dürüst not:** demo `conf = 0,25` eşiğinde koşuyor, yani modelin emin
olduğu tespitler. mAP sayıları `conf = 0,001`'de ölçülür (standart); ikisi
farklı sorulara cevap verir ve jüri sorarsa böyle açıklanmalı.

---

## ArduPilot / PX4 simülasyonu kurulsun mu? — DEMO için HAYIR

Değerlendirildi ve **yapılmamasına karar verildi.** Gerekçe:

**1. Kanıt değeri açısından geri adım olurdu.** VisDrone, gerçek bir İHA
kamerasından çekilmiş gerçek görüntüdür. SITL + Gazebo ise sentetik sahne
üretir. "Gerçek hava görüntüsünde çalışıyor"dan "simülasyon görüntüsünde
çalışıyor"a geçmek, jüri gözünde güçlenmek değil **zayıflamaktır**.

**2. Yanlış katmanı simüle eder.** ArduPilot/PX4 SITL *uçuş kontrolünü*
simüle eder: otopilot, PID döngüleri, MAVLink telemetrisi. Bizim projemiz
bir **algılama** projesi. SITL'in simüle ettiği şey bizim katkımızın
bulunmadığı katman.

**3. Zaman.** 1 Ocak'tayız, sunum 8 Ocak. Windows'ta SITL genelde WSL
ister; üstüne Gazebo/AirSim kamera eklentisi, MAVLink köprüsü ve görüntü
akışını boru hattına besleme. İyimser tahminle 2–3 gün — raporun ve saha
çekiminin tam üstüne.

**4. Yeni çökme riski.** Sunum haftasında sisteme yeni bağımlılık eklemek,
çalışan bir demoyu riske atmaktır.

**Zaten yaptığımız daha iyisi.** Sistem bir dış sunucuyla konuşabildiğini
TEKNOFEST istemcisiyle gösteriyor (`src/uav_perception/io/`), ve yerel
benzetim kipi modülleri bağımsız koşturuyor (NFR_002). "Gerçek uçuş
yığınına bağlanabilir mi" sorusunun cevabı bu.

> **Ama odometri ÖLÇÜMÜ için Gazebo ayrı bir konu ve kurulacak.**
> Görsel odometrinin hatasını ölçmek kesin gerçek konum ister; gerçek
> videoda o yok. TEKNOFEST şartnamesi pozisyonu **%40** ile puanlıyor.
> Bkz. [elenenler_defteri.md](elenenler_defteri.md) C5 ve
> [plan/GAZEBO_PLANI.md](plan/GAZEBO_PLANI.md).

**Jüri sorarsa verilecek cevap:** *"SITL'i değerlendirdik. Uçuş kontrolünü
simüle ediyor, algılamayı değil; ve elimizdeki veri zaten gerçek İHA
görüntüsü — simülasyona geçmek kanıtı zayıflatırdı. Uçuş yığınıyla
konuşma yeteneğini TEKNOFEST istemcisiyle gösteriyoruz."*

---

## Katman 2 — KAYITLI GÖRSEL (risksiz yedek)

Canlı koşu sayı üretir; jüri **kutu** görmek ister.

- **Web demo sayfası**: canlı tespit oynatıcı (kutular çizilmiş gerçek
  kareler), 3D Bayraktar TB2 modeli, odometri grafiği, referans eşleştirme
  canlandırması, UAP/UAİ örnekleri. Sağ panelde sahte telemetri **yok** —
  hepsi gerçek proje verisi.
- **Kokpit bölümü** (`kokpit.html`).
- **Etiketli video** (D4) — senin çekeceğin, henüz yok.

Bunlar internet/GPU istemez. Canlı koşu çökerse sunum hiç aksamaz.

---

## Katman 3 — ÖLÇÜM DEFTERİ (jüri sorusu için)

Demo "çalışıyor" der, ölçüm **"ne kadar iyi"** der. Sorulduğunda açılacak:

| soru | belge |
|---|---|
| Ne kadar doğru? | `docs/rapor_sayilari.md` |
| Gerçek zamanlı mı? | `docs/es_gecikme.md` — 33 ms bütçesinde yolo11n@1600 |
| Neyi denediniz de olmadı? | `docs/elenenler_defteri.md` |
| Özgün katkınız ne? | `docs/ozgun_katkilar.md` |
| Test seti ayrı mı? | `tests/test_veri_ayrimi.py` (9 test, sha256 denetimli) |
| Hangi sonuç hangi koddan? | `docs/izlenebilirlik.md` |

---

## Jürinin sorabileceği zor sorular

**"Bu sayılar eğitim verisinden mi?"**
Hayır. Veri ayrımı sha256 ile denetleniyor, testi var (NFR_006).

**"Modeliniz gerçekten mi çalışıyor, ezber mi?"**
35 karelik oturum ezberden koşmuyor; isterseniz başka bir VisDrone
dizisinde canlı koşalım.

**"Neden bu model?"**
16 (model, çözünürlük) çiftini 33 ms bütçesi altında ölçtük. Kapasiteye
harcanan milisaniye çözünürlüğe harcanandan kötü bir yatırım çıktı.

**"Başarısız olduğunuz yer var mı?"** ← en önemlisi
Var ve yazdık: hayalet iniş pistleri (ağırlık düzeyinde teşhis edildi,
cos = 0,998), bandı yanlış yönde aşan iki kol (AB-20, AB-22), iki işletim
arızası, iki kirli gecikme ölçümü. Bu soruya hazır cevap vermek, tüm
sunumdan daha çok güven kazandırır.

---

## Eksikler (dürüstçe)

- **D2 — 60 fotoğraf** çekilmedi.
- **D4 — etiketli video** yok. Katman 2'nin en görsel parçası bu; canlı
  koşu çökerse elde yalnız web sayfası kalır.
- `logs/session_demo.jsonl` **sahte dedektörle** koşulmuş (`--detector none`,
  tespitler boş). Modül bağımsızlığı testi için bilinçli, ama **jüriye bu
  dosya gösterilmemeli.** Gösterilecek olan `session_visdrone_0000289.jsonl`.
