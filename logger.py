"""
Yolculuk kaydı: her olay zamanıyla birlikte CSV dosyasına yazılır,
program kapanınca kısa bir yolculuk özeti gösterilir.
"""
import csv
import os
from collections import Counter
from datetime import datetime

import config


class YolculukKaydi:
    def __init__(self, klasor=config.LOG_KLASORU):
        os.makedirs(klasor, exist_ok=True)
        ad = datetime.now().strftime("yolculuk_%Y%m%d_%H%M%S.csv")
        self.yol = os.path.join(klasor, ad)
        self._dosya = open(self.yol, "w", newline="", encoding="utf-8")
        self._yazici = csv.writer(self._dosya)
        self._yazici.writerow(["saat", "gecen_sure_sn", "olay", "ear",
                               "perclos", "pitch_sapma", "yaw_sapma"])
        self._sayac = Counter()
        self._perclos_toplam = 0.0
        self._perclos_adet = 0
        self._son_t = 0.0

    def kaydet(self, t, olay, durum):
        self._sayac[olay] += 1
        self._yazici.writerow([
            datetime.now().strftime("%H:%M:%S"), f"{t:.1f}", olay,
            f"{durum.ear:.3f}", f"{durum.perclos:.3f}",
            f"{durum.pitch_sapma:.1f}", f"{durum.yaw_sapma:.1f}",
        ])
        self._dosya.flush()

    def adim(self, t, durum):
        """Her karede çağrılır; ortalama PERCLOS için."""
        self._son_t = t
        if durum.seviye != "KALIBRASYON":
            self._perclos_toplam += durum.perclos
            self._perclos_adet += 1

    def kapat(self):
        self._dosya.close()
        ort_perclos = self._perclos_toplam / max(1, self._perclos_adet)
        print("\n========== YOLCULUK ÖZETİ ==========")
        print(f"Süre               : {self._son_t / 60:.1f} dk")
        print(f"Ortalama PERCLOS   : %{ort_perclos * 100:.1f}")
        if self._sayac:
            for olay, adet in self._sayac.most_common():
                print(f"{olay:<19}: {adet}")
        else:
            print("Hiç olay kaydedilmedi.")
        print(f"Kayıt dosyası      : {self.yol}")
        print("====================================")
