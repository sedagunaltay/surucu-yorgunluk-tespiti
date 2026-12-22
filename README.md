# 🚗 Sürücü Yorgunluk Tespit Sistemi

Araç içine yerleştirilen bir kamerayla sürücünün yüzünü gerçek zamanlı izleyip **uyuklama, baş düşmesi, sık esneme ve dikkat dağınıklığını** tespit eden, gerektiğinde sesli alarm veren bir görüntü işleme projesi.

Python, OpenCV ve MediaPipe ile geliştirildi. Bilgisayarda web kamerasıyla, araçta ise Raspberry Pi ve kızılötesi (IR) kamera ile çalışacak şekilde tasarlandı.

## Özellikler

| Tespit | Yöntem | Seviye |
|---|---|---|
| Mikro uyku (gözler 1,5 sn'den uzun kapalı) | EAR + zamanlayıcı | 🔴 ALARM |
| Baş düşmesi (baş öne düşüyor) | Baş eğim açısı (pitch) | 🔴 ALARM |
| Yorgunluk (son 1 dk'da gözler sık/uzun kapanıyor) | PERCLOS | 🟠 UYARI |
| Sık esneme (5 dk'da 3+) | MAR + süre | 🟠 UYARI |
| Yola bakmama (baş uzun süre yana dönük) | Baş dönüş açısı (yaw) | 🟠 UYARI |
| Sürücü görünmüyor | Yüz algılanamıyor | 🟠 UYARI |

Ek olarak:
- **Gece modu:** Ortam karardığında gamma düzeltme ve güçlü CLAHE otomatik devreye girer
- **Kişiye özel kalibrasyon:** İlk 3 saniyede sürücünün normal göz açıklığı ölçülür, eşik ona göre belirlenir
- **Yolculuk kaydı:** Tüm olaylar `logs/` klasörüne CSV olarak yazılır, çıkışta özet gösterilir
- **Canlı EAR grafiği** ve ön işleme karşılaştırma görünümü (orijinal ve işlenmiş görüntü, histogramlarıyla)

## Kullanılan Görüntü İşleme Adımları

```
Kamera ─► Ön İşleme ─► Yüz Algılama ─► Yüz Noktaları ─► Öznitelik ─► Zamansal ─► Alarm
          (CLAHE,       (ROI)           (478 nokta)      (EAR, MAR,   Analiz
           gamma,                                         baş açısı)  (PERCLOS)
           blur)
```

| # | Adım | Dosya | Teknikler |
|---|---|---|---|
| 1 | Görüntü edinme | `main.py` | `VideoCapture`, kare kare okuma, ayna çevirme |
| 2 | Ön işleme | `preprocessing.py` | Yeniden boyutlandırma, BGR→LAB renk uzayı dönüşümü, **CLAHE** (yerel histogram eşitleme), **gamma düzeltme** (LUT), **Gaussian blur**, histogram hesaplama |
| 3 | Yüz algılama | `landmarks.py` | MediaPipe yüz dedektörü → ilgi bölgesi (ROI) |
| 4 | Yüz noktaları | `landmarks.py` | 478 noktalı yüz ağı (Face Mesh), 3B baş dönüşüm matrisi |
| 5 | Öznitelik çıkarma | `features.py` | **EAR**, **MAR**, dönme matrisinden Euler açıları |
| 6 | Zamansal analiz | `drowsiness.py` | Hareketli ortalama, süre eşikleri, **PERCLOS**, kalibrasyon |
| 7 | Çıktı | `gorsellestirme.py`, `alarm.py`, `logger.py` | Kontur çizimi, yarı saydam bindirme (`addWeighted`), sesli alarm, CSV kaydı |

### EAR (Eye Aspect Ratio)

Her göz için 6 nokta kullanılır (p1, p4 köşeler; p2, p3 üst kapak; p5, p6 alt kapak):

```
EAR = (|p2 − p6| + |p3 − p5|) / (2 × |p1 − p4|)
```

Göz açıkken yaklaşık 0,25–0,30, kapalıyken 0,15'in altında olur. Bir oran olduğu için yüzün kameraya uzaklığından etkilenmez.

### PERCLOS

*Percentage of Eye Closure*: son 60 saniyede gözlerin kapalı olduğu sürenin oranı. Otomotiv alanında yorgunluk ölçümünde kullanılan standart bir metriktir. %15'in üzeri yorgunluk belirtisi kabul edilir.

## Kurulum

Python 3.10 veya üstü gerekir.

```bash
git clone https://github.com/<kullanici-adin>/surucu-yorgunluk-tespiti.git
cd surucu-yorgunluk-tespiti
python -m venv venv
# Windows: venv\Scripts\activate    |    Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
```

İlk çalıştırmada MediaPipe yüz modeli (`face_landmarker.task`, ~3,7 MB) otomatik olarak `models/` klasörüne indirilir.

## Kullanım

```bash
python main.py                      # bilgisayar kamerası
python main.py --kamera 1           # harici / USB kamera
python main.py --kaynak video.mp4   # kayıtlı video ile test
python main.py --sessiz             # sesli alarm kapalı
```

| Tuş | İşlev |
|---|---|
| `q` / `ESC` | Çıkış (yolculuk özeti yazdırılır) |
| `p` | Ön işleme karşılaştırma görünümü |
| `c` | Yeniden kalibrasyon |

Başlangıçta 3 saniye boyunca kameraya normal şekilde bakın (kalibrasyon). Tüm eşikler `config.py` içinden değiştirilebilir.

## 🚘 Araca Uyarlama

### Donanım

| Parça | Not |
|---|---|
| Raspberry Pi 5 (veya 4, en az 4 GB) | Sistemin beyni |
| IR kamera (Pi NoIR Camera veya USB IR kamera) | Gece karanlıkta görüntü almak için |
| 850 nm IR LED aydınlatma | İnsan gözü görmez, sürücüyü rahatsız etmez |
| Aktif buzzer | GPIO pinine bağlanır |
| 12 V → 5 V USB araç adaptörü | Pi 5 için 5 V / 5 A önerilir |

### Kameranın yerleşimi
- Direksiyon kolonunun üstüne veya ön panele, yüzü **hafif aşağıdan (15–30°)** görecek şekilde
- Yüze uzaklık yaklaşık **50–80 cm**
- Direksiyon simidi gözleri kapatmamalı

### Raspberry Pi ayarları
1. `pip install -r requirements.txt gpiozero`
2. `config.py` içinde `BUZZER_GPIO_PIN = 17` (buzzer'ı bağladığın pin)
3. Hız için `ISLEME_GENISLIGI = 480` yapılabilir. Kararlar kare sayısına değil saniyeye bağlı olduğundan düşük FPS'te de doğru çalışır.
4. Araç çalışınca otomatik başlaması için bir `systemd` servisi veya `crontab` içinde `@reboot` satırı eklenebilir.

### Bilinen sınırlamalar
- IR geçirmeyen güneş gözlükleri gözlerin görünmesini engelleyebilir
- Arkadan gelen güçlü güneş ışığı yüzü karartabilir
- Sistem bir **yardımcı uyarı sistemidir**. Sürücünün dinlenme sorumluluğunu ortadan kaldırmaz.

> ⚠️ **Güvenlik:** Testleri araç park halindeyken ya da kayıtlı video (`--kaynak`) ile yapın. Sürüş sırasında ekrana bakmayın.

## Proje Yapısı

```
├── main.py             # Ana döngü: tüm adımları sırayla çalıştırır
├── config.py           # Tüm eşik ve ayarlar
├── preprocessing.py    # Ön işleme (CLAHE, gamma, blur, histogram)
├── landmarks.py        # Yüz algılama ve yüz noktaları (MediaPipe)
├── features.py         # EAR, MAR, baş açıları
├── drowsiness.py       # Zamansal analiz ve karar mekanizması
├── alarm.py            # Sesli alarm / GPIO buzzer
├── logger.py           # Yolculuk kaydı (CSV) ve özet
├── gorsellestirme.py   # Ekrana çizim
└── requirements.txt
```
