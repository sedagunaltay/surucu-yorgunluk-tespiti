"""
Sürücü Yorgunluk Tespit Sistemi - Adım 2: Yüz noktaları ve EAR / MAR / baş açısı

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
from features import bas_acilari, goz_ear, mar
from gorsellestirme import (BEYAZ, SARI, EarGrafigi, bilgi_paneli,
                            konturlari_ciz, on_isleme_karsilastirma, yazi)
from landmarks import YuzNoktaBulucu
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

    bulucu = YuzNoktaBulucu()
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

            gosterim = islenmis.copy()
            satirlar = []

            # 5) ÖZNİTELİK ÇIKARMA
            if sonuc is not None:
                noktalar = sonuc["noktalar"]
                sol, sag, ear_ort = goz_ear(noktalar)
                agiz = mar(noktalar)
                acilar = bas_acilari(sonuc["matris"])

                konturlari_ciz(gosterim, noktalar)
                grafik.ekle(ear_ort)
                satirlar += [
                    (f"EAR: {ear_ort:.3f}  (sol {sol:.2f} / sag {sag:.2f})", BEYAZ),
                    (f"MAR: {agiz:.3f}", BEYAZ),
                ]
                if acilar is not None:
                    pitch, yaw, roll = acilar
                    satirlar.append((f"Bas: egim {pitch:+.0f} donus {yaw:+.0f} "
                                     f"yatma {roll:+.0f}", BEYAZ))
            else:
                yazi(gosterim, "Yuz bulunamadi", (10, gosterim.shape[0] - 20), SARI, 0.7, 2)

            simdi = time.monotonic()
            fps = 0.9 * fps + 0.1 / max(simdi - onceki_kare_zamani, 1e-6)
            onceki_kare_zamani = simdi
            satirlar.append((f"{'GECE' if gece else 'GUNDUZ'} modu  |  FPS: {fps:.0f}", BEYAZ))

            bilgi_paneli(gosterim, satirlar)
            grafik.ciz(gosterim)

            if karsilastirma_gorunumu:
                cv2.imshow(PENCERE, on_isleme_karsilastirma(kare, islenmis, gece))
            else:
                cv2.imshow(PENCERE, gosterim)

            tus = cv2.waitKey(1) & 0xFF
            if tus in (ord("q"), 27):
                break
            if tus == ord("p"):
                karsilastirma_gorunumu = not karsilastirma_gorunumu
    finally:
        bulucu.kapat()
        kaynak.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
