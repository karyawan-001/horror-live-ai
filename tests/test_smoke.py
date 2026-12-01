"""Smoke test horror-live-ai — tanpa internet, tanpa ffmpeg, tanpa API key.

Jalankan:  python3 -m unittest tests.test_smoke -v
       atau python3 tests/test_smoke.py
"""

import json
import os
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

import config as config_mod
from modules import db as db_mod
from modules.ai_reply import ReplyEngine, adalah_spam
from modules.scheduler import hitung_jadwal_berikutnya, parse_jadwal
from modules.story_generator import buat_episode_template, muat_bank_cerita
from modules.video_renderer import buat_srt
from modules.voice_generator import pecah_kalimat


class TestConfig(unittest.TestCase):
    def test_muat_default_tanpa_env(self):
        cfg = config_mod.muat_config(env_path="/tmp/tidak-ada.env")
        self.assertEqual(cfg["PLATFORM"], "tiktok")
        self.assertEqual(cfg["TTS_VOICE"], "id-ID-ArdiNeural")

    def test_validasi_stream_key_kosong(self):
        cfg = config_mod.muat_config(env_path="/tmp/tidak-ada.env")
        error = config_mod.validasi_stream(cfg)
        self.assertTrue(any("TIKTOK_STREAM_KEY" in e for e in error))

    def test_jadwal_list(self):
        cfg = {"SCHEDULE_TIMES": "12:00,18:30,25:99,21:00"}
        hasil = config_mod.jadwal_list(cfg)
        self.assertEqual(hasil, ["12:00", "18:30", "21:00"])


class TestStoryBank(unittest.TestCase):
    def test_bank_dimuat(self):
        episode = muat_bank_cerita()
        self.assertGreaterEqual(len(episode), 12, "Harus ada 12 episode (6+6)")
        id_list = [e["id"] for e in episode]
        self.assertIn("kontrakan_s1_e1", id_list)
        self.assertIn("night_shift_ch5", id_list)

    def test_struktur_episode(self):
        for ep in muat_bank_cerita():
            for kunci in ("id", "judul", "narasi", "cliffhanger",
                          "pertanyaan_interaktif", "durasi_menit"):
                self.assertIn(kunci, ep, "Episode %s kehilangan %s" % (ep.get("id"), kunci))
            self.assertGreaterEqual(len(ep["narasi"].split()), 400,
                                    "Narasi %s terlalu pendek" % ep["id"])
            self.assertEqual(len(ep["pertanyaan_interaktif"]), 3)

    def test_json_valid(self):
        for nama in ("kontrakan_no13_episodes.json", "night_shift_episodes.json"):
            jalur = os.path.join(REPO_ROOT, "stories", nama)
            with open(jalur, encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(len(data), 6)

    def test_template_generator(self):
        ep = buat_episode_template(seed=42)
        self.assertIn("narasi", ep)
        self.assertEqual(len(ep["pertanyaan_interaktif"]), 3)


class TestAiReply(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp, "test.db")
        db_mod.init_db(self.db_path)
        cfg = config_mod.muat_config(env_path="/tmp/tidak-ada.env")
        self.engine = ReplyEngine(cfg, self.db_path)
        self.engine.set_episode({"id": "night_shift_ch1", "judul": "Tiga Aturan"})

    def test_pola_lanjut(self):
        j = self.engine.jawab({"username": "rina", "teks": "lanjut kak!",
                               "hash": "h1"})
        self.assertIsNotNone(j)
        self.assertIn("lanjut", j.lower())

    def test_pola_hadir(self):
        j = self.engine.jawab({"username": "budi", "teks": "hadir",
                               "hash": "h2"})
        self.assertIsNotNone(j)
        self.assertIn("budi", j.lower())

    def test_dedup(self):
        k = {"username": "rina", "teks": "lanjut", "hash": "h3"}
        self.assertIsNotNone(self.engine.jawab(k))
        self.assertIsNone(self.engine.jawab(k))

    def test_spam_diblokir(self):
        self.assertTrue(adalah_spam("cek link https://contoh.com gratis"))
        self.assertTrue(adalah_spam("dasar tolol"))
        self.assertFalse(adalah_spam("seram banget kak"))


class TestScheduler(unittest.TestCase):
    def test_parse_jadwal(self):
        self.assertEqual(parse_jadwal(["12:00", "99:99", "21:00"]),
                         [(12, 0), (21, 0)])

    def test_jadwal_berikutnya(self):
        from datetime import datetime
        sekarang = datetime(2026, 12, 2, 11, 0)
        berikut = hitung_jadwal_berikutnya(["12:00", "18:30"], sekarang)
        self.assertEqual((berikut.hour, berikut.minute), (12, 0))
        sekarang = datetime(2026, 12, 2, 22, 0)
        berikut = hitung_jadwal_berikutnya(["12:00", "18:30"], sekarang)
        self.assertEqual((berikut.day, berikut.hour), (3, 12))


class TestVideoUtil(unittest.TestCase):
    def test_buat_srt(self):
        tmp = tempfile.mkdtemp()
        jalur = os.path.join(tmp, "test.srt")
        buat_srt("Malam itu Raka pulang. Pintu berderit pelan.", 10, jalur)
        with open(jalur, encoding="utf-8") as f:
            isi = f.read()
        self.assertIn("00:00:00,000 -->", isi)
        self.assertIn("Raka", isi)

    def test_pecah_kalimat(self):
        teks = "Kalimat satu. " * 200
        chunk = pecah_kalimat(teks, maks_karakter=800)
        self.assertTrue(all(len(c) <= 900 for c in chunk))
        self.assertGreater(len(chunk), 1)


class TestDatabase(unittest.TestCase):
    def test_simpan_dan_hitung_komentar(self):
        tmp = tempfile.mkdtemp()
        db_path = os.path.join(tmp, "test.db")
        db_mod.init_db(db_path)
        self.assertTrue(db_mod.simpan_komentar(db_path, "manual", "rina",
                                               "seram!", "abc123", "2026-12-02"))
        self.assertFalse(db_mod.simpan_komentar(db_path, "manual", "rina",
                                                "seram!", "abc123", "2026-12-02"))
        self.assertEqual(db_mod.hitung_komentar_belum_dijawab(db_path), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
