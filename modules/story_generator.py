"""Generator cerita horor.

Tiga sumber cerita, berurutan dari yang paling bisa diandalkan:
1. Bank cerita bawaan (stories/*.json) — selalu tersedia, tanpa internet.
2. Generator template prosedural — gabungkan setting + hantu + twist
   menjadi episode baru tanpa API apa pun.
3. Google Gemini API (opsional, free tier) — hanya bila GEMINI_API_KEY
   diisi di .env. Bila key kosong, modul memakai template dan mencatatnya.
"""

import json
import logging
import os
import random

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None

log = logging.getLogger("horror_live.story")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORIES_DIR = os.path.join(REPO_ROOT, "stories")

# Bahan generator template prosedural.
SETTING = [
    "kontrakan tua nomor 13 di ujung gang",
    "toko kelontong Sinar Mart yang buka 24 jam",
    "bus malam terakhir jurusan kota",
    "rumah tanpa penghuni di pinggir hutan",
    "kamar nomor 7 di losmen tua",
    "sumur tua di belakang rumah nenek",
    "makam tua di tengah kampung",
    "lorong rumah sakit yang sudah ditutup",
]
HANTU = [
    "perempuan bergaun merah yang bayangannya tidak mengikutinya",
    "anak kecil yang memegang boneka tanpa mata",
    "penjaga malam yang wajahnya selalu tertutup topi",
    "nenek yang menangis tapi air matanya berwarna hitam",
    "sopir bus yang tidak pernah sampai tujuan",
    "bayangan yang berdiri di ujung lorong dan tidak pernah bergerak",
]
TWIST = [
    "ternyata tokoh utama sudah meninggal sejak awal cerita",
    "ternyata hantu itu adalah keluarga tokoh utama sendiri",
    "ternyata semua kejadian direkam oleh kamera yang tidak ada pemiliknya",
    "ternyata nama tokoh utama sudah tertulis di batu nisan sejak lama",
    "ternyata suara yang memanggil itu berasal dari dalam diri tokoh utama",
    "ternyata rumah itu tidak pernah ada di peta mana pun",
]
PERTANYAAN_TEMPLATE = [
    "Menurut kalian, siapa yang mengetuk pintu itu?",
    "Kalau kalian jadi tokohnya, apa yang kalian lakukan?",
    "Tulis 'lanjut' kalau mau tahu kelanjutannya!",
]


def muat_bank_cerita():
    """Muat semua episode dari stories/*.json. Kembalikan list dict episode."""
    episode = []
    if not os.path.isdir(STORIES_DIR):
        log.warning("Folder stories tidak ditemukan: %s", STORIES_DIR)
        return episode
    for nama_file in sorted(os.listdir(STORIES_DIR)):
        if not nama_file.endswith(".json"):
            continue
        jalur = os.path.join(STORIES_DIR, nama_file)
        try:
            with open(jalur, "r", encoding="utf-8") as f:
                data = json.load(f)
            serial = "kontrakan" if "kontrakan" in nama_file else "night_shift"
            for ep in data:
                ep = dict(ep)
                ep["serial"] = serial
                episode.append(ep)
        except (OSError, ValueError) as e:
            log.error("Gagal memuat %s: %s", jalur, e)
    return episode


def cari_episode(episode_id):
    """Cari satu episode di bank cerita berdasarkan id. None bila tak ada."""
    for ep in muat_bank_cerita():
        if ep.get("id") == episode_id:
            return ep
    return None


def buat_episode_template(seed=None):
    """Buat episode baru dari template prosedural (tanpa API, tanpa internet).

    Narasi yang dihasilkan singkat (pembuka ~250 kata) dan dimaksudkan
    sebagai kerangka — narator TTS membacakannya, lalu penonton diajak
    memilih kelanjutan lewat komentar.
    """
    acak = random.Random(seed)
    setting = acak.choice(SETTING)
    hantu = acak.choice(HANTU)
    twist = acak.choice(TWIST)
    narasi = (
        "Malam itu, di %s, udara terasa lebih dingin dari biasanya. "
        "Lampu berkedip dua kali, lalu padam. Dari ujung ruangan terdengar "
        "langkah kaki yang berhenti tepat di belakang pintu. "
        "Sosok itu berdiri diam: %s. "
        "Tidak ada yang berani bersuara. Jam dinding berdetak makin lambat, "
        "seolah waktu sendiri takut bergerak. "
        "Lalu terdengar suara pelan, hampir seperti bisikan: "
        "'Jangan buka pintunya. Belum waktunya.' "
        "Dan saat itulah semua orang sadar — %s. "
        "Cerita malam ini belum selesai. Masih ada satu pintu lagi "
        "yang belum dibuka."
        % (setting, hantu, twist)
    )
    return {
        "id": "template_%s" % acak.randint(1000, 9999),
        "judul": "Misteri di %s" % setting.split(" di ")[-1].title(),
        "narasi": narasi,
        "cliffhanger": "Pintu itu berderit pelan... dan seseorang memanggil nama kalian.",
        "pertanyaan_interaktif": list(PERTANYAAN_TEMPLATE),
        "durasi_menit": 10,
        "serial": "template",
    }


def buat_cerita_gemini(config, tema="cerita horor Indonesia"):
    """Minta cerita baru ke Google Gemini (opsional).

    Mengembalikan dict episode, atau None bila API key kosong / requests
    tidak tersedia / API gagal. Kegagalan TIDAK menghentikan sistem —
    pemanggil harus jatuh kembali ke template.
    """
    api_key = str(config.get("GEMINI_API_KEY", "")).strip()
    if not api_key:
        log.info("GEMINI_API_KEY kosong — memakai generator template.")
        return None
    if requests is None:
        log.warning("Library requests tidak terpasang — tidak bisa memanggil Gemini.")
        return None
    model = str(config.get("GEMINI_MODEL", "gemini-2.0-flash"))
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
        % model
    )
    prompt = (
        "Tulis satu episode cerita horor singkat Bahasa Indonesia (500-700 kata) "
        "dengan tema: %s. Tokoh dan setting Indonesia. Akhiri dengan cliffhanger "
        "satu kalimat. Balas HANYA dalam format JSON: "
        '{"judul": "...", "narasi": "...", "cliffhanger": "..."}' % tema
    )
    try:
        resp = requests.post(
            url,
            params={"key": api_key},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=30,
        )
        resp.raise_for_status()
        teks = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        teks = teks.strip().strip("`")
        if teks.startswith("json"):
            teks = teks[4:].strip()
        data = json.loads(teks)
        return {
            "id": "gemini_%s" % abs(hash(data.get("judul", ""))) % 100000,
            "judul": data.get("judul", "Cerita Horor Baru"),
            "narasi": data.get("narasi", ""),
            "cliffhanger": data.get("cliffhanger", ""),
            "pertanyaan_interaktif": list(PERTANYAAN_TEMPLATE),
            "durasi_menit": 10,
            "serial": "gemini",
        }
    except Exception as e:  # noqa: BLE001 — API eksternal, semua error ditangani sama
        log.error("Gemini gagal: %s — memakai generator template.", e)
        return None
