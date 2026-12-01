"""Penjadwal live otomatis + watchdog.

- Jadwal dari config (default 12:00, 18:30, 21:00, 00:00 WIB) atau tabel
  schedules di SQLite (diubah lewat dashboard).
- Thread scheduler memeriksa tiap 30 detik dan memicu callback start live.
- Watchdog: bila proses ffmpeg mati mendadak, reconnect ditangani oleh
  LiveStreamer; scheduler hanya mencatat event ke logs/scheduler.log.
- Notifikasi gagal = tulis ke log + status FAILED yang dibaca dashboard.
  TIDAK ada SMS/push tanpa layanan tambahan.
"""

import logging
import os
import threading
import time
from datetime import datetime, timedelta

from . import db as db_mod

log = logging.getLogger("horror_live.scheduler")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _setup_log_file():
    jalur = os.path.join(REPO_ROOT, "logs", "scheduler.log")
    os.makedirs(os.path.dirname(jalur), exist_ok=True)
    handler = logging.FileHandler(jalur, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger = logging.getLogger("horror_live.scheduler.file")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


log_file = _setup_log_file()


def parse_jadwal(daftar_waktu):
    """Ubah list string 'HH:MM' menjadi list (jam, menit) yang valid."""
    hasil = []
    for item in daftar_waktu:
        item = str(item).strip()
        try:
            jam, menit = item.split(":")
            jam, menit = int(jam), int(menit)
            if 0 <= jam < 24 and 0 <= menit < 60:
                hasil.append((jam, menit))
        except ValueError:
            log.warning("Format jadwal tidak valid, dilewati: %s", item)
    return sorted(set(hasil))


def hitung_jadwal_berikutnya(daftar_waktu, sekarang=None):
    """Hitung datetime jadwal berikutnya (hari ini atau besok).

    Kembalikan datetime atau None bila daftar kosong.
    """
    jadwal = parse_jadwal(daftar_waktu)
    if not jadwal:
        return None
    sekarang = sekarang or datetime.now()
    for jam, menit in jadwal:
        kandidat = sekarang.replace(hour=jam, minute=menit, second=0, microsecond=0)
        if kandidat > sekarang:
            return kandidat
    jam, menit = jadwal[0]
    besok = sekarang + timedelta(days=1)
    return besok.replace(hour=jam, minute=menit, second=0, microsecond=0)


class Scheduler:
    """Daemon penjadwal: memicu callback saat waktunya live."""

    def __init__(self, config, db_path, on_jadwal):
        self.config = config
        self.db_path = db_path
        self.on_jadwal = on_jadwal  # callback(dict jadwal) saat waktunya
        self._berhenti = threading.Event()
        self._thread = None
        self.status_terakhir = "idle"
        self.jadwal_berikutnya = None

    def _daftar_jadwal(self):
        """Jadwal dari DB (bila ada) atau dari config."""
        try:
            dari_db = [j for j in db_mod.ambil_jadwal(self.db_path) if j.get("aktif")]
            if dari_db:
                return dari_db
        except Exception as e:  # noqa: BLE001
            log.warning("Gagal baca jadwal DB, memakai config: %s", e)
        waktu = str(self.config.get("SCHEDULE_TIMES", "")).split(",")
        platform = str(self.config.get("PLATFORM", "tiktok"))
        return [{"waktu": w.strip(), "platform": platform, "episode_id": None}
                for w in waktu if w.strip()]

    def mulai(self):
        """Jalankan thread scheduler."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._berhenti.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        log_file.info("Scheduler dimulai.")
        log.info("Scheduler dimulai.")

    def berhenti(self):
        """Hentikan thread scheduler."""
        self._berhenti.set()
        log_file.info("Scheduler dihentikan.")

    def _loop(self):
        while not self._berhenti.is_set():
            try:
                daftar = self._daftar_jadwal()
                waktu_list = [j["waktu"] for j in daftar]
                self.jadwal_berikutnya = hitung_jadwal_berikutnya(waktu_list)
                sekarang = datetime.now()
                for item in daftar:
                    jam, menit = item["waktu"].split(":")
                    if sekarang.hour == int(jam) and sekarang.minute == int(menit):
                        # Cegah pemicu ganda dalam menit yang sama.
                        kunci = "%s-%s" % (item["waktu"], sekarang.strftime("%Y-%m-%d"))
                        if getattr(self, "_terakhir_picuan", None) == kunci:
                            continue
                        self._terakhir_picuan = kunci
                        self.status_terakhir = "memulai live terjadwal %s" % item["waktu"]
                        log_file.info("Jadwal tiba: %s platform=%s episode=%s",
                                      item["waktu"], item.get("platform"),
                                      item.get("episode_id"))
                        try:
                            self.on_jadwal(item)
                        except Exception as e:  # noqa: BLE001
                            self.status_terakhir = "FAILED: %s" % e
                            log_file.error("Live terjadwal gagal: %s", e)
                            log.error("Live terjadwal gagal: %s", e)
            except Exception as e:  # noqa: BLE001
                log.error("Error loop scheduler: %s", e)
            self._berhenti.wait(30)

    def status(self):
        """Status scheduler untuk dashboard."""
        return {
            "status": self.status_terakhir,
            "jadwal_berikutnya": (self.jadwal_berikutnya.strftime("%Y-%m-%d %H:%M")
                                  if self.jadwal_berikutnya else "tidak ada"),
            "berjalan": self._thread is not None and self._thread.is_alive(),
        }
