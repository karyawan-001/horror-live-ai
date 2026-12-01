"""Konfigurasi horror-live-ai.

Membaca file .env dengan parser manual (tanpa dependensi tambahan) dan
menyediakan nilai default yang aman. Semua rahasia (stream key, token,
API key) HANYA dibaca dari .env — tidak pernah ditulis di kode.
"""

import os

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))

# Nilai default tiap variabel. Kunci rahasia default-nya string kosong.
DEFAULTS = {
    # Platform aktif: tiktok | facebook | both
    "PLATFORM": "tiktok",
    # TikTok RTMP (disalin dari aplikasi/LIVE Center tiap sesi live)
    "TIKTOK_RTMP_URL": "",
    "TIKTOK_STREAM_KEY": "",
    # Facebook RTMP
    "FACEBOOK_RTMP_URL": "rtmps://live-api-s.facebook.com:443/rtmp/",
    "FACEBOOK_STREAM_KEY": "",
    "FACEBOOK_PAGE_ID": "",
    "FACEBOOK_PAGE_TOKEN": "",
    "FACEBOOK_API_VERSION": "v21.0",
    # Jadwal live (WIB), dipisah koma, format HH:MM
    "SCHEDULE_TIMES": "12:00,18:30,21:00,00:00",
    "LIVE_DURATION_MINUTES": "60",
    # TTS
    "TTS_VOICE": "id-ID-ArdiNeural",
    "TTS_RATE": "-5%",
    # Visual default (lihat video_renderer.VISUALS)
    "VISUAL": "rumah_kosong",
    # Batas balasan AI (anti spam)
    "REPLY_MAX_PER_10S": "1",
    "REPLY_MAX_SAME_USER": "3",
    "REPLY_COOLDOWN_S": "10",
    # Jalur file
    "DB_PATH": os.path.join(REPO_ROOT, "database", "horror_live.db"),
    "LOG_PATH": os.path.join(REPO_ROOT, "logs", "horror_live.log"),
    "FONT_PATH": "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
    # Dashboard
    "DASHBOARD_HOST": "0.0.0.0",
    "DASHBOARD_PORT": "8000",
    # Channel
    "CHANNEL_NAME": "The Night Shift Horror",
    "WATERMARK": "THE NIGHT SHIFT HORROR",
    # Opsional
    "GEMINI_API_KEY": "",
    "GEMINI_MODEL": "gemini-2.0-flash",
    # Pembaca komentar TikTok tidak resmi — NONAKTIF secara default.
    # Hanya aktif bila user sadar risikonya (lihat comment_reader.py).
    "TIKTOK_UNOFFICIAL_READER": "false",
    "TIKTOK_USERNAME": "",
}


def _parse_env_file(path):
    """Baca file .env sederhana: KEY=VALUE, abaikan komentar dan baris kosong."""
    hasil = {}
    if not os.path.isfile(path):
        return hasil
    with open(path, "r", encoding="utf-8") as f:
        for baris in f:
            baris = baris.strip()
            if not baris or baris.startswith("#") or "=" not in baris:
                continue
            kunci, nilai = baris.split("=", 1)
            kunci = kunci.strip()
            nilai = nilai.strip().strip('"').strip("'")
            if kunci:
                hasil[kunci] = nilai
    return hasil


def muat_config(env_path=None):
    """Gabungkan .env + environment OS + default. Environment OS menang
    atas .env, .env menang atas default."""
    if env_path is None:
        env_path = os.path.join(REPO_ROOT, ".env")
    dari_file = _parse_env_file(env_path)
    config = dict(DEFAULTS)
    config.update(dari_file)
    for kunci in list(config.keys()):
        if kunci in os.environ:
            config[kunci] = os.environ[kunci]
    return config


def _ke_int(config, kunci, default):
    try:
        return int(str(config.get(kunci, default)).strip())
    except (TypeError, ValueError):
        return default


def jadwal_list(config):
    """Ubah SCHEDULE_TIMES menjadi list string HH:MM yang valid."""
    mentah = str(config.get("SCHEDULE_TIMES", "")).split(",")
    hasil = []
    for item in mentah:
        item = item.strip()
        if len(item) == 5 and item[2] == ":":
            jam, menit = item.split(":")
            if jam.isdigit() and menit.isdigit() and 0 <= int(jam) < 24 and 0 <= int(menit) < 60:
                hasil.append(item)
    return hasil


def validasi_stream(config):
    """Periksa apakah stream key tersedia untuk platform yang dipilih.

    Mengembalikan list pesan error (kosong bila valid). Stream key TikTok
    dibuat PER SESI — jadi error ini normal sebelum user menyalin key baru.
    """
    error = []
    platform = str(config.get("PLATFORM", "tiktok")).lower()
    if platform in ("tiktok", "both"):
        if not config.get("TIKTOK_RTMP_URL"):
            error.append("TIKTOK_RTMP_URL kosong — salin Server URL dari aplikasi TikTok (LIVE > Cast to PC) atau LIVE Center.")
        if not config.get("TIKTOK_STREAM_KEY"):
            error.append("TIKTOK_STREAM_KEY kosong — salin Stream Key baru dari TikTok sebelum live (key dibuat per sesi).")
    if platform in ("facebook", "both"):
        if not config.get("FACEBOOK_STREAM_KEY"):
            error.append("FACEBOOK_STREAM_KEY kosong — ambil dari Facebook Live Producer (bisa persistent key) atau via Graph API.")
    return error


def ringkasan_aman(config):
    """Ringkasan config untuk log — nilai rahasia disamarkan."""
    rahasia = ("STREAM_KEY", "TOKEN", "API_KEY", "PASSWORD")
    ringkas = {}
    for kunci, nilai in sorted(config.items()):
        if any(kata in kunci for kata in rahasia):
            ringkas[kunci] = "****" if nilai else "(kosong)"
        else:
            ringkas[kunci] = nilai
    return ringkas
