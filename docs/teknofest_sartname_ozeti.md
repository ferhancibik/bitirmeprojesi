# TEKNOFEST şartnamesi: çalıştığını nasıl göstermek gerekiyor

Kaynak: **2026 Havacılıkta Yapay Zeka Yarışması Teknik Şartnamesi**
(v1, 20.04.2026, 33 sayfa), teknofest.org'dan indirilip okundu — 1 Ocak 2027.

---

## Cevap: üç aşama, hiçbiri "demo" değil

| # | Aşama | Ne oluyor | Puana etkisi |
|---|---|---|---|
| 1 | **Ön Tasarım Raporu** | 22/04/2026'ya kadar t3kys.com'a | **Yok** (katılım şartı) |
| 2 | **Çevrimiçi Yarışma Simülasyonu** | Sunucuya bağlanıp kare kare tahmin gönderme; ön eleme | Geçemezsen finale gidemezsin |
| 3 | **Yarışma oturumları + sunum** | Yarışma alanında, 4 oturum | Puanın tamamı |

Yani jüriye "bakın çalışıyor" diye bir şey **gösterilmiyor** — sistem
sunucuya bağlanıp sonuç gönderiyor, sunucu puanlıyor. Gösterim değil,
**ölçüm**.

### Yarışma oturumları nasıl işliyor

- **4 oturum**, her biri **75 dakika** (ilk 15 dk hazırlık + 60 dk yarışma)
- Her oturumda **2 250 video karesi**
- Öncesinde **75 dakikalık test oturumu** (900 kare, puana etkisi yok)
- Bağlantı **ethernet kablosuyla yerel ağa**; **internet kesinlikle yok**
- Her oturumun gizli bir teması var: "Güneşli", "Zorlu Hava Şartları",
  "Akşam", "Deniz Üstü" örnek veriliyor
- Oturuma takımdan aynı anda 3 kişi girebiliyor

---

## Puan nasıl dağılıyor — burası önemli

| Puan türü | Oran |
|---|---|
| **İkinci Görev — Pozisyon Tespiti** | **%40** |
| Birinci Görev — Nesne Tespiti | %25 |
| Üçüncü Görev — Görüntü Eşleme | %25 |
| Final Tasarım Raporu | %5 |
| Yarışma Sunumu | %5 |

**En büyük kalem pozisyon kestirimi (%40), nesne tespiti değil (%25).**

### Görev 1 — tespit
mAP, **IoU eşiği 0,5**. Bizim mAP50 ile birebir aynı ölçüt.
Ayrıca: *iniş durumu yanlışsa o sınıfın AP'si düşüyor; hareket durumu
yanlışsa yine düşüyor.* Yani **hayalet UAP/UAİ doğrudan puan kaybı.**

### Görev 2 — pozisyon
Ortalama Öklid hatası:
`E = (1/N) · Σ √((x̂−x)² + (ŷ−y)² + (ẑ−z)²)`

### Görev 3 — eşleme
Yine mAP; ayrıntı revizyona bırakılmış.

---

## Şartnameyle aramızdaki üç gerilim

### 1. Hız puanlanmıyor — bizim çerçevemiz 33 ms üzerine kurulu

Şartname, madde 7:

> *"Yarışmacılardan saniyede 1 görüntü karesi işleyebilecek donanıma
> sahip olmaları yeterli olacaktır. Algoritmanın çalışma hızı, bir
> puanlandırma kriteri değildir."*

Bizim eş-gecikme çerçevemiz **33 ms** (30 FPS) bütçesi varsayıyor.
Şartnamenin istediği **1 000 ms**. Otuz kat gevşek.

**Sonucu ne:** TEKNOFEST puanı hedefse model seçimimiz yanlış olur.

| | süre | mAP50 | 1000 ms'ye sığar mı |
|---|---|---|---|
| yolo11n @1600 *(sistem ayarı)* | 23,1 ms | 0,5868 | evet |
| yolo11s @1280 *(33 ms kazananı)* | 26,8 ms | 0,6201 | evet |
| **yolo11m @1600** | 91–133 ms | **0,6530** | **evet** |

1 000 ms'lik bütçede 33 ms kazananının üstüne **+0,0329** daha duruyor.
33 ms'de m@1600 elenmişti; 1 000 ms'de elenmiyor.

**Ama bu çerçeveyi çöpe atmaz.** İki ayrı soru var ve ikisi de meşru:
- *"TEKNOFEST'te en çok puanı ne alır?"* → m@1600
- *"Gerçek bir İHA'da 30 FPS ile ne koşar?"* → n@1600

Bitirme jürisi ikincisini sorar, yarışma sunucusu birincisini ölçer.
Karar: **çerçeveyi koru, ama raporda iki bütçeyi ayrı ayrı göster** ve
yarışmaya gidilecekse m@1600 ile gidilsin.

### 2. En çok puan getiren görev bizim en zayıf tarafımız

Pozisyon %40 ama odometrimiz "taban sürüm, zayıf" durumda ve **İHA
görüntüsünde hiç ölçülmedi** (yalnız KITTI araç verisinde). Bu, 31 Aralık
Gazebo planının var oluş sebebi: odometriyi ölçmek için **kesin gerçek
konum** gerekiyor ve gerçek videoda o yok.

### 3. Sunum başlıkları bizim güçlü yanımıza denk geliyor

Şartnamenin önerdiği sunum başlıkları arasında **"Alternatif Algoritmalar"**
ve **"Yenilikçi Yaklaşım"** var. `elenenler_defteri.md` ve
`ozgun_katkilar.md` tam bu iki başlık için yazılmış durumda.

Sunum: **5 dakika**, **3 kişilik hakem heyeti**, soru sorulabiliyor.

---

## Bizim lehimize olanlar

- **IoU 0,5** — ölçtüğümüz metrik zaten bu
- **İnternet yok** — NFR_001 (çevrimdışı çalışma) zaten şart koşulmuş
- **İstenen platform serbest** — Python/PyTorch sorun değil
- **Protokol kodda uygulanmış** — `io/teknofest_client.py`, resmi depodan
  çıkarılmış uç noktalarla
- Donanım zayıflığı yarışmayı etkilemeyecek şekilde düzenleniyor

## Dikkat

- Bu **2026** şartnamesi. Katılım 2027'ye olacaksa yeni sürüm çıkar;
  özellikle Görev 3 puanlaması "revizyonlarda" denmiş.
- Ön Tasarım Raporu **puana etkisiz** ama teslimi zorunlu.
- Final Tasarım Raporu teslim edilmezse **dereceye girilemiyor**.
