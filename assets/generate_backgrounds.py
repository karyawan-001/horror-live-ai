"""Hasilkan semua gambar latar prosedural (8 visual x 2 preset).

Jalankan:  python assets/generate_backgrounds.py
Hasil:     assets/backgrounds/*.png (file ini masuk .gitignore — hasilkan
           ulang di tiap perangkat, jangan commit gambarnya).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.video_renderer import VISUALS, buat_background


def main():
    for preset, (lebar, tinggi) in (("tiktok", (720, 1280)), ("facebook", (1280, 720))):
        for visual in VISUALS:
            jalur = buat_background(visual, lebar, tinggi)
            print("OK %s -> %s" % (visual, jalur))
    print("Selesai: %d gambar." % (len(VISUALS) * 2))


if __name__ == "__main__":
    main()
