# damned_waters/tools/dev/tests/test_play_keys.py
# Purpose: the ghost at the keyboard (play_keys.py) reads the game's trace and picks the keys a
# player would by the picture on the screen: up is away from the camera, right is screen right.
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import play_keys  # noqa: E402


class PlayKeysTests(unittest.TestCase):
    def test_the_keys_go_by_the_picture(self):
        north = (0.0, -1.0)   # the camera looks up the floor plan: screen right is +x
        self.assertEqual(play_keys.chord_for(north, 0, -1), "w")
        self.assertEqual(play_keys.chord_for(north, 1, 0), "d")
        self.assertEqual(play_keys.chord_for(north, 0, 1), "s")
        self.assertEqual(play_keys.chord_for(north, -1, 1), "a+s")
        self.assertEqual(play_keys.chord_for((1.0, 0.0), 1, 0), "w")   # turned to the east: east is up

    def test_a_trace_line_reads_back(self):
        f = play_keys.Frame.parse("1.500 voorkamer c+peek -0.450 7.950 -90 4.950 -2.550 -0.42 0.37 0")
        self.assertEqual((f.room, f.shot, f.x, f.door, f.text), ("voorkamer", "c+peek", -0.45, -0.42, False))
        self.assertIsNone(play_keys.Frame.parse("1.500 voorkamer c"))   # (half written)


if __name__ == "__main__":
    unittest.main()
