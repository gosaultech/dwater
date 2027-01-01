# damned_waters/tools/dev/tests/test_reel.py
# Purpose: the seconds a clip is cut from (tools/dev/reel.py).
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reel  # noqa: E402


def run(kills, hp=None, blown=None):
    return [{"t": t, "room": "dam", "kills": k, "hp": (hp or {}).get(t, 80), "shown": 1, "blown": sum(t >= b for b in blown or [])} for t, k in enumerate(kills)]


class Reel(unittest.TestCase):
    def test_reads_a_line_a_second_and_skips_the_rest(self):
        got = reel.read_marks("12 dam b kills 3 hp 80 near 4 closest 1.2 mode 1 gun 0:12 shown 3 bottles 2 at 3,4\nnonsense\n")
        self.assertEqual(got, [{"t": 12, "room": "dam", "kills": 3, "hp": 80, "shown": 3, "blown": 2}])

    def test_goes_where_the_killing_is(self):
        at = reel.best(run([0] * 20 + [1, 2, 3, 4, 5] + [5] * 20), 10)
        self.assertTrue(14 <= at <= 20, at)

    def test_a_blast_is_worth_more_than_a_kill_or_two(self):
        at = reel.best(run([0] * 3 + [1] * 37, blown=[30]), 8)
        self.assertTrue(22 <= at <= 30, at)

    def test_not_where_he_dies(self):
        at = reel.best(run([0] * 5 + [1, 2, 3, 4] + [4] * 20 + [5, 6, 7] + [7] * 5, hp={8: 0, 7: 0, 6: 0, 5: 0}), 6)
        self.assertGreater(at, 20)

    def test_a_kill_nobody_sees_is_no_kill(self):
        marks = run([0] * 5 + [1, 2, 3, 4, 5] + [5] * 20 + [6, 7] + [7] * 5)
        for m in marks[:20]:
            m["shown"] = 0
        self.assertGreater(reel.best(marks, 8), 18)

    def test_a_short_run_is_taken_from_its_start(self):
        self.assertEqual(reel.best(run([0, 1, 2]), 10), 0)


if __name__ == "__main__":
    unittest.main()
