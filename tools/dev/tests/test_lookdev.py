# damned_waters/tools/dev/tests/test_lookdev.py
"""Purpose: the look-development workbench carries off and rebuilds only what changed in a room's file."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lookdev  # noqa: E402

LAMP, BIKE, WALL = {"type": "lamp", "pos": [1, 0, 2]}, {"type": "bike", "pos": [3, 0, 2], "yaw": 40}, {"facing": "east", "z0": 0.05}


class Changes(unittest.TestCase):
    def test_nothing_changed_nothing_built(self):
        standing = {lookdev.key(e) for e in (LAMP, BIKE, WALL)}
        self.assertEqual(lookdev.changes(standing, [LAMP, BIKE, WALL]), ([], []))

    def test_a_thing_that_moved_goes_and_comes_back(self):
        moved = dict(BIKE, yaw=55)
        gone, new = lookdev.changes({lookdev.key(e) for e in (LAMP, BIKE)}, [LAMP, moved])
        self.assertEqual((gone, new), ([lookdev.key(BIKE)], [moved]))

    def test_what_left_the_file_is_carried_off_and_what_came_is_built(self):
        gone, new = lookdev.changes({lookdev.key(LAMP)}, [WALL])
        self.assertEqual((gone, new), ([lookdev.key(LAMP)], [WALL]))

    def test_the_order_of_the_words_doesn_t_matter(self):
        self.assertEqual(lookdev.key({"a": 1, "b": 2}), lookdev.key({"b": 2, "a": 1}))


if __name__ == "__main__":
    unittest.main()
