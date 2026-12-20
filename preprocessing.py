"""
Ön işleme adımları:
  1) Yeniden boyutlandırma  -> hız
  2) Parlaklık ölçümü       -> gece / gündüz modu seçimi
  3) Gamma düzeltme (gece)  -> karanlık bölgeleri açma
  4) CLAHE                  -> yerel kontrast artırma (sadece L kanalında)
  5) Gaussian blur          -> kamera gürültüsünü azaltma
"""
import cv2
import numpy as np

import config

_clahe_gunduz = cv2.createCLAHE(clipLimit=config.CLAHE_CLIP_LIMIT,
                                tileGridSize=config.CLAHE_IZGARA)
_clahe_gece = cv2.createCLAHE(clipLimit=config.GECE_CLAHE_CLIP_LIMIT,
                              tileGridSize=config.CLAHE_IZGARA)

# Gamma düzeltme için hazır tablo (Look-Up Table): her piksel değeri için
# yeni değer bir kez hesaplanır, sonra cv2.LUT ile çok hızlı uygulanır.
_gamma_tablosu = np.array(
    [((i / 255.0) ** (1.0 / config.GECE_GAMMA)) * 255 for i in range(256)],
    dtype=np.uint8,
)


def yeniden_boyutlandir(kare, genislik=config.ISLEME_GENISLIGI):
    """En-boy oranını koruyarak kareyi verilen genişliğe getirir."""
    h, w = kare.shape[:2]
    if w == genislik:
        return kare
    yeni_h = int(h * genislik / w)
    return cv2.resize(kare, (genislik, yeni_h), interpolation=cv2.INTER_AREA)


def ortalama_parlaklik(kare):
    """Gri tonlamalı görüntünün ortalama piksel değeri (0-255)."""
    gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
    return float(gri.mean())


def on_isle(kare):
    """
    Kareyi yüz noktası tespitine hazırlar.
    Dönüş: (islenmis_kare, gece_modu_mu, ortalama_parlaklik)
    """
    parlaklik = ortalama_parlaklik(kare)
    gece = parlaklik < config.GECE_PARLAKLIK_ESIGI

    if gece:
        kare = cv2.LUT(kare, _gamma_tablosu)

    # CLAHE'yi renkleri bozmamak için LAB renk uzayının sadece
    # L (aydınlık) kanalına uyguluyoruz.
    lab = cv2.cvtColor(kare, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = _clahe_gece if gece else _clahe_gunduz
    l = clahe.apply(l)
    kare = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)

    kare = cv2.GaussianBlur(kare, config.BLUR_CEKIRDEK, 0)
    return kare, gece, parlaklik


def histogram_ciz(kare, genislik=256, yukseklik=100):
    """Gri tonlama histogramını küçük bir görüntü olarak çizer."""
    gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
    hist = cv2.calcHist([gri], [0], None, [256], [0, 256]).flatten()
    hist = hist / (hist.max() + 1e-6) * (yukseklik - 1)

    tuval = np.zeros((yukseklik, genislik, 3), dtype=np.uint8)
    for x in range(256):
        cv2.line(tuval, (x, yukseklik - 1), (x, yukseklik - 1 - int(hist[x])),
                 (200, 200, 200), 1)
    return tuval
