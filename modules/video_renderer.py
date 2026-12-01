"""Renderer video live horor.

- Gambar latar dibuat prosedural dengan PIL (siluet gelap: rumah, hutan,
  lorong, kuburan, dsb.) — tanpa aset berhak cipta.
- Video dirakit HANYA dengan ffmpeg: zoompan pelan, noise (kabut),
  vignette, subtitle SRT yang dibakar, watermark teks, backsound loop.
- Dua preset: tiktok (720x1280 vertikal) dan facebook (1280x720 horizontal).
"""

import logging
import os
import random
import shutil
import subprocess

log = logging.getLogger("horror_live.video")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG_DIR = os.path.join(REPO_ROOT, "assets", "backgrounds")
SOUNDS_DIR = os.path.join(REPO_ROOT, "assets", "sounds")

VISUALS = (
    "rumah_kosong", "hutan_kabut", "lorong_rs", "bayangan",
    "boneka", "kuburan", "jalanan_hujan", "animasi_bergerak",
)

PRESET = {
    "tiktok": (720, 1280),
    "facebook": (1280, 720),
}


def _gradasi_gelap(gambar, lebar, tinggi):
    """Gradasi vertikal gelap: hitam di bawah, biru sangat gelap di atas."""
    from PIL import ImageDraw
    gambar_gambar = ImageDraw.Draw(gambar)
    for y in range(tinggi):
        t = y / max(1, tinggi - 1)
        r = int(8 + 10 * t)
        g = int(10 + 12 * t)
        b = int(18 + 22 * t)
        gambar_gambar.line([(0, y), (lebar, y)], fill=(r, g, b))
    return gambar


def _bulan(gambar, lebar, tinggi):
    """Bulan pucat dengan kabut tipis di sekitarnya."""
    from PIL import Image, ImageDraw, ImageFilter
    lapisan = Image.new("RGBA", (lebar, tinggi), (0, 0, 0, 0))
    d = ImageDraw.Draw(lapisan)
    cx, cy, r = int(lebar * 0.78), int(tinggi * 0.16), max(20, lebar // 14)
    d.ellipse([cx - r * 2, cy - r * 2, cx + r * 2, cy + r * 2], fill=(200, 200, 180, 40))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(220, 220, 200, 220))
    lapisan = lapisan.filter(ImageFilter.GaussianBlur(2))
    gambar.alpha_composite(lapisan)


def buat_background(visual, lebar=720, tinggi=1280, seed=13):
    """Buat gambar latar prosedural. Kembalikan jalur file PNG."""
    from PIL import Image, ImageDraw
    if visual not in VISUALS:
        log.warning("Visual '%s' tidak dikenal — memakai rumah_kosong.", visual)
        visual = "rumah_kosong"
    os.makedirs(BG_DIR, exist_ok=True)
    jalur = os.path.join(BG_DIR, "%s_%dx%d.png" % (visual, lebar, tinggi))
    if os.path.isfile(jalur):
        return jalur
    acak = random.Random(seed)
    gambar = Image.new("RGBA", (lebar, tinggi), (5, 6, 12, 255))
    gambar = _gradasi_gelap(gambar, lebar, tinggi)
    _bulan(gambar, lebar, tinggi)
    d = ImageDraw.Draw(gambar)
    hitam = (2, 2, 4, 255)
    tanah_y = int(tinggi * 0.82)

    if visual == "rumah_kosong":
        # Siluet rumah dengan atap segitiga + 2 jendela menyala redup.
        x0, x1 = int(lebar * 0.2), int(lebar * 0.8)
        d.polygon([(x0, tanah_y), (x0, int(tinggi * 0.55)),
                   (lebar // 2, int(tinggi * 0.42)),
                   (x1, int(tinggi * 0.55)), (x1, tanah_y)], fill=hitam)
        d.rectangle([int(lebar * 0.32), int(tinggi * 0.58),
                     int(lebar * 0.42), int(tinggi * 0.68)], fill=(90, 70, 20, 255))
        d.rectangle([int(lebar * 0.58), int(tinggi * 0.58),
                     int(lebar * 0.68), int(tinggi * 0.68)], fill=(20, 18, 8, 255))
    elif visual == "hutan_kabut":
        for _ in range(14):
            x = acak.randint(0, lebar)
            w = acak.randint(6, 18)
            d.polygon([(x, tanah_y), (x + w // 2, int(tinggi * 0.25)),
                       (x + w, tanah_y)], fill=hitam)
    elif visual == "lorong_rs":
        # Lorong: dinding menyempit ke titik hilang + pintu-pintu.
        cx = lebar // 2
        d.polygon([(0, 0), (cx - 60, int(tinggi * 0.45)), (cx - 60, tanah_y),
                   (0, tinggi)], fill=(10, 10, 16, 255))
        d.polygon([(lebar, 0), (cx + 60, int(tinggi * 0.45)), (cx + 60, tanah_y),
                   (lebar, tinggi)], fill=(10, 10, 16, 255))
        d.rectangle([cx - 60, int(tinggi * 0.45), cx + 60, tanah_y], fill=(30, 28, 26, 255))
    elif visual == "bayangan":
        # Siluet sosok tinggi di tengah kabut.
        cx = lebar // 2
        d.ellipse([cx - 26, int(tinggi * 0.42), cx + 26, int(tinggi * 0.50)], fill=hitam)
        d.polygon([(cx - 34, int(tinggi * 0.50)), (cx + 34, int(tinggi * 0.50)),
                   (cx + 44, tanah_y), (cx - 44, tanah_y)], fill=hitam)
    elif visual == "boneka":
        cx = lebar // 2
        d.ellipse([cx - 46, int(tinggi * 0.48), cx + 46, int(tinggi * 0.60)], fill=(16, 12, 10, 255))
        d.ellipse([cx - 14, int(tinggi * 0.52), cx - 4, int(tinggi * 0.55)], fill=(150, 30, 30, 255))
        d.ellipse([cx + 4, int(tinggi * 0.52), cx + 14, int(tinggi * 0.55)], fill=(150, 30, 30, 255))
    elif visual == "kuburan":
        for _ in range(9):
            x = acak.randint(0, lebar - 40)
            w = acak.randint(24, 44)
            h = acak.randint(50, 90)
            d.rounded_rectangle([x, tanah_y - h, x + w, tanah_y], radius=12, fill=hitam)
    elif visual == "jalanan_hujan":
        d.rectangle([0, tanah_y, lebar, tinggi], fill=(8, 9, 14, 255))
        for _ in range(60):
            x = acak.randint(0, lebar)
            y = acak.randint(0, tanah_y)
            d.line([(x, y), (x - 4, y + 14)], fill=(120, 130, 150, 120), width=1)
        d.ellipse([int(lebar * 0.42), int(tinggi * 0.70), int(lebar * 0.58),
                   int(tinggi * 0.76)], fill=(60, 60, 70, 160))
    else:  # animasi_bergerak — rumah + sosok, zoompan ffmpeg yang menggerakkan
        x0, x1 = int(lebar * 0.22), int(lebar * 0.78)
        d.polygon([(x0, tanah_y), (x0, int(tinggi * 0.55)),
                   (lebar // 2, int(tinggi * 0.42)),
                   (x1, int(tinggi * 0.55)), (x1, tanah_y)], fill=hitam)
        cx = int(lebar * 0.62)
        d.ellipse([cx - 18, int(tinggi * 0.60), cx + 18, int(tinggi * 0.66)], fill=hitam)
        d.polygon([(cx - 22, int(tinggi * 0.66)), (cx + 22, int(tinggi * 0.66)),
                   (cx + 28, tanah_y), (cx - 28, tanah_y)], fill=hitam)

    d.rectangle([0, tanah_y, lebar, tinggi], fill=(3, 3, 5, 255))
    gambar.convert("RGB").save(jalur, "PNG")
    return jalur


def buat_srt(narasi, durasi_detik, jalur_srt):
    """Bagi narasi menjadi potongan subtitle dan tulis file SRT.

    Tiap potongan tampil ~4 detik, maksimal 2 baris x 42 karakter.
    """
    kata = narasi.split()
    potongan, saat_ini = [], []
    for k in kata:
        saat_ini.append(k)
        teks = " ".join(saat_ini)
        if len(teks) >= 70:
            potongan.append(teks)
            saat_ini = []
    if saat_ini:
        potongan.append(" ".join(saat_ini))
    if not potongan:
        potongan = ["..."]
    durasi_tiap = max(2.0, durasi_detik / len(potongan))

    def cap(detik):
        jam = int(detik // 3600)
        menit = int((detik % 3600) // 60)
        dtk = int(detik % 60)
        ms = int((detik - int(detik)) * 1000)
        return "%02d:%02d:%02d,%03d" % (jam, menit, dtk, ms)

    def bungkus(teks):
        if len(teks) <= 42:
            return teks
        tengah = teks.rfind(" ", 0, 42)
        if tengah <= 0:
            tengah = 42
        return teks[:tengah] + "\n" + teks[tengah + 1:]

    with open(jalur_srt, "w", encoding="utf-8") as f:
        for i, teks in enumerate(potongan):
            mulai = i * durasi_tiap
            selesai = min(durasi_detik, (i + 1) * durasi_tiap)
            f.write("%d\n%s --> %s\n%s\n\n" % (i + 1, cap(mulai), cap(selesai), bungkus(teks)))
    return jalur_srt


def render_episode(episode, voice_file, visual, durasi_detik, preset, config,
                   backsound=None):
    """Render video episode lengkap. Kembalikan jalur file MP4.

    Raises:
        RuntimeError: bila ffmpeg tidak ditemukan atau render gagal.
    """
    if shutil.which("ffmpeg") is None:
        raise RuntimeError(
            "ffmpeg tidak ditemukan. Di Termux jalankan: pkg install ffmpeg"
        )
    lebar, tinggi = PRESET.get(preset, PRESET["tiktok"])
    bg = buat_background(visual, lebar, tinggi)
    tmp_dir = os.path.join(REPO_ROOT, "assets", "audio_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    dasar = episode.get("id", "episode")
    jalur_srt = os.path.join(tmp_dir, dasar + ".srt")
    buat_srt(episode.get("narasi", ""), durasi_detik, jalur_srt)
    jalur_keluar = os.path.join(tmp_dir, "%s_%s.mp4" % (dasar, preset))

    font = str(config.get("FONT_PATH", ""))
    font_opt = ":fontfile='%s'" % font if (font and os.path.isfile(font)) else ""
    watermark = str(config.get("WATERMARK", "THE NIGHT SHIFT HORROR")).replace("'", "")
    channel = str(config.get("CHANNEL_NAME", "")).replace("'", "")

    # Filter video: zoompan pelan + noise (kabut) + vignette + subtitle + watermark.
    vf = (
        "zoompan=z='min(zoom+0.0004,1.25)':d=250:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=%dx%d:fps=25,"
        "noise=alls=8:allf=t,"
        "vignette=PI/4,"
        "subtitles='%s'%s,"
        "drawtext=text='%s'%s:fontsize=20:fontcolor=white@0.55:x=(w-text_w)/2:y=28,"
        "drawtext=text='%s'%s:fontsize=16:fontcolor=white@0.45:x=(w-text_w)/2:y=h-40"
        % (lebar, tinggi, jalur_srt.replace("'", "\\'"), "",
           watermark, font_opt,
           channel, font_opt)
    )
    perintah = [
        "ffmpeg", "-y", "-loop", "1", "-i", bg,
        "-i", voice_file,
    ]
    if backsound and os.path.isfile(backsound):
        perintah += ["-stream_loop", "-1", "-i", backsound]
        filter_audio = (
            "[1:a]aformat=sample_fmts=fltp:channel_layouts=stereo,volume=1.0[a1];"
            "[2:a]aformat=sample_fmts=fltp:channel_layouts=stereo,volume=0.12[a2];"
            "[a1][a2]amix=inputs=2:duration=first:dropout_transition=0[aout]"
        )
    else:
        log.info("Backsound tidak ada — video dirender tanpa musik latar.")
        filter_audio = "[1:a]aformat=sample_fmts=fltp:channel_layouts=stereo[aout]"
    perintah += [
        "-filter_complex", "[0:v]%s[vout];%s" % (vf, filter_audio),
        "-map", "[vout]", "-map", "[aout]",
        "-t", str(int(durasi_detik)),
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        jalur_keluar,
    ]
    hasil = subprocess.run(perintah, capture_output=True, text=True, timeout=1800)
    if hasil.returncode != 0:
        raise RuntimeError("Render ffmpeg gagal: %s" % hasil.stderr[-500:])
    log.info("Video selesai: %s", jalur_keluar)
    return jalur_keluar
