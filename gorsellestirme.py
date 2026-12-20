"""
Ekrana çizim fonksiyonları.
Not: cv2.putText Türkçe karakterleri (ş, ğ, ı, ö, ü, ç) çizemez,
bu yüzden ekrandaki yazılar Türkçe karaktersiz yazıldı.
"""
import cv2
import numpy as np

from preprocessing import histogram_ciz

YAZI = cv2.FONT_HERSHEY_SIMPLEX
BEYAZ = (255, 255, 255)
YESIL = (80, 220, 80)
SARI = (0, 220, 255)


def yazi(kare, metin, konum, renk=BEYAZ, olcek=0.55, kalinlik=1):
    # Önce siyah gölge, sonra yazı: her arka planda okunur.
    cv2.putText(kare, metin, konum, YAZI, olcek, (0, 0, 0), kalinlik + 2, cv2.LINE_AA)
    cv2.putText(kare, metin, konum, YAZI, olcek, renk, kalinlik, cv2.LINE_AA)


def yari_saydam_kutu(kare, x1, y1, x2, y2, alfa=0.45):
    alt = kare[y1:y2, x1:x2]
    siyah = np.zeros_like(alt)
    kare[y1:y2, x1:x2] = cv2.addWeighted(alt, 1 - alfa, siyah, alfa, 0)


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


def bilgi_paneli(kare, satirlar):
    """Sol üstte yarı saydam kutu içinde (metin, renk) satırları."""
    yukseklik = 12 + 22 * len(satirlar)
    yari_saydam_kutu(kare, 5, 5, 270, 5 + yukseklik)
    for i, (metin, renk) in enumerate(satirlar):
        yazi(kare, metin, (15, 28 + 22 * i), renk)
