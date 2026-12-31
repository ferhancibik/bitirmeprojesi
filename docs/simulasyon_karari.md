# Benzetim: neden gerekti, nasıl yapıldı, neyi karşılamıyor

Bu belge bir kararın hikâyesi. Benzetim önce **kapsam dışı** bırakılmıştı;
sonra H3'ün ölçülebilmesi için zorunlu hâle geldi ve yapıldı. Burada hem
gerekçe hem yöntem hem de sınırlar duruyor.

## Neden gerekti

Vize raporunun H3 hipotezi "konum kesintisinde Öklid hatası + RMSE" istiyor
ve istatistik olarak **eşli bootstrap** taahhüt ediyor. Eşli bootstrap
birbirinden bağımsız ölçüm birimleri ister.

Elimizdeki tek odometri verisi KITTI örneğiydi (bkz. D3,
[hipotez_eslemesi.md](hipotez_eslemesi.md)). O veri:

- tek bir **araç** dizisidir, İHA değildir,
- kamera **ileri** bakar, bizim sistemimizde **aşağı** bakar,
- parçaları birbiriyle **örtüşür**, yani bağımsız değildir.

Betiğin kendi başlığı bunu zaten yazıyordu: *"İHA uçuşu yerine geçmez."*
Gerçek İHA uçuşu çekmek için ne araç ne izin ne de kare başına kesin konum
verecek bir ölçüm düzeneği vardı. Kare başına kesin konum olmadan konum
hatası zaten ölçülemez. Geriye benzetim kaldı.

## Nasıl yapıldı

Gazebo (gz-sim), nadir kamera, zemin dokusu gerçek VisDrone karelerinden.
Uçuşlar `scripts/ucus_kaydet.sh` ile kaydediliyor; her kare için odometri
damgası, konum ve yönelim CSV'ye, kamera iç parametreleri `kamera.json`'a
yazılıyor.

12 bağımsız uçuş: 4 düz, 4 dönüşlü, 4 yükseklik değişimli.

## Zor çıkan beş şey — hepsi ölçülerek çözüldü

**1. Benzetim saati serbest koşuyordu.** Duvar saatiyle 20 saniyelik bir
koşu, benzetim zamanında 20 ile 234 saniye arasında herhangi bir şey
veriyordu; uçuş uzunlukları karşılaştırılamazdı. `gz service multi_step`
denendi ve bırakıldı — adım adım ilerletmek yerine dünyayı serbest
bırakıyordu (bir koşuda 2.346 kare). Çözüm: dünya **duraklatılmış**
başlatılıyor, aboneler bağlanıyor, `cmd_vel` yayınlanıyor, sonra
`gz service /world/ucus/control -r "pause: false"` ile serbest bırakılıyor
ve geçen süre **odometrinin kendi `sec:` damgalarından** ölçülüyor. Sonuç:
12 uçuşun hepsi 20,0–20,6 saniye.

**2. Kamera abone olmadan hiç görüntü üretmiyor.** `<always_on>` tek başına
yetmiyor; görüntü konusuna bir abone bağlanana kadar hiçbir kare
render edilmiyor. Betik artık aboneyi uçuş başlamadan bağlıyor.

**3. Protobuf sıfır alanları atlıyor.** İlk odometri iletisinde `sec:`
**yok**, yalnız `nsec:` var — çünkü değeri sıfır. Süre hesabı bu yüzden ilk
karede bozuluyordu.

**4. Zemin çok küçüktü, uçuşlar bağımsız değildi.** İlk 12 uçuş 60 × 60 m
zeminde kaydedildi. Ayak izi örtüşmesi 0,25 m ızgarada, kasten abartan bir
yöntemle (çevrel daire) ölçüldü: **ortalama %46, en kötü çift %100**
(`duz_01`/`yukseklik_01`), tekrarlanan alan 6.971 m². Bu veriyle "bağımsız
uçuş" denemezdi. Zemin 150 × 150 m'ye büyütüldü ve uçuşlar 4 × 3 ızgaraya,
satırları 37 m arayla yerleştirildi. Yeniden ölçüm: **ortalama %0,3**, en
kötü çift %13 (`donus_01`/`donus_04`), 66 çiftin yalnız 1'i %10'u aşıyor,
tekrarlanan alan 161 m², birleşim 9.506 m² (zeminin %42'si).

**5. Doku karolarının dikişleri.** Zemin 8 × 8 = 64 VisDrone karesinden
8192² piksel olarak üretiliyor. Dikişlerin yapay köşe üretip görsel
odometriyi kolaylaştırması riskine karşı karolar örtüştürülüp kosinüs
rampayla harmanlandı. Kalan etki ölçüldü: dikiş sütunlarındaki yatay
değişim, karenin genel ortalamasının **0,42–0,70 katı** — yani dikişler
etrafından daha **sakin**; en keskin sütun (833) bir karonun **içinde**.
Sorun kalkmadı, **yumuşatıldı** ve öyle yazıldı.

## Geometri yerine piksel: bir yanlış alarmın düzeltilmesi

Uçuşların zeminden taşıp taşmadığını önce geometriyle denetledim ve 12
uçuşun 6'sı "SORUN" verdi (0,5–1,7 m taşma). Denetim fazla katıydı: zemin
büyütüldükten sonra betik hâlâ 60 m'lik zemini varsayıyordu. Doğrusu
karelerin kendisinden ölçüldü — her uçuşun son karesindeki **gök pikseli
oranı**: en yüksek %0,12. Yani hiçbir uçuş gerçekte zeminden çıkmıyor.
Kabul ölçütü piksele taşındı, geometri bilgi amaçlı bırakıldı.

## Ne elde edildi

12 uçuş, **2.449 kare**, uçuş başına 201–207 kare, 20,0–20,6 saniye, kare
başına 872–2.000 köşe, ardışık kare farkı 8,2–17,0, gök pikseli %0,00–0,12.
Hepsi `scripts/k4_dogrula.py` denetiminden geçti.

Bu veriyle H3 ölçüldü ([h3_benzetim.md](h3_benzetim.md)) ve beklenmedik bir
şey ortaya çıktı: taban görsel odometri bu veride çalışmıyor, çünkü düz
arazide Essential Matrix dejenere oluyor. O bulgu benzetim olmasaydı
görünmezdi — ve gerçek bir İHA'da ilk uçuşta ortaya çıkardı.

Aynı 12 uçuş sonra H1 ve H2 için de kullanıldı
([h1_hareket_telafisi.md](h1_hareket_telafisi.md),
[h2_inis_uygunlugu.md](h2_inis_uygunlugu.md)).

## Neyi karşılamıyor

- **Uçuş dinamiği yok.** Yerçekimi kapalı, gövde hız komutuyla sürülüyor.
  Rüzgâr, titreşim, gaz tepkisi yok.
- **Zemin tam düzlem.** Gerçek arazide eğim ve yükselti vardır. Düzlemsel
  odometrinin üstünlüğü orada bu kadar büyük olmayabilir; taban yöntem de
  orada bu kadar kötü olmayabilir.
- **Doku gerçekçi, geometri değil.** Kareler gerçek VisDrone görüntüleri
  ama **eğik** çekim; zemine düz serildiklerinde görünüm gerçekçiliği
  sağlarlar, geometrik gerçekçilik iddiası taşımazlar.
- **Kamera kusursuz.** Lens bozulması, haddeleme perdesi (rolling shutter),
  pozlama değişimi, hareket bulanıklığı yok.
- **Benzetim gerçek uçuşun yerine geçmez.** Buradaki sayılar sistemin
  mantığını ölçer, saha başarımını değil. Raporda böyle anılmalıdır.

## Yeniden üretim

```
py -I scripts/make_sim_ground.py --bindirme 96      # zemin dokusu
bash scripts/k4_tum_ucuslar.sh                      # 12 ucus (~25 dk)
py -I scripts/k4_dogrula.py --zemin 150             # denetim
py -I scripts/k4_ortusme.py                         # bagimsizlik olcumu
```

Uçuş kayıtları depoda değil (~1,2 GB). Her uçuşun `gercek_konum.csv`,
`kamera.json` ve `ucus.json` dosyaları depoda duruyor.
