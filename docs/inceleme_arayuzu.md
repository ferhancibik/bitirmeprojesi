# İnceleme arayüzü (FR_021)

Kaydedilmiş bir oturumu kare kare gezip her kararın **neden** öyle verildiğini
gösteren yerel araç. 31 Aralık 2026'da yazıldı.

Çalıştırma:

```
py scripts/run_local_session.py --session visdrone_0000289 --detector real
py scripts/review_ui.py
```

Sonra `http://127.0.0.1:8799`.

## Kabul kriterleri ve karşılanma biçimi

| Kriter | Nasıl karşılandı |
|---|---|
| Bir örnek oturum baştan sona incelenebiliyor | 35 karelik gerçek VisDrone oturumu, 2.193 tespit, 2 referans, 11 eşleşme kaydı |
| **Arayüz kapalıyken çekirdek işlem sürüyor** | Mimari ayrım + iki yapısal test + işlevsel koşu (aşağıda) |
| Kararlar metinle de gösteriliyor, yalnız renkle değil (NFR_008) | Her karar `*_text` alanıyla dönüyor; kutuların üstüne de metin basılıyor |

### "Arayüz kapalıyken çekirdek işlem sürüyor" nasıl kanıtlandı

Bu, çalışma zamanında bir kez deneyip geçilecek bir şart değil; bağımlılık yanlış
yöne kurulursa ileride sessizce bozulur. Üç katmanda bağlandı:

1. **Mimari.** `src/uav_perception/review/` yalnızca okur. İşleme hattını
   çağırmaz, veritabanına yazmaz, ayrı bir süreç olarak açılıp kapanır.
2. **Yapısal testler** (`tests/test_review.py`): inceleme paketinin
   `uav_perception.pipeline`, `detection` veya `tracking` modüllerini import
   etmediği ve içinde `commit/add/delete/flush` çağrısı bulunmadığı test ediliyor.
   Biri bu bağımlılığı eklerse test kırılır.
3. **İşlevsel koşu.** Arayüz süreci durdurulup bağlantı reddedildiği
   doğrulandıktan sonra tam bir oturum koşuldu: 30 kare, hata sayısı 0.

## Ekranda ne var

- **Kareler şeridi** — sıra, nesne sayısı, kalite uyarıları, kanıt derecesi
- **Kare görüntüsü** — tespit kutuları, üstlerinde sınıf ve hareket kararı metni;
  bulunan referans kesik mavi çerçeveyle
- **Nesne kararları** — sınıf, güven, iz kimliği, hareket ve iniş durumu (metin)
- **Konum** — sağlık, tahmin, iz durumu; FR_014 son geçerli konuma dönüşü açıkça yazılı
- **Referans eşleşmesi** — bulundu/reddedildi + **ret gerekçesi** + eşleşen nokta sayısı
- **Kanıt vektörü** — derece, çekinme, üç boyut puanı, 13 ham gösterge
- **İzlenebilirlik** — kod sürümü, çalışma ağacının temiz olup olmadığı,
  yapılandırma özeti, model dosyası ve özeti, tohum (NFR_007)

## Örnek oturum

`scripts/make_local_session.py` gerçek bir VisDrone doğrulama dizisinden
(`0000289`, 35 kare, yoğun cadde sahnesi) oturum kurar.

Depodaki `data/local_sessions/demo` bir **birim test düzeneğidir**: kareleri
rastgele gürültü. İşleme hattını sınamak için doğru ama arayüzü onun üzerinde
göstermek anlamsız — ekranda gürültü ve gürültü üzerinde üretilmiş tespitler
çıkıyor. İlk kurulumda bu fark edilmeyip örnek oturum onun üzerine kurulmuştu;
gerçek dizi sonradan eklendi.

### Referanslar

Oturumun kendi klasöründe durur (`references/kunye.json`), yapılandırmada değil:
her oturumun referansı farklıdır ve yapılandırmaya sabit yol yazmak, başka bir
oturum koşulduğunda sessizce yanlış referansı yükler.

İki referans var ve bu bilinçli: biri sahnede **gerçekten bulunuyor**, biri başka
bir diziden geliyor ve **reddediliyor**. Tek referansla ret yolu hiç çalışmaz ve
arayüz o alanı boş gösterirdi.

Kırpım rastgele seçilmiyor, SIFT nokta yoğunluğu en yüksek pencere seçiliyor;
gerekçesi H4 deneyinde ölçüldü — dokusuz bir yama sahnede var olsa bile
bulunamıyor, o zaman ölçülen şey hipotez değil kırpımın kalitesi oluyor.

Aktif aralık da varsayımla değil **ölçülerek** belirlendi. Referans 16–21.
karelerde bulunuyor (zirve 271 inlier, 18. karede), aralık bilerek 14–24 seçildi:
böylece arayüz hem bulmayı hem nesne görüş alanında yokken doğru reddetmeyi
gösteriyor.

| Referans | Sonuç |
|---|---|
| `ref_var.jpg` | 6 karede bulundu (en çok 271 eşleşen nokta), 5 karede reddedildi |
| `ref_yok.jpg` | 11 karede reddedildi, gerekçe `yetersiz_eslesme(0)` |

## Bu iş sırasında bulunan ve kapatılan üç boşluk

FR_021 için örnek oturum hazırlanırken referans eşlemenin hiç çalışmadığı
anlaşıldı:

1. **`set_references()` hiçbir yerden çağrılmıyordu.** Modül yazılı ve birim
   testleri var ama işleme hattında bir kez bile koşmamış.
2. **`prepare_reference()` çağırmak çağıranın sorumluluğundaydı.** Unutulduğunda
   eşleyici her kare için sessizce `referans_hazirlanmadi` dönüyor ve oturum,
   referans eşleme hiç çalışmamasına rağmen **hatasız** görünüyordu. Artık
   `set_references` kendisi hazırlıyor.
3. **`SessionStore`, `Referans` ve `Eslesme` tablolarını hiç yazmıyordu.**
   Sonuçlar yalnızca JSONL çıktısına gidiyordu, yani arayüzün okuduğu
   veritabanında referans ve ret gerekçesi hiç görünmüyordu.

## Okurken dikkat edilecek iki nokta

**Bütün karelerin kanıt derecesi ZAYIF.** Bu bir sistem arızası değil, girdinin
doğası: VisDrone-DET sürekli bir video değil. Kare adları `00001`, `00201`,
`00401` şeklinde ilerliyor, yani ardışık kareler arasında büyük boşluk var.
Sonuç olarak iz yaşı 2 kare, odometri sağlığı 0,085 ve takip puanı 0 çıkıyor.
Takip ve odometri göstergelerinin anlamlı olması için gerçek video gerekir
(D4 — etiketli video çekimi).

**Ölçülemeyen gösterge nötr bir yer tutucuyla saklanıyor** (`evidence.py`,
`limits[k].neutral`). Arayüz bunları `·ölçülemedi` ve `(nötr)` etiketiyle
işaretliyor; ölçülmüş bir değer gibi göstermek yanıltıcı olurdu.

## Konum sağlığı hakkında dürüstlük notu

VisDrone bir tespit veri kümesidir, GPS/konum verisi içermez. Örnek oturumdaki
`health_status` alanı **senaryodur, ölçülmüş veri değildir**: 12–19. karelerde
konum kesintisi olduğu varsayılıyor ve amaç FR_014'ü (iz kaybında son geçerli
konuma dönme kararı) arayüzde görünür kılmak. Bu, üretilen `meta.jsonl`in başına
yorum satırı olarak da yazılıyor. Hiçbir sonuçta ölçüm gibi sunulmamalıdır.

Bu senaryoyla 12. karede iz kaybı yakalandı ve son geçerli konuma dönüldü;
arayüz bunu "iz kayboldu — son geçerli konum kullanıldı" diye yazıyor.

## Güvenlik

Sunucu yalnız `127.0.0.1`'e bağlanır ve yalnızca okur. Kare görüntüleri
`image_path`ten sunulur ama önce `data/` ve `logs/` altında oldukları
doğrulanır; aksi hâlde veritabanına yazılmış herhangi bir yol diskten dosya
okutabilirdi.

Sayfa dışarıdan hiçbir şey yüklemez (font, betik, biçem); araç çevrimdışı bir
makinede açılabilmeli.
