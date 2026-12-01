# Horror Live AI — The Night Shift Horror

Sistem live streaming horor **faceless** (tanpa wajah) untuk TikTok dan Facebook,
dijalankan dari HP Android (Termux). AI membacakan cerita horor dengan suara
(text-to-speech), video latar horor dibuat otomatis dengan ffmpeg, dan komentar
penonton dijawab **lewat suara di dalam stream** — bukan lewat komentar tertulis.

> **Jujur dulu:** sistem ini TIDAK bisa membalas komentar TikTok secara tertulis
> (TikTok tidak menyediakan API resmi untuk itu), TIDAK bisa live saat HP mati,
> dan TIDAK menjamin penghasilan apa pun. Baca semua batasan di
> [LIMITATIONS.md](LIMITATIONS.md) sebelum memakai.

## Untuk siapa

- Kreator horor faceless yang mau live cerita horor rutin (mis. Rabu / Jumat / Minggu 19:30 WIB).
- Dijalankan dari satu HP Android dengan Termux — tanpa laptop, tanpa kamera, tanpa mikrofon.

## Arsitektur singkat

```
Cerita (.txt / folder stories/)
        │
        ▼
┌─────────────────┐
│  TTS (edge-tts) │  Suara neural Bahasa Indonesia
│  id-ID-ArdiNeural / id-ID-GadisNeural
│  Fallback: gTTS → espeak (offline)
└────────┬────────┘
         │ audio .mp3/.wav
         ▼
┌─────────────────┐
│  Render video   │  ffmpeg saja (tanpa OpenCV)
│  Gambar latar prosedural (PIL) + zoompan,
│  subtitle dibakar, vignette, noise/kabut,
│  overlay watermark "THE NIGHT SHIFT HORROR"
└────────┬────────┘
         │ video .mp4 (720x1280 vertikal)
         ▼
┌─────────────────┐
│  Streaming RTMP │  ffmpeg → Server URL + Stream Key
│  TikTok / Facebook (satu platform per sesi)
└─────────────────┘

Komentar penonton ──► MANUAL BRIDGE (default)
   Moderator mengetik/menempel komentar di dashboard
        │
        ▼
   AI menyusun jawaban ──► dibacakan lewat SUARA di stream
   (TikTokLive reader hanya opsional, nonaktif default,
    read-only, tidak resmi — lihat LIMITATIONS.md)
```

### Modul

| Modul | Fungsi |
|---|---|
| `main.py` | Titik masuk CLI (`--dashboard`, `--live`, `--render`, `--schedule`, `--check`) |
| `stories/` | Naskah cerita horor (.txt / .md) |
| `tts/` | Text-to-speech (edge-tts utama, gTTS, espeak) |
| `render/` | Render video dengan ffmpeg + gambar latar PIL |
| `streamer/` | Kirim video ke RTMP (TikTok / Facebook), auto-reconnect |
| `dashboard/` | Dashboard web lokal (http://localhost:8000) untuk kontrol live + manual bridge komentar |
| `assets/sounds/` | Backsound opsional (`backsound.mp3`) |
| `assets/fonts/` | Font subtitle (DejaVu) |

## Cara jalan cepat

```bash
# 1. Instal (sekali saja) — panduan lengkap: docs/INSTALL-TERMUX.md
pkg update && pkg upgrade
pkg install python ffmpeg git ttf-dejavu
pkg install python-pillow
git clone https://github.com/karyawan-001/horror-live-ai
cd horror-live-ai
pip install -r requirements.txt
cp .env.example .env
# ... isi .env dengan editor (nano .env)

# 2. Cek sistem
python main.py --check

# 3. Buka dashboard
python main.py --dashboard
# lalu buka http://localhost:8000 di browser HP
```

## Perintah main.py

| Perintah | Fungsi |
|---|---|
| `python main.py --dashboard` | Menjalankan dashboard web di http://localhost:8000 (kontrol live, tempel komentar, atur stream key) |
| `python main.py --live` | Memulai sesi live (render + streaming RTMP ke platform yang dikonfigurasi di `.env`) |
| `python main.py --render` | Render video dari satu cerita tanpa streaming (untuk uji coba / pratinjau) |
| `python main.py --schedule` | Menampilkan jadwal live yang dikonfigurasi (hari + jam) |
| `python main.py --check` | Memeriksa dependensi: python, ffmpeg, font, TTS, koneksi, dan isi `.env` |

Contoh:

```bash
# Render satu cerita saja (tanpa live)
python main.py --render --story stories/s1e1-ch1.txt

# Live dengan cerita tertentu
python main.py --live --story stories/s1e1-ch1.txt --platform tiktok

# Lihat jadwal
python main.py --schedule
```

## Konfigurasi

Semua pengaturan ada di file `.env` (disalin dari `.env.example`). Yang paling penting:

```bash
# TikTok — diisi ULANG tiap sesi live (key per sesi, bisa kedaluwarsa)
TIKTOK_RTMP_URL=rtmp://...            # salin persis dari aplikasi TikTok
TIKTOK_STREAM_KEY=...

# Facebook — persistent stream key dari Live Producer
FACEBOOK_RTMP_URL=rtmps://live-api-s.facebook.com:443/rtmp/
FACEBOOK_STREAM_KEY=...

# Suara & subtitle
TTS_VOICE=id-ID-ArdiNeural
FONT_PATH=/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf
```

Panduan per platform:

- TikTok: [docs/CONFIG-TIKTOK.md](docs/CONFIG-TIKTOK.md)
- Facebook: [docs/CONFIG-FACEBOOK.md](docs/CONFIG-FACEBOOK.md)
- Instalasi Termux: [docs/INSTALL-TERMUX.md](docs/INSTALL-TERMUX.md)
- Monetisasi: [docs/MONETISASI.md](docs/MONETISASI.md)
- Masalah umum: [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)

## Batasan — ringkasan

- **TikTok tidak punya API resmi** untuk membaca atau membalas komentar live.
  Komentar dijawab lewat suara oleh moderator (manual bridge). Pembaca
  TikTokLive (tidak resmi) hanya opsional dan nonaktif secara default.
- **Stream key TikTok dibuat per sesi** dan harus disalin ulang tiap live;
  tidak ada URL ingest publik yang tetap. Opsi stream key hanya muncul di
  sebagian akun yang sudah punya akses LIVE.
- **Facebook:** akun ≥ 60 hari, Page/profil ≥ 100 followers; live otomatis
  berakhir setelah 8 jam.
- **HP harus menyala** selama live. Android bisa mematikan proses latar;
  auto-reconnect hanya menangani putus jaringan, bukan HP mati.
- **Monetisasi tidak dijamin.** TikTok LIVE Gifts butuh 1.000 followers + 18+;
  1 Diamond ≈ $0,005; TikTok memotong ~50%.
- **TTS gratis** (edge-tts) memakai endpoint publik Microsoft yang tidak resmi
  dan bisa berubah sewaktu-waktu.

Selengkapnya: [LIMITATIONS.md](LIMITATIONS.md)

## Status

Repo GitHub: https://github.com/karyawan-001/horror-live-ai
