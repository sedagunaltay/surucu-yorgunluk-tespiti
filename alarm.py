"""
Sesli / fiziksel uyarı.

- Bilgisayarda: Windows'ta winsound, macOS'ta sistem sesi, Linux'ta terminal zili.
- Raspberry Pi'de: config.BUZZER_GPIO_PIN ayarlanırsa GPIO'ya bağlı buzzer öter.

Ses ayrı bir thread'de çalar, böylece görüntü işleme döngüsü yavaşlamaz.
"""
import subprocess
import sys
import threading
import time


class Alarm:
    def __init__(self, gpio_pin=None, sessiz=False):
        self._seviye = None
        self._sessiz = sessiz
        self._dur = threading.Event()
        self._buzzer = None

        if gpio_pin is not None and not sessiz:
            try:
                from gpiozero import Buzzer
                self._buzzer = Buzzer(gpio_pin)
                print(f"Buzzer GPIO {gpio_pin} pinine bağlandı.")
            except Exception as hata:
                print(f"Buzzer kullanılamıyor ({hata}), bilgisayar sesi kullanılacak.")

        self._thread = threading.Thread(target=self._dongu, daemon=True)
        self._thread.start()

    def ayarla(self, seviye):
        """seviye: None, 'UYARI' veya 'ALARM'"""
        self._seviye = seviye

    def _dongu(self):
        while not self._dur.is_set():
            seviye = None if self._sessiz else self._seviye
            if seviye == "ALARM":
                self._bip(2500, 300)      # hızlı, tiz, sürekli
                time.sleep(0.1)
            elif seviye == "UYARI":
                self._bip(1000, 200)      # arada bir, daha yumuşak
                time.sleep(1.5)
            else:
                time.sleep(0.05)

    def _bip(self, frekans, sure_ms):
        try:
            if self._buzzer is not None:
                self._buzzer.on()
                time.sleep(sure_ms / 1000)
                self._buzzer.off()
            elif sys.platform.startswith("win"):
                import winsound
                winsound.Beep(frekans, sure_ms)
            elif sys.platform == "darwin":
                subprocess.Popen(["afplay", "/System/Library/Sounds/Ping.aiff"])
                time.sleep(sure_ms / 1000)
            else:
                sys.stdout.write("\a")
                sys.stdout.flush()
                time.sleep(sure_ms / 1000)
        except Exception:
            time.sleep(sure_ms / 1000)

    def kapat(self):
        self._dur.set()
        self._thread.join(timeout=1.0)
        if self._buzzer is not None:
            self._buzzer.off()
