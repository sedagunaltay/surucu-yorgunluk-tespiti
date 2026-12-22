# 🚗 Sürücü Yorgunluk Tespit Sistemi

Araç içine yerleştirilen bir kamerayla sürücünün yüzünü gerçek zamanlı izleyip uyuklama ve yorgunluk belirtilerini tespit eden bir görüntü işleme projesi (Python + OpenCV + MediaPipe).

> 🛠️ Proje geliştirme aşamasında.

## Şu ana kadar yapılanlar
- [x] Kamera veya video dosyasından görüntü okuma
- [x] Ön işleme: yeniden boyutlandırma, gece modu, gamma düzeltme, CLAHE, Gaussian blur
- [x] **Yüz algılama** ve **478 yüz noktası** tespiti (MediaPipe Face Landmarker)
- [x] **EAR** (göz açıklık oranı) hesaplama
- [x] **MAR** (ağız açıklık oranı) hesaplama (esneme tespiti için)
- [x] Baş dönüşüm matrisinden **baş açıları** (eğim / dönüş / yatma)
- [x] Göz ve ağız konturlarının çizimi, canlı EAR grafiği
- [ ] Yorgunluk karar mekanizması (kalibrasyon, PERCLOS, süre eşikleri)
- [ ] Sesli alarm ve yolculuk kaydı

### EAR (Eye Aspect Ratio)

```
EAR = (|p2 − p6| + |p3 − p5|) / (2 × |p1 − p4|)
```

Göz açıkken yaklaşık 0,25–0,30, kapalıyken 0,15'in altında olur. Bir oran olduğu için kameraya uzaklıktan etkilenmez.

## Kurulum ve Kullanım

Python 3.10 veya üstü gerekir.

```bash
pip install -r requirements.txt
python main.py                      # bilgisayar kamerası
python main.py --kaynak video.mp4   # kayıtlı video ile test
```

İlk çalıştırmada MediaPipe yüz modeli otomatik olarak `models/` klasörüne indirilir.
