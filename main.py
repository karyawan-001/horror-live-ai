"""Titik masuk horror-live-ai: CLI + orkestrasi live streaming horor.

Perintah:
    python main.py --check
        Cek ffmpeg, Python, library, koneksi, dan config. Laporan OK/GAGAL.
    python main.py --dashboard
        Jalankan dashboard di 0.0.0.0:8000 (buka dari browser HP).
    python main.py --render --episode <id> [--visual ...] [--preset tiktok|facebook]
        Render video episode saja (tanpa live).
    python main.py --live --platform tiktok|facebook|both --episode <id>
        Render + streaming langsung ke RTMP.
    python main.py --schedule
        Mode daemon: jalankan scheduler otomatis + dashboard.
"""

import argparse
import logging
import os
import signal
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config as config_mod
from modules import db as db_mod
from modules.ai_reply import ReplyEngine
from modules.comment_reader import AntreanKomentar
from modules.dashboard_server import LiveController, jalankan_dashboard
from modules.live_stream import LiveStreamer, cek_internet, samarkan_url
from modules.monetization import Monetisasi
from modules.scheduler import Scheduler
from modules.story_generator import (buat_cerita_gemini,
                                     buat_episode_template, cari_episode,
                                     muat_bank_cerita)
from modules.video_renderer import VISUALS, render_episode
from modules.voice_generator import sintesis_episode

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
log = logging.getLogger("horror_live.main")

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))


class MesinLive:
    """Orkestrasi: episode -> TTS -> render -> stream -> komentar -> jawab."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.db_path = cfg.get("DB_PATH")
        db_mod.init_db(self.db_path)
        self.controller = LiveController(cfg, self.db_path)
        self.antrean = AntreanKomentar(self.db_path)
        self.controller.antrean = self.antrean
        self.monetisasi = Monetisasi()
        self.controller.monetisasi = self.monetisasi
        self.reply = ReplyEngine(cfg, self.db_path)
        self.streamer = LiveStreamer(cfg, on_gagal=self._saat_live_gagal)
        self.scheduler = None
        self._thread_jawab = None
        self._berhenti_jawab = threading.Event()
        self._sesi_id = None

    def _saat_live_gagal(self, pesan):
        self.controller.status_live = "failed"
        self.controller.pesan_error = pesan
        self.controller.catat("LIVE GAGAL: " + pesan)

    def siapkan_episode(self, episode_id):
        """Ambil episode dari bank, template, atau Gemini (berurutan)."""
        episode = cari_episode(episode_id) if episode_id else None
        if episode is None and episode_id:
            log.warning("Episode %s tidak ada di bank — mencoba Gemini/template.",
                        episode_id)
            episode = buat_cerita_gemini(self.cfg) or buat_episode_template()
        if episode is None:
            bank = muat_bank_cerita()
            episode = bank[0] if bank else buat_episode_template()
        return episode

    def render_dan_suara(self, episode, visual, preset):
        """Hasilkan audio TTS + video. Kembalikan jalur video."""
        log.info("Membuat suara untuk episode '%s'...", episode.get("judul"))
        audio = sintesis_episode(episode, self.cfg)
        durasi = int(episode.get("durasi_menit", 10)) * 60
        backsound = os.path.join(REPO_ROOT, "assets", "sounds", "backsound.mp3")
        log.info("Merender video (%s, %s, %d detik)...", preset, visual, durasi)
        return render_episode(episode, audio, visual, durasi, preset, self.cfg,
                              backsound=backsound if os.path.isfile(backsound) else None)

    def mulai_live(self, platform, episode_id, visual=None):
        """Mulai live di satu platform. Kembalikan True bila jalan."""
        visual = visual or self.cfg.get("VISUAL", "rumah_kosong")
        platform = (platform or "tiktok").lower()
        episode = self.siapkan_episode(episode_id)
        self.reply.set_episode(episode)
        self.controller.episode_aktif = episode
        self.controller.platform_aktif = platform
        preset = "facebook" if platform == "facebook" else "tiktok"
        try:
            video = self.render_dan_suara(episode, visual, preset)
        except Exception as e:  # noqa: BLE001
            self._saat_live_gagal("Gagal menyiapkan video: %s" % e)
            return False
        if platform == "facebook":
            rtmp_url = self.cfg.get("FACEBOOK_RTMP_URL", "")
            stream_key = self.cfg.get("FACEBOOK_STREAM_KEY", "")
        else:
            rtmp_url = self.cfg.get("TIKTOK_RTMP_URL", "")
            stream_key = self.cfg.get("TIKTOK_STREAM_KEY", "")
        if not rtmp_url or not stream_key:
            self._saat_live_gagal(
                "Stream key/URL %s kosong. Salin dari aplikasi/Live Producer "
                "sebelum live (key TikTok dibuat per sesi)." % platform)
            return False
        from datetime import datetime, timezone
        self._sesi_id = db_mod.mulai_sesi(
            self.db_path, platform, episode.get("id"),
            datetime.now(timezone.utc).isoformat())
        db_mod.catat_episode(self.db_path, episode.get("id"),
                             episode.get("judul"),
                             datetime.now(timezone.utc).isoformat())
        self.monetisasi.mulai_sesi()
        ok = self.streamer.start(video, rtmp_url, stream_key)
        if not ok:
            self._saat_live_gagal("ffmpeg tidak bisa memulai stream. Cek internet dan URL RTMP.")
            return False
        self.controller.status_live = "live"
        self.controller.catat("LIVE dimulai: %s (%s) -> %s"
                              % (episode.get("judul"), platform,
                                 samarkan_url(rtmp_url)))
        self._berhenti_jawab.clear()
        self._thread_jawab = threading.Thread(target=self._loop_jawab, daemon=True)
        self._thread_jawab.start()
        return True

    def _loop_jawab(self):
        """Loop: ambil komentar antrean -> jawab -> sintesis suara jawaban."""
        while not self._berhenti_jawab.is_set():
            komentar = self.antrean.ambil(timeout=2)
            if komentar is None:
                cta = self.monetisasi.cta_berkala()
                if cta:
                    self.controller.catat("CTA: " + cta)
                continue
            self.monetisasi.jumlah_komentar += 1
            jawaban = self.reply.jawab(komentar)
            if jawaban:
                self.controller.catat("@%s: %s" % (komentar["username"], komentar["teks"]))
                self.controller.catat("AI: " + jawaban)
                try:
                    jalur = sintesis_episode(
                        {"id": "balasan", "narasi": jawaban}, self.cfg)
                    self.controller.catat("Jawaban dibacakan (audio: %s)" % jalur)
                except Exception as e:  # noqa: BLE001
                    log.warning("Gagal membacakan jawaban: %s", e)

    def hentikan_live(self):
        """Hentikan live + tutup sesi di database."""
        self._berhenti_jawab.set()
        self.streamer.stop()
        self.antrean.berhenti()
        if self._sesi_id:
            from datetime import datetime, timezone
            laporan = self.monetisasi.laporan_sesi()
            db_mod.akhiri_sesi(
                self.db_path, self._sesi_id,
                datetime.now(timezone.utc).isoformat(),
                laporan["penonton_maks"] if isinstance(laporan["penonton_maks"], int) else None,
                laporan["jumlah_komentar"], laporan["diamond_tiktok"],
                status="selesai")
            self._sesi_id = None
        self.controller.status_live = "idle"
        self.controller.catat("Live dihentikan.")

    def jeda_live(self):
        """Jeda live (ffmpeg berhenti, posisi disimpan)."""
        if self.streamer.pause():
            self.controller.status_live = "paused"
            self.controller.catat("Live dijeda.")
            return True
        return False


def perintah_check(cfg):
    """Cek lingkungan dan config. Cetak laporan OK/GAGAL per item."""
    import shutil
    print("=== CEK SISTEM horror-live-ai ===")
    hasil = []

    def laporkan(nama, ok, detail=""):
        hasil.append(ok)
        print("[%s] %s %s" % ("OK" if ok else "GAGAL", nama, ("— " + detail) if detail else ""))

    laporkan("Python 3.8+", sys.version_info >= (3, 8), sys.version.split()[0])
    laporkan("ffmpeg", shutil.which("ffmpeg") is not None,
             "jalankan 'pkg install ffmpeg' bila gagal")
    try:
        import PIL  # noqa: F401
        laporkan("Pillow (gambar latar)", True, PIL.__version__)
    except ImportError:
        laporkan("Pillow (gambar latar)", False, "pip install pillow")
    try:
        import requests  # noqa: F401
        laporkan("requests (API)", True, requests.__version__)
    except ImportError:
        laporkan("requests (API)", False, "pip install requests")
    try:
        import edge_tts  # noqa: F401
        laporkan("edge-tts (suara AI)", True)
    except ImportError:
        laporkan("edge-tts (suara AI)", False, "pip install edge-tts (atau pakai gTTS/espeak)")
    laporkan("Koneksi internet", cek_internet(), "cek WiFi/data bila gagal")
    bank = muat_bank_cerita()
    laporkan("Bank cerita", len(bank) > 0, "%d episode dimuat" % len(bank))
    db_mod.init_db(cfg.get("DB_PATH"))
    laporkan("Database SQLite", os.path.isfile(cfg.get("DB_PATH")))
    error = config_mod.validasi_stream(cfg)
    if error:
        for e in error:
            laporkan("Stream key " + cfg.get("PLATFORM", ""), False, e)
    else:
        laporkan("Stream key " + cfg.get("PLATFORM", ""), True, "tersedia (disamarkan di log)")
    print("=== %d/%d cek lolos ===" % (sum(hasil), len(hasil)))
    return all(hasil)


def main():
    parser = argparse.ArgumentParser(description="Horror Live AI — live horor otomatis (Termux)")
    parser.add_argument("--check", action="store_true", help="Cek sistem dan config")
    parser.add_argument("--dashboard", action="store_true", help="Jalankan dashboard web")
    parser.add_argument("--render", action="store_true", help="Render video episode saja")
    parser.add_argument("--live", action="store_true", help="Mulai live streaming")
    parser.add_argument("--schedule", action="store_true", help="Mode daemon scheduler otomatis")
    parser.add_argument("--platform", default=None, help="tiktok | facebook | both")
    parser.add_argument("--episode", default=None, help="ID episode dari story bank")
    parser.add_argument("--visual", default=None, help="Pilihan visual: %s" % ", ".join(VISUALS))
    parser.add_argument("--preset", default="tiktok", help="tiktok (720x1280) | facebook (1280x720)")
    args = parser.parse_args()

    cfg = config_mod.muat_config()
    if args.platform:
        cfg["PLATFORM"] = args.platform

    if args.check:
        sys.exit(0 if perintah_check(cfg) else 1)

    mesin = MesinLive(cfg)

    def aksi(nama, data=None):
        data = data or {}
        if nama == "episodes":
            from modules.story_generator import muat_bank_cerita as _muat
            return [{"id": e.get("id"), "judul": e.get("judul"),
                     "serial": e.get("serial"), "durasi_menit": e.get("durasi_menit")}
                    for e in _muat()]
        if nama == "get_schedule":
            return {"jadwal": db_mod.ambil_jadwal(cfg.get("DB_PATH")) or
                    [{"waktu": w, "platform": cfg.get("PLATFORM"), "episode_id": None}
                     for w in str(cfg.get("SCHEDULE_TIMES", "")).split(",") if w.strip()]}
        if nama == "set_schedule":
            daftar = data.get("jadwal", [])
            db_mod.simpan_jadwal(cfg.get("DB_PATH"), daftar)
            return {"ok": True, "disimpan": len(daftar)}
        if nama == "start":
            ok = mesin.mulai_live(data.get("platform") or cfg.get("PLATFORM"),
                                  data.get("episode_id"), data.get("visual"))
            return {"ok": ok, "status": mesin.controller.status_live,
                    "error": mesin.controller.pesan_error}
        if nama == "stop":
            mesin.hentikan_live()
            return {"ok": True, "status": "idle"}
        if nama == "pause":
            return {"ok": mesin.jeda_live(), "status": mesin.controller.status_live}
        if nama == "comment":
            ok = mesin.antrean.tambah_manual(data.get("username", "penonton"),
                                             data.get("teks", ""))
            return {"ok": ok}
        return {"error": "aksi tidak dikenal"}

    if args.render:
        episode = mesin.siapkan_episode(args.episode)
        video = mesin.render_dan_suara(episode, args.visual or cfg.get("VISUAL"),
                                       args.preset)
        print("Video selesai: %s" % video)
        return

    if args.live:
        platform = args.platform or cfg.get("PLATFORM", "tiktok")
        if platform == "both":
            log.warning("Mode 'both' memakai dua proses terpisah — jalankan dua "
                        "terminal: --platform tiktok dan --platform facebook.")
            platform = "tiktok"
        if not mesin.mulai_live(platform, args.episode, args.visual):
            print("Live gagal dimulai: %s" % mesin.controller.pesan_error)
            sys.exit(1)
        print("Live berjalan. Tekan Ctrl+C untuk berhenti.")
        try:
            signal.pause()
        except KeyboardInterrupt:
            pass
        mesin.hentikan_live()
        return

    if args.schedule or args.dashboard:
        if args.schedule:
            def _saat_jadwal(item):
                mesin.mulai_live(item.get("platform") or cfg.get("PLATFORM"),
                                 item.get("episode_id"))
            mesin.scheduler = Scheduler(cfg, cfg.get("DB_PATH"), _saat_jadwal)
            mesin.controller.scheduler = mesin.scheduler
            mesin.scheduler.mulai()
            log.info("Mode scheduler aktif.")
        host = cfg.get("DASHBOARD_HOST", "0.0.0.0")
        port = int(cfg.get("DASHBOARD_PORT", 8000))
        print("Dashboard: http://%s:%s (buka dari browser HP)" % (host, port))
        try:
            jalankan_dashboard(mesin.controller, aksi, host, port)
        except KeyboardInterrupt:
            pass
        finally:
            mesin.hentikan_live()
        return

    parser.print_help()


if __name__ == "__main__":
    main()
