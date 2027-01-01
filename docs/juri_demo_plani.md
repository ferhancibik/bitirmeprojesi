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
