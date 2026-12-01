"""Monetisasi — HANYA dari data nyata yang tersedia.

Prinsip: tidak pernah mengarang angka. Bila data penonton/gift tidak
tersedia dari platform, laporan menulis 'tidak tersedia'.

Rumus jujur (berdasarkan laporan kreator 2026, TikTok tidak mempublikasikan
angka resmi):
- 1 Diamond TikTok ≈ $0,005.
- TikTok memotong ~50% dari nilai gift (2 koin penonton ≈ 1 Diamond).
- Jadi nilai kreator ≈ jumlah_koin x 0,5 x $0,005.
"""

import logging
import time

log = logging.getLogger("horror_live.monetisasi")

DIAMOND_USD = 0.005
POTONGAN_TIKTOK = 0.5  # ~50% dipotong platform

CTA_GIFT = [
    "Kalau suka ceritanya, kirim mawar ya — mawar kalian yang bikin shift malam ini tetap menyala.",
    "Jangan lupa follow dan share live ini ke teman yang suka horor. Satu share, satu nyawa terselamatkan... mungkin.",
    "Gift kalian bukan cuma dukungan — itu tanda kalian masih berani nonton sampai akhir.",
]

CTA_FOLLOW = [
    "Yang baru masuk, follow dulu biar tidak ketinggalan part berikutnya.",
    "Live berikutnya Rabu, Jumat, dan Minggu jam setengah delapan malam. Follow biar ada notifikasinya.",
]


class Monetisasi:
    """Mencatat gift/Stars yang benar-benar terbaca dan membuat laporan sesi."""

    def __init__(self):
        self.diamond_tiktok = 0
        self.stars_facebook = 0
        self.penonton_maks = None  # None = tidak tersedia
        self.jumlah_komentar = 0
        self.mulai_epoch = None
        self._indeks_cta = 0
        self._cta_terakhir = 0

    def mulai_sesi(self):
        """Reset penghitung di awal sesi live."""
        self.diamond_tiktok = 0
        self.stars_facebook = 0
        self.penonton_maks = None
        self.jumlah_komentar = 0
        self.mulai_epoch = time.time()
        self._cta_terakhir = 0

    def catat_gift_tiktok(self, diamond):
        """Tambah Diamond dari gift TikTok yang terbaca reader (bila aktif)."""
        try:
            self.diamond_tiktok += int(diamond)
        except (TypeError, ValueError):
            pass

    def catat_stars_facebook(self, jumlah):
        """Tambah Stars Facebook (bila Graph API mengembalikannya)."""
        try:
            self.stars_facebook += int(jumlah)
        except (TypeError, ValueError):
            pass

    def catat_penonton(self, jumlah):
        """Simpan jumlah penonton tertinggi (bila platform menyediakannya)."""
        try:
            jumlah = int(jumlah)
        except (TypeError, ValueError):
            return
        if self.penonton_maks is None or jumlah > self.penonton_maks:
            self.penonton_maks = jumlah

    def estimasi_usd(self):
        """Estimasi USD dari Diamond TikTok. 0 bila tidak ada data."""
        return round(self.diamond_tiktok * DIAMOND_USD, 4)

    def cta_berkala(self, interval_menit=15):
        """Kembalikan teks CTA bila sudah waktunya (tiap 15 menit), atau None."""
        if self.mulai_epoch is None:
            return None
        sekarang = time.time()
        if sekarang - self._cta_terakhir < interval_menit * 60:
            return None
        self._cta_terakhir = sekarang
        semua = CTA_GIFT + CTA_FOLLOW
        teks = semua[self._indeks_cta % len(semua)]
        self._indeks_cta += 1
        return teks

    def laporan_sesi(self):
        """Laporan akhir sesi — angka kosong ditulis 'tidak tersedia'."""
        durasi = 0
        if self.mulai_epoch:
            durasi = int(time.time() - self.mulai_epoch)
        return {
            "durasi_menit": round(durasi / 60, 1),
            "penonton_maks": self.penonton_maks if self.penonton_maks is not None else "tidak tersedia",
            "jumlah_komentar": self.jumlah_komentar,
            "diamond_tiktok": self.diamond_tiktok,
            "estimasi_usd": self.estimasi_usd(),
            "stars_facebook": self.stars_facebook,
            "catatan": ("Estimasi memakai 1 Diamond ≈ $0,005 dan potongan TikTok ~50%. "
                        "Bukan jaminan penghasilan — gift tergantung penonton."),
        }
