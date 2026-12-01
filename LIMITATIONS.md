# Batasan Sistem — Horror Live AI

Dokumen ini menulis **jujur** semua batasan sistem. Baca sebelum live pertama.
Tidak ada yang ditutup-tutupi di sini: kalau sesuatu tidak bisa dilakukan,
ditulis tidak bisa.

---

## 1. TikTok tidak punya API resmi untuk komentar live

**Fakta:** Dokumentasi publik TikTok for Developers tidak memuat endpoint
untuk membaca komentar live, membalas komentar, membaca gift, atau melihat
daftar penonton live.

**Akibatnya:**

- Sistem ini **TIDAK BISA** membaca komentar TikTok secara otomatis lewat jalur resmi.
- Sistem ini **TIDAK BISA** membalas komentar TikTok secara tertulis — sama sekali.
- Yang dipakai adalah **manual bridge** (default): moderator menonton live dari
  aplikasi TikTok, lalu mengetik atau menempel komentar penonton yang menarik
  ke dashboard. AI menyusun jawaban, dan jawaban itu **dibacakan lewat suara
  di dalam stream** — penonton mendengarnya, bukan membacanya sebagai balasan
  komentar.

## 2. Pembaca TikTokLive (tidak resmi) hanya opsional dan berisiko

Library komunitas "TikTokLive" (PyPI) bisa membaca komentar dan gift live,
tetapi:

- **Tidak resmi** — bukan dari TikTok, tidak didukung, dan bisa rusak
  sewaktu-waktu kalau TikTok mengubah sistemnya.
- **Read-only** — hanya membaca; tetap **tidak bisa membalas** komentar.
- **Berisiko terhadap akun** — memakai jalur tidak resmi bisa dianggap
  melanggar ketentuan TikTok.

Karena itu pembaca TikTokLive di sistem ini **NONAKTIF secara default** dan
hanya opsional. Mengaktifkannya adalah keputusan dan risiko pengguna sendiri.

## 3. Stream key TikTok dibuat per sesi dan tidak ada URL ingest tetap

**Fakta:**

- Stream key TikTok didapat dari aplikasi TikTok (tombol `+` → `LIVE` →
  "Cast to PC" / "Stream to PC"), atau dari LIVE Center
  (livecenter.tiktok.com), atau TikTok LIVE Studio.
- Key dibuat **per sesi**: harus disalin ulang setiap kali mau live, dan bisa
  **kedaluwarsa setelah tidak aktif**.
- **Tidak ada URL ingest publik yang tetap** — Server URL harus disalin persis
  seperti yang ditampilkan TikTok pada sesi itu. Jangan menebak atau memakai
  URL dari internet.
- Opsi stream key **hanya muncul di sebagian akun** yang sudah punya akses LIVE.

**Akun Nandita (per 2 Des 2026):** 59 followers, dan dia bilang sudah bisa LIVE
dari aplikasi. Namun opsi stream key **mungkin belum muncul** di akunnya.
Instruksi: cek sendiri di aplikasi (`+` → `LIVE` → cari "Cast to PC" /
"Stream to PC"). Kalau opsinya tidak ada, sistem ini belum bisa streaming
TikTok dari Termux — live harus dilakukan langsung dari aplikasi TikTok.

## 4. Facebook: syarat akun, batas 8 jam, App Review

**Fakta resmi Facebook:**

- Server RTMP: `rtmps://live-api-s.facebook.com:443/rtmp/`
- Stream key diambil dari Live Producer; tersedia opsi **persistent stream key**
  (kunci tetap yang bisa dipakai berulang).
- Syarat: akun **≥ 60 hari**, Page/profil **≥ 100 followers**.
- Live **otomatis berakhir setelah 8 jam**.
- Graph API `POST /{page-id}/live_videos` dengan Page access token
  (permissions `pages_manage_posts`, `pages_read_engagement`, `publish_video`)
  mengembalikan `stream_url` + `stream_key`.
- Komentar **bisa dibaca** (`GET /{live-video-id}/comments`) dan **dibalas**
  (`POST /{comment-id}/comments`) lewat Graph API resmi — ini kelebihan
  Facebook dibanding TikTok.
- Permission `publish_video` **kemungkinan butuh App Review Meta** untuk
  pemakaian produksi; mode development bisa dipakai untuk Page sendiri.

**Status Page Nandita (per 2 Des 2026):** Page "The Night Shift Horror" sedang
dibuat, tetapi pembuatan tertunda karena login Facebook yang tersimpan ditolak
— dia harus memasukkan login yang benar dulu sebelum Page bisa dibuat.

## 5. TTS gratis memakai endpoint publik yang tidak resmi

TTS utama adalah **edge-tts** (suara neural Microsoft Edge, suara Indonesia
`id-ID-ArdiNeural` dan `id-ID-GadisNeural`), gratis tanpa API key.

- edge-tts memakai **endpoint publik Microsoft yang tidak resmi** dan bisa
  berubah sewaktu-waktu tanpa pemberitahuan. Kalau suatu hari gagal, itu
  kemungkinan penyebabnya — lihat [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).
- Fallback: **gTTS** (butuh internet), lalu **espeak** (offline, suara robot).
- Tidak ada TTS berbayar yang dipakai sebagai default.

## 6. Video hanya ffmpeg — tanpa OpenCV

- Video dibuat **hanya dengan ffmpeg** (filter `zoompan`, `subtitles`,
  `overlay`, `drawtext`, `vignette`, `noise` untuk kabut).
- **OpenCV tidak dipakai** — terlalu berat di Termux.
- Gambar latar dibuat prosedural dengan **PIL** — tanpa aset berhak cipta.
  Artinya visual latar bersifat generatif/abstrak (gradasi gelap, siluet,
  kabut), bukan foto atau ilustrasi berlisensi.
- Subtitle dibakar dengan filter `subtitles`, font DejaVu
  (`pkg install ttf-dejavu`).

## 7. Android bisa mematikan proses latar — HP harus menyala

- Termux bisa berjalan dengan `termux-wake-lock` + Termux:Boot, tetapi
  **Android dapat mematikan proses latar** kapan saja (penghemat baterai,
  manajemen RAM, pembaruan sistem).
- **HP harus menyala** selama live. Colokkan pengisi daya selama live.
- **Auto-reconnect hanya menangani putus jaringan**, BUKAN HP mati.
  Kalau HP mati, kehabisan baterai, atau Termux dimatikan sistem — live
  berhenti dan harus dimulai ulang secara manual.

## 8. Monetisasi: syarat nyata, angka jujur, tanpa janji

- **TikTok LIVE Gifts** butuh **1.000 followers + usia 18+**.
  Akun Nandita saat ini 59 followers (2 Des 2026) — **belum memenuhi syarat**.
  Rencana yang realistis: live dulu untuk menumbuhkan followers sampai 1.000,
  baru gift terbuka.
- **1 Diamond ≈ $0,005.** TikTok memotong **~50%** (2 koin yang dibelanjakan
  penonton ≈ 1 Diamond untuk kreator).
- **Facebook Stars** butuh syarat Page (lihat [docs/MONETISASI.md](docs/MONETISASI.md)).
- **Penghasilan TIDAK dijamin dan TIDAK BOLEH dikarang.** Angka di dokumen
  monetisasi adalah contoh hitung, bukan prediksi pendapatan.

---

## Yang TIDAK bisa dilakukan sistem ini

| Tidak bisa | Alasannya |
|---|---|
| Membalas komentar TikTok secara tertulis | TikTok tidak menyediakan API resmi untuk itu |
| Membaca komentar TikTok otomatis (jalur resmi) | Tidak ada endpoint resmi LIVE chat di TikTok for Developers |
| Live saat HP mati / kehabisan baterai | Streaming berjalan di HP; HP mati = stream berhenti |
| Menjamin penghasilan / gift / Diamond | Tergantung penonton, syarat platform, dan kebijakan platform |
| Bypass keamanan atau ketentuan platform | Sistem ini tidak mencoba mengakali verifikasi, batasan akun, atau deteksi bot platform |
| Streaming TikTok kalau opsi stream key tidak muncul di akun | Opsi hanya tersedia di sebagian akun dengan akses LIVE |
| Live Facebook lebih dari 8 jam | Batas resmi Facebook |
| Menjamin edge-tts selalu berfungsi | Endpoint publik Microsoft yang tidak resmi, bisa berubah |
| Memakai musik/foto berhak cipta | Semua aset visual dibuat prosedural (PIL); backsound harus bebas lisensi (lihat `assets/sounds/README.md`) |
