"""
Zamansal analiz ve karar mekanizması.

Tek bir kareye bakıp karar vermiyoruz (göz kırpmak da gözü kapatır).
Ölçümleri zaman içinde takip edip şu kuralları uyguluyoruz:

  ALARM  - Gözler GOZ_KAPALI_ALARM_SURESI'nden uzun kapalı (mikro uyku)
  ALARM  - Baş uzun süre öne düşmüş (baş düşmesi)
  UYARI  - PERCLOS yüksek: son 1 dakikada gözler çok fazla kapalı kalmış
  UYARI  - Son 5 dakikada çok sık esneme
  UYARI  - Sürücü uzun süre yola bakmıyor (baş yana dönük)
  UYARI  - Sürücünün yüzü görünmüyor

Süreler kare sayısıyla değil saniyeyle ölçülür. Böylece sistem yavaş bir
Raspberry Pi'de (10 fps) de hızlı bir bilgisayarda (30 fps) de aynı çalışır.
"""
from collections import deque
from dataclasses import dataclass, field

import numpy as np

import config

# Olay kodları (kayıt dosyasına bu isimlerle yazılır)
GOZ_KAPALI = "GOZ_KAPALI"
BAS_DUSMESI = "BAS_DUSMESI"
YORGUNLUK_PERCLOS = "YORGUNLUK_PERCLOS"
SIK_ESNEME = "SIK_ESNEME"
YOLA_BAKMIYOR = "YOLA_BAKMIYOR"
SURUCU_YOK = "SURUCU_YOK"
ESNEME = "ESNEME"

ALARM_OLAYLARI = {GOZ_KAPALI, BAS_DUSMESI}
UYARI_OLAYLARI = {YORGUNLUK_PERCLOS, SIK_ESNEME, YOLA_BAKMIYOR, SURUCU_YOK}


@dataclass
class Durum:
    seviye: str = "KALIBRASYON"        # KALIBRASYON / NORMAL / UYARI / ALARM
    aktif_olaylar: set = field(default_factory=set)
    yeni_olaylar: list = field(default_factory=list)
    ear: float = 0.0                   # yumuşatılmış EAR
    ear_esik: float = config.EAR_VARSAYILAN_ESIK
    goz_kapali_sure: float = 0.0
    perclos: float = 0.0
    esneme_sayisi: int = 0
    pitch_sapma: float = 0.0
    yaw_sapma: float = 0.0
    kalibrasyon_ilerleme: float = 0.0  # 0-1


def _aci_farki(a, b):
    """İki açı arasındaki farkı -180..180 aralığına getirir."""
    return (a - b + 180.0) % 360.0 - 180.0


class _Zamanlayici:
    """Bir koşulun kaç saniyedir kesintisiz doğru olduğunu ölçer."""

    def __init__(self):
        self.baslangic = None

    def guncelle(self, kosul, t):
        if not kosul:
            self.baslangic = None
            return 0.0
        if self.baslangic is None:
            self.baslangic = t
        return t - self.baslangic


class YorgunlukAnalizci:
    def __init__(self):
        self.yeniden_kalibre()

    def yeniden_kalibre(self):
        self._kalibrasyon_baslangic = None
        self._kal_ear, self._kal_pitch, self._kal_yaw = [], [], []
        self.kalibre = False
        self.ear_esik = config.EAR_VARSAYILAN_ESIK
        self.pitch0 = 0.0
        self.yaw0 = 0.0

        self._ear_tampon = deque(maxlen=config.YUMUSATMA_PENCERESI)
        self._perclos_tampon = deque()       # (zaman, kapali_mi)
        self._esneme_zamanlari = deque()
        self._esniyor = False
        self._son_yuz_zamani = None
        self._onceki_olaylar = set()

        self._goz_z = _Zamanlayici()
        self._agiz_z = _Zamanlayici()
        self._bas_z = _Zamanlayici()
        self._yaw_z = _Zamanlayici()

    # -----------------------------------------------------------
    def _kalibrasyon_adimi(self, t, olcum, durum):
        if olcum is None:
            return
        if self._kalibrasyon_baslangic is None:
            self._kalibrasyon_baslangic = t
        self._kal_ear.append(olcum["ear"])
        if olcum.get("pitch") is not None:
            self._kal_pitch.append(olcum["pitch"])
            self._kal_yaw.append(olcum["yaw"])

        gecen = t - self._kalibrasyon_baslangic
        durum.kalibrasyon_ilerleme = min(1.0, gecen / config.KALIBRASYON_SURESI)
        if gecen < config.KALIBRASYON_SURESI:
            return

        # Medyan, kalibrasyon sırasında göz kırpmalardan etkilenmez.
        acik_goz_ear = float(np.median(self._kal_ear))
        self.ear_esik = float(np.clip(acik_goz_ear * config.EAR_ESIK_ORANI,
                                      config.EAR_MIN_ESIK, config.EAR_MAX_ESIK))
        if self._kal_pitch:
            self.pitch0 = float(np.median(self._kal_pitch))
            self.yaw0 = float(np.median(self._kal_yaw))
        self.kalibre = True
        print(f"Kalibrasyon tamam: açık göz EAR={acik_goz_ear:.3f}, "
              f"eşik={self.ear_esik:.3f}")

    # -----------------------------------------------------------
    def guncelle(self, t, olcum):
        """
        t     : saniye cinsinden zaman
        olcum : yüz yoksa None, varsa {"ear", "mar", "pitch", "yaw"}
        """
        durum = Durum(ear_esik=self.ear_esik)
        olaylar = set()

        if not self.kalibre:
            self._kalibrasyon_adimi(t, olcum, durum)
            if not self.kalibre:
                if olcum is not None:
                    durum.ear = olcum["ear"]
                return durum
            durum.ear_esik = self.ear_esik

        # --- Sürücü görünüyor mu? ---
        if olcum is None:
            if self._son_yuz_zamani is None:
                self._son_yuz_zamani = t
            if t - self._son_yuz_zamani >= config.SURUCU_YOK_SURESI:
                olaylar.add(SURUCU_YOK)
            # Yüz yokken göz/baş zamanlayıcılarını sıfırla
            for z in (self._goz_z, self._agiz_z, self._bas_z, self._yaw_z):
                z.guncelle(False, t)
        else:
            self._son_yuz_zamani = t

            # --- Gözler ---
            self._ear_tampon.append(olcum["ear"])
            ear_y = float(np.mean(self._ear_tampon))
            kapali = ear_y < self.ear_esik
            durum.ear = ear_y
            durum.goz_kapali_sure = self._goz_z.guncelle(kapali, t)
            if durum.goz_kapali_sure >= config.GOZ_KAPALI_ALARM_SURESI:
                olaylar.add(GOZ_KAPALI)

            # PERCLOS: son pencerede gözlerin kapalı olduğu karelerin oranı
            self._perclos_tampon.append((t, kapali))

            # --- Esneme ---
            agiz_acik_sure = self._agiz_z.guncelle(
                olcum["mar"] > config.MAR_ESNEME_ESIGI, t)
            if agiz_acik_sure >= config.ESNEME_MIN_SURESI and not self._esniyor:
                self._esniyor = True
                self._esneme_zamanlari.append(t)
                durum.yeni_olaylar.append(ESNEME)
            elif agiz_acik_sure == 0.0:
                self._esniyor = False

            # --- Baş pozisyonu ---
            if olcum.get("pitch") is not None:
                durum.pitch_sapma = _aci_farki(olcum["pitch"], self.pitch0)
                durum.yaw_sapma = _aci_farki(olcum["yaw"], self.yaw0)
                if self._bas_z.guncelle(abs(durum.pitch_sapma) > config.BAS_EGIM_ESIGI,
                                        t) >= config.BAS_EGIM_SURESI:
                    olaylar.add(BAS_DUSMESI)
                if self._yaw_z.guncelle(abs(durum.yaw_sapma) > config.YANA_BAKMA_ESIGI,
                                        t) >= config.YANA_BAKMA_SURESI:
                    olaylar.add(YOLA_BAKMIYOR)

        # --- Pencere dışında kalan eski kayıtları at ---
        while self._perclos_tampon and t - self._perclos_tampon[0][0] > config.PERCLOS_PENCERESI:
            self._perclos_tampon.popleft()
        while self._esneme_zamanlari and t - self._esneme_zamanlari[0] > config.ESNEME_PENCERESI:
            self._esneme_zamanlari.popleft()

        if self._perclos_tampon:
            durum.perclos = sum(k for _, k in self._perclos_tampon) / len(self._perclos_tampon)
            # En az 10 sn veri birikmeden PERCLOS'a güvenme
            yeterli = t - self._perclos_tampon[0][0] >= 10.0
            if yeterli and durum.perclos > config.PERCLOS_UYARI_ESIGI:
                olaylar.add(YORGUNLUK_PERCLOS)

        durum.esneme_sayisi = len(self._esneme_zamanlari)
        if durum.esneme_sayisi >= config.ESNEME_UYARI_SAYISI:
            olaylar.add(SIK_ESNEME)

        # --- Seviye belirleme ---
        if olaylar & ALARM_OLAYLARI:
            durum.seviye = "ALARM"
        elif olaylar & UYARI_OLAYLARI:
            durum.seviye = "UYARI"
        else:
            durum.seviye = "NORMAL"

        durum.aktif_olaylar = olaylar
        durum.yeni_olaylar.extend(sorted(olaylar - self._onceki_olaylar))
        self._onceki_olaylar = olaylar
        durum.kalibrasyon_ilerleme = 1.0
        return durum
