"""Pemuat bank cerita horor untuk live AI.

Modul ini memuat episode dari dua serial horor:
- "Kontrakan Angker No. 13" (kontrakan_no13_episodes.json)
- "The Night Shift — The Customer Who Never Pays" (night_shift_episodes.json)

File JSON dicari relatif terhadap lokasi file ini, sehingga modul tetap
berfungsi dari direktori kerja mana pun. Hanya memakai pustaka standar.
"""

import json
import os

_DIR = os.path.dirname(os.path.abspath(__file__))

_FILE_SERIAL = {
    "kontrakan": os.path.join(_DIR, "kontrakan_no13_episodes.json"),
    "night_shift": os.path.join(_DIR, "night_shift_episodes.json"),
}


def _muat_file(path):
    """Muat satu file JSON episode dan kembalikan list dict-nya."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data


def muat_semua_episode():
    """Muat semua episode dari kedua serial.

    Mengembalikan list dict episode dari kedua file JSON. Setiap dict
    episode mendapat field tambahan "serial" bernilai "kontrakan" atau
    "night_shift" sesuai asal file-nya. Urutan: semua episode Kontrakan
    No. 13 dulu, lalu semua chapter The Night Shift.
    """
    semua = []
    for serial, path in _FILE_SERIAL.items():
        for episode in _muat_file(path):
            episode = dict(episode)
            episode["serial"] = serial
            semua.append(episode)
    return semua


def cari_episode(episode_id):
    """Cari satu episode berdasarkan id-nya.

    Mengembalikan dict episode (dengan field "serial") jika ditemukan,
    atau None jika tidak ada episode dengan id tersebut.
    """
    for episode in muat_semua_episode():
        if episode["id"] == episode_id:
            return episode
    return None


def daftar_episode():
    """Kembalikan daftar ringkas semua episode.

    Setiap entri berisi {"id", "judul", "serial", "durasi_menit"},
    cocok untuk menampilkan menu pilihan episode saat live.
    """
    return [
        {
            "id": episode["id"],
            "judul": episode["judul"],
            "serial": episode["serial"],
            "durasi_menit": episode["durasi_menit"],
        }
        for episode in muat_semua_episode()
    ]


if __name__ == "__main__":
    for ringkas in daftar_episode():
        print(f"{ringkas['serial']:>12} | {ringkas['id']:<18} | {ringkas['judul']}")
