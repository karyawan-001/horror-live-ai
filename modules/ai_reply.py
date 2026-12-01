"""Mesin penjawab komentar AI.

Bekerja PENUH tanpa API key: jawaban template cerdas berbasis pola +
konteks episode yang sedang berjalan. Bila GEMINI_API_KEY tersedia,
jawaban variatif boleh diminta ke Gemini — tapi kegagalan API selalu
jatuh kembali ke template.

Aturan yang ditegakkan:
- Dedup: komentar dengan hash yang sama tidak dijawab 2x.
- Filter spam: blokir URL/link dan kata kasar dasar.
- Rate limit: maks 1 balasan per 10 detik (global), maks 3 balasan
  beruntun ke user yang sama.
- Jawaban dikembalikan sebagai TEKS untuk dibacakan TTS ke dalam stream.
  (TikTok tidak punya API untuk memposting komentar live, jadi balasan
  diwujudkan sebagai SUARA, bukan komentar tertulis.)
"""

import hashlib
import logging
import re
import time

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None

from . import db as db_mod

log = logging.getLogger("horror_live.reply")

KATA_KASAR = ("anjing", "bangsat", "tolol", "goblok", "bego", "kampret",
              "jancuk", "asu")
POLA_URL = re.compile(r"https?://\S+|www\.\S+|\S+\.(com|id|net|org)\b", re.I)

# (pola regex, template jawaban). {nama} = username, {judul} = judul episode.
POLA_JAWABAN = [
    (r"\blanjut\b", "Baik, {nama}, kita lanjutkan. Tapi ingat — jangan pernah membuka pintu kalau ada yang memanggil namamu tengah malam."),
    (r"\bseram\b|\btakut\b|\bngeri\b", "Seram ya, {nama}? Tenang, ini baru awal dari '{judul}'. Yang paling seram masih di belakang."),
    (r"\bpart\s*2\b|\bepisode\s*berikutnya\b|\bkelanjutan\b", "Part 2 tayang di live berikutnya, {nama}. Follow dulu biar tidak ketinggalan!"),
    (r"\bhadir\b|\babsen\b", "Hadir dicatat, {nama}! Selamat datang di shift malam."),
    (r"\bmengetuk\b|\bsiapa.*pintu\b|\bpintu.*ketuk\b", "Katanya penghuni kamar nomor 13 sudah meninggal sepuluh tahun lalu. Lalu... siapa yang mengetuk pintu itu, {nama}?"),
    (r"\bhalo\b|\bhai\b|\bhi\b|\bhello\b", "Halo {nama}! Selamat datang di The Night Shift. Tulis kotamu di komentar ya."),
    (r"\bmawar\b|\bgift\b|\btopi\b|\bsinga\b", "Terima kasih gift-nya, {nama}! Kamu penyelamat shift malam ini."),
    (r"\bjam\s*03|0333\b", "Jam 03:33... jarumnya berhenti di sana. Dan pria berjas abu-abu itu selalu datang tepat saat itu."),
    (r"\bsari\b", "Sari... dia baru berumur sembilan belas tahun saat meninggal. Dan dia masih menunggu di kontrakan nomor 13."),
    (r"\brian\b", "Rian itu kasir shift malam di Sinar Mart. Dia pikir ini cuma toko biasa. Dia salah."),
    (r"\bmbah sarti\b", "Mbah Sarti menjaga kontrakan itu. Dia menangis bukan karena takut — tapi karena bersalah."),
    (r"\bcerita.*(bagus|keren|mantap)\b", "Makasih {nama}! Cerita '{judul}' ini memang dibuat khusus untuk live malam ini."),
]

PERTANYAAN_MISTERI = [
    "Menurut kalian, siapa yang mengetuk pintu kamar nomor 13 tadi?",
    "Kalau kalian jadi Rian, apakah kalian akan melayani pria berjas abu-abu itu?",
    "Ada yang pernah dengar suara langkah kaki di rumah kosong? Ceritakan!",
    "Jam dinding kalian pernah berhenti sendiri di angka yang sama? Angka berapa?",
    "Kalau struk belanja kalian bertanggal 1998, apa yang kalian lakukan?",
]


def bersihkan_teks(teks):
    """Normalisasi ringan untuk pencocokan pola."""
    return re.sub(r"\s+", " ", (teks or "").strip().lower())


def adalah_spam(teks):
    """True bila komentar mengandung link atau kata kasar dasar."""
    rendah = bersihkan_teks(teks)
    if POLA_URL.search(teks or ""):
        return True
    return any(kata in rendah for kata in KATA_KASAR)


class ReplyEngine:
    """Menjawab komentar dari antrean sesuai pola + konteks episode."""

    def __init__(self, config, db_path):
        self.config = config
        self.db_path = db_path
        self.episode = None  # dict episode yang sedang berjalan
        self._sudah_dijawab = set()  # hash komentar yang sudah dijawab
        self._terakhir_global = 0.0
        self._balasan_beruntun = {}  # username -> (jumlah, waktu_terakhir)
        self._indeks_misteri = 0

    def set_episode(self, episode):
        """Set konteks episode yang sedang berjalan."""
        self.episode = episode

    def _boleh_balas(self, username):
        """Cek rate limit global dan per-user."""
        sekarang = time.time()
        batas_global = float(self.config.get("REPLY_MAX_PER_10S", 1))
        cooldown = float(self.config.get("REPLY_COOLDOWN_S", 10))
        if sekarang - self._terakhir_global < cooldown and batas_global <= 1:
            return False
        maks_user = int(self.config.get("REPLY_MAX_SAME_USER", 3))
        jumlah, terakhir = self._balasan_beruntun.get(username, (0, 0))
        if jumlah >= maks_user and sekarang - terakhir < 120:
            return False
        return True

    def _catat_balas(self, username):
        sekarang = time.time()
        self._terakhir_global = sekarang
        jumlah, _ = self._balasan_beruntun.get(username, (0, 0))
        self._balasan_beruntun[username] = (jumlah + 1, sekarang)

    def jawab(self, komentar):
        """Hasilkan jawaban untuk satu komentar dict.

        Kembalikan string jawaban, atau None bila komentar dilewati
        (spam, duplikat, atau kena rate limit).
        """
        teks = komentar.get("teks", "")
        username = komentar.get("username", "penonton")
        hash_k = komentar.get("hash") or hashlib.sha256(
            ("%s|%s" % (username, teks)).encode("utf-8")).hexdigest()[:16]
        if hash_k in self._sudah_dijawab:
            return None
        if adalah_spam(teks):
            log.info("Komentar spam dilewati dari %s.", username)
            self._sudah_dijawab.add(hash_k)
            return None
        if not self._boleh_balas(username):
            return None
        rendah = bersihkan_teks(teks)
        judul = (self.episode or {}).get("judul", "cerita malam ini")
        jawaban = None
        for pola, template in POLA_JAWABAN:
            if re.search(pola, rendah):
                jawaban = template.format(nama=username, judul=judul)
                break
        if jawaban is None:
            jawaban = self._jawaban_gemini(teks, username, judul)
        if jawaban is None:
            jawaban = (
                "Makasih komentarnya, %s! Cerita '%s' masih berlanjut — "
                "tulis 'lanjut' kalau mau tahu kelanjutannya."
                % (username, judul)
            )
        self._sudah_dijawab.add(hash_k)
        self._catat_balas(username)
        db_mod.tandai_dijawab(self.db_path, hash_k, jawaban)
        return jawaban

    def _jawaban_gemini(self, teks, username, judul):
        """Jawaban variatif via Gemini bila key tersedia. None bila tidak."""
        api_key = str(self.config.get("GEMINI_API_KEY", "")).strip()
        if not api_key or requests is None:
            return None
        model = str(self.config.get("GEMINI_MODEL", "gemini-2.0-flash"))
        url = ("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
               % model)
        prompt = (
            "Kamu adalah narator horor live 'The Night Shift'. Penonton bernama %s "
            "berkomentar: '%s' saat cerita '%s' dibacakan. Jawab dengan 1-2 kalimat "
            "Bahasa Indonesia yang misterius, ramah, dan sesuai cerita. Jangan kasar."
            % (username, teks, judul)
        )
        try:
            resp = requests.post(url, params={"key": api_key},
                                 json={"contents": [{"parts": [{"text": prompt}]}]},
                                 timeout=15)
            resp.raise_for_status()
            hasil = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            return hasil if hasil else None
        except Exception as e:  # noqa: BLE001
            log.warning("Gemini gagal menjawab komentar: %s", e)
            return None

    def pertanyaan_misteri(self):
        """Pertanyaan misteri berikutnya (diputar bergiliran)."""
        soal = PERTANYAAN_MISTERI[self._indeks_misteri % len(PERTANYAAN_MISTERI)]
        self._indeks_misteri += 1
        return soal

    def sapa_penonton_baru(self, username):
        """Sapaan standar untuk penonton baru."""
        return ("Selamat datang, %s! Kamu baru saja masuk ke shift malam. "
                "Follow dulu, lalu tulis 'hadir' di komentar." % username)
