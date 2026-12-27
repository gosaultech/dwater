# damned_waters/tools/audio/reel.py
# Purpose: something to judge the sounds by ear with: the audition reel (every sound as it was, then as it is
# now, with a list of what comes when) and half a minute of a fight in the hall. The new sounds go through
# the game's own mixer (engine/src/mixdown.cpp: same table of events, levels, echo, ducking and limiter), so
# this is what the player hears; the old ones are taken out of git and played at the level the old engine
# gave them.
#   python3 tools/audio/reel.py --mixer <build dir>/dw_mixdown --before <git revision> --out <dir>
from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy import signal

import dsp

ROOT = Path(__file__).resolve().parents[2]
AUDIO = ROOT / "game" / "assets" / "audio"
RATE = 48000
OLD_PAN = 0.6875          # what raylib leaves of a sound sat in the middle, each side
WHO = ("the office worker (mussels)", "the woman in the summer dress (eels)", "Pieter")


class Reel:
    def __init__(self, before: str):
        self.t, self.lines, self.old, self.index, self.before = 0.5, [], [], [], before

    def mark(self, text):
        self.index.append((self.t, text))

    def say(self, at, what):
        self.lines.append((self.t + at, what))

    def play(self, when, name, **k):
        self.say(when, f"play {name} " + " ".join(f"{a}={v}" for a, v in k.items()))

    def was(self, label, *events, gap=0.7):
        """The old sounds: (when, name, volume)."""
        self.mark(f"was: {label}")
        end = 0.0
        for at, name, vol in events:
            raw = subprocess.run(["git", "-C", str(ROOT), "show", f"{self.before}:game/assets/audio/{name}.wav"], capture_output=True, check=True).stdout
            with tempfile.NamedTemporaryFile(suffix=".wav") as f:
                f.write(raw)
                f.flush()
                x, sr = dsp.read_wav(f.name)
            x = signal.resample_poly(x, 160, 147) * vol * OLD_PAN
            self.old.append((self.t + at, x))
            end = max(end, at + min(len(x) / RATE, 2.2))
        self.t += end + gap

    def now(self, label, length, *events):
        """The new ones: (when, event, {how})."""
        self.mark(f"now: {label}")
        for at, name, how in events:
            self.play(at, name, **how)
        self.t += length


def far(d):
    """The old engine's own fall-off."""
    return 1 / (1 + 0.0875 * d * d)


def steps(n, gap, name, film=True, **how):
    out = []
    for i in range(n):
        out.append((i * gap, name, how))
        if film:
            out.append((i * gap, "step_film", {"vol": 1.4 if name == "step_run" else 1.0}))
    return out


def pump(t):
    return [(t + 0.25, "pump_slide", {}), (t + 0.37, "pump_back", {}), (t + 0.40, "pump_slide", {}), (t + 0.52, "pump_home", {}),
            (t + 0.72, "hull", {"at": "0.4,0,-0.3", "vol": 0.9}), (t + 0.98, "hull", {"at": "0.5,0,-0.4", "vol": 0.3})]


def brass(t):
    return [(t + 0.62, "brass", {"at": "0.9,0,0", "vol": 1}), (t + 0.98, "brass", {"at": "1.1,0,0.1", "vol": 0.45}), (t + 1.11, "brass", {"at": "1.15,0,0.1", "vol": 0.14})]


def reel(r: Reel):
    near = "0.4,1.3,-3"
    r.say(0, "listen 0 1.6 0 1 0 0")

    def place(space, floor):
        r.say(-0.02, f"place {space} {floor}")
    place("hall", "marble")
    r.was("the pistol", (0, "gunshot", 1), (1.3, "gunshot", 1))
    r.now("the pistol, in the marble hall", 3.4, (0, "pistol_fire", {}), (1.3, "pistol_fire", {}), *brass(1.3))
    place("small", "wood")
    r.now("... in a furnished room", 2.2, (0, "pistol_fire", {}), *brass(0))
    place("street", "cobble")
    r.now("... in a street", 3.0, (0, "pistol_fire", {}), *brass(0))
    place("hall", "marble")
    r.was("the shotgun, pumped", (0, "shotgun", 1), (0.25, "shotgun_pump", 0.9))
    r.now("the shotgun, pumped, in the hall", 3.6, (0, "shotgun_fire", {}), *pump(0))
    place("tunnel", "water")
    r.now("... in the cellar, in the water", 4.0, (0, "shotgun_fire", {}), *pump(0))
    place("hall", "marble")
    r.was("the trigger on an empty gun", (0, "dry_fire", 0.9), (0.5, "dry_fire", 0.9))
    r.now("the trigger: the slack coming out, the hammer on nothing, the click back (pistol, shotgun)", 2.4, (0, "trigger_slack", {}), (0.16, "pistol_dry", {}), (0.45, "trigger_reset", {}),
          (1.0, "trigger_slack", {}), (1.16, "shotgun_dry", {}), (1.45, "trigger_reset", {}))
    r.was("the pistol reloaded", (0.11, "mag_out", 0.8), (0.55, "mag_drop", 0.9), (0.90, "mag_in", 0.9), (1.12, "slide_release", 1))
    r.now("the pistol reloaded", 2.3, (0.11, "mag_out", {}), (0.55, "mag_drop", {"at": "0.1,0,-0.2"}), (0.90, "mag_in", {}), (1.12, "slide_release", {}))
    r.was("two shells and the rack", (0.47, "shell_insert", 0.8), (0.97, "shell_insert", 0.8), (1.55, "shotgun_pump", 0.9))
    r.now("two shells and the rack", 2.9, (0.44, "shell_push", {}), (0.47, "shell_insert", {}), (0.94, "shell_push", {}), (0.97, "shell_insert", {}), (1.45, "pump_slide", {}), (1.54, "pump_back", {}),
          (1.62, "pump_slide", {}), (1.70, "pump_home", {}))
    r.was("a round into one of them, three times", *[(k * 0.8, n, v) for k in range(3) for n, v in (("gunshot", 1), ("enemy_hit", 0.9 * far(3)))])
    r.now("a round into one of them, three times", 4.6, *[(k * 0.9, n, h) for k in range(3) for n, h in (("pistol_fire", {}), ("hit_flesh", {"at": near}))])
    r.now("the same hits without the gun", 3.4, *[(k * 0.9, "hit_flesh", {"at": near}) for k in range(3)])
    r.was("a head shot, and a head bursting", (0, "gunshot", 1), (0, "enemy_hit", 0.9 * far(3)), (1.0, "gunshot", 1), (1.0, "enemy_hit", 0.9 * far(3)), (1.0, "splash", far(3)))
    r.now("a head shot, and a head bursting", 5.0, (0, "pistol_fire", {}), (0, "hit_head", {"at": near}), (1.8, "pistol_fire", {}), (1.8, "hit_head", {"at": near}), (1.8, "head_burst", {"at": near}))
    r.was("buckshot at the length of a table", (0, "shotgun", 1), (0, "enemy_hit", 0.9 * far(1.8)), (0.25, "shotgun_pump", 0.9))
    r.now("buckshot at the length of a table; then an arm gone", 6.0, (0, "shotgun_fire", {}), (0, "hit_buck", {"at": "0.2,1.2,-1.8"}), *pump(0), (2.6, "shotgun_fire", {}), (2.6, "hit_buck", {"at": "0.2,1.2,-1.8"}),
          (2.6, "limb_off", {"at": "0.4,1.2,-1.8"}), (3.4, "gib_land", {"at": "0.9,0,-2"}), *pump(2.6))
    r.was("the kick", (0, "kick", 0.9), (0, "enemy_hit", 0.8 * far(1.2)))
    r.now("the kick", 1.6, (0, "kick", {}), (0.18, "kick_hit", {"at": "0,1.2,-1.1"}))
    r.now("(new) a round into plaster, into brick, into marble, into water", 5.6, (0, "pistol_fire", {}), (0, "miss_wall", {"at": "2,1.5,-4"}), (1.4, "pistol_fire", {}), (1.4, "miss_brick", {"at": "-2,1.5,-4"}),
          (2.8, "pistol_fire", {}), (2.8, "miss_floor", {"at": "0,0,-4"}), (4.2, "pistol_fire", {}), (4.2, "miss_floor", {"at": "0,0,-4", "floor": "water"}))
    r.was("the Drowned, all three alike: idle, noticing him, about to bite, hit, dying", (0, "enemy_gurgle", 0.7 * far(3)), (1.9, "enemy_alert", far(3)), (3.2, "enemy_windup", far(1.5)), (4.2, "enemy_hit", 0.9 * far(3)), (4.7, "enemy_death", far(3)))
    for w in range(3):
        o = {"at": "0.6,1.6,-2.6", "who": w}
        v = {**o, "throat": 5 + w}
        r.now(f"{WHO[w]}: three idle groans, noticing him, the climb to the bite and the bite, hit twice, dying", 22.0, (0, "drowned_idle", v), (0.5, "drowned_move", o), (2.9, "drowned_idle", v), (3.6, "drowned_move", o), (5.8, "drowned_idle", v),
              (8.7, "drowned_alert", v), (10.9, "drowned_windup", {**v, "at": "0.3,1.6,-1.4"}), (11.75, "drowned_attack", {**v, "at": "0.2,1.6,-0.9"}), (13.4, "drowned_hurt", v), (14.8, "drowned_hurt", v), (16.4, "drowned_death", v), (17.4, "body_fall", o))
    r.now("(new) its feet: dragged over marble, over boards, through water, all three in turn; what lives in it shifting", 9.5,
          *[(k * 0.62, n, {"at": f"{0.8 - 0.1 * k:.1f},0.1,-2.4", "who": k // 4, "floor": ("marble", "wood", "water")[k // 4]}) for k in range(12) for n in ("drowned_step", *(("drowned_move",) if k % 2 == 0 else ()))])
    r.now("(new) one that has lost its legs, coming on", 4.6, *[(k * 0.75, "drowned_crawl", {"at": f"0.3,0.1,{-3 + 0.3 * k:.1f}"}) for k in range(5)], (0.9, "drowned_idle", {"at": "0.3,0.4,-2.6", "who": 0, "throat": 9}))
    r.now("(new) a body going down: marble, boards, water", 5.4, (0, "body_fall", {"at": "0.5,0.1,-2"}), (1.4, "body_fall", {"at": "0.5,0.1,-2", "floor": "wood"}), (2.8, "body_fall", {"at": "0.5,0.1,-2", "floor": "water"}))
    r.was("his steps on marble", *[(k * 0.33, "step_marble", 0.5) for k in range(6)], *[(2.4 + k * 0.23, "step_marble", 0.8) for k in range(8)])
    r.now("his steps on marble: a walk, a run", 7.2, *steps(8, 0.43, "step_walk"), *[(3.9 + t, n, h) for t, n, h in steps(11, 0.257, "step_run")])
    for floor, old in (("wood", "step_wood"), ("cobble", None), ("water", "step_water")):
        if old:
            r.was({"wood": "on boards", "water": "in water"}[floor], *[(k * 0.33, old, 0.5) for k in range(5)], *[(2.0 + k * 0.23, old, 0.8) for k in range(6)])
        place({"wood": "small", "cobble": "street", "water": "tunnel"}[floor], floor)
        r.now({"wood": "on boards", "cobble": "on wet setts, in a street", "water": "to the ankle in water"}[floor] + ": a walk, a run", 6.4, *steps(7, 0.43, "step_walk", floor == "cobble"),
              *[(3.4 + t, n, h) for t, n, h in steps(10, 0.257, "step_run", floor == "cobble")])
    place("hall", "marble")
    r.was("a dodge; the bite just missing him", (0, "dodge", 0.8), (0.9, "perfect_dodge", 0.9))
    r.now("a dodge; the bite just missing him", 3.4, (0, "dodge", {}), (0.40, "step_run", {}), (1.2, "dodge", {}), (1.25, "perfect_dodge", {}), (1.60, "step_run", {}))
    r.was("bitten", (0, "player_hurt", 1))
    r.now("bitten, twice; his breath after a run, and badly hurt; the last of him", 13.5, (0, "drowned_bite", {"at": "0,1.5,-0.3"}), (0, "player_hurt", {"throat": 1000}), (1.3, "drowned_bite", {"at": "0,1.5,-0.3"}), (1.3, "player_hurt", {"throat": 1000}),
          *[(3.0 + k * 0.62, ("breath_in", "breath_out")[k % 2], {"throat": 1000}) for k in range(4)], *[(5.8 + k * 0.95, ("breath_hurt_in", "breath_hurt_out")[k % 2], {"throat": 1000}) for k in range(4)],
          (9.9, "drowned_bite", {"at": "0,1.5,-0.3"}), (9.9, "player_death", {"throat": 1000}), (10.9, "player_fall", {}))
    r.was("a door: opened, slammed, locked", (0, "door_open", 0.55), (1.6, "door_bang", 0.7), (2.8, "door_locked", 0.8))
    r.now("a door: opened, slammed, locked; and one of them beating on it from the other side, groaning", 8.0, (0, "door_open", {"at": "0,1.2,-1"}), (1.6, "door_bang", {"at": "0,1.2,-1"}), (3.0, "door_locked", {}),
          *[(4.3 + 0.45 * k, "door_beat", {"at": "0,1.2,-1.5"}) for k in range(3)], (4.6, "drowned_idle", {"at": "0,1.6,-2.2", "who": 2, "muffle": 0.72, "throat": 20}))
    r.was("picking something up; the menu; the case; a page", (0, "pickup", 0.7), (1.4, "ui_move", 0.6), (1.6, "ui_move", 0.6), (1.9, "ui_confirm", 0.6), (2.5, "case_open", 0.7), (3.4, "paper", 0.8), (4.2, "case_close", 0.7))
    r.now("picking something up; the menu; the case; a page", 6.0, (0, "pickup", {}), (1.4, "ui_move", {}), (1.6, "ui_move", {}), (1.9, "ui_confirm", {}), (2.5, "case_open", {}), (3.6, "paper", {}), (4.5, "case_close", {}))
    for amb, what in (("amb_street_rain", "the rain in the streets"), ("amb_house", "the house at night"), ("amb_cellar", "the cellar")):
        r.mark(f"now: {what} (turn it up)")
        r.say(0, f"ambience {amb} 1.0")
        r.t += 6.0
    r.say(0, "ambience - 0")
    r.t += 0.6


def fight(r: Reel):
    """The hall, one night: something at the door, something else behind it."""
    r.mark("a fight in the hall: the office worker, then the woman, then Pieter")
    m, e, p = ({"who": 0, "owner": 1, "throat": 1}, {"who": 1, "owner": 2, "throat": 2}, {"who": 2, "owner": 3, "throat": 3})

    def at(x, z, y=1.6):
        return {"at": f"{x:.2f},{y},{z:.2f}"}

    def go(t0, t1, who, x, z0, z1, gap=0.56):      # it comes on, a step at a time
        n = int((t1 - t0) / gap)
        for k in range(n + 1):
            u = k / max(n, 1)
            z = z0 + (z1 - z0) * u
            r.say(t0 + k * gap, f"move {who['owner']} {x:.2f} 1.6 {z:.2f} 0")
            r.play(t0 + k * gap, "drowned_step", **at(x + 0.1 * (-1) ** k, z, 0.1), who=who["who"])
            if k % 2 == 0:
                r.play(t0 + k * gap, "drowned_move", **at(x, z, 1.2), who=who["who"])
    r.say(0, "listen 0 1.6 0 1 0 0")
    r.say(0, "place hall marble")
    r.say(0, "ambience amb_house 1.0")
    ev = [*steps(7, 0.43, "step_walk"), (1.5, "drowned_idle", {**m, **at(-0.4, -6), "muffle": 0.72})]
    ev += [(3.5 + 0.45 * k, "door_beat", at(-0.3, -5, 1.2)) for k in range(3)]
    ev += [(4.9, "door_open", at(-0.3, -5, 1.2)), (5.0, "drowned_alert", {**m, **at(-0.3, -5)}), (5.3, "gun_up", {}), (5.9, "trigger_slack", {})]
    ev += [(6.1, "pistol_fire", {}), (6.1, "hit_flesh", at(-0.3, -4.2, 1.2)), (6.1, "drowned_hurt", {**m, **at(-0.3, -4.2)}), (6.3, "trigger_reset", {}), *brass(6.1)]
    ev += [(6.75, "pistol_fire", {}), (6.75, "miss_wall", at(0.8, -6, 1.5)), *brass(6.75), (7.35, "pistol_fire", {}), (7.35, "hit_flesh", at(-0.3, -3.4, 1.2)), *brass(7.35)]
    ev += [(8.0, "drowned_windup", {**m, **at(-0.2, -1.5)}), (8.72, "dodge", {}), (8.85, "drowned_attack", {**m, **at(-0.1, -0.9)}), (8.87, "perfect_dodge", {}), (9.12, "step_run", {})]
    ev += [(9.75, "pistol_fire", {}), (9.75, "hit_head", at(-0.9, -1.4)), (9.75, "head_burst", at(-0.9, -1.4)), *brass(9.75), (10.65, "body_fall", {**at(-1.0, -1.8, 0.1), "who": 0})]
    ev += [(10.9, "drowned_alert", {**e, **at(1.6, -5.5)}), *[(11.3 + t, n, h) for t, n, h in steps(7, 0.257, "step_run")], (12.3, "weapon_switch", {}), (13.1, "breath_out", {"throat": 1000}), (13.2, "gun_up", {})]
    ev += [(14.0, "drowned_windup", {**e, **at(0.5, -1.6)}), (14.55, "shotgun_fire", {}), (14.55, "hit_buck", at(0.5, -1.6, 1.0)), (14.55, "limb_off", at(0.6, -1.6, 0.6)), (14.62, "drowned_hurt", {**e, **at(0.6, -2.0)}), *pump(14.55),
           (15.35, "body_fall", {**at(0.7, -2.6, 0.1), "who": 1}), (15.5, "gib_land", at(1.4, -3, 0))]
    ev += [(16.5 + 0.7 * k, "drowned_crawl", at(0.7, -2.6 + 0.35 * k, 0.1)) for k in range(3)] + [(16.8, "drowned_idle", {**e, **at(0.7, -2.4, 0.4)})]
    ev += [(18.4, "shotgun_fire", {}), (18.4, "hit_buck", at(0.7, -1.6, 0.4)), (18.4, "drowned_death", {**e, **at(0.7, -1.6, 0.4)}), *pump(18.4)]
    ev += [(19.9, "drowned_alert", {**p, **at(-1.2, -5)}), (21.7, "drowned_windup", {**p, **at(-0.3, -1.4)}), (22.0, "shotgun_dry", {}), (22.55, "drowned_attack", {**p, **at(-0.1, -0.8)}), (22.55, "drowned_bite", at(0, -0.4)),
           (22.55, "player_hurt", {"throat": 1000}), (23.0, "step_run", {}), (23.5, "kick", {}), (23.68, "kick_hit", at(-0.2, -1.1, 1.2)), (23.72, "drowned_hurt", {**p, **at(-0.3, -1.4)}), (24.4, "body_fall", {**at(-0.4, -2, 0.1), "who": 2}),
           (24.75, "shell_push", {}), (24.78, "shell_insert", {}), (25.05, "pump_slide", {}), (25.14, "pump_back", {}), (25.22, "pump_slide", {}), (25.30, "pump_home", {})]
    ev += [(26.1, "shotgun_fire", {}), (26.1, "hit_buck", at(-0.4, -1.8, 0.4)), (26.1, "head_burst", at(-0.4, -1.8, 0.3)), *pump(26.1)]
    ev += [(27.7 + 0.95 * k, ("breath_hurt_in", "breath_hurt_out")[k % 2], {"throat": 1000}) for k in range(3)]
    for t, n, h in ev:
        r.play(t, n, **h)
    go(5.4, 7.9, m, -0.3, -4.9, -1.7)
    go(12.0, 13.9, e, 0.6, -4.6, -1.7)
    go(20.2, 21.6, p, -0.5, -3.6, -1.6, 0.7)
    r.t += 30.5


def render(r: Reel, mixer: str, out: Path, kbps: int):
    script = out.with_suffix(".script")
    script.write_text("\n".join(f"{t:.4f} {w}" for t, w in sorted(r.lines, key=lambda x: x[0])) + f"\n{r.t:.3f} quiet 0.3\n")
    wav = out.with_suffix(".wav")
    print(subprocess.run([mixer, str(AUDIO), str(script), str(wav), "1.0"], capture_output=True, text=True, check=True).stdout.strip())
    x, sr = dsp.read_wav(wav)
    for at, y in r.old:
        i = int(at * sr)
        y = y[:len(x) - i]
        x[i:i + len(y)] += y[:, None]
    x = np.clip(x, -1, 1)
    raw = (x * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(sr), "-ac", "2", "-i", "-", "-c:a", "libmp3lame", "-b:a", f"{kbps}k", str(out)], input=raw, check=True)
    if r.index:
        out.with_suffix(".txt").write_text("\n".join(f"{int(t // 60)}:{t % 60:04.1f}  {w}" for t, w in r.index) + "\n")
    wav.unlink()
    script.unlink()
    print(f"[reel] {out} {len(x) / sr:.0f} s, {out.stat().st_size / 1e6:.1f} MB")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mixer", required=True)
    p.add_argument("--before", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    f = Reel(a.before)
    fight(f)
    render(f, a.mixer, out / "sound_fight.mp3", 192)
    r = Reel(a.before)
    reel(r)
    fight(r)
    render(r, a.mixer, out / "sound_reel.mp3", 160)


if __name__ == "__main__":
    main()
