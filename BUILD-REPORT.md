# BUILD REPORT — horror-live-ai

Tanggal: 2 Desember 2026 (WIB)
Lokasi: `~/workspace/horror-live-ai/` (repo GitHub: https://github.com/karyawan-001/horror-live-ai — upload via web UI, 2 Des 2026)
Status: Tahap 2–9 selesai dibangun dan diuji di VM. Belum diuji di HP Android asli.

## 1. Daftar file (34 file)

```
horror-live-ai/
├── main.py                      # CLI + orkestrasi (--dashboard/--live/--render/--schedule/--check)
├── config.py                    # Parser .env manual + validasi stream key
├── requirements.txt             # requests, edge-tts, Pillow (minimal)
├── README.md                    # Gambaran proyek + cara jalan cepat
├── LIMITATIONS.md               # Batasan jujur (wajib dibaca)
├── BUILD-REPORT.md              # File ini
├── .env.example                 # Semua variabel, nilai contoh kosong
├── .gitignore                   # .env, *.db, logs, *.mp4, audio_tmp, __pycache__
├── modules/
│   ├── __init__.py
│   ├── db.py                    # SQLite stdlib (comments, live_sessions, stories_log, schedules)
│   ├── story_generator.py       # Bank cerita + template prosedural + Gemini opsional
│   ├── voice_generator.py       # edge-tts -> gTTS -> espeak (fallback berurutan)
│   ├── video_renderer.py        # Background PIL + ffmpeg (zoompan, noise, vignette, subtitle, watermark)
│   ├── live_stream.py           # RTMP via ffmpeg + auto-reconnect 5x + masking stream key
│   ├── comment_reader.py        # Manual bridge (default) + Facebook Graph API + TikTokLive opsional
│   ├── ai_reply.py              # Template pola + dedup + filter spam + rate limit (+ Gemini opsional)
│   ├── monetization.py          # Hanya data nyata; estimasi 1 Diamond ≈ $0,005
│   ├── scheduler.py             # Jadwal WIB + watchdog + logs/scheduler.log
│   └── dashboard_server.py      # HTTP stdlib (tanpa Flask) + endpoint /api/*
├── stories/
│   ├── kontrakan_no13_episodes.json  # 6 episode, narasi 594–729 kata/episode
│   ├── night_shift_episodes.json     # 6 chapter, narasi 616–789 kata/episode
│   └── story_bank.py                 # Loader bank cerita
├── dashboard/
│   ├── index.html               # START/STOP/PAUSE, pilih cerita/suara/visual, statistik, komentar manual
│   ├── style.css                # Tema gelap horor, ringan untuk HP
│   └── app.js                   # Fetch /api/*, polling status tiap 5 detik
├── assets/
│   ├── generate_backgrounds.py  # Hasilkan 16 background prosedural (8 visual x 2 preset)
│   ├── backgrounds/             # PNG hasil generate (gitignored, dibuat ulang per perangkat)
│   ├── sounds/README.md         # Sumber musik bebas lisensi; backsound.mp3 opsional
│   ├── fonts/README.md          # Font DejaVu via ttf-dejavu
│   └── audio_tmp/               # Audio + video hasil render (gitignored)
├── database/.gitkeep
├── docs/
│   ├── INSTALL-TERMUX.md        # Tutorial dari nol + Termux:Boot + wake-lock
│   ├── CONFIG-TIKTOK.md         # Ambil stream key per sesi + manual bridge
│   ├── CONFIG-FACEBOOK.md       # Live Producer / Graph API + syarat 60 hari & 100 followers
│   ├── MONETISASI.md            # Syarat gift/Stars + rumus jujur, tanpa janji penghasilan
│   └── TROUBLESHOOTING.md       # 9 masalah umum + solusi
├── logs/.gitkeep
└── tests/
    └── test_smoke.py            # 16 unit test (tanpa internet/API key)
```

Total: ±2.493 baris kode Python, ±1.440 baris dokumentasi.

## 2. Arsitektur (alur live)

```
Episode (stories/*.json / template / Gemini)
  -> TTS (edge-tts, fallback gTTS, lalu espeak) ......... voice_generator
  -> Render video (PIL background + ffmpeg) .............. video_renderer
  -> Dorong ke RTMP/RTMPS (ffmpeg -re, auto-reconnect) .. live_stream
  -> Komentar masuk (manual bridge / Facebook Graph API) . comment_reader
  -> AI jawab (pola + konteks episode) ................... ai_reply
  -> Jawaban dibacakan TTS ke dalam stream ............... voice_generator
  -> Statistik + CTA berkala ............................. monetization
  -> Jadwal otomatis + watchdog .......................... scheduler
  -> Kontrol lewat browser HP (http://localhost:8000) .... dashboard_server
```

## 3. Hasil pengujian di VM (2 Des 2026)

| # | Pengujian | Hasil | Bukti |
|---|---|---|---|
| 1 | `py_compile` semua file .py (config, main, 11 modul, story_bank, generate_backgrounds, test_smoke) | ✅ LOLOS | `PY_COMPILE ALL OK` |
| 2 | `python3 -m unittest tests.test_smoke` — 16 test (config, story bank, ai_reply, scheduler, SRT, pecah kalimat, DB) | ✅ LOLOS 16/16 | `Ran 16 tests ... OK` |
| 3 | `python3 main.py --check` | ⚠️ 8/10 | OK: Python 3.12.3, ffmpeg 8.1.2, Pillow 10.2.0, requests 2.31.0, edge-tts 7.4.2, internet, 12 episode, SQLite. GAGAL (sesuai harapan): stream key TikTok kosong — belum ada key asli |
| 4 | Dashboard: `python3 main.py --dashboard`, curl | ✅ LOLOS | `/api/status` → `{"status_live":"idle",...}`; `/api/stats` → penonton_maks `"tidak tersedia"`; `/api/episodes` → 12 episode; `POST /api/comment` → `{"ok":true}`; `GET /` → HTML dashboard |
| 5 | TTS 1 kalimat Indonesia via `sintesis()` | ✅ LOLOS via fallback | edge-tts GAGAL di VM (lihat bawah), gTTS BERHASIL: 51.840 byte, durasi 6,48 detik |
| 6 | Render video sampel TikTok 10 detik (night_shift_ch1, rumah_kosong) | ✅ LOLOS | `night_shift_ch1_tiktok.mp4`: 720x1280, h264+aac, 10,000 detik, 1.218.352 byte |
| 7 | Render video sampel Facebook 10 detik (kontrakan_s1_e1, kuburan) | ✅ LOLOS | `kontrakan_s1_e1_facebook.mp4`: 1280x720, h264+aac, 10,000 detik, 1.544.595 byte |
| 8 | `generate_backgrounds.py` (8 visual x 2 preset) | ✅ LOLOS | 16 file PNG terbuat |
| 9 | Validasi JSON cerita | ✅ LOLOS | Kedua file valid; narasi Kontrakan 594–729 kata, Night Shift 616–789 kata per episode |

### Bug yang ditemukan & diperbaiki saat pengujian
1. `video_renderer.py`: `NameError: font_bagian` — sisa referensi dari edit font handling. Diperbaiki (subtitles tanpa force_style, drawtext tanpa fontfile bila font tidak ada).
2. `voice_generator.py` CLI edge-tts: argumen `--file` tidak dikenal edge-tts 7.x (harus `--write-media`) dan `--rate -5%` ditolak argparse (harus `--rate=-5%`). Diperbaiki ke `--rate=<nilai>` + `--write-media`.

### Yang GAGAL di VM dan penyebabnya (bukan bug kode)
- **edge-tts (library & CLI)**: `SSL: WRONG_VERSION_NUMBER` saat konek ke `speech.platform.bing.com:443` — jaringan VM ini memblokir/proxy TLS ke endpoint Microsoft tersebut. Library terpasang (7.4.2) dan jalur kode benar; sintesis edge-tts HARUS diuji ulang di HP/network asli. Fallback gTTS terbukti jalan, jadi sistem tetap bisa bersuara tanpa edge-tts.
- **espeak**: tidak terpasang di VM (cadangan offline terakhir belum teruji di sini).
- **gTTS**: awalnya belum terpasang; dipasang saat pengujian (`pip install gtts`) dan BERHASIL. Catatan: gTTS tidak ada di `requirements.txt` utama (opsional) — bila Nandita mau memakainya sebagai fallback, tambahkan ke requirements atau install manual di Termux.

## 4. Yang HANYA bisa diuji di HP Android asli / akun Nandita

- Compile & jalan di ARM Termux (VM ini x86_64): `pip install` di Termux, `pkg install python ffmpeg git ttf-dejavu python-pillow`.
- Stream key TikTok asli (per sesi, dari aplikasi/LIVE Center) + dorong RTMP nyata ke TikTok (di VM hanya diuji render lokal, TIDAK ada streaming RTMP sungguhan).
- Komentar Facebook asli via Graph API (butuh Page + token + live_video_id aktif; App Review untuk produksi).
- Pembaca TikTokLive tidak resmi (butuh akun + library; berisiko — default NONAKTIF).
- edge-tts di network HP (di VM diblokir proxy).
- Termux:Boot auto-start, wake-lock, dan daya tahan HP selama live 60 menit (Android bisa mematikan proses latar).
- Tampilan dashboard di browser HP + performa RAM/baterai saat ffmpeg jalan.
- Token Facebook Page, GEMINI_API_KEY (opsional), dan file `backsound.mp3` bebas lisensi (belum ada — live jalan tanpa backsound bila file tidak ada).

## 5. Yang masih dibutuhkan dari Nandita (sebelum live pertama)

1. Repo GitHub dibuat 2 Des 2026: https://github.com/karyawan-001/horror-live-ai — file di-upload via GitHub web UI.
2. Isi `.env`: `TIKTOK_RTMP_URL` + `TIKTOK_STREAM_KEY` baru sebelum tiap live (dari aplikasi TikTok).
3. Untuk Facebook: selesaikan Page "The Night Shift Horror" (login Facebook yang benar masih tertunda sejak 2 Des 00:03 WIB) + ambil stream key/token Page.
4. (Opsional) `GEMINI_API_KEY` free tier bila mau cerita/jawaban variatif — tanpa ini sistem tetap jalan penuh dengan template.
5. (Opsional) File `assets/sounds/backsound.mp3` musik horor bebas lisensi (mis. dari Pixabay Music).
