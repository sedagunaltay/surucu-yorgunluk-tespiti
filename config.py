"""
Projenin tüm ayarları tek yerde.
Değerleri kendi kamerana ve aracına göre buradan değiştirebilirsin.
"""

# ---------------------------------------------------------------
# Kamera / görüntü kaynağı
# ---------------------------------------------------------------
KAMERA_INDEX = 0          # Bilgisayardaki kamera numarası (harici kamera için 1, 2...)
ISLEME_GENISLIGI = 640    # Kareler bu genişliğe küçültülür (hız için)

# ---------------------------------------------------------------
# Ön işleme
# ---------------------------------------------------------------
CLAHE_CLIP_LIMIT = 2.0          # Gündüz kontrast artırma gücü
GECE_CLAHE_CLIP_LIMIT = 4.0     # Gece kontrast artırma gücü
CLAHE_IZGARA = (8, 8)           # CLAHE'nin görüntüyü böldüğü ızgara
GECE_PARLAKLIK_ESIGI = 70       # Ortalama parlaklık (0-255) bunun altındaysa gece modu
GECE_GAMMA = 1.6                # Gece modunda karanlık bölgeleri açan gamma değeri
BLUR_CEKIRDEK = (3, 3)          # Gaussian blur çekirdek boyutu (tek sayı olmalı)

# ---------------------------------------------------------------
# Yüz noktaları (MediaPipe Face Landmarker)
# ---------------------------------------------------------------
MODEL_YOLU = "models/face_landmarker.task"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
             "face_landmarker/float16/1/face_landmarker.task")

# ---------------------------------------------------------------
# Karar mekanizması
# ---------------------------------------------------------------
KALIBRASYON_SURESI = 3.0        # sn - başta sürücünün normal (açık göz) hali ölçülür
EAR_ESIK_ORANI = 0.75           # eşik = kalibrasyondaki ortalama EAR x bu oran
EAR_VARSAYILAN_ESIK = 0.21
EAR_MIN_ESIK = 0.15
EAR_MAX_ESIK = 0.28
YUMUSATMA_PENCERESI = 3         # EAR için hareketli ortalama (kare sayısı)

GOZ_KAPALI_ALARM_SURESI = 1.5   # sn - göz bu kadar kapalı kalırsa ALARM

MAR_ESNEME_ESIGI = 0.55         # ağız açıklık oranı bunun üstündeyse esneme olabilir
ESNEME_MIN_SURESI = 1.0         # sn - konuşmayı esnemeden ayırmak için
ESNEME_PENCERESI = 300.0        # sn - son 5 dakikadaki esnemeler sayılır
ESNEME_UYARI_SAYISI = 3         # bu pencerede bu kadar esneme olursa UYARI

BAS_EGIM_ESIGI = 20.0           # derece - baş öne/arkaya bu kadar saparsa
BAS_EGIM_SURESI = 1.5           # sn - ... ve bu kadar sürerse ALARM (baş düşmesi)
YANA_BAKMA_ESIGI = 35.0         # derece - baş sağa/sola bu kadar dönerse
YANA_BAKMA_SURESI = 2.0         # sn - ... ve bu kadar sürerse UYARI (yola bakmıyor)

SURUCU_YOK_SURESI = 3.0         # sn - yüz bu kadar görünmezse UYARI

PERCLOS_PENCERESI = 60.0        # sn - PERCLOS hesaplanan zaman penceresi
PERCLOS_UYARI_ESIGI = 0.15      # gözlerin %15'ten fazla kapalı olması yorgunluk işareti

# ---------------------------------------------------------------
# Alarm ve kayıt
# ---------------------------------------------------------------
BUZZER_GPIO_PIN = None          # Raspberry Pi'de buzzer bağladıysan pin no (ör. 17)
LOG_KLASORU = "logs"
