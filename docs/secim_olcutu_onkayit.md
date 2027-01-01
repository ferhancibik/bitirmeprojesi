# Ön kayıt: kolları nasıl seçeceğiz

**Bu belge sonuçlar görülmeden yazıldı.** Yazıldığı an: 1 Ocak 2027, 05:45.
O anda kuyrukta bekleyen kolların (AB-18, AB-20, AB-8, AB-21, AB-5,
yolo12n, yolo26n) hiçbirinin sonucu yoktu; ilki yeni başlıyordu.
Amaç basit: sonuca bakıp ölçüt uydurmamak. Proje bunu AB-15'te de yapmıştı
(ölçüt koşudan önce `scripts/ablation_evidence.py` içine yazılmıştı).

Doğrulanabilir: bu dosyanın ilk commit'i, kolların sonuç dosyalarından
öncedir. `git log --diff-filter=A -- docs/secim_olcutu_onkayit.md`

## Birincil ölçüt

**İnsan küçük-kova recall** (COCO tanımı: alan < 32² piksel), VisDrone
test-dev'de, IoU ≥ 0,5.

Neden bu, mAP50 değil: projenin ölçülen zaafı tek bir yerde toplanmış.
İnsan küçük kovada recall **0,284**, orta kovada 0,697; ve İnsan
kutularının **%90'ı** küçük kovada. mAP50 bütün sınıf ve kovaların
ortalaması olduğu için bu sayı onun içinde erir. Bir kol küçük kovaya hiç
dokunmadan mAP50'yi yükseltebilir — o zaman yanlış kolu seçmiş oluruz.

## İkincil ölçüt

mAP50 (aynı test kümesi). Birincil ölçütte berabere kalan kollar burada
ayrılır. **mAP50'de gerileme kabul edilmez:** küçük kovayı düzeltirken
Taşıt'ı ya da orta/büyük kovayı bozan bir kol alınmaz.

## Gürültü eşiği

Tohum gürültüsü ölçüldü (AB-7, iki koşul × üç tohum): mAP50'de σ = 0,0039,
iki kolun farkı için σ√2 = 0,0055, **2σ = 0,0111**.

- mAP50 farkı **0,0111'in altındaysa** kol "iyileştirme" sayılmaz.
- Küçük-kova recall için ayrı bir tohum ölçümümüz yok. Bu yüzden orada
  **aynı bağıl eşik** kullanılacak: kontrol değerinin (0,284) %2,1'i
  (0,0111/0,5234), yani **0,006**. Bu bir varsayımdır ve rapora varsayım
  olarak yazılacak; daha iyisi her kolu üç tohumla koşmaktı, eğitim
  bütçesi elvermedi.

## Birleştirme kuralı (açgözlü ileri seçim)

1. Tek tek kollar yukarıdaki ölçütle sıralanır.
2. Eşiği geçen **en iyi** kol alınır.
3. Üzerine, eşiği geçen ikinci kol **farklı bir eksendense** eklenir ve
   birlikte ölçülür. Eksenler: atama (AB-18/20), kayıp (AB-8), veri
   (AB-21), mimari (P2 başlığı), model boyutu (AB-2/3).
   Aynı eksendeki iki kol birleştirilmez — AB-18 ile AB-20 birbirinin
   alternatifidir, ikisi birden takılmaz.
4. Birleşim tek başına en iyi kolu eşik kadar geçmezse **birleşim alınmaz**;
   daha basit olan tercih edilir.

## Peşinen kabul edilen şey

Bu kolların hiçbiri eşiği geçmeyebilir. O durumda rapora yazılacak cümle
hazır: *"Denendi, ölçüldü, kazanç gürültü bandının içinde kaldı."*
Bu bir başarısızlık değil; ölçülmüş bir negatif sonuçtur ve ölçülmemiş bir
iyimserlikten değerlidir.

## Eşiği geçse bile rapora girecek uyarılar

- Her sayı **tek tohumludur**. σ başka bir deneyden ödünç alındı.
- Kollar 50 turda, 640 pikselde koşuldu; sistem 1600 pikselde çalışıyor.
  Bir kolun 640'taki kazancı 1600'de aynen tekrarlanmayabilir.
- Test kümesi bir kez kullanılır. Eşik ve ayar seçimleri doğrulamada yapılır.

---

## Ek (05:50, eş-gecikme sonucundan sonra; kol sonuçları HÂLÂ yok)

Bu ek, **kolların sonuçları görülmeden** yazıldı; yalnız eş-gecikme
ölçümünün ilk 11 kolu görüldü. Yukarıdaki seçim ölçütü değişmiyor;
eklenen şey seçimden *sonraki* adım.

### Neden ek gerekti: P2 örneği

Eş-gecikme ölçümü somut bir uyarı verdi. P2 başlıklı model:

| çözünürlük | yolo11n | yolo11n+P2 | fark |
|---|---|---|---|
| 640 | 0,4512 | 0,4714 | **+0,0202** |
| 1600 | 0,5868 | 0,5778 | **−0,0090** |

640'ta kazandıran şey 1600'de **kaybettiriyor** — üstelik süre 23,2 ms'den
42,9 ms'ye çıkıp bütçeyi de aşıyor.

**Yorum:** P2 başlığı çözünürlüğün *tamamlayıcısı* değil, **ikamesi.**
İkisi de ince ölçek detayı ekliyor; biri varken öteki pek bir şey katmıyor
ama bedelini ödetiyor. Bu, M5 kolunun 640'taki +0,0354'lük kazancına
bakıp P2'yi sisteme almanın **yanlış** olacağını gösteriyor.

### Eklenen adım: kazanan kol dağıtım koşullarında doğrulanacak

AB-18/20/8/21 hepsi 640'ta, 50 turda koşuluyor (kontrolle kıyaslanabilsin
diye). Ama sistem **1600 piksel**te çalışıyor. P2 örneği iki düzeyin aynı
şeyi söylemediğini kanıtladı. Bu yüzden:

1. 640'ta eleme yapılır (yukarıdaki ölçütle).
2. Kazanan kol, **dağıtılan modelin tarifiyle** yeniden eğitilir: v3 gibi
   960 pikselte eğitim, 1600 pikselte kullanım.
3. Sistem modeliyle (v3, 1600'de mAP50 0,6155) karşılaştırılır.
4. **O karşılaştırmayı geçmeyen kol sisteme alınmaz**, 640'ta ne kadar
   kazandırmış olursa olsun.

Rapora girecek cümle: *640'taki ablasyon bir eleme aracıdır, dağıtım
kararı değildir.*
