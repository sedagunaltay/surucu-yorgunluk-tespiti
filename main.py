"""
Sürücü Yorgunluk Tespit Sistemi - Adım 1: Görüntü edinme ve ön işleme

Kullanım:
    python main.py                      # bilgisayar kamerası
    python main.py --kamera 1           # harici kamera
    python main.py --kaynak video.mp4   # kayıtlı video ile test

Tuşlar:
    q / ESC : çıkış
    p       : ön işleme karşılaştırma görünümü aç/kapat
"""
import argparse
import time

import cv2

import config
from gorsellestirme import BEYAZ, SARI, bilgi_paneli, on_isleme_karsilastirma
from preprocessing import on_isle, yeniden_boyutlandir

PENCERE = "Surucu Yorgunluk Tespiti"


def argumanlari_al():
    p = argparse.ArgumentParser(description="Sürücü Yorgunluk Tespit Sistemi")
    p.add_argument("--kaynak", help="Video dosyası yolu (verilmezse kamera)")
    p.add_argument("--kamera", type=int, default=config.KAMERA_INDEX,
                   help="Kamera numarası")
    return p.parse_args()


def main():
    args = argumanlari_al()
    video_dosyasi = args.kaynak is not None
    kaynak = cv2.VideoCapture(args.kaynak if video_dosyasi else args.kamera)
    if not kaynak.isOpened():
        raise SystemExit("Kamera / video açılamadı. --kamera numarasını kontrol et.")

    karsilastirma_gorunumu = True
    onceki_kare_zamani = time.monotonic()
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

            # 2) ÖN İŞLEME
            kare = yeniden_boyutlandir(ham)
            islenmis, gece, parlaklik = on_isle(kare)

            simdi = time.monotonic()
            fps = 0.9 * fps + 0.1 / max(simdi - onceki_kare_zamani, 1e-6)
            onceki_kare_zamani = simdi

            if karsilastirma_gorunumu:
                gosterim = on_isleme_karsilastirma(kare, islenmis, gece)
            else:
                gosterim = islenmis.copy()
            bilgi_paneli(gosterim, [
                (f"{'GECE' if gece else 'GUNDUZ'} modu", SARI),
                (f"Parlaklik: {parlaklik:.0f} / 255", BEYAZ),
                (f"FPS: {fps:.0f}", BEYAZ),
            ])
            cv2.imshow(PENCERE, gosterim)

            tus = cv2.waitKey(1) & 0xFF
            if tus in (ord("q"), 27):
                break
            if tus == ord("p"):
                karsilastirma_gorunumu = not karsilastirma_gorunumu
    finally:
        kaynak.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
