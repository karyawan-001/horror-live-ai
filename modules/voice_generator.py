"""Generator suara AI (Text-to-Speech) untuk narasi horor.

Urutan percobaan (yang pertama berhasil dipakai):
1. edge-tts — suara neural Microsoft Edge (id-ID-ArdiNeural /
   id-ID-GadisNeural). Gratis, tanpa API key. CATATAN JUJUR: ini memakai
   endpoint publik Microsoft yang tidak resmi dan bisa berubah sewaktu-waktu.
2. gTTS — Google Text-to-Speech gratis (butuh internet).
3. espeak — offline, suara robot, hanya sebagai cadangan terakhir.

Teks panjang dipecah per kalimat agar TTS stabil dan tidak gagal di tengah.
"""

import logging
import os
import re
import shutil
import subprocess

log = logging.getLogger("horror_live.voice")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_TMP = os.path.join(REPO_ROOT, "assets", "audio_tmp")

# Kalimat seram: tambahkan jeda dengan memberi jeda "..." di teks.
KATA_SERAM = ("hantu", "meninggal", "darah", "kubur", "menangis", "gelap",
              "pintu", "mengetuk", "bayangan", "jeritan")


def pecah_kalimat(teks, maks_karakter=800):
    """Pecah teks panjang menjadi chunk per kalimat (maks ~800 karakter).

    Tiap chunk dipotong di akhir kalimat agar intonasi TTS tetap wajar.
    """
    kalimat = re.split(r"(?<=[.!?…])\s+", teks.strip())
    chunk, hasil = "", []
    for kal in kalimat:
        kal = kal.strip()
        if not kal:
            continue
        if len(chunk) + len(kal) + 1 > maks_karakter and chunk:
            hasil.append(chunk.strip())
            chunk = kal
        else:
            chunk = (chunk + " " + kal).strip()
    if chunk:
        hasil.append(chunk.strip())
    return hasil


def beri_jeda_dramatis(teks):
    """Tambahkan jeda '...' setelah kalimat yang mengandung kata seram,
    agar narasi terdengar lebih misterius."""
    def ganti(m):
        kal = m.group(0)
        rendah = kal.lower()
        if any(kata in rendah for kata in KATA_SERAM):
            return kal + " ..."
        return kal
    return re.sub(r"[^.!?…]+[.!?…]", ganti, teks)


def _coba_edge_tts(teks, jalur_keluar, voice, rate):
    """Sintesis via library edge-tts (async). Kembalikan True bila berhasil."""
    try:
        import asyncio
        import edge_tts
    except ImportError:
        return False
    async def _jalan():
        komunikator = edge_tts.Communicate(teks, voice, rate=rate)
        await komunikator.save(jalur_keluar)
    try:
        asyncio.run(_jalan())
        return os.path.isfile(jalur_keluar) and os.path.getsize(jalur_keluar) > 0
    except Exception as e:  # noqa: BLE001
        log.warning("edge-tts (library) gagal: %s", e)
        return False


def _coba_edge_tts_cli(teks, jalur_keluar, voice, rate):
    """Sintesis via perintah edge-tts (CLI). Kembalikan True bila berhasil.

    Catatan: edge-tts 7.x memakai -t untuk teks dan --write-media untuk
    file keluar (bukan --file).
    """
    if shutil.which("edge-tts") is None:
        return False
    try:
        hasil = subprocess.run(
            ["edge-tts", "--voice", voice, "--rate=%s" % rate,
             "-t", teks, "--write-media", jalur_keluar],
            capture_output=True, text=True, timeout=120,
        )
        return (hasil.returncode == 0 and os.path.isfile(jalur_keluar)
                and os.path.getsize(jalur_keluar) > 0)
    except Exception as e:  # noqa: BLE001
        log.warning("edge-tts (CLI) gagal: %s", e)
        return False


def _coba_gtts(teks, jalur_keluar):
    """Sintesis via gTTS. Kembalikan True bila berhasil."""
    try:
        from gtts import gTTS
    except ImportError:
        return False
    try:
        gTTS(text=teks, lang="id").save(jalur_keluar)
        return os.path.isfile(jalur_keluar) and os.path.getsize(jalur_keluar) > 0
    except Exception as e:  # noqa: BLE001
        log.warning("gTTS gagal: %s", e)
        return False


def _coba_espeak(teks, jalur_keluar):
    """Sintesis via espeak (offline). Hasil WAV, bukan MP3."""
    if shutil.which("espeak") is None:
        return False
    jalur_wav = jalur_keluar.rsplit(".", 1)[0] + ".wav"
    try:
        hasil = subprocess.run(
            ["espeak", "-v", "id", "-s", "130", "-w", jalur_wav, teks],
            capture_output=True, text=True, timeout=120,
        )
        return hasil.returncode == 0 and os.path.isfile(jalur_wav)
    except Exception as e:  # noqa: BLE001
        log.warning("espeak gagal: %s", e)
        return False


def sintesis(teks, nama_file, config):
    """Ubah teks menjadi file audio. Kembalikan jalur file yang dihasilkan.

    Raises:
        RuntimeError: bila semua mesin TTS gagal — pesan menjelaskan
            cara memperbaiki (cek internet / install edge-tts).
    """
    os.makedirs(AUDIO_TMP, exist_ok=True)
    teks = beri_jeda_dramatis(teks)
    voice = str(config.get("TTS_VOICE", "id-ID-ArdiNeural"))
    rate = str(config.get("TTS_RATE", "-5%"))
    jalur_mp3 = os.path.join(AUDIO_TMP, nama_file)
    if not jalur_mp3.endswith(".mp3"):
        jalur_mp3 += ".mp3"

    for nama, fungsi in (
        ("edge-tts", lambda: _coba_edge_tts(teks, jalur_mp3, voice, rate)),
        ("edge-tts CLI", lambda: _coba_edge_tts_cli(teks, jalur_mp3, voice, rate)),
        ("gTTS", lambda: _coba_gtts(teks, jalur_mp3)),
        ("espeak", lambda: _coba_espeak(teks, jalur_mp3)),
    ):
        if fungsi():
            log.info("TTS berhasil dengan %s -> %s", nama, jalur_mp3)
            if nama == "espeak":
                return jalur_mp3.rsplit(".", 1)[0] + ".wav"
            return jalur_mp3
        log.info("TTS %s tidak tersedia/gagal, mencoba berikutnya.", nama)

    raise RuntimeError(
        "Semua mesin TTS gagal. Periksa koneksi internet, lalu jalankan "
        "'pip install edge-tts gtts'. Cadangan offline: 'pkg install espeak'."
    )


def sintesis_episode(episode, config):
    """Sintesis seluruh narasi episode (dipecah per chunk), lalu gabungkan
    jadi satu file audio dengan ffmpeg bila tersedia.

    Kembalikan jalur file audio akhir.
    """
    judul_bersih = re.sub(r"[^a-z0-9]+", "_", episode.get("id", "episode").lower())
    chunk = pecah_kalimat(episode.get("narasi", ""))
    if not chunk:
        raise RuntimeError("Narasi episode kosong — tidak ada yang bisa dibacakan.")
    daftar_file = []
    for i, bagian in enumerate(chunk):
        jalur = sintesis(bagian, "%s_bagian%02d.mp3" % (judul_bersih, i), config)
        daftar_file.append(jalur)
    if len(daftar_file) == 1:
        return daftar_file[0]
    # Gabung dengan ffmpeg concat (aman: semua file dari mesin yang sama).
    if shutil.which("ffmpeg") is None:
        log.warning("ffmpeg tidak ada — memakai bagian pertama saja.")
        return daftar_file[0]
    daftar_txt = os.path.join(AUDIO_TMP, judul_bersih + "_daftar.txt")
    with open(daftar_txt, "w", encoding="utf-8") as f:
        for jalur in daftar_file:
            f.write("file '%s'\n" % jalur)
    jalur_gabung = os.path.join(AUDIO_TMP, judul_bersih + "_full.mp3")
    hasil = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", daftar_txt,
         "-c", "copy", jalur_gabung],
        capture_output=True, text=True, timeout=120,
    )
    if hasil.returncode != 0:
        log.warning("Gabung audio gagal (%s) — memakai bagian pertama.", hasil.stderr[-200:])
        return daftar_file[0]
    return jalur_gabung
