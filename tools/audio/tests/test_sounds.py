# damned_waters/tools/audio/tests/test_sounds.py
# Purpose: unittest suite for the finished sounds and the bench they're made on: every name the engine asks
# for is there with takes enough, nothing clips, no DC, no silence where a sound should start, the tells as
# long as the bite takes, loops without a seam, no bubbles in a Drowned's throat; the weight of guns and steps
# still there on a phone; and a recording named in the ledger joins or replaces its layer.
#   python3 -m unittest discover -s tools/audio/tests          (needs numpy, scipy, numba)
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy import signal

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
import build_sounds  # noqa: E402
import dsp  # noqa: E402
import measure  # noqa: E402
import recorded  # noqa: E402

ROOT = HERE.parents[3]
AUDIO = ROOT / "game" / "assets" / "audio"
FILL = {"{space}": ("small", "hall", "vast", "tunnel", "street"), "{floor}": ("marble", "wood", "cobble", "water"), "{who}": ("mussel", "eel", "pieter")}


def asked_for() -> set:
    """Every set of takes the engine's table of events (engine/src/sound.cpp) can come down to."""
    text = (ROOT / "engine" / "src" / "sound.cpp").read_text()
    table = text[text.index("const Event EVENTS[]"):text.index("std::string fill(")]
    out = set()
    for name in re.findall(r'\{"([a-z_{}]+)", -?[\d.]+f?, [\d.]+f?, ', table):
        k = next((k for k in FILL if k in name), None)
        out |= {name.replace(k, v) for v in FILL[k]} if k else {name}
    return out


def takes(name: str) -> list:
    return sorted(AUDIO.glob(f"{name}_[0-9]*.wav")) or [p for p in [AUDIO / f"{name}.wav"] if p.exists()]


class Finished(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = asked_for()
        cls.all = {p: dsp.read_wav(p) for n in cls.names for p in takes(n)}
        cls.loops = {n: dsp.read_wav(AUDIO / f"{n}.wav") for n in ("amb_house", "amb_cellar", "amb_street_rain", "title_drone")}

    def test_every_name_the_engine_asks_for_is_there(self):
        self.assertGreater(len(self.names), 100)
        self.assertEqual([n for n in sorted(self.names) if not takes(n)], [])

    def test_what_is_heard_most_has_takes_enough(self):
        for f in FILL["{floor}"]:
            for gait in ("walk", "run"):
                self.assertGreaterEqual(len(takes(f"step_{f}_{gait}")), 6)
        for w in FILL["{who}"]:
            for cue, least in (("idle", 5), ("alert", 3), ("windup", 3), ("attack", 3), ("hurt", 4), ("death", 3), ("move", 5)):
                self.assertGreaterEqual(len(takes(f"{w}_{cue}")), least, f"{w}_{cue}")
        self.assertGreaterEqual(len(takes("pistol_crack")), 4)

    def test_nothing_clips_or_leans(self):
        for p, (x, sr) in {**self.all, **{Path(n): v for n, v in self.loops.items()}}.items():
            self.assertEqual(sr, 44100, p)
            self.assertLessEqual(np.max(np.abs(x)), dsp.db(-0.9), p)
            self.assertGreater(np.max(np.abs(x)), dsp.db(-34), p)
            self.assertLess(abs(float(np.mean(x))), 0.007, f"{p}: DC")      # (a thump of a quarter second has a hair of its own)
            self.assertTrue(np.isfinite(x).all(), p)

    def test_it_starts_at_once_and_ends_in_silence(self):
        # What must land on its frame is there within 5 ms of the file's start.
        for n in self.names:
            if not re.match(r"(pistol|shotgun)_(crack|body|sear|dry)|flesh_(slap|thud)|skull|buck_smack|step_|drag_|body_|kick_hit|brass|hull|mag_drop|pump_(back|home)|door_(slam|beat)|bite", n):
                continue
            for p in takes(n):
                x = measure.mono(self.all[p][0])
                self.assertLess(np.argmax(np.abs(x) > 0.1 * np.max(np.abs(x))) / 44100, 0.008, p)
        for p, (x, _) in self.all.items():
            self.assertLess(np.max(np.abs(x[-20:])), 0.02 * np.max(np.abs(x)) + 1e-4, f"{p}: cut off")

    def test_what_is_placed_in_the_room_is_mono(self):
        for p, (x, _) in self.all.items():
            self.assertEqual(x.ndim, 2 if "_tail_" in p.name else 1, p)

    def test_the_tell_climbs_to_the_bite(self):
        windup = float(re.search(r"windup = ([\d.]+)f", (ROOT / "engine/include/dw/core.hpp").read_text()).group(1))
        for w in FILL["{who}"]:
            for p in takes(f"{w}_windup"):
                x = self.all[p][0]
                self.assertAlmostEqual(len(x) / 44100, windup, delta=0.02)
                third = len(x) // 3
                level = [np.sqrt(np.mean(x[i * third:(i + 1) * third] ** 2)) for i in range(3)]
                self.assertGreater(level[2], level[0] * 1.8, p)

    def test_the_loops_have_no_seam(self):
        for n, (x, _) in self.loops.items():
            m = measure.mono(x)
            step = np.abs(np.diff(m))
            self.assertLess(abs(m[0] - m[-1]), np.percentile(step, 99.9) * 1.5, n)          # no click
            a, b = m[:22050], m[-22050:]
            self.assertLess(abs(20 * np.log10(np.std(a) / np.std(b))), 4.0, n)                # no jump in level

    def test_the_folder_stays_a_sensible_size(self):
        self.assertLess(sum(p.stat().st_size for p in AUDIO.glob("*.wav")) / 1e6, 64)

    def test_a_shot_is_a_shot(self):
        for gun, low in (("pistol", 90), ("shotgun", 70)):
            for p in takes(f"{gun}_crack"):
                n = measure.numbers(*self.all[p])
                self.assertLess(n["attack"], 3.0, p)                  # ms: there at once
                self.assertLess(n["crest"], 9.0, p)                   # dB over its first tenth of a second: dense, not a tick
            for p in takes(f"{gun}_thump"):
                x, sr = self.all[p]
                f = np.fft.rfftfreq(len(x), 1 / sr)[np.argmax(np.abs(np.fft.rfft(x)))]
                self.assertLess(f, low, p)
        def loud(n):
            return np.mean([dsp.loudness(self.all[p][0]) for p in takes(n)])
        for part in ("crack", "body", "thump", "tail_hall", "tail_street"):
            self.assertGreater(loud(f"shotgun_{part}"), loud(f"pistol_{part}") + 0.8, part)

    def test_a_run_is_heavier_than_a_walk_not_just_louder(self):
        for f in FILL["{floor}"]:
            walk, run = ([measure.numbers(*self.all[p]) for p in takes(f"step_{f}_{g}")] for g in ("walk", "run"))
            mean = lambda t, k: float(np.mean([n[k] for n in t]))
            self.assertGreater(mean(run, "lufs"), mean(walk, "lufs") + 3, f)
            self.assertGreater(mean(run, "low"), 0.25, f)                       # a quarter of it under 120 Hz, or more
            self.assertGreater(mean(walk, "low"), 0.18, f)

    def test_the_weight_is_still_there_on_a_phone(self):
        for n, lost, chest in (("pistol_body", 3, 0.5), ("shotgun_body", 3.5, 0.55), ("pistol_thump", 11, 0.7), ("shotgun_thump", 11, 0.7), ("flesh_thud", 8.5, 0.6), ("kick_hit", 4.5, 0.35),
                               *((f"step_{f}_{g}", 6, 0.12) for f in FILL["{floor}"] for g in ("walk", "run"))):
            w = [measure.weight(*self.all[p]) for p in takes(n)]
            self.assertLess(np.mean([a["lost"] for a in w]), lost, n)
            self.assertGreater(np.mean([a["chest"] for a in w]), chest, n)

    def test_the_three_of_them_are_told_apart(self):
        def low(w):     # how much of its voice comes from the bottom of a chest
            return np.mean([measure.share(self.all[p][0], 44100, 40, 150) for c in ("idle", "alert", "windup") for p in takes(f"{w}_{c}")])

        def bright(w):
            return np.mean([measure.numbers(*self.all[p])["c100"] for p in takes(f"{w}_move")])
        self.assertGreater(low("pieter"), 1.3 * low("mussel"))
        self.assertGreater(low("mussel"), 1.3 * low("eel"))
        self.assertGreater(bright("mussel"), 1.5 * bright("eel"))
        self.assertGreater(bright("eel"), 1.5 * bright("pieter"))

    def test_no_bubbles(self):
        """A bubble is a clean note that slides up. In every voice, count the frames where one narrow line has
        the spectrum to itself, 250-1500 Hz, and is climbing."""
        def chirps(x):
            f, t, s = signal.spectrogram(x, 44100, nperseg=1024, noverlap=768)
            band = (f > 250) & (f < 1500)
            s, f = s[band], f[band]
            peak = s.argmax(0)
            alone = s.max(0) > 0.45 * s.sum(0)
            loud = s.sum(0) > 0.05 * s.sum(0).max()
            run = best = 0
            for i in range(1, len(t)):
                run = run + 1 if alone[i] and loud[i] and 0 <= f[peak[i]] - f[peak[i - 1]] < 250 and f[peak[i]] >= f[peak[max(0, i - run)]] else 0
                best = max(best, run if run and f[peak[i]] - f[peak[i - run]] > 90 else 0)
            return best
        t = np.arange(4410) / 44100
        old = np.sin(2 * np.pi * np.cumsum(np.linspace(400, 760, 4410)) / 44100) * np.exp(-t / 0.05)
        self.assertGreaterEqual(chirps(np.concatenate([np.zeros(4410), old, np.zeros(4410)])), 4)     # (the old sound's: it sees one)
        for w in FILL["{who}"]:
            for cue in ("idle", "alert", "windup", "attack", "hurt", "death"):
                for p in takes(f"{w}_{cue}"):
                    self.assertLess(chirps(self.all[p][0]), 4, p)


class Ledger(unittest.TestCase):
    def test_every_licence_is_one_we_may_use(self):
        d = json.loads(recorded.LEDGER.read_text())
        credits = (ROOT / "docs" / "sound_credits.md").read_text()
        for k, e in d.items():
            if k.startswith("_"):
                continue
            self.assertRegex(e["license"], recorded.ALLOWED, k)
            for field in ("title", "creator", "license_url", "landing"):
                self.assertTrue(e.get(field), f"{k}: {field}")
            self.assertIn(e["landing"], credits)

    def swap(self, entry, x):
        """The module pointed at a ledger and a folder of our own for one test."""
        d = Path(tempfile.mkdtemp())
        dsp.write_wav(d / "mine.wav", x)
        (d / "sounds.json").write_text(json.dumps({"_file": "test", "mine": {"title": "t", "creator": "c", "license": "CC0", "file": "mine.wav", **entry}}))
        keep = recorded.LEDGER, recorded.STORE

        def back():
            recorded.LEDGER, recorded.STORE = keep
            recorded.ledger.cache_clear(), recorded.parts.cache_clear()
        self.addCleanup(back)
        recorded.LEDGER, recorded.STORE = d / "sounds.json", d
        recorded.ledger.cache_clear(), recorded.parts.cache_clear()

    def test_a_recording_takes_a_layers_place_or_joins_it(self):
        t = np.arange(8820) / 44100
        real, model = 0.5 * np.sin(2 * np.pi * 3000 * t), 0.5 * np.sin(2 * np.pi * 200 * t)
        spectrum = lambda y, f: np.abs(np.fft.rfft(y[:8000]))[round(f * 8000 / 44100)]
        self.swap({"layers": [{"sound": "flesh_tear", "mode": "replace"}, {"sound": "bite", "mode": "add"}]}, real)
        y = recorded.with_recordings("flesh_tear", 0, lambda: model)
        self.assertGreater(spectrum(y, 3000), 50 * spectrum(y, 200))
        y = recorded.with_recordings("bite", 0, lambda: model)
        self.assertGreater(spectrum(y, 3000), 100)
        self.assertGreater(spectrum(y, 200), 100)
        self.assertIs(recorded.with_recordings("squelch", 0, lambda: model), model)     # nobody asked: as it was

    def test_a_row_of_steps_becomes_a_take_each(self):
        r = np.random.default_rng(3)
        row = np.concatenate([np.concatenate([r.standard_normal(3000) * np.exp(-np.arange(3000) / 600) * 0.3, np.zeros(12000)]) for _ in range(5)])
        self.assertEqual(len(recorded.events(row)), 5)
        self.swap({"layers": [{"sound": "step_marble_walk", "mode": "replace", "split": True}]}, row)
        got = [recorded.with_recordings("step_marble_walk", k, lambda: np.zeros(100)) for k in range(5)]
        for a in range(5):
            self.assertLess(len(got[a]), 6000)
            for b in range(a):
                n = min(len(got[a]), len(got[b]))
                self.assertLess(abs(np.corrcoef(got[a][:n], got[b][:n])[0, 1]), 0.5)

    def test_a_licence_we_may_not_use_stops_the_build(self):
        self.swap({"license": "CC BY-NC 4.0"}, np.zeros(100))
        with self.assertRaises(SystemExit):
            recorded.ledger()


class Bench(unittest.TestCase):
    def test_a_sound_comes_out_as_loud_as_asked_and_under_the_ceiling(self):
        x = np.random.default_rng(1).standard_normal(22050) * np.exp(-np.arange(22050) / 4000)
        for lufs in (-30, -18):
            y = build_sounds.finish(x, lufs)
            self.assertAlmostEqual(dsp.loudness(y), lufs, delta=0.6)
            self.assertLessEqual(np.max(np.abs(y)), build_sounds.CEILING + 1e-9)

    def test_the_same_name_always_gives_the_same_dice(self):
        self.assertEqual(dsp.rng_for("a_1").random(), dsp.rng_for("a_1").random())
        self.assertNotEqual(dsp.rng_for("a_1").random(), dsp.rng_for("a_2").random())

    def test_a_blast_wave_jumps_falls_and_sucks(self):
        y = dsp.friedlander(0.0005, sec=0.01)
        self.assertLess(np.argmax(y), 8)
        self.assertGreater(y.max(), 0.7)
        self.assertLess(y[30:80].min(), -0.03)

    def test_heft_puts_the_overtones_of_the_bottom_where_a_phone_can_reach(self):
        t = np.arange(13230) / 44100
        boom = np.sin(2 * np.pi * 55 * t) * np.exp(-t / 0.08)
        self.assertGreater(measure.weight(boom)["lost"], measure.weight(dsp.heft(boom, 0.6))["lost"] + 8)


if __name__ == "__main__":
    unittest.main()
