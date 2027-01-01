"""Jiroskoptan yonelim: acisal hizi tumleyip donus matrisi uretir.

Neden var: gorsel odometrinin biriktirdigi donus quadrotor ucusunda 100
karede 155 derece sapiyor -- gercek toplam donusten buyuk (olcum:
scripts/vo_teshis.py, belge: docs/hipotez_sonuclari.md). Jiroskop kisa
pencerede cok daha guvenilirdir; gercek sistemlerin gorsel-ATALETSEL
odometri kullanmasinin sebebi budur.

Bu modul YALNIZ yonelim uretir. Konum hala gorsel odometriden gelir; ivme
olcerden konum tumlemek ayri bir is ve burada yapilmaz.

Kapsam disi oldugu bilinerek birakilanlar:
  - Olcek faktoru ve eksen hizasizligi duzeltmesi yok (EuRoC jiroskobu
    fabrika kalibrasyonludur, artik hata bu pencerede kucuktur).
  - Sapma (bias) sabit kabul edilir; sicaklikla surukleme modellenmez.
  - Tumleme birinci derecedendir (ust us serisi kesilir); 200 Hz'de
    ornekler arasi donus kucuk oldugu icin yeterlidir.
"""

from __future__ import annotations

import numpy as np

__all__ = ["GyroYonelim", "us_donus", "sapma_kestir"]


def us_donus(aci_vektoru: np.ndarray) -> np.ndarray:
    """Rodrigues us haritasi: acisal yer degistirme vektoru -> 3x3 donus.

    aci_vektoru = omega * dt (rad). Normu kucukken seri acilimina duser,
    boylece sifira bolme olmaz.
    """
    v = np.asarray(aci_vektoru, dtype=float).reshape(3)
    aci = float(np.linalg.norm(v))
    capraz = np.array([[0.0, -v[2], v[1]],
                       [v[2], 0.0, -v[0]],
                       [-v[1], v[0], 0.0]])
    if aci < 1e-9:                      # cok kucuk donus: 1. derece yeterli
        return np.eye(3) + capraz
    return (np.eye(3)
            + (np.sin(aci) / aci) * capraz
            + ((1.0 - np.cos(aci)) / (aci * aci)) * (capraz @ capraz))


def sapma_kestir(omega: np.ndarray, ornek: int) -> np.ndarray:
    """Ilk `ornek` orneğin ortalamasi = jiroskop sapmasi.

    Gecerli olmasinin KOSULU arac o sirada DURUYOR olmasidir; hareket
    varsa bu kestirim gercek donusu sapma sanip siler. Cagiran taraf
    kosulu dogrulamalidir.
    """
    if ornek <= 0 or ornek > len(omega):
        raise ValueError(f"gecersiz ornek sayisi: {ornek}")
    return np.asarray(omega[:ornek], dtype=float).mean(axis=0)


class GyroYonelim:
    """Zaman damgali jiroskop orneklerini tumleyip yonelim sorgular.

    Yonelim her zaman ILK ornege goredir (ilk karede birim matris).
    """

    def __init__(self, zaman_ns: np.ndarray, omega: np.ndarray,
                 sapma: np.ndarray | None = None) -> None:
        zaman_ns = np.asarray(zaman_ns, dtype=np.int64)
        omega = np.asarray(omega, dtype=float)
        if len(zaman_ns) != len(omega):
            raise ValueError("zaman ve omega uzunluklari farkli")
        if len(zaman_ns) < 2:
            raise ValueError("en az iki ornek gerekir")
        if np.any(np.diff(zaman_ns) <= 0):
            raise ValueError("zaman damgalari artan olmali")

        self.zaman_ns = zaman_ns
        self._omega = omega - (np.zeros(3) if sapma is None else np.asarray(sapma, float))
        self._R = self._tumle()

    def _tumle(self) -> np.ndarray:
        dt = np.diff(self.zaman_ns).astype(float) / 1e9
        R = np.empty((len(self.zaman_ns), 3, 3))
        R[0] = np.eye(3)
        for i in range(1, len(R)):
            # Orta nokta: ornekler arasi ortalama acisal hiz.
            orta = 0.5 * (self._omega[i - 1] + self._omega[i])
            R[i] = R[i - 1] @ us_donus(orta * dt[i - 1])
        return R

    def yonelim(self, zaman_ns: int) -> np.ndarray:
        """Verilen ana EN YAKIN ornegin yonelimi (govde cercevesinde)."""
        i = int(np.searchsorted(self.zaman_ns, zaman_ns).clip(1, len(self.zaman_ns) - 1))
        if abs(zaman_ns - self.zaman_ns[i - 1]) <= abs(self.zaman_ns[i] - zaman_ns):
            i -= 1
        return self._R[i]

    def kamera_yonelimi(self, zaman_ns: int, R_govde_kamera: np.ndarray) -> np.ndarray:
        """Kamera yonelimi, ILK kameraya gore.

        R_C0Ci = R_CB @ R_B0Bi @ R_BC. R_govde_kamera, kamera eksenlerini
        govde eksenlerine goturen donustur (EuRoC sensor.yaml'daki T_BS).
        """
        R_BC = np.asarray(R_govde_kamera, dtype=float)
        return R_BC.T @ self.yonelim(zaman_ns) @ R_BC


def oteleme_yonu(nokta1: np.ndarray, nokta2: np.ndarray, R: np.ndarray,
                 K: np.ndarray) -> np.ndarray | None:
    """Donus BILINIRKEN oteleme yonunu cozer (birim vektor, 1. kamera cercevesi).

    Neden ayri bir cozucu: cv2.recoverPose esas matrisi E = [t]x R
    ayristirir. Kareler arasi oteleme sahne derinligine gore cok kucukse
    E sifira yaklasir ve ayrisimin t kismi gurultuye doner -- quadrotor
    ucusunda olculen durum budur (kare basina ~2 cm oteleme, metrelerce
    derinlik; adim yonu hatasi 92 derece, yani rastgele).

    Donus disaridan (jiroskoptan) bilindiginde sorun dogrusallasir. Epipolar
    kisit p2 . (t x R p1) = 0 her eslesme icin t'de DOGRUSAL bir denklemdir:
        (p2 x (R p1)) . t = 0
    Yiginin en kucuk tekil vektoru t yonunu verir. Isaret, noktalarin iki
    kamerada da ONDE olmasi (cheirality) kosuluyla secilir.

    Donen deger birim uzunluktadir; olcek monokuler gorusten cikmaz.
    Eslesme yetersizse ya da cozum kotu kosullanmissa None doner --
    sessizce kotu bir yon dondurmez.
    """
    p1 = np.asarray(nokta1, dtype=float).reshape(-1, 2)
    p2 = np.asarray(nokta2, dtype=float).reshape(-1, 2)
    if len(p1) < 8 or len(p1) != len(p2):
        return None

    Kters = np.linalg.inv(np.asarray(K, dtype=float))
    bir = np.ones((len(p1), 1))
    y1 = (Kters @ np.hstack([p1, bir]).T).T      # normalize goruntu koordinatlari
    y2 = (Kters @ np.hstack([p2, bir]).T).T
    Ry1 = (np.asarray(R, dtype=float) @ y1.T).T

    A = np.cross(y2, Ry1)                        # her satir: (p2 x R p1)^T
    _, tekil, Vt = np.linalg.svd(A)
    if tekil[1] < 1e-12 or tekil[2] / tekil[1] > 0.5:
        return None                              # kotu kosullanmis: yon belirsiz
    t = Vt[-1]
    t = t / np.linalg.norm(t)

    # Isaret: dogru t ile noktalar iki kamerada da onde olmali.
    onde = 0
    for isaret in (1.0, -1.0):
        derinlik = np.sum(np.cross(Ry1, y2) * np.cross(isaret * t, y2), axis=1)
        sayi = int((derinlik > 0).sum())
        if sayi > onde:
            onde, t_en_iyi = sayi, isaret * t
    return t_en_iyi if onde > len(p1) // 2 else None
