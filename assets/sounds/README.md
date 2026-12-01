# Folder Suara — assets/sounds/

Folder ini berisi file backsound (musik latar) untuk live. Backsound bersifat
**opsional**: kalau tidak ada file backsound, live tetap jalan — hanya tanpa
musik latar.

## Jangan commit audio berhak cipta

- **Jangan** menaruh lagu komersial, potongan lagu artis, atau audio dari
  video/film berhak cipta di folder ini.
- **Jangan** meng-commit file audio berhak cipta ke repo (GitHub) — itu bisa
  menyebabkan teguran hak cipta / takedown pada live dan repo.
- Hanya pakai musik **bebas lisensi** atau musik yang kamu buat sendiri.

## Sumber musik bebas lisensi

| Sumber | Alamat | Keterangan |
|---|---|---|
| Pixabay Music | pixabay.com/music | Gratis, bebas lisensi, tanpa atribusi (cek lisensi tiap lagu) |
| YouTube Audio Library | youtube.com/audiolibrary/music | Gratis untuk kreator YouTube; cek syarat tiap lagu |
| Free Music Archive | freemusicarchive.org | Koleksi musik berlisensi terbuka (CC) — cek lisensi tiap lagu |

Tips memilih:

- Cari kata kunci: `dark ambient`, `horror`, `suspense`, `creepy piano`,
  `drone` — cocok untuk cerita horor.
- Pilih lagu yang **loop-nya mulus** (tidak ada jeda kasar di akhir).
- Unduh format **MP3** (paling mudah dipakai ffmpeg).
- **Baca lisensi tiap lagu** sebelum dipakai — "bebas lisensi" tidak selalu
  berarti "bebas syarat": sebagian lagu meminta atribusi (cantumkan nama
  pembuat di deskripsi live).

## File yang dicari sistem

| File | Fungsi | Wajib? |
|---|---|---|
| `assets/sounds/backsound.mp3` | Musik latar selama live (diputar pelan di bawah narasi) | **Tidak** — opsional |

Kalau file ini tidak ada, sistem **tetap jalan tanpa backsound** (narasi saja).
Tidak ada error, tidak ada yang perlu diperbaiki.

## Cara menaruh file sendiri

1. Unduh musik bebas lisensi (MP3) dari salah satu sumber di atas.
2. Salin / pindahkan ke folder ini dengan nama persis `backsound.mp3`:

```bash
# Contoh: file unduhan ada di folder Download
cp ~/storage/downloads/lagu-horor.mp3 ~/horror-live-ai/assets/sounds/backsound.mp3
```

3. Periksa:

```bash
ls -lh ~/horror-live-ai/assets/sounds/
```

4. Atur volume backsound di `.env` (kalau pengaturan tersedia) — backsound
   harus **jauh lebih pelan** dari suara narasi, supaya cerita tetap jelas:

```bash
BACKSOUND_VOLUME=0.12
```

5. Uji dengan render percobaan sebelum live:

```bash
python main.py --render --story stories/s1e1-ch1.txt
```

## Catatan

- Satu file backsound dipakai untuk semua cerita (loop selama live).
- Kalau mau ganti lagu, timpa saja `backsound.mp3` dengan file baru —
  tidak perlu mengubah kode.
- File audio **tidak** di-commit ke repo kecuali kamu yakin lisensinya
  mengizinkan. Kalau ragu, biarkan folder ini kosong di repo dan taruh file
  backsound hanya di HP.
