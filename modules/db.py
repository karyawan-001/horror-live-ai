"""Lapisan database SQLite (stdlib sqlite3 saja).

Tabel:
- comments: komentar penonton dari semua sumber.
- live_sessions: ringkasan tiap sesi live.
- stories_log: episode yang pernah diputar.
- schedules: jadwal live yang bisa diubah dari dashboard.
"""

import os
import sqlite3


def koneksi(db_path):
    """Buka koneksi SQLite, buat folder bila belum ada."""
    folder = os.path.dirname(os.path.abspath(db_path))
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path):
    """Buat semua tabel bila belum ada."""
    conn = koneksi(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform TEXT NOT NULL,
                username TEXT NOT NULL,
                teks TEXT NOT NULL,
                hash TEXT UNIQUE,
                waktu TEXT NOT NULL,
                sudah_dijawab INTEGER DEFAULT 0,
                jawaban TEXT
            );
            CREATE TABLE IF NOT EXISTS live_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform TEXT NOT NULL,
                episode_id TEXT,
                mulai TEXT NOT NULL,
                selesai TEXT,
                penonton_maks INTEGER,
                jumlah_komentar INTEGER DEFAULT 0,
                gift_diamond INTEGER DEFAULT 0,
                status TEXT DEFAULT 'berjalan'
            );
            CREATE TABLE IF NOT EXISTS stories_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                episode_id TEXT NOT NULL,
                judul TEXT,
                waktu TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                waktu TEXT NOT NULL,
                platform TEXT NOT NULL DEFAULT 'tiktok',
                episode_id TEXT,
                aktif INTEGER DEFAULT 1
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def simpan_komentar(db_path, platform, username, teks, hash_komentar, waktu):
    """Simpan komentar. Kembalikan True bila baru, False bila duplikat hash."""
    conn = koneksi(db_path)
    try:
        conn.execute(
            "INSERT OR IGNORE INTO comments (platform, username, teks, hash, waktu)"
            " VALUES (?, ?, ?, ?, ?)",
            (platform, username, teks, hash_komentar, waktu),
        )
        conn.commit()
        return conn.total_changes > 0
    finally:
        conn.close()


def tandai_dijawab(db_path, hash_komentar, jawaban):
    """Tandai komentar sudah dijawab beserta teks jawabannya."""
    conn = koneksi(db_path)
    try:
        conn.execute(
            "UPDATE comments SET sudah_dijawab = 1, jawaban = ? WHERE hash = ?",
            (jawaban, hash_komentar),
        )
        conn.commit()
    finally:
        conn.close()


def hitung_komentar_belum_dijawab(db_path):
    """Jumlah komentar yang masuk tapi belum dijawab AI."""
    conn = koneksi(db_path)
    try:
        baris = conn.execute(
            "SELECT COUNT(*) AS n FROM comments WHERE sudah_dijawab = 0"
        ).fetchone()
        return int(baris["n"])
    finally:
        conn.close()


def mulai_sesi(db_path, platform, episode_id, mulai):
    """Catat awal sesi live. Kembalikan id sesi."""
    conn = koneksi(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO live_sessions (platform, episode_id, mulai)"
            " VALUES (?, ?, ?)",
            (platform, episode_id, mulai),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def akhiri_sesi(db_path, sesi_id, selesai, penonton_maks, jumlah_komentar,
               gift_diamond, status="selesai"):
    """Tutup sesi live dengan statistik akhir (boleh None bila tak tersedia)."""
    conn = koneksi(db_path)
    try:
        conn.execute(
            "UPDATE live_sessions SET selesai = ?, penonton_maks = ?,"
            " jumlah_komentar = ?, gift_diamond = ?, status = ? WHERE id = ?",
            (selesai, penonton_maks, jumlah_komentar, gift_diamond, status, sesi_id),
        )
        conn.commit()
    finally:
        conn.close()


def catat_episode(db_path, episode_id, judul, waktu):
    """Catat episode yang diputar ke stories_log."""
    conn = koneksi(db_path)
    try:
        conn.execute(
            "INSERT INTO stories_log (episode_id, judul, waktu) VALUES (?, ?, ?)",
            (episode_id, judul, waktu),
        )
        conn.commit()
    finally:
        conn.close()


def ambil_jadwal(db_path):
    """Ambil semua jadwal dari tabel schedules."""
    conn = koneksi(db_path)
    try:
        baris = conn.execute(
            "SELECT id, waktu, platform, episode_id, aktif FROM schedules"
            " ORDER BY waktu"
        ).fetchall()
        return [dict(b) for b in baris]
    finally:
        conn.close()


def simpan_jadwal(db_path, daftar_jadwal):
    """Ganti seluruh isi tabel schedules dengan daftar baru.

    daftar_jadwal: list dict {"waktu": "HH:MM", "platform": ..., "episode_id": ...}
    """
    conn = koneksi(db_path)
    try:
        conn.execute("DELETE FROM schedules")
        for item in daftar_jadwal:
            conn.execute(
                "INSERT INTO schedules (waktu, platform, episode_id, aktif)"
                " VALUES (?, ?, ?, 1)",
                (item.get("waktu"), item.get("platform", "tiktok"),
                 item.get("episode_id")),
            )
        conn.commit()
    finally:
        conn.close()
