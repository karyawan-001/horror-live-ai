"""Streaming live ke RTMP/RTMPS via ffmpeg.

- Cek koneksi internet sebelum start (TCP ke 8.8.8.8:53 atau host ingest).
- Start/stop/pause (pause = hentikan ffmpeg, simpan posisi kira-kira).
- Auto-reconnect maks 5x dengan backoff 10/20/40/60/120 detik.
- Stream key TIDAK PERNAH ditulis ke log (disamarkan ****).
"""

import logging
import socket
import subprocess
import threading
import time
from urllib.parse import urlparse

log = logging.getLogger("horror_live.stream")

BACKOFF = [10, 20, 40, 60, 120]
MAKS_RECONNECT = 5


def cek_internet(timeout=5):
    """Cek koneksi dengan TCP connect ke DNS Google. True bila tersambung."""
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=timeout).close()
        return True
    except OSError:
        return False


def samarkan_url(url):
    """Samarkan stream key di URL untuk keperluan log."""
    try:
        parsed = urlparse(url)
        potongan = parsed.path.rsplit("/", 1)
        if len(potongan) == 2 and potongan[1]:
            aman = parsed._replace(path=potongan[0] + "/****")
            return aman.geturl()
        return "%s://%s/****" % (parsed.scheme, parsed.netloc)
    except Exception:  # noqa: BLE001
        return "<url disamarkan>"


class LiveStreamer:
    """Mengelola satu proses ffmpeg yang mendorong video ke RTMP."""

    def __init__(self, config, on_gagal=None):
        self.config = config
        self.on_gagal = on_gagal  # callback(str pesan) bila live gagal total
        self.proses = None
        self.thread = None
        self.berjalan = False
        self.dijeda = False
        self.mulai_epoch = None
        self.posisi_detik = 0
        self.jumlah_reconnect = 0
        self._stop_event = threading.Event()

    def _perintah_ffmpeg(self, video_path, rtmp_lengkap):
        return [
            "ffmpeg", "-re",
            "-ss", str(int(self.posisi_detik)),
            "-i", video_path,
            "-c:v", "libx264", "-preset", "veryfast", "-b:v", "2500k",
            "-maxrate", "2500k", "-bufsize", "5000k", "-pix_fmt", "yuv420p",
            "-g", "50",
            "-c:a", "aac", "-b:a", "128k",
            "-f", "flv", rtmp_lengkap,
        ]

    def start(self, video_path, rtmp_url, stream_key):
        """Mulai streaming. Kembalikan True bila proses ffmpeg jalan."""
        if self.berjalan:
            log.warning("Live sudah berjalan — start diabaikan.")
            return False
        if not cek_internet():
            log.error("Tidak ada koneksi internet — live dibatalkan.")
            return False
        rtmp_lengkap = rtmp_url.rstrip("/") + "/" + stream_key
        log.info("Memulai live ke %s", samarkan_url(rtmp_lengkap))
        self._stop_event.clear()
        self.berjalan = True
        self.mulai_epoch = time.time()
        self.jumlah_reconnect = 0
        self.thread = threading.Thread(
            target=self._loop_stream,
            args=(video_path, rtmp_lengkap),
            daemon=True,
        )
        self.thread.start()
        return True

    def _loop_stream(self, video_path, rtmp_lengkap):
        """Loop utama: jalankan ffmpeg, reconnect bila mati mendadak."""
        while not self._stop_event.is_set():
            self.proses = subprocess.Popen(
                self._perintah_ffmpeg(video_path, rtmp_lengkap),
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                text=True,
            )
            _, stderr = self.proses.communicate()
            if self._stop_event.is_set():
                break
            kode = self.proses.returncode
            if kode == 0:
                log.info("ffmpeg selesai dengan normal (video habis).")
                break
            self.jumlah_reconnect += 1
            if self.jumlah_reconnect > MAKS_RECONNECT:
                pesan = ("Live gagal setelah %d kali reconnect. Periksa stream key "
                         "(key TikTok dibuat per sesi dan bisa kedaluwarsa) dan "
                         "koneksi internet." % MAKS_RECONNECT)
                log.error(pesan)
                if self.on_gagal:
                    self.on_gagal(pesan)
                break
            jeda = BACKOFF[min(self.jumlah_reconnect - 1, len(BACKOFF) - 1)]
            log.warning("ffmpeg mati (kode %s). Reconnect ke-%d dalam %d detik. %s",
                        kode, self.jumlah_reconnect, jeda,
                        (stderr or "")[-200:])
            if self.mulai_epoch:
                self.posisi_detik = time.time() - self.mulai_epoch
            self._stop_event.wait(jeda)
        self.berjalan = False
        self.proses = None

    def pause(self):
        """Jeda live: hentikan ffmpeg, simpan posisi. Lanjutkan via resume()."""
        if not self.berjalan or self.proses is None:
            return False
        self.dijeda = True
        if self.mulai_epoch:
            self.posisi_detik = time.time() - self.mulai_epoch
        self._stop_event.set()
        self.proses.terminate()
        try:
            self.proses.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proses.kill()
        self.berjalan = False
        log.info("Live dijeda pada posisi ~%d detik.", int(self.posisi_detik))
        return True

    def resume(self, video_path, rtmp_url, stream_key):
        """Lanjutkan live dari posisi jeda (stream key bisa sudah baru)."""
        if not self.dijeda:
            return False
        self.dijeda = False
        return self.start(video_path, rtmp_url, stream_key)

    def stop(self):
        """Hentikan live dengan bersih."""
        self._stop_event.set()
        if self.proses is not None:
            self.proses.terminate()
            try:
                self.proses.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proses.kill()
        self.berjalan = False
        self.dijeda = False
        log.info("Live dihentikan.")

    def masih_hidup(self):
        """True bila proses ffmpeg masih berjalan."""
        return self.berjalan and self.proses is not None and self.proses.poll() is None

    def durasi_berjalan(self):
        """Durasi live dalam detik (0 bila belum mulai)."""
        if not self.mulai_epoch:
            return 0
        return int(time.time() - self.mulai_epoch)
