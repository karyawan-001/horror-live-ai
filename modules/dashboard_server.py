"""Server dashboard HTTP — Python stdlib saja (tanpa Flask, ringan).

Endpoint JSON:
- GET  /api/status   -> status live, scheduler, config ringkas
- GET  /api/stats    -> statistik sesi (monetisasi)
- GET  /api/episodes -> daftar episode dari story bank
- GET  /api/logs     -> 50 baris log terakhir
- GET  /api/schedule -> jadwal saat ini
- POST /api/schedule -> simpan jadwal baru {"jadwal": [{"waktu": "HH:MM", ...}]}
- POST /api/start    -> {"platform": ..., "episode_id": ..., "visual": ...}
- POST /api/stop     -> hentikan live
- POST /api/pause    -> jeda live
- POST /api/comment  -> {"username": ..., "teks": ...} (manual bridge)
- GET  /             -> halaman dashboard (file statis)
"""

import json
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

log = logging.getLogger("horror_live.dashboard")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DASHBOARD_DIR = os.path.join(REPO_ROOT, "dashboard")


class LiveController:
    """Jembatan antara dashboard dan mesin live. Diisi oleh main.py."""

    def __init__(self, config, db_path):
        self.config = config
        self.db_path = db_path
        self.status_live = "idle"  # idle | live | paused | failed
        self.episode_aktif = None
        self.platform_aktif = None
        self.pesan_error = ""
        self.log_aktivitas = []  # list string, maks 200
        self.monetisasi = None  # objek Monetisasi (diisi main.py)
        self.antrean = None  # objek AntreanKomentar (diisi main.py)
        self.scheduler = None  # objek Scheduler (diisi main.py)
        self._kunci = threading.Lock()

    def catat(self, pesan):
        """Tambah baris ke log aktivitas AI (tampil di dashboard)."""
        with self._kunci:
            self.log_aktivitas.append(pesan)
            self.log_aktivitas = self.log_aktivitas[-200:]

    def status(self):
        """Status lengkap untuk /api/status."""
        return {
            "status_live": self.status_live,
            "episode_aktif": (self.episode_aktif or {}).get("judul"),
            "platform_aktif": self.platform_aktif,
            "pesan_error": self.pesan_error,
            "antrean_komentar": self.antrean.jumlah_antrean() if self.antrean else 0,
            "scheduler": self.scheduler.status() if self.scheduler else {},
        }


def _buat_handler(controller, aksi):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002 - redam log HTTP
            pass

        def _kirim_json(self, data, kode=200):
            isi = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(kode)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(isi)))
            self.end_headers()
            self.wfile.write(isi)

        def _baca_json(self):
            panjang = int(self.headers.get("Content-Length") or 0)
            if panjang <= 0:
                return {}
            try:
                return json.loads(self.rfile.read(panjang).decode("utf-8"))
            except ValueError:
                return {}

        def _sajikan_statis(self, jalur_rel):
            jalur = os.path.join(DASHBOARD_DIR, jalur_rel.lstrip("/"))
            if not os.path.isfile(jalur):
                self.send_response(404)
                self.end_headers()
                return
            tipe = "text/html; charset=utf-8"
            if jalur.endswith(".css"):
                tipe = "text/css; charset=utf-8"
            elif jalur.endswith(".js"):
                tipe = "text/javascript; charset=utf-8"
            with open(jalur, "rb") as f:
                isi = f.read()
            self.send_response(200)
            self.send_header("Content-Type", tipe)
            self.send_header("Content-Length", str(len(isi)))
            self.end_headers()
            self.wfile.write(isi)

        def do_GET(self):  # noqa: N802
            jalur = self.path.split("?")[0]
            if jalur in ("/", "/index.html"):
                self._sajikan_statis("index.html")
            elif jalur in ("/style.css", "/app.js"):
                self._sajikan_statis(jalur)
            elif jalur == "/api/status":
                self._kirim_json(controller.status())
            elif jalur == "/api/stats":
                stats = controller.monetisasi.laporan_sesi() if controller.monetisasi else {}
                self._kirim_json(stats)
            elif jalur == "/api/episodes":
                self._kirim_json(aksi("episodes"))
            elif jalur == "/api/logs":
                self._kirim_json({"logs": controller.log_aktivitas[-50:]})
            elif jalur == "/api/schedule":
                self._kirim_json(aksi("get_schedule"))
            else:
                self._kirim_json({"error": "endpoint tidak dikenal"}, 404)

        def do_POST(self):  # noqa: N802
            jalur = self.path.split("?")[0]
            data = self._baca_json()
            if jalur == "/api/start":
                self._kirim_json(aksi("start", data))
            elif jalur == "/api/stop":
                self._kirim_json(aksi("stop", data))
            elif jalur == "/api/pause":
                self._kirim_json(aksi("pause", data))
            elif jalur == "/api/comment":
                self._kirim_json(aksi("comment", data))
            elif jalur == "/api/schedule":
                self._kirim_json(aksi("set_schedule", data))
            else:
                self._kirim_json({"error": "endpoint tidak dikenal"}, 404)

    return Handler


def jalankan_dashboard(controller, aksi, host, port):
    """Jalankan server dashboard (blocking — panggil dari thread/utama)."""
    server = ThreadingHTTPServer((host, int(port)), _buat_handler(controller, aksi))
    log.info("Dashboard berjalan di http://%s:%s", host, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
