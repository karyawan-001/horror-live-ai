# Konfigurasi Facebook

Dokumen ini menjelaskan dua cara streaming ke Facebook: (A) stream key tetap
dari Live Producer — cara paling mudah, dan (B) Graph API resmi — cara
otomatis yang juga memungkinkan membaca dan membalas komentar.

> **Status Page Nandita (per 2 Des 2026):** Page "The Night Shift Horror"
> sedang dibuat, tetapi pembuatan tertunda karena login Facebook yang
> tersimpan ditolak — dia harus memasukkan login yang benar dulu sebelum
> Page bisa dibuat. Langkah-langkah di bawah baru bisa dilakukan setelah
> Page berhasil dibuat.

## Syarat resmi Facebook

| Syarat | Keterangan |
|---|---|
| Umur akun | Akun Facebook **≥ 60 hari** |
| Followers | Page/profil **≥ 100 followers** |
| Durasi live | Live **otomatis berakhir setelah 8 jam** |
| Server RTMP | `rtmps://live-api-s.facebook.com:443/rtmp/` |

Kalau akun atau Page belum memenuhi syarat di atas, tombol Live mungkin tidak
muncul atau stream ditolak. Tidak ada pengaturan di sistem ini yang bisa
mengakali syarat tersebut.

## Cara A — Persistent stream key dari Live Producer (disarankan)

Cara ini paling sederhana: satu kunci tetap yang bisa dipakai berulang kali,
tanpa perlu membuat aplikasi Meta.

### 1. Buat Page (kalau belum ada)

1. Buka Facebook, buat Page **"The Night Shift Horror"**.
2. Lengkapi foto profil, deskripsi, dan kategori Page.
3. Undang teman/follower sampai Page mencapai **≥ 100 followers**.

### 2. Ambil stream key dari Live Producer

1. Buka **Live Producer**: dari Page, klik **Buat Postingan → Video Live**,
   atau buka langsung `facebook.com/live/producer`.
2. Pilih sumber **"Streaming software"** (perangkat lunak streaming).
3. Facebook menampilkan:
   - **Server URL:** `rtmps://live-api-s.facebook.com:443/rtmp/`
   - **Stream Key:** deretan karakter panjang.
4. Centang / pilih opsi **"Use a persistent stream key"**
   (gunakan stream key tetap) kalau tersedia — kunci ini bisa dipakai
   berulang untuk live berikutnya tanpa disalin ulang tiap sesi.
5. Salin Server URL dan Stream Key.

### 3. Masukkan ke sistem

Lewat dashboard (`python main.py --dashboard` → bagian **Facebook**), atau
lewat `.env`:

```bash
nano .env
```

```bash
PLATFORM=facebook
FACEBOOK_RTMP_URL=rtmps://live-api-s.facebook.com:443/rtmp/
FACEBOOK_STREAM_KEY=...
```

Simpan, lalu jalankan:

```bash
python main.py --live --platform facebook
```

> Berbeda dengan TikTok, persistent stream key Facebook **tidak perlu**
> disalin ulang tiap sesi. Tapi tetap jaga kerahasiaannya — siapa pun yang
> memiliki key ini bisa streaming ke Page-mu. Kalau key bocor, reset dari
> Live Producer dan ganti di `.env`.

## Cara B — Graph API resmi (otomatis + bisa balas komentar)

Cara ini untuk pengguna yang nyaman membuat aplikasi Meta. Kelebihannya:
sistem bisa membuat live video otomatis dan — yang paling penting —
**membaca dan membalas komentar live lewat API resmi**, sesuatu yang tidak
bisa dilakukan di TikTok.

### 1. Buat aplikasi Meta

1. Buka [developers.facebook.com](https://developers.facebook.com) dan login.
2. **Buat Aplikasi** → pilih tipe **Lainnya / Business** (sesuai pilihan yang
   tersedia).
3. Tambahkan produk **Facebook Login** dan **Graph API** bila diminta.

### 2. Dapatkan Page access token

1. Di Graph API Explorer (atau lewat kode), minta token dengan permissions:
   - `pages_manage_posts`
   - `pages_read_engagement`
   - `publish_video`
2. Tukar token pengguna menjadi **Page access token** untuk Page
   "The Night Shift Horror":

```bash
curl "https://graph.facebook.com/v19.0/me/accounts?access_token=<USER_ACCESS_TOKEN>"
```

3. Salin `access_token` milik Page tersebut. Simpan di `.env`:

```bash
FACEBOOK_PAGE_ID=<ID_PAGE>
FACEBOOK_PAGE_ACCESS_TOKEN=<PAGE_ACCESS_TOKEN>
```

### 3. Buat live video dan ambil stream URL + key

```bash
curl -X POST "https://graph.facebook.com/v19.0/<PAGE_ID>/live_videos" \
  -d "access_token=<PAGE_ACCESS_TOKEN>" \
  -d "title=The Night Shift Horror - Live Cerita Horor" \
  -d "description=Live cerita horor faceless. Tulis pertanyaanmu di komentar!"
```

Respons yang berhasil mengembalikan antara lain:

```json
{
  "id": "<LIVE_VIDEO_ID>",
  "stream_url": "rtmps://live-api-s.facebook.com:443/rtmp/",
  "stream_key": "..."
}
```

Masukkan `stream_url` dan `stream_key` itu ke dashboard / `.env`, lalu mulai
streaming seperti Cara A.

### 4. Membaca komentar live

```bash
curl "https://graph.facebook.com/v19.0/<LIVE_VIDEO_ID>/comments?access_token=<PAGE_ACCESS_TOKEN>"
```

Komentar yang masuk bisa diteruskan ke dashboard (manual bridge) atau dibaca
oleh modul pembaca komentar sistem.

### 5. Membalas komentar live

```bash
curl -X POST "https://graph.facebook.com/v19.0/<COMMENT_ID>/comments" \
  -d "access_token=<PAGE_ACCESS_TOKEN>" \
  -d "message=Halo! Terima kasih sudah menonton, jawabannya..."
```

Balasan ini **muncul sebagai komentar tertulis** di bawah komentar penonton —
resmi dan didukung Facebook.

### Catatan App Review

- Permission `publish_video` **kemungkinan butuh App Review Meta** untuk
  pemakaian produksi (dipakai orang lain / aplikasi publik).
- **Mode development** bisa dipakai untuk Page sendiri — cukup untuk
  kebutuhan sistem ini selama hanya Page "The Night Shift Horror" yang
  dipakai.
- Kalau suatu saat Meta meminta App Review, ikuti prosesnya di
  developers.facebook.com (isi deskripsi penggunaan, kirim video demo).
  Jangan memalsukan data saat App Review.

## Batas 8 jam

Live Facebook **otomatis berakhir setelah 8 jam**. Rencanakan sesi live
(60–90 menit untuk format cerita horor) jauh di bawah batas ini. Kalau live
mendekati 8 jam, sistem akan berhenti dan stream terputus — itu batas
Facebook, bukan bug.

## Checklist sebelum live Facebook

- [ ] Page "The Night Shift Horror" sudah dibuat dan aktif
- [ ] Page sudah ≥ 100 followers, akun ≥ 60 hari
- [ ] Persistent stream key sudah disalin dari Live Producer (Cara A) atau
      stream key sesi ini sudah didapat via Graph API (Cara B)
- [ ] `FACEBOOK_RTMP_URL` = `rtmps://live-api-s.facebook.com:443/rtmp/`
- [ ] `python main.py --check` tidak melaporkan error
- [ ] HP dicharge, `termux-wake-lock` aktif
- [ ] Durasi live direncanakan < 8 jam (disarankan 60–90 menit)
