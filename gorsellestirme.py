"""
Ekrana çizim fonksiyonları.
Not: cv2.putText Türkçe karakterleri (ş, ğ, ı, ö, ü, ç) çizemez,
bu yüzden ekrandaki yazılar Türkçe karaktersiz yazıldı.
"""
from collections import deque

import cv2
import numpy as np

from features import AGIZ_KONTUR, SAG_GOZ_KONTUR, SOL_GOZ_KONTUR
from preprocessing import histogram_ciz

YAZI = cv2.FONT_HERSHEY_SIMPLEX
BEYAZ = (255, 255, 255)
YESIL = (80, 220, 80)
KIRMIZI = (0, 0, 255)
SARI = (0, 220, 255)

def yazi(kare, metin, konum, renk=BEYAZ, olcek=0.55, kalinlik=1):
    # Önce siyah gölge, sonra yazı: her arka planda okunur.
    cv2.putText(kare, metin, konum, YAZI, olcek, (0, 0, 0), kalinlik + 2, cv2.LINE_AA)
    cv2.putText(kare, metin, konum, YAZI, olcek, renk, kalinlik, cv2.LINE_AA)


def yari_saydam_kutu(kare, x1, y1, x2, y2, alfa=0.45):
    alt = kare[y1:y2, x1:x2]
    siyah = np.zeros_like(alt)
    kare[y1:y2, x1:x2] = cv2.addWeighted(alt, 1 - alfa, siyah, alfa, 0)


def konturlari_ciz(kare, noktalar, goz_rengi=YESIL):
    for kontur, renk in ((SOL_GOZ_KONTUR, goz_rengi),
                         (SAG_GOZ_KONTUR, goz_rengi),
                         (AGIZ_KONTUR, SARI)):
        pts = noktalar[kontur].astype(np.int32)
        cv2.polylines(kare, [pts], True, renk, 1, cv2.LINE_AA)


def on_isleme_karsilastirma(orijinal, islenmis, gece):
    """Orijinal ve ön işlenmiş kareyi histogramlarıyla yan yana gösterir."""
    h, w = orijinal.shape[:2]
    sol, sag = orijinal.copy(), islenmis.copy()
    for goruntu, baslik in ((sol, "ORIJINAL"),
                            (sag, "ON ISLENMIS" + (" (GECE MODU)" if gece else ""))):
        yazi(goruntu, baslik, (10, 25), SARI, 0.6, 2)
        hist = histogram_ciz(goruntu)
        hh, hw = hist.shape[:2]
        goruntu[h - hh - 10:h - 10, w - hw - 10:w - 10] = hist
    return np.hstack([sol, sag])


class EarGrafigi:
    """Son birkaç saniyenin EAR değerini ve eşiği canlı grafik olarak çizer."""

    def __init__(self, uzunluk=150, genislik=220, yukseklik=80):
        self.veri = deque(maxlen=uzunluk)
        self.g, self.y = genislik, yukseklik

    def ekle(self, deger):
        self.veri.append(deger)

    def ciz(self, kare, esik=None, ust=0.45):
        h, w = kare.shape[:2]
        x0, y0 = w - self.g - 10, h - self.y - 10
        yari_saydam_kutu(kare, x0, y0, x0 + self.g, y0 + self.y, 0.6)

        def y_koord(v):
            return int(y0 + self.y - 1 - min(v, ust) / ust * (self.y - 1))

        if esik is not None:
            cv2.line(kare, (x0, y_koord(esik)), (x0 + self.g, y_koord(esik)),
                     KIRMIZI, 1, cv2.LINE_AA)
        if len(self.veri) > 1:
            adim = self.g / (self.veri.maxlen - 1)
            pts = np.array([(int(x0 + i * adim), y_koord(v))
                            for i, v in enumerate(self.veri)], dtype=np.int32)
            cv2.polylines(kare, [pts], False, YESIL, 1, cv2.LINE_AA)
        yazi(kare, "EAR", (x0 + 5, y0 + 15), BEYAZ, 0.45)


def bilgi_paneli(kare, satirlar):
    """Sol üstte yarı saydam kutu içinde (metin, renk) satırları."""
    yukseklik = 12 + 22 * len(satirlar)
    yari_saydam_kutu(kare, 5, 5, 270, 5 + yukseklik)
    for i, (metin, renk) in enumerate(satirlar):
        yazi(kare, metin, (15, 28 + 22 * i), renk)
