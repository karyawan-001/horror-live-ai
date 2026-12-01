# Folder Font — assets/fonts/

Folder ini berisi catatan tentang font yang dipakai sistem untuk subtitle
yang dibakar ke video. Font **tidak perlu** ditaruh manual di folder ini —
sistem memakai font DejaVu dari paket sistem.

## Font yang dipakai

Sistem memakai font **DejaVu Sans** (biasa) untuk subtitle:

- Nama file: `DejaVuSans.ttf`
- Dipakai oleh filter `subtitles` ffmpeg saat render video.

## Cara mendapatkan font

### Termux (Android) — cara utama

```bash
pkg install ttf-dejavu
```

Font terinstal di:

```
/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf
```

### Debian / Ubuntu (PC/laptop)

```bash
sudo apt update
sudo apt install fonts-dejavu
```

Font biasanya ada di:

```
/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
```

## Path default yang dipakai sistem

Path default di `.env.example`:

```bash
FONT_PATH=/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf
```

Itu adalah path Termux. Kalau kamu menjalankan sistem di PC/laptop
(Debian/Ubuntu), ubah ke path di atas.

## Cara mengubah font di .env

1. Periksa dulu file font benar-benar ada:

```bash
ls -lh /data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf
```

Kalau tidak ada, cari di mana font DejaVu berada:

```bash
find /data/data/com.termux/files/usr/share/fonts -name "DejaVuSans.ttf"
```

2. Buka `.env`:

```bash
nano .env
```

3. Ubah baris `FONT_PATH` ke hasil yang ditemukan:

```bash
FONT_PATH=/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf
```

4. Simpan (`Ctrl+O`, Enter, `Ctrl+X`), lalu uji render:

```bash
python main.py --render --story stories/s1e1-ch1.txt
```

## Kalau mau memakai font lain

- Font harus berformat `.ttf` atau `.otf` dan mendukung huruf Indonesia
  (huruf Latin standar sudah cukup).
- Taruh file font di folder ini (`assets/fonts/`), lalu arahkan `FONT_PATH`
  ke file tersebut, contoh:

```bash
FONT_PATH=/data/data/com.termux/files/home/horror-live-ai/assets/fonts/NamaFont.ttf
```

- **Perhatian lisensi:** hanya pakai font berlisensi bebas (mis. SIL Open
  Font License seperti DejaVu). Jangan memakai font komersial tanpa lisensi.
- Kalau render gagal setelah ganti font, kembalikan `FONT_PATH` ke DejaVu
  dan lihat [docs/TROUBLESHOOTING.md](../docs/TROUBLESHOOTING.md) bagian 7.
