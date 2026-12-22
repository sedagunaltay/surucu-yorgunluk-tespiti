"""
Yüz algılama + yüz noktaları (landmark) tespiti.

MediaPipe Face Landmarker önce karede yüzü bulur (yüz algılama / ROI),
sonra yüzün üzerinde 478 noktanın koordinatlarını çıkarır. Ayrıca başın
3B dönüşünü veren bir dönüşüm matrisi döndürür (baş düşmesi tespiti için).
"""
import os
import urllib.request

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

import config


def modeli_hazirla(yol=config.MODEL_YOLU, url=config.MODEL_URL):
    """Model dosyası yoksa ilk çalıştırmada indirir (~3.7 MB)."""
    if os.path.exists(yol):
        return yol
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    print(f"Model indiriliyor: {url}")
    try:
        urllib.request.urlretrieve(url, yol)
    except Exception as hata:
        if os.path.exists(yol):
            os.remove(yol)
        raise SystemExit(
            f"Model indirilemedi ({hata}).\n"
            f"Şu dosyayı elle indirip '{yol}' konumuna koy:\n{url}"
        )
    print("Model indirildi.")
    return yol


class YuzNoktaBulucu:
    def __init__(self):
        yol = modeli_hazirla()
        secenekler = vision.FaceLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=yol),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5,
            output_facial_transformation_matrixes=True,
        )
        self._bulucu = vision.FaceLandmarker.create_from_options(secenekler)
        self._son_zaman_ms = -1

    def bul(self, kare_bgr, zaman_ms):
        """
        Dönüş: yüz yoksa None, varsa
          {"noktalar": (478, 2) piksel koordinatları,
           "matris":   4x4 baş dönüşüm matrisi veya None}
        """
        # VIDEO modunda zaman damgası her karede artmak zorunda.
        zaman_ms = int(zaman_ms)
        if zaman_ms <= self._son_zaman_ms:
            zaman_ms = self._son_zaman_ms + 1
        self._son_zaman_ms = zaman_ms

        # OpenCV BGR okur, MediaPipe RGB ister.
        rgb = cv2.cvtColor(kare_bgr, cv2.COLOR_BGR2RGB)
        goruntu = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        sonuc = self._bulucu.detect_for_video(goruntu, zaman_ms)

        if not sonuc.face_landmarks:
            return None

        h, w = kare_bgr.shape[:2]
        # MediaPipe koordinatları 0-1 arasında verir, piksele çeviriyoruz.
        noktalar = np.array(
            [(p.x * w, p.y * h) for p in sonuc.face_landmarks[0]],
            dtype=np.float32,
        )
        matris = None
        if sonuc.facial_transformation_matrixes:
            matris = np.array(sonuc.facial_transformation_matrixes[0])
        return {"noktalar": noktalar, "matris": matris}

    def kapat(self):
        self._bulucu.close()
