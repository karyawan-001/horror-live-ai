# Konfigurasi TikTok

Dokumen ini menjelaskan cara mengambil Server URL + Stream Key TikTok dan
cara memasukkannya ke sistem sebelum tiap sesi live.

> **Poin terpenting:** Stream key TikTok dibuat **per sesi** dan harus disalin
> ulang setiap kali mau live. Tidak ada URL ingest publik yang tetap — Server
> URL harus disalin persis seperti yang ditampilkan TikTok pada sesi itu.

## Syarat akun

- Akun bisa LIVE dari aplikasi TikTok. Nandita (59 followers, per 2 Des 2026)
  bilang sudah bisa LIVE dari aplikasi — itu kabar baik.
- Namun **opsi stream key hanya muncul di sebagian akun** yang sudah punya
  akses LIVE. Jadi: bisa LIVE dari aplikasi **belum tentu** berarti opsi
  "Cast to PC" / "Stream to PC" muncul.
- **Cek sendiri di aplikasi** (langkah di bawah). Kalau opsinya tidak ada,
  sistem ini belum bisa streaming TikTok dari Termux — live harus dilakukan
  langsung dari aplikasi TikTok, dan tidak ada jalan pintas lain yang aman.

## Cara 1 — Dari aplikasi TikTok (cara utama)

1. Buka aplikasi **TikTok** di HP.
2. Ketuk tombol **`+`** di bawah tengah.
3. Geser/pilih tab **`LIVE`**.
4. Cari tombol **"Cast to PC"** atau **"Stream to PC"**
   (letaknya bisa berbeda-beda di tiap versi aplikasi; kadang di bawah tombol
   "Go LIVE", kadang di menu `...` / pengaturan LIVE).
5. TikTok akan menampilkan dua hal:
   - **Server URL** — contoh bentuknya `rtmp://...` (alamatnya berbeda-beda
     tiap sesi; salin persis apa adanya).
   - **Stream Key** — deretan huruf/angka panjang.
6. **Salin keduanya** — ketuk tombol salin di samping masing-masing, atau
   salin manual dengan hati-hati, karakter per karakter.

> **Jangan menebak Server URL** dari internet atau dari sesi sebelumnya.
> TikTok bisa menampilkan alamat server yang berbeda tiap sesi. Kalau salah
> satu karakter saja berbeda, stream ditolak.

## Cara 2 — TikTok LIVE Studio (PC/laptop)

1. Unduh dan instal **TikTok LIVE Studio** dari situs resmi TikTok.
2. Login dengan akun TikTok yang sama.
3. Buka pengaturan stream — Server URL dan Stream Key ditampilkan di sana.
4. Salin keduanya untuk dipakai di Termux (cara ini berguna untuk memeriksa
   apakah akunmu memang punya akses stream key, sebelum mencoba dari HP).

## Cara 3 — LIVE Center

1. Buka **livecenter.tiktok.com** di browser dan login.
2. Cari menu streaming / stream key di dashboard LIVE Center.
3. Salin Server URL dan Stream Key yang ditampilkan.

> Kalau di ketiga cara di atas opsi stream key tidak muncul, artinya akunmu
> belum mendapat akses stream key dari TikTok. Tidak ada pengaturan di sistem
> ini yang bisa memunculkannya — akses itu ditentukan TikTok.

## Memasukkan Server URL + Stream Key ke sistem

Lakukan ini **sebelum tiap sesi live**, karena key dibuat per sesi dan bisa
kedaluwarsa setelah tidak aktif.

### Lewat dashboard (disarankan)

1. Jalankan dashboard:

```bash
python main.py --dashboard
```

2. Buka `http://localhost:8000` di browser HP.
3. Di bagian **TikTok**, tempel **Server URL** dan **Stream Key** yang baru
   saja disalin dari aplikasi.
4. Tekan **Simpan**, lalu **Mulai Live**.

### Lewat file .env

Buka `.env` dengan editor:

```bash
nano .env
```

Isi (tempel persis dari TikTok, tanpa spasi tambahan di awal/akhir):

```bash
PLATFORM=tiktok
TIKTOK_RTMP_URL=rtmp://...
TIKTOK_STREAM_KEY=...
```

Simpan (`Ctrl+O`, Enter, `Ctrl+X`), lalu jalankan:

```bash
python main.py --live --platform tiktok
```

### Catatan kedaluwarsa

- Key yang disalin pagi hari bisa **kedaluwarsa** kalau baru dipakai malam
  hari setelah lama tidak aktif.
- Aturan praktis: **salin key maksimal 10–15 menit sebelum live dimulai**,
  dan langsung mulai live setelah ditempel.
- Kalau stream ditolak dengan pesan key tidak valid, ambil key baru dari
  aplikasi dan ulangi — jangan mencoba key lama berulang kali.
  Lihat [docs/TROUBLESHOOTING.md](TROUBLESHOOTING.md) bagian "RTMP ditolak".

## Komentar penonton — manual bridge (default)

TikTok **tidak menyediakan API resmi** untuk membaca atau membalas komentar
live. Jadi alur komentar di sistem ini adalah manual:

1. **Moderator** (kamu atau temanmu) menonton live dari aplikasi TikTok di
   HP kedua — atau dari HP yang sama sambil membuka dashboard di browser.
2. Saat ada komentar penonton yang menarik (pertanyaan, tebakan, reaksi),
   moderator **mengetik atau menempel komentar itu ke kolom komentar di
   dashboard** (`http://localhost:8000`).
3. AI menyusun jawaban berdasarkan naskah cerita dan konteks live.
4. Jawaban **dibacakan lewat suara di dalam stream** — penonton mendengar
   jawaban itu sebagai narasi. Jawaban **tidak** muncul sebagai balasan
   komentar tertulis di TikTok, karena itu memang tidak dimungkinkan.
5. Untuk menjaga alur, pilih **1 komentar setiap 1–2 menit** — jangan semua
   komentar ditempel, nanti narasi jadi kacau.

### Pembaca TikTokLive (opsional, nonaktif default)

Library komunitas "TikTokLive" (PyPI) bisa **membaca** komentar dan gift —
tetapi tidak resmi, read-only (tidak bisa membalas), bisa rusak sewaktu-waktu,
dan berisiko terhadap akun. Karena itu:

- Fitur ini **NONAKTIF secara default**.
- Kalau kamu memutuskan mengaktifkannya, itu risiko kamu sendiri.
- Aktifkan hanya setelah membaca [LIMITATIONS.md](../LIMITATIONS.md)
  bagian 2, dan tetap siapkan manual bridge sebagai cadangan.

## Checklist sebelum live TikTok

- [ ] Opsi "Cast to PC" / "Stream to PC" muncul di aplikasi
- [ ] Server URL + Stream Key baru sudah disalin (≤ 15 menit sebelum live)
- [ ] Keduanya sudah ditempel ke dashboard / `.env` tanpa spasi tambahan
- [ ] `python main.py --check` tidak melaporkan error
- [ ] HP dicharge, `termux-wake-lock` aktif, aplikasi lain ditutup
- [ ] Moderator siap di dashboard untuk manual bridge komentar
- [ ] Cerita sudah dipilih di dashboard
