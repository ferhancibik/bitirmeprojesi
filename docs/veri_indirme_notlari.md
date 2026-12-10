# Veri Indirme Notlari (NFR_005: 50 GB gelistirme veri butcesi)

Bu oturumda HICBIR veri kumesi otomatik olarak indirilmedi. Nedeni: Bu
boyutlar disk/bant genisligini onemli olcude kullanir ve NFR_005'teki
50 GB gelistirme veri butcesi ile karsilastirilip ONCE sizinle
onaylanmalidir.

## Gerekli veri kaynaklari (gereksinim raporu, Tablo - Gorev/Kaynak)

| Kaynak | Yaklasik boyut (resmi depo) | Not |
|---|---|---|
| VisDrone (tespit alt kumesi) | ~1.5-2 GB (train+val goruntu+etiket) | Resmi depo: github.com/VisDrone/VisDrone-Dataset |
| UAVDT | ~ birkac GB | Video karelerinden olusur |
| Mid-Air | Secilen ucus sayisina bagli, 420.000+ karelik tam kume COK BUYUK; **birkac ucus secmek yeterli ve onerilir** | midair.ulg.ac.be |
| LLVIP | ~ birkac GB (30.976 goruntu) | github.com/bupt-ai-cz/LLVIP |
| University-1652 | Veri talebi gerektirir (basvuru formu) | github.com/layumi/University1652-Baseline |

## Onerilen sira (gereksinim raporunun kendi plani ile uyumlu)

1. Once VisDrone'un KUCUK bir alt kumesini (orn. 1-2 video) indirip
   `scripts/make_demo_session.py` benzeri bir akista deneyin.
2. `scripts/convert_visdrone_labels.py` (bu depoda iskelet halinde var)
   ile VisDrone etiketlerini 4 sinifa (Tasit=0, Insan=1) donusturun;
   bicycle/motor siniflari OTOMATIK donusturulmez (gereksinim raporu
   notu: "sürücü ve yarışma tanımı incelenecektir") - bunlar
   `review_needed.jsonl`'e yazilir, elle karar gerekir.
3. Mid-Air'den TUM veri kumesini degil, 2-3 ucus secin (konum etiketli
   VO deneyleri icin yeterli).
4. Her indirmeden sonra `scripts/setup_check.py` ile toplam disk
   kullanimini NFR_005'teki 50 GB hedefine karsi kontrol edin.

## Sizin onayiniz gereken karar

Hangi kaynaklari, ne kadar alt kumeyle indirmemi istersiniz? Varsayilan
onerim: VisDrone'un egitim alt kumesinden ~500 goruntu + Mid-Air'den
2 ucus ile baslamak (toplam tahmini <5 GB), ilk calisan surumu bu kucuk
kumeyle dogrulamak, sonra kapsami ihtiyaca gore buyutmek.
