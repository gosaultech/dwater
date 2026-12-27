# damned_waters/tools/assets/tests/test_filmlook.py
# Purpose: the film look for drafts (tools/art/filmlook.py) keeps the game's own numbers (POST_FS, engine/src/shaders.cpp),
# darkens the corners and leaves the middle nearly as it was.
import re
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "art"))
import filmlook  # noqa: E402


class FilmLookTests(unittest.TestCase):
    def test_it_has_the_games_numbers(self):
        glsl = (REPO / "engine" / "src" / "shaders.cpp").read_text(encoding="utf-8")
        glsl = glsl[glsl.index("const char* POST_FS"):]
        glsl, own = glsl[:glsl.index(')"')], (REPO / "tools" / "art" / "filmlook.py").read_text(encoding="utf-8")
        glsl = "\n".join(line.split("//")[0] for line in glsl.splitlines()[4:])
        for number in set(re.findall(r"\d*\.\d{2,}", glsl)) - {"12.9898", "78.233", "43758.5453"}:
            self.assertIn(number, own, number)

    def test_corners_dark_middle_kept(self):
        a = np.asarray(filmlook.grade(Image.new("RGB", (320, 180), (120, 120, 120))), float)
        self.assertLess(abs(a[80:100, 150:170].mean() - 120), 10)
        self.assertLess(a[:8, :8].mean(), 0.62 * a[80:100, 150:170].mean())


if __name__ == "__main__":
    unittest.main()
