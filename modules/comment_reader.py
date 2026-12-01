"""Pembaca komentar live dari tiga sumber — semuanya masuk satu antrean.

1. MANUAL BRIDGE (DEFAULT AKTIF): moderator/Nandita mengetik atau menempel
   komentar penonton lewat dashboard (POST /api/comment). Ini satu-satunya
   cara komentar TikTok yang dijamin bekerja, karena TikTok TIDAK PUNYA
   API resmi untuk membaca komentar live.
2. FACEBOOK (resmi): polling Graph API GET /{live-video-id}/comments
   tiap 10 detik. Butuh FACEBOOK_PAGE_TOKEN; bila token kosong, sumber
   ini nonaktif dengan pesan yang jelas.
3. TIKTOK (TIDAK RESMI, OPSIONAL, NONAKTIF DEFAULT): library TikTokLive
   membaca Webcast internal TikTok — READ-ONLY (tidak bisa membalas),
   bisa rusak sewaktu-waktu saat TikTok mengubah protokol, dan berisiko
   terhadap akun. Hanya aktif bila TIKTOK_UNOFFICIAL_READER=true di .env
   DAN library terpasang. Import dilakukan secara lazy di dalam fungsi.

Semua komentar disimpan ke SQLite (tabel comments) dengan hash dedup.
"""

import hashlib
import logging
import queue
import threading
import time
from datetime import datetime, timezone

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None

from . import db as db_mod

log = logging.getLogger("horror_live.comments")


def hash_komentar(platform, username, teks, waktu):
    """Hash unik untuk dedup komentar yang sama."""
    mentah = "%s|%s|%s|%s" % (platform, username, teks, waktu)
    return hashlib.sha256(mentah.encode("utf-8")).hexdigest()[:16]


class AntreanKomentar:
    """Antrean thread-safe untuk komentar dari semua sumber."""

    def __init__(self, db_path):
        self.db_path = db_path
        self.antrean = queue.Queue()
        self._berhenti = threading.Event()
        self._thread_fb = None
        self._thread_tt = None

    def tambah(self, platform, username, teks):
        """Masukkan komentar ke antrean + simpan ke SQLite.

        Kembalikan True bila komentar baru, False bila duplikat.
        """
        teks = (teks or "").strip()
        if not teks:
            return False
        waktu = datetime.now(timezone.utc).isoformat()
        hash_k = hash_komentar(platform, username, teks, waktu[:19])
        baru = db_mod.simpan_komentar(self.db_path, platform, username, teks,
                                      hash_k, waktu)
        if baru:
            self.antrean.put({
                "platform": platform, "username": username, "teks": teks,
                "waktu": waktu, "hash": hash_k,
            })
        return baru

    def tambah_manual(self, username, teks):
        """Komentar dari dashboard (manual bridge). Platform dicatat 'manual'."""
        return self.tambah("manual", username or "penonton", teks)

    def ambil(self, timeout=1):
        """Ambil satu komentar dari antrean, atau None bila kosong."""
        try:
            return self.antrean.get(timeout=timeout)
        except queue.Empty:
            return None

    def jumlah_antrean(self):
        """Jumlah komentar yang masih menunggu diproses."""
        return self.antrean.qsize()

    # ---------- Facebook (resmi) ----------

    def mulai_polling_facebook(self, config, live_video_id):
        """Mulai thread polling komentar Facebook tiap 10 detik."""
        token = str(config.get("FACEBOOK_PAGE_TOKEN", "")).strip()
        if not token:
            log.warning("FACEBOOK_PAGE_TOKEN kosong — polling komentar Facebook nonaktif.")
            return False
        if requests is None:
            log.warning("Library requests tidak terpasang — polling Facebook nonaktif.")
            return False
        if self._thread_fb is not None and self._thread_fb.is_alive():
            return True
        self._berhenti.clear()
        self._thread_fb = threading.Thread(
            target=self._loop_facebook,
            args=(config, live_video_id), daemon=True,
        )
        self._thread_fb.start()
        log.info("Polling komentar Facebook dimulai (live_video_id=%s).", live_video_id)
        return True

    def _loop_facebook(self, config, live_video_id):
        versi = str(config.get("FACEBOOK_API_VERSION", "v21.0"))
        token = str(config.get("FACEBOOK_PAGE_TOKEN", ""))
        url = "https://graph.facebook.com/%s/%s/comments" % (versi, live_video_id)
        terakhir = set()
        while not self._berhenti.is_set():
            try:
                resp = requests.get(url, params={
                    "access_token": token,
                    "fields": "from,message,created_time",
                    "order": "reverse_chronological", "limit": 25,
                }, timeout=15)
                resp.raise_for_status()
                for item in resp.json().get("data", []):
                    cid = item.get("id")
                    if cid in terakhir:
                        continue
                    terakhir.add(cid)
                    nama = (item.get("from") or {}).get("name", "penonton")
                    self.tambah("facebook", nama, item.get("message", ""))
            except Exception as e:  # noqa: BLE001
                log.warning("Polling komentar Facebook gagal: %s", e)
            self._berhenti.wait(10)

    # ---------- TikTok tidak resmi (opsional, berisiko) ----------

    def mulai_reader_tiktok(self, config):
        """Mulai pembaca TikTokLive — HANYA bila diaktifkan eksplisit.

        PERINGATAN: library ini tidak resmi, read-only, bisa rusak bila
        TikTok mengubah protokol, dan penggunaannya berisiko terhadap akun.
        """
        aktif = str(config.get("TIKTOK_UNOFFICIAL_READER", "false")).lower() == "true"
        if not aktif:
            log.info("Pembaca TikTok tidak resmi NONAKTIF (default). "
                     "Gunakan manual bridge di dashboard.")
            return False
        username = str(config.get("TIKTOK_USERNAME", "")).strip()
        if not username:
            log.warning("TIKTOK_USERNAME kosong — pembaca TikTok tidak bisa jalan.")
            return False
        try:
            from TikTokLive import TikTokLiveClient  # noqa: F401
        except ImportError:
            log.error("Library TikTokLive tidak terpasang. Install opsional: "
                      "pip install TikTokLive — baca dulu peringatan risiko di README.")
            return False
        if self._thread_tt is not None and self._thread_tt.is_alive():
            return True
        self._berhenti.clear()
        self._thread_tt = threading.Thread(
            target=self._loop_tiktok, args=(username,), daemon=True,
        )
        self._thread_tt.start()
        log.warning("Pembaca TikTok TIDAK RESMI aktif untuk @%s (read-only).", username)
        return True

    def _loop_tiktok(self, username):
        """Loop pembaca TikTokLive (import lazy, read-only)."""
        import asyncio
        from TikTokLive import TikTokLiveClient
        from TikTokLive.events import CommentEvent, GiftEvent

        antrean = self

        async def jalan():
            client = TikTokLiveClient(unique_id="@%s" % username.lstrip("@"))

            @client.on(CommentEvent)
            async def _on_komentar(event):
                try:
                    antrean.tambah("tiktok", event.user.nickname or "penonton",
                                   event.comment)
                except Exception as e:  # noqa: BLE001
                    log.warning("Gagal memproses komentar TikTok: %s", e)

            @client.on(GiftEvent)
            async def _on_gift(event):
                # Gift hanya dicatat sebagai komentar sistem untuk monetisasi.
                try:
                    antrean.tambah(
                        "tiktok",
                        event.user.nickname or "penonton",
                        "[GIFT] %s x%d" % (event.gift.name, event.repeat_count),
                    )
                except Exception as e:  # noqa: BLE001
                    log.warning("Gagal memproses gift TikTok: %s", e)

            await client.start()

        try:
            asyncio.run(jalan())
        except Exception as e:  # noqa: BLE001
            log.error("Pembaca TikTok berhenti: %s", e)

    def berhenti(self):
        """Hentikan semua thread polling."""
        self._berhenti.set()
