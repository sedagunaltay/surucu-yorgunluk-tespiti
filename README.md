# 🚗 Sürücü Yorgunluk Tespit Sistemi

Araç içine yerleştirilen bir kamerayla sürücünün yüzünü gerçek zamanlı izleyip uyuklama ve yorgunluk belirtilerini tespit eden bir görüntü işleme projesi (Python + OpenCV + MediaPipe).

> 🛠️ Proje geliştirme aşamasında.

## Şu ana kadar yapılanlar
- [x] Kamera veya video dosyasından kare kare görüntü okuma
- [x] Ön işleme hattı
  - Yeniden boyutlandırma (hız için)
  - Ortalama parlaklığa göre **gece / gündüz modu** seçimi
  - Gece modunda **gamma düzeltme** (LUT ile)
  - LAB renk uzayının L kanalında **CLAHE** (yerel kontrast artırma)
  - **Gaussian blur** ile gürültü azaltma
- [x] Orijinal ve işlenmiş görüntüyü **histogramlarıyla** yan yana gösterme
- [ ] Yüz algılama ve yüz noktaları
- [ ] EAR / MAR hesaplama
- [ ] Yorgunluk karar mekanizması ve alarm

## Kurulum ve Kullanım

```bash
pip install -r requirements.txt
python main.py                      # bilgisayar kamerası
python main.py --kaynak video.mp4   # kayıtlı video ile test
```

`p` tuşu karşılaştırma görünümünü açıp kapatır, `q` tuşu çıkış yapar.
