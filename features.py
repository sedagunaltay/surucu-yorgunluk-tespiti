"""
Öznitelik çıkarma: yüz noktalarından sayısal ölçümler.

  EAR (Eye Aspect Ratio)   : gözün ne kadar açık olduğu
  MAR (Mouth Aspect Ratio) : ağzın ne kadar açık olduğu (esneme)
  Baş açıları              : pitch (öne/arkaya), yaw (sağa/sola), roll (yana yatma)
"""
import math

import numpy as np

# MediaPipe Face Mesh nokta numaraları.
# Sıra: p1 (dış köşe), p2, p3 (üst kapak), p4 (iç köşe), p5, p6 (alt kapak)
SOL_GOZ = [33, 160, 158, 133, 153, 144]
SAG_GOZ = [362, 385, 387, 263, 373, 380]

AGIZ_KOSELERI = (61, 291)
AGIZ_DIKEY_CIFTLER = [(81, 178), (13, 14), (311, 402)]

# Sadece çizim için kullanılan tam kontur noktaları
SOL_GOZ_KONTUR = [33, 7, 163, 144, 145, 153, 154, 155, 133,
                  173, 157, 158, 159, 160, 161, 246]
SAG_GOZ_KONTUR = [362, 382, 381, 380, 374, 373, 390, 249, 263,
                  466, 388, 387, 386, 385, 384, 398]
AGIZ_KONTUR = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415,
               308, 324, 318, 402, 317, 14, 87, 178, 88, 95]


def _mesafe(a, b):
    return float(np.linalg.norm(np.asarray(a) - np.asarray(b)))


def ear(goz):
    """
    goz: 6 noktalık dizi [p1..p6]
    EAR = (|p2-p6| + |p3-p5|) / (2 * |p1-p4|)
    Oran olduğu için kameraya uzaklıktan etkilenmez.
    """
    p1, p2, p3, p4, p5, p6 = goz
    yatay = _mesafe(p1, p4)
    if yatay < 1e-6:
        return 0.0
    return (_mesafe(p2, p6) + _mesafe(p3, p5)) / (2.0 * yatay)


def goz_ear(noktalar):
    """Dönüş: (sol_ear, sag_ear, ortalama_ear)"""
    sol = ear(noktalar[SOL_GOZ])
    sag = ear(noktalar[SAG_GOZ])
    return sol, sag, (sol + sag) / 2.0


def mar(noktalar):
    """Ağız açıklık oranı: ortalama dikey açıklık / ağız genişliği."""
    genislik = _mesafe(noktalar[AGIZ_KOSELERI[0]], noktalar[AGIZ_KOSELERI[1]])
    if genislik < 1e-6:
        return 0.0
    dikey = np.mean([_mesafe(noktalar[a], noktalar[b])
                     for a, b in AGIZ_DIKEY_CIFTLER])
    return float(dikey / genislik)


def bas_acilari(matris):
    """
    4x4 dönüşüm matrisinin dönme kısmından Euler açıları (derece).
    Dönüş: (pitch, yaw, roll) veya matris yoksa None.
    Mutlak değerler kameranın konumuna bağlıdır; bu yüzden karar
    mekanizmasında kalibrasyondaki değere göre sapmaya bakıyoruz.
    """
    if matris is None:
        return None
    r = np.asarray(matris)[:3, :3]
    sy = math.hypot(r[0, 0], r[1, 0])
    pitch = math.degrees(math.atan2(r[2, 1], r[2, 2]))
    yaw = math.degrees(math.atan2(-r[2, 0], sy))
    roll = math.degrees(math.atan2(r[1, 0], r[0, 0]))
    return pitch, yaw, roll
