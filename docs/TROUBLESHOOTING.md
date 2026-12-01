# Troubleshooting — Masalah Umum & Solusi

Cari masalahmu di tabel, ikuti solusinya dari atas ke bawah. Kalau masalah
berlanjut setelah semua langkah dicoba, catat pesan error persisnya (salin
dari layar Termux) sebelum bertanya atau melapor.

## Tabel cepat

| # | Masalah | Penyebab paling mungkin | Solusi singkat |
|---|---|---|---|
| 1 | `ffmpeg: command not found` | ffmpeg belum terinstal | `pkg install ffmpeg` |
| 2 | TTS gagal (edge-tts) | Endpoint Microsoft berubah / tidak ada internet | Cek internet → coba gTTS → coba espeak |
| 3 | RTMP ditolak / `Connection refused` | Stream key kedaluwarsa atau Server URL salah | Ambil key baru, salin persis dari aplikasi |
| 4 | Komentar tidak masuk ke dashboard | Salah tempel / dashboard belum jalan | Pastikan dashboard jalan, tempel ulang |
| 5 | HP tidur / live berhenti sendiri | Wake lock mati / Android mematikan Termux | `termux-wake-lock`, colok charger |
| 6 | Dashboard tidak bisa dibuka | Dashboard belum dijalankan / port salah | Jalankan `python main.py --dashboard`, buka `http://localhost:8000` |
| 7 | Video render gagal (font tidak ada) | Font DejaVu belum terinstal / `FONT_PATH` salah | `pkg install ttf-dejavu`, cek `FONT_PATH` |
| 8 | Stream putus-putus / buffering | Jaringan tidak stabil | Pindah ke Wi-Fi stabil, turunkan bitrate |
| 9 | Error Python (ModuleNotFoundError, dsb.) | Dependensi belum terinstal / salah folder | `pip install -r requirements.txt`, cek posisi folder |

---

## 1. ffmpeg tidak ditemukan

**Gejala:**

```
bash: ffmpeg: command not found
```

atau dari `python main.py --check`: `ffmpeg: TIDAK DITEMUKAN`.

**Solusi:**

```bash
pkg update
pkg install ffmpeg
ffmpeg -version
```

Perintah terakhir harus menampilkan versi ffmpeg. Kalau sudah terinstal tapi
tetap tidak ditemukan, tutup Termux dan buka lagi, lalu coba
`ffmpeg -version` sekali lagi.

## 2. TTS gagal

### edge-tts gagal (TTS utama)

**Gejala:** error saat membuat suara, misalnya `Connection error`,
`404`, atau proses berhenti di tahap TTS.

**Solusi, urut:**

```bash
# a. Pastikan internet jalan
ping -c 3 8.8.8.8

# b. Coba edge-tts langsung
edge-tts --voice id-ID-ArdiNeural --text "Halo, ini tes suara." --write-media /tmp/tes.mp3
ls -lh /tmp/tes.mp3
```

- Kalau `/tmp/tes.mp3` terbentuk dan bisa diputar → edge-tts sehat,
  masalahnya mungkin di naskah (karakter aneh) atau di modul pemanggil.
- Kalau gagal → kemungkinan **endpoint publik Microsoft berubah**
  (edge-tts memakai endpoint tidak resmi — lihat LIMITATIONS.md).
  Lanjut ke fallback gTTS.

### gTTS gagal (fallback 1)

```bash
pip install --upgrade gtts
python -c "from gtts import gTTS; gTTS(text='Halo, ini tes.', lang='id').save('/tmp/tes-gtts.mp3')"
ls -lh /tmp/tes-gtts.mp3
```

gTTS butuh internet. Kalau tetap gagal, lanjut ke espeak.

### espeak gagal / suara robot (fallback 2, offline)

```bash
pkg install espeak
espeak -v id "Halo, ini tes suara." --stdout > /tmp/tes-espeak.wav
ls -lh /tmp/tes-espeak.wav
```

espeak bekerja offline, tapi suaranya robot dan kurang natural. Ini jalan
terakhir supaya live tetap bisa jalan tanpa internet TTS. Kalau espeak pun
tidak ada suara Indonesianya (`-v id` gagal), coba tanpa `-v id`:

```bash
espeak "Halo, ini tes suara." --stdout > /tmp/tes-espeak.wav
```

### Mengganti suara

Di `.env`:

```bash
# Pilihan suara Indonesia edge-tts:
TTS_VOICE=id-ID-ArdiNeural   # laki-laki
TTS_VOICE=id-ID-GadisNeural  # perempuan
```

## 3. RTMP ditolak (stream key / server salah)

**Gejala:** ffmpeg berhenti dengan pesan seperti `Connection refused`,
`RTMP_Connect failed`, `Authentication failed`, atau live tidak muncul di
TikTok/Facebook padahal ffmpeg jalan.

**Solusi, urut:**

1. **Ambil stream key BARU** dari aplikasi (TikTok) atau Live Producer
   (Facebook). Key lama bisa kedaluwarsa setelah tidak aktif.
2. **Salin Server URL persis** seperti yang ditampilkan — jangan mengetik
   manual, jangan memakai URL dari sesi sebelumnya (TikTok).
3. Periksa tidak ada **spasi di awal/akhir** saat menempel ke dashboard
   atau `.env`.
4. Periksa platform yang dipilih cocok dengan key yang dipakai
   (`PLATFORM=tiktok` dengan key TikTok, bukan key Facebook).
5. Coba lagi. Kalau masih ditolak di TikTok, periksa apakah opsi stream key
   masih muncul di akunmu — aksesnya bisa berubah.

Untuk TikTok, lihat [docs/CONFIG-TIKTOK.md](CONFIG-TIKTOK.md).
Untuk Facebook, lihat [docs/CONFIG-FACEBOOK.md](CONFIG-FACEBOOK.md).

## 4. Komentar tidak masuk

**Gejala:** komentar yang ditempel di dashboard tidak dibacakan / tidak
muncul di daftar.

**Solusi:**

1. Pastikan dashboard sedang berjalan (`python main.py --dashboard`) dan
   halaman `http://localhost:8000` sudah dimuat ulang.
2. Pastikan komentar ditempel di **kolom komentar dashboard**, lalu tekan
   tombol kirim — jangan hanya mengetik tanpa menekan kirim.
3. Periksa satu komentar dulu (bukan banyak sekaligus) untuk memastikan
   alurnya jalan.
4. Kalau memakai pembaca TikTokLive (opsional): ingat fitur itu nonaktif
   default dan tidak resmi — kalau rusak, kembali ke manual bridge.

## 5. HP tidur / live berhenti sendiri

**Gejala:** live berhenti di tengah jalan, Termux tertutup, atau HP panas
lalu stream mati.

**Solusi:**

```bash
# Nyalakan wake lock SEBELUM live
termux-wake-lock
```

- **Colok pengisi daya** selama live.
- **Tutup aplikasi lain** supaya Android tidak mematikan Termux karena RAM.
- Matikan **penghemat baterai** untuk Termux (Pengaturan → Aplikasi →
  Termux → Baterai → Tanpa batasan / Jangan optimalkan).
- Matikan layar boleh — wake lock menjaga Termux tetap berjalan.
- Kalau HP **mati total** (baterai habis), live berhenti dan **tidak bisa**
  dilanjutkan otomatis. Nyalakan HP, buka Termux, ambil stream key baru
  (TikTok), dan mulai live ulang.

> Auto-reconnect hanya menangani **putus jaringan**, bukan HP mati.
> Lihat LIMITATIONS.md bagian 7.

## 6. Dashboard tidak bisa dibuka

**Gejala:** browser menampilkan "Tidak dapat terhubung" saat membuka
`http://localhost:8000`.

**Solusi:**

```bash
# a. Pastikan dashboard sedang berjalan — jalankan di Termux:
python main.py --dashboard

# b. Pastikan alamatnya benar:
#    http://localhost:8000   (bukan https, bukan 127.0.0.1:5000)
```

- Jangan menutup jendela Termux tempat dashboard berjalan.
- Kalau port 8000 dipakai aplikasi lain, hentikan aplikasi itu atau ubah
  port di konfigurasi dashboard.
- Kalau membuka dari HP lain / laptop di jaringan yang sama, pakai alamat IP
  HP (mis. `http://192.168.1.5:8000`) — cari IP lewat `ifconfig` atau
  pengaturan Wi-Fi.

## 7. Video render gagal (font tidak ada)

**Gejala:** error dari ffmpeg seperti `Cannot find a valid font`,
`fontconfig`, atau subtitle tidak muncul di video.

**Solusi:**

```bash
# a. Instal font DejaVu
pkg install ttf-dejavu

# b. Periksa file font ada
ls /data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf

# c. Kalau path di atas tidak ada, cari fontnya
find /data/data/com.termux/files/usr/share/fonts -name "DejaVuSans.ttf"
```

Lalu sesuaikan `FONT_PATH` di `.env` dengan hasil `find` di atas:

```bash
nano .env
# FONT_PATH=<hasil find di atas>
```

Juga pastikan naskah cerita tidak mengandung karakter yang merusak file
subtitle (mis. tanda aneh hasil salin dari aplikasi lain).

## 8. Stream putus-putus / buffering

**Gejala:** penonton melihat video macet, atau ffmpeg menampilkan pesan
`bitrate too high`, `dropped frames`, reconnect berulang.

**Solusi:**

1. **Pindah ke Wi-Fi yang stabil** — data seluler yang naik-turun adalah
   penyebab paling umum.
2. Turunkan bitrate di konfigurasi (cari pengaturan bitrate video di `.env`
   atau dashboard; turunkan bertahap, mis. dari 2500k ke 1500k).
3. Tutup aplikasi lain yang memakai internet (unduhan, update otomatis).
4. Render video **sebelum** live (`python main.py --render`) supaya CPU
   tidak render dan streaming sekaligus.
5. Kalau putus berulang, hentikan live, tunggu jaringan stabil, lalu mulai
   ulang dengan stream key baru (TikTok).

## 9. Error umum Python

### ModuleNotFoundError: No module named '...'

```bash
# Pastikan berada di folder repo
cd ~/horror-live-ai

# Instal ulang dependensi
pip install -r requirements.txt
```

### Permission denied saat menjalankan script

```bash
chmod +x main.py
# atau jalankan lewat python:
python main.py --check
```

### File .env tidak ditemukan

```bash
cp .env.example .env
nano .env
```

### Error yang tidak ada di dokumen ini

1. Salin **pesan error lengkap** dari Termux (bukan ringkasannya).
2. Catat perintah yang dijalankan sebelum error muncul.
3. Jalankan `python main.py --check` dan catat hasilnya.
4. Cocokkan dengan [LIMITATIONS.md](../LIMITATIONS.md) — mungkin yang
   terjadi memang batasan yang sudah diketahui (mis. opsi stream key tidak
   muncul, endpoint TTS berubah).
