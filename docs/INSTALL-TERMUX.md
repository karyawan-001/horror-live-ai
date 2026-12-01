# Instalasi di Termux (Android) — dari Nol

Panduan ini mengasumsikan HP Android dengan aplikasi **Termux** yang sudah
terpasang (dari F-Droid — versi Play Store sudah lama tidak diperbarui).
Semua perintah dijalankan di dalam Termux dan bisa di-copy-paste.

> Perkiraan waktu: 15–30 menit (tergantung kecepatan internet).
> Yang dibutuhkan: HP Android, koneksi internet, pengisi daya (disarankan).

## 1. Perbarui paket Termux

```bash
pkg update && pkg upgrade
```

Ketik `Y` lalu Enter setiap kali diminta konfirmasi.

## 2. Instal paket yang dibutuhkan

```bash
pkg install python ffmpeg git ttf-dejavu
```

Penjelasan tiap paket:

| Paket | Fungsi |
|---|---|
| `python` | Menjalankan `main.py` dan semua modul |
| `ffmpeg` | Render video + streaming RTMP (satu-satunya alat video yang dipakai) |
| `git` | Meng-clone repo |
| `ttf-dejavu` | Font DejaVu untuk subtitle yang dibakar ke video |

## 3. Instal Pillow (untuk gambar latar prosedural)

```bash
pkg install python-pillow
```

Kalau paket di atas tidak tersedia, pakai pip:

```bash
pip install pillow
```

## 4. Clone repo

Repo GitHub: https://github.com/karyawan-001/horror-live-ai

```bash
git clone https://github.com/karyawan-001/horror-live-ai
cd horror-live-ai
```

## 5. Instal dependensi Python

```bash
pip install -r requirements.txt
```

Isi `requirements.txt` (untuk referensi):

```
edge-tts
gtts
pillow
flask
requests
```

Kalau instalasi gagal karena keterbatasan memori, coba satu per satu:

```bash
pip install edge-tts
pip install gtts
pip install pillow
pip install flask requests
```

## 6. Salin dan isi file konfigurasi

```bash
cp .env.example .env
nano .env
```

Isi minimal yang harus diisi sebelum live pertama:

```bash
# Pilih platform sesi ini: tiktok atau facebook
PLATFORM=tiktok

# TikTok — diisi ULANG tiap sesi (lihat docs/CONFIG-TIKTOK.md)
TIKTOK_RTMP_URL=
TIKTOK_STREAM_KEY=

# Facebook — persistent stream key (lihat docs/CONFIG-FACEBOOK.md)
FACEBOOK_RTMP_URL=rtmps://live-api-s.facebook.com:443/rtmp/
FACEBOOK_STREAM_KEY=

# Suara & subtitle
TTS_VOICE=id-ID-ArdiNeural
FONT_PATH=/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf
```

Simpan di nano: `Ctrl+O`, Enter, lalu `Ctrl+X`.

> **Jangan pernah membagikan isi `.env`** — stream key itu seperti kata sandi
> live. Siapa pun yang memilikinya bisa streaming ke akunmu. File `.env`
> tidak boleh di-commit ke Git.

## 7. Periksa sistem

```bash
python main.py --check
```

Perintah ini memeriksa: Python, ffmpeg, font DejaVu, TTS, dan isi `.env`.
Perbaiki apa pun yang dilaporkan gagal sebelum lanjut — lihat
[docs/TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## 8. Jalankan dashboard

```bash
python main.py --dashboard
```

Lalu buka di browser HP (Chrome atau bawaan):

```
http://localhost:8000
```

Dari dashboard kamu bisa: memilih cerita, memasukkan Server URL + Stream Key,
memulai/menghentikan live, dan menempel komentar penonton (manual bridge).

Untuk berhenti: kembali ke Termux, tekan `Ctrl+C`.

## 9. Hubungkan platform

Sebelum live pertama, lakukan langkah per platform:

- **TikTok:** [docs/CONFIG-TIKTOK.md](CONFIG-TIKTOK.md) — ambil Server URL +
  Stream Key dari aplikasi, masukkan ke dashboard/`.env`.
- **Facebook:** [docs/CONFIG-FACEBOOK.md](CONFIG-FACEBOOK.md) — ambil
  persistent stream key dari Live Producer (atau via Graph API).

## 10. Jalankan streaming

Dari dashboard, tekan **Mulai Live**. Atau dari Termux:

```bash
python main.py --live --story stories/s1e1-ch1.txt --platform tiktok
```

Biarkan jendela Termux tetap terbuka selama live.

## 11. Jaga Termux tetap hidup selama live

### Wake lock (wajib)

Agar Android tidak menidurkan Termux saat layar mati:

```bash
termux-wake-lock
```

Untuk melepas setelah live selesai:

```bash
termux-wake-unlock
```

Atau dari menu: jalankan perintah `termux-wake-lock` sekali sebelum live.

### Termux:Boot (auto-start saat HP nyala)

Supaya Termux (dan live terjadwal) bisa jalan otomatis setelah HP di-restart:

1. Instal aplikasi **Termux:Boot** (dari F-Droid, sumber yang sama dengan Termux).
2. Buka Termux:Boot sekali agar izinnya aktif.
3. Buat file boot script:

```bash
mkdir -p ~/.termux/boot
nano ~/.termux/boot/start-horror-live.sh
```

Isi contoh (menyalakan wake lock + dashboard saat HP nyala):

```bash
#!/data/data/com.termux/files/usr/bin/bash
termux-wake-lock
cd ~/horror-live-ai
python main.py --dashboard
```

4. Jadikan executable:

```bash
chmod +x ~/.termux/boot/start-horror-live.sh
```

> **Catatan jujur:** Termux:Boot hanya menjalankan script saat HP selesai
> booting. Ini BUKAN jaminan live berjalan sendiri — Android tetap bisa
> mematikan proses latar, dan stream key TikTok harus dimasukkan ulang tiap
> sesi. Selalu periksa dashboard sebelum jam live.

## 12. Tips hemat baterai & RAM

- **Colok pengisi daya selama live.** Streaming + render video menguras
  baterai dengan cepat.
- **Tutup aplikasi lain** sebelum live — Termux butuh RAM untuk ffmpeg.
- **Turunkan kecerahan layar** atau matikan layar (wake lock tetap menjaga
  Termux berjalan).
- **Matikan sinkronisasi / unduhan latar** yang tidak perlu selama live.
- **Render video sebelum live** (`python main.py --render`) kalau HP terasa
  berat — render saat live menambah beban CPU.
- **Jangan live sambil HP panas.** Kalau HP terasa sangat panas, hentikan
  live, dinginkan dulu, baru lanjutkan.
- **Sediakan kuota/Wi-Fi stabil.** Stream putus-putus paling sering disebabkan
  jaringan, bukan aplikasinya. Sebisa mungkin pakai Wi-Fi.

## Perintah ringkas (cheat sheet)

```bash
pkg update && pkg upgrade
pkg install python ffmpeg git ttf-dejavu
pkg install python-pillow
git clone https://github.com/karyawan-001/horror-live-ai
cd horror-live-ai
pip install -r requirements.txt
cp .env.example .env
nano .env
python main.py --check
termux-wake-lock
python main.py --dashboard
```
