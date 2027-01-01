"""Kucuk nesne kopyala-yapistir artirmasi (AB-21).

NEDEN. Olculen en zayif sayimiz Insan kucuk kovada recall 0,284, ve Insan
kutularinin %90'i o kovada. Kisantal ve ark. (2019) kucuk nesne sorununun
buyuk olcude ORNEK SAYISI sorunu oldugunu gosterdi: kucuk nesneler goruntu
basina az ve her biri az piksel kapladigi icin egitimde az gradyan uretiyor.
Cozum kopyala-yapistir: ayni goruntudeki kucuk ornekleri cogaltmak.
2025-2026 IHA calismalari (CASA-Net, Symmetry 2026 derlemesi, drone-vs-bird)
teknigi hala guclu buluyor.

NEDEN KENDIMIZ YAZIYORUZ. Ultralytics'in `copy_paste` ayari bizde ise
yaramaz: `apply_image` icinde `instances2.segments[...]` ile KONTUR ciziyor,
yani bolutleme maskesi istiyor. VisDrone etiketlerimiz kutu-only; maske yok.
Ayar varsayilan olarak zaten kapali (copy_paste: 0.0). Kutu tabanli surumu
yazmak gerekiyordu.

DIKKAT EDILEN SEY: dikdortgen yapistirma kenarda dikis izi birakir ve ag
bunu kisayol olarak ogrenebilir -- "kenarinda keskin gecis olan seyler
insandir" gibi. Iki onlem alindi:
  1. kenar yumusatma (alfa rampasi), dikisi yumusatir
  2. yapistirma yeri mevcut hicbir kutuyla ortusmez (IoA esigi)
Yine de bu bir risk; AB-21 olculdukten sonra kazanc gurultu tabanini
(0,011 mAP50) asmiyorsa kol elenecek ve nedeni rapora yazilacak.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

__all__ = ["KucukNesneCogalt", "kenar_yumusat", "uygun_konum_bul"]


def kenar_yumusat(yama: np.ndarray, pay: int = 2) -> np.ndarray:
    """Yamanin kenarinda 0->1 alfa rampasi uretir.

    Dikdortgen yapistirmanin biraktigi keskin dikis, agin ogrenebilecegi bir
    kisayol. Rampa onu yumusatir.

    Args:
        yama: (h, w, k) kaynak kesit.
        pay: rampanin piksel genisligi.

    Returns:
        (h, w, 1) alfa, [0, 1].
    """
    h, w = yama.shape[:2]
    if h == 0 or w == 0:
        return np.zeros((h, w, 1), np.float32)
    p = max(1, min(int(pay), (min(h, w) - 1) // 2)) if min(h, w) > 2 else 0
    a = np.ones((h, w), np.float32)
    if p > 0:
        rampa = (np.arange(p, dtype=np.float32) + 1.0) / (p + 1.0)
        a[:p, :] = np.minimum(a[:p, :], rampa[:, None])
        a[-p:, :] = np.minimum(a[-p:, :], rampa[::-1][:, None])
        a[:, :p] = np.minimum(a[:, :p], rampa[None, :])
        a[:, -p:] = np.minimum(a[:, -p:], rampa[::-1][None, :])
    return a[..., None]


def cevre_rengi(im: np.ndarray, x: int, y: int, kw: int, kh: int,
                pay: int = 6) -> np.ndarray:
    """Bir kutunun CEVRESINDEKI halkanin ortalama rengi.

    Baglam olcusu olarak kullanilir: bir yayayi agac tepesine ya da cati
    ustune yapistirmak, ag icin yanlis baglam ogretmek demektir. Halkanin
    rengi, "burasi kaldirim mi, yesillik mi, cati mi" sorusuna ucuz ama
    isleyen bir yanit verir.
    """
    h, w = im.shape[:2]
    dx1, dy1 = max(x - pay, 0), max(y - pay, 0)
    dx2, dy2 = min(x + kw + pay, w), min(y + kh + pay, h)
    dis = im[dy1:dy2, dx1:dx2].astype(np.float32)
    if dis.size == 0:
        return np.zeros(im.shape[2] if im.ndim == 3 else 1, np.float32)
    maske = np.ones(dis.shape[:2], bool)
    iy1, ix1 = max(y - dy1, 0), max(x - dx1, 0)
    maske[iy1:iy1 + kh, ix1:ix1 + kw] = False      # nesnenin kendisi haric
    if not maske.any():
        return dis.reshape(-1, dis.shape[-1]).mean(0)
    return dis[maske].mean(0)


def _ioa(kutu: np.ndarray, hepsi: np.ndarray) -> np.ndarray:
    """kutu'nun hepsi'ndeki her kutuyla kesisiminin kutu alanina orani."""
    if len(hepsi) == 0:
        return np.zeros(0, np.float32)
    x1 = np.maximum(kutu[0], hepsi[:, 0])
    y1 = np.maximum(kutu[1], hepsi[:, 1])
    x2 = np.minimum(kutu[2], hepsi[:, 2])
    y2 = np.minimum(kutu[3], hepsi[:, 3])
    kes = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    alan = max((kutu[2] - kutu[0]) * (kutu[3] - kutu[1]), 1e-6)
    return kes / alan


def uygun_konum_bul(
    kh: int,
    kw: int,
    h: int,
    w: int,
    mevcut: np.ndarray,
    rng: np.random.Generator,
    *,
    deneme: int = 12,
    ortusme_esigi: float = 0.10,
    kabul: Callable[[int, int], bool] | None = None,
) -> tuple[int, int] | None:
    """Mevcut kutularla ortusmeyen bir yapistirma kosesi arar.

    Args:
        kabul: istege bagli ek olcut; (x, y) alip kabul edilirse True doner.
            Baglam kontrolu buradan gecirilir.

    Returns:
        (x, y) sol ust kose, ya da bulunamazsa None. Bulunamayinca rastgele
        bir yere YAPISTIRMAZ: var olan bir nesnenin ustune basmak etiketi
        bozar, artirma degil veri kirlenmesi olur.
    """
    if kh <= 0 or kw <= 0 or kh >= h or kw >= w:
        return None
    for _ in range(deneme):
        x = int(rng.integers(0, w - kw))
        y = int(rng.integers(0, h - kh))
        aday = np.array([x, y, x + kw, y + kh], np.float32)
        if len(mevcut) and _ioa(aday, mevcut).max() >= ortusme_esigi:
            continue
        if kabul is not None and not kabul(x, y):
            continue
        return x, y
    return None


class KucukNesneCogalt:
    """Kucuk ornekleri ayni goruntu icinde cogaltan artirma.

    Ultralytics donusum hattina `Format`'tan hemen once takilir; o noktada
    kutular mutlak xyxy biciminde olur.

    Args:
        sinif: cogaltilacak sinif indeksi (bizde 1 = Insan).
        esik_px: sqrt(w*h) bundan kucuk ornekler "kucuk" sayilir.
        tekrar: secilen her ornegin kac kopyasi yapistirilir.
        p: goruntu basina artirmanin uygulanma olasiligi.
        en_fazla: bir goruntuye eklenecek azami kopya (kalabaligi sinirlar).
        baglam_esigi: hedef yerin cevresi kaynagin cevresinden bu kadar
            uzaksa (kanal basina ortalama mutlak renk farki) yapistirilmaz.
            VARSAYILAN None, yani KAPALI -- ve bu bir olcum sonucu.
            Gerekcesi: 60 goruntude 916 cift olculdu. Iki GERCEK insan
            konumunun cevreleri arasindaki fark ortanca 19,2; gercek bir
            konumla RASTGELE bir nokta arasindaki fark ortanca 30,4.
            Dagilimlar agir bicimde ortusuyor: esik 28'de gercek ciftlerin
            %63,9'u gecerken rastgelelerin de %45,4'u geciyor. Yani bu ucuz
            olcu "insanin bulundugu yer" ile "herhangi bir yer"i ayirt
            edemiyor. Sebebi de anlasilir -- VisDrone'da insanlar kaldirimda,
            cimende, golgede, her yerde; tek bir "insan baglami" yok.
            Yetenek kodda duruyor ve acilabilir, ama varsayilan olarak
            kapatildi: olculmeden savunulamaz. Bkz. sekil12.
        tohum: yeniden uretilebilirlik icin.
    """

    def __init__(
        self,
        sinif: int = 1,
        esik_px: float = 32.0,
        tekrar: int = 2,
        p: float = 0.5,
        en_fazla: int = 30,
        baglam_esigi: float | None = None,
        tohum: int | None = None,
    ) -> None:
        if tekrar < 1:
            raise ValueError("tekrar en az 1 olmali")
        if not 0.0 <= p <= 1.0:
            raise ValueError("p [0,1] araliginda olmali")
        if esik_px <= 0:
            raise ValueError("esik_px pozitif olmali")
        if baglam_esigi is not None and baglam_esigi <= 0:
            raise ValueError("baglam_esigi pozitif ya da None olmali")
        self.sinif = sinif
        self.esik_px = float(esik_px)
        self.tekrar = int(tekrar)
        self.p = float(p)
        self.en_fazla = int(en_fazla)
        self.baglam_esigi = baglam_esigi
        self._rng = np.random.default_rng(tohum)
        self.sayac = {"goruntu": 0, "eklenen": 0, "baglam_reddi": 0}

    def __call__(self, labels: dict) -> dict:
        from ultralytics.utils.instance import Instances

        if self._rng.random() > self.p:
            return labels
        im = labels.get("img")
        inst = labels.get("instances")
        cls = labels.get("cls")
        if im is None or inst is None or cls is None or len(inst) == 0:
            return labels

        inst.convert_bbox(format="xyxy")
        h, w = im.shape[:2]
        if getattr(inst, "normalized", False):
            inst.denormalize(w, h)

        kutular = np.asarray(inst.bboxes, np.float32)
        sinif_d = np.asarray(cls).reshape(-1)
        kenar = np.sqrt(
            np.clip(kutular[:, 2] - kutular[:, 0], 0, None)
            * np.clip(kutular[:, 3] - kutular[:, 1], 0, None)
        )
        aday = np.nonzero((sinif_d == self.sinif) & (kenar < self.esik_px) & (kenar >= 2))[0]
        if len(aday) == 0:
            return labels

        yeni_kutu: list[np.ndarray] = []
        yeni_sinif: list[float] = []
        mevcut = kutular.copy()
        butce = self.en_fazla

        for i in aday:
            if butce <= 0:
                break
            x1, y1, x2, y2 = (int(round(v)) for v in kutular[i])
            x1, y1 = max(x1, 0), max(y1, 0)
            x2, y2 = min(x2, w), min(y2, h)
            kh, kw = y2 - y1, x2 - x1
            if kh < 2 or kw < 2:
                continue
            yama = im[y1:y2, x1:x2]
            alfa = kenar_yumusat(yama)
            kaynak_cevre = (cevre_rengi(im, x1, y1, kw, kh)
                            if self.baglam_esigi is not None else None)

            def kabul(nx: int, ny: int, _kw=kw, _kh=kh, _kc=kaynak_cevre) -> bool:
                if _kc is None:
                    return True
                fark = float(np.abs(cevre_rengi(im, nx, ny, _kw, _kh) - _kc).mean())
                if fark > self.baglam_esigi:
                    self.sayac["baglam_reddi"] += 1
                    return False
                return True

            for _ in range(self.tekrar):
                if butce <= 0:
                    break
                yer = uygun_konum_bul(kh, kw, h, w, mevcut, self._rng, kabul=kabul)
                if yer is None:
                    continue
                nx, ny = yer
                hedef = im[ny:ny + kh, nx:nx + kw].astype(np.float32)
                im[ny:ny + kh, nx:nx + kw] = (
                    alfa * yama.astype(np.float32) + (1.0 - alfa) * hedef
                ).astype(im.dtype)
                k = np.array([nx, ny, nx + kw, ny + kh], np.float32)
                yeni_kutu.append(k)
                yeni_sinif.append(float(self.sinif))
                mevcut = np.vstack([mevcut, k[None]])
                butce -= 1

        self.sayac["goruntu"] += 1
        if not yeni_kutu:
            return labels
        self.sayac["eklenen"] += len(yeni_kutu)

        ek = Instances(
            bboxes=np.asarray(yeni_kutu, np.float32),
            segments=None,
            keypoints=None,
            bbox_format="xyxy",
            normalized=False,
        )
        labels["instances"] = Instances.concatenate([inst, ek])
        labels["cls"] = np.concatenate(
            [np.asarray(cls).reshape(-1, 1),
             np.asarray(yeni_sinif, np.float32).reshape(-1, 1)]
        )
        labels["img"] = im
        return labels
