"""
Sürücü Yorgunluk Tespit Sistemi

Kullanım:
    python main.py                      # bilgisayar kamerası
    python main.py --kamera 1           # harici kamera
    python main.py --kaynak video.mp4   # kayıtlı video ile test
    python main.py --sessiz             # sesli alarm kapalı

Tuşlar:
    q / ESC : çıkış
    p       : ön işleme karşılaştırma görünümü aç/kapat
    c       : yeniden kalibrasyon
"""
import argparse
import time

import cv2

import config
from alarm import Alarm
from drowsiness import YorgunlukAnalizci
from features import bas_acilari, goz_ear, mar
from gorsellestirme import (BEYAZ, KIRMIZI, SEVIYE_RENGI, YESIL, EarGrafigi,
                            bilgi_paneli, durum_ciz, konturlari_ciz,
                            on_isleme_karsilastirma)
from landmarks import YuzNoktaBulucu
from logger import YolculukKaydi
from preprocessing import on_isle, yeniden_boyutlandir

PENCERE = "Surucu Yorgunluk Tespiti"


def argumanlari_al():
    p = argparse.ArgumentParser(description="Sürücü Yorgunluk Tespit Sistemi")
    p.add_argument("--kaynak", help="Video dosyası yolu (verilmezse kamera)")
    p.add_argument("--kamera", type=int, default=config.KAMERA_INDEX,
                   help="Kamera numarası")
    p.add_argument("--sessiz", action="store_true", help="Sesli alarmı kapat")
    return p.parse_args()


def main():
    args = argumanlari_al()
    video_dosyasi = args.kaynak is not None
    kaynak = cv2.VideoCapture(args.kaynak if video_dosyasi else args.kamera)
    if not kaynak.isOpened():
        raise SystemExit("Kamera / video açılamadı. --kamera numarasını kontrol et.")

    bulucu = YuzNoktaBulucu()
    analizci = YorgunlukAnalizci()
    alarm = Alarm(gpio_pin=config.BUZZER_GPIO_PIN, sessiz=args.sessiz)
    kayit = YolculukKaydi()
    grafik = EarGrafigi()

    karsilastirma_gorunumu = False
    baslangic = time.monotonic()
    onceki_kare_zamani = baslangic
    fps = 0.0

    try:
        while True:
            # 1) GÖRÜNTÜ EDİNME
            okundu, ham = kaynak.read()
            if not okundu:
                if video_dosyasi:
                    print("Video bitti.")
                break
            if not video_dosyasi:
                ham = cv2.flip(ham, 1)  # ayna görüntüsü

            if video_dosyasi:
                t = kaynak.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
            else:
                t = time.monotonic() - baslangic

            # 2) ÖN İŞLEME
            kare = yeniden_boyutlandir(ham)
            islenmis, gece, parlaklik = on_isle(kare)

            # 3-4) YÜZ ALGILAMA + YÜZ NOKTALARI
            sonuc = bulucu.bul(islenmis, t * 1000)

            # 5) ÖZNİTELİK ÇIKARMA
            olcum = None
            gosterim = islenmis.copy()
            if sonuc is not None:
                noktalar = sonuc["noktalar"]
                _, _, ear_ort = goz_ear(noktalar)
                olcum = {"ear": ear_ort, "mar": mar(noktalar),
                         "pitch": None, "yaw": None}
                acilar = bas_acilari(sonuc["matris"])
                if acilar is not None:
                    olcum["pitch"], olcum["yaw"], _ = acilar

            # 6) ZAMANSAL ANALİZ VE KARAR
            durum = analizci.guncelle(t, olcum)
            alarm.ayarla(durum.seviye if durum.seviye in ("UYARI", "ALARM") else None)
            for olay in durum.yeni_olaylar:
                kayit.kaydet(t, olay, durum)
                print(f"[{t:7.1f} sn] {olay}")
            kayit.adim(t, durum)

            # 7) GÖRSELLEŞTİRME
            if sonuc is not None:
                goz_rengi = KIRMIZI if durum.goz_kapali_sure > 0 else YESIL
                konturlari_ciz(gosterim, sonuc["noktalar"], goz_rengi)
                grafik.ekle(durum.ear)

            simdi = time.monotonic()
            fps = 0.9 * fps + 0.1 / max(simdi - onceki_kare_zamani, 1e-6)
            onceki_kare_zamani = simdi

            satirlar = [
                (f"Durum: {durum.seviye}", SEVIYE_RENGI[durum.seviye]),
                (f"EAR: {durum.ear:.3f}  (esik {durum.ear_esik:.3f})", BEYAZ),
                (f"Goz kapali: {durum.goz_kapali_sure:.1f} sn", BEYAZ),
                (f"PERCLOS: %{durum.perclos * 100:.1f}", BEYAZ),
                (f"Esneme (5 dk): {durum.esneme_sayisi}", BEYAZ),
                (f"Bas: egim {durum.pitch_sapma:+.0f}  donus {durum.yaw_sapma:+.0f}", BEYAZ),
                (f"{'GECE' if gece else 'GUNDUZ'} modu  |  FPS: {fps:.0f}", BEYAZ),
            ]
            bilgi_paneli(gosterim, satirlar)
            grafik.ciz(gosterim, esik=durum.ear_esik)
            durum_ciz(gosterim, durum)

            if karsilastirma_gorunumu:
                cv2.imshow(PENCERE, on_isleme_karsilastirma(kare, islenmis, gece))
            else:
                cv2.imshow(PENCERE, gosterim)

            tus = cv2.waitKey(1) & 0xFF
            if tus in (ord("q"), 27):
                break
            if tus == ord("p"):
                karsilastirma_gorunumu = not karsilastirma_gorunumu
            if tus == ord("c"):
                analizci.yeniden_kalibre()
                print("Yeniden kalibrasyon başladı.")
    finally:
        alarm.kapat()
        kayit.kapat()
        bulucu.kapat()
        kaynak.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
