# damned_waters/tools/dev/play_keys.py
"""Purpose: play the game with a real keyboard: start it on a virtual screen, press real X11 keys
(xdotool) and watch what he does (DW_PLAY_TRACE). For bugs a player reports that the engine's own
tests, which hold an exact stick, walk straight past.

ELI5: a ghost at the keyboard. It can only press W, A, S, D, E and Shift, and it can only see where
he is on the screen, like you.

  python3 tools/dev/play_keys.py --game <build>/damned_waters --plan parlour_door
  python3 tools/dev/play_keys.py --game <build>/damned_waters --tour <pictures>/
  python3 tools/dev/play_keys.py --game <build>/damned_waters --room voorkamer --keys "d:1.0 d+e:0.1 d:2"

Libraries: only the standard library, plus the programs xdotool and Xvfb.
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

KEYS = {"w": (0, 1), "s": (0, -1), "a": (-1, 0), "d": (1, 0)}
COMPASS = {k: v for k, v in (("w", (0, 1)), ("w+d", (1, 1)), ("d", (1, 0)), ("d+s", (1, -1)),
                             ("s", (0, -1)), ("a+s", (-1, -1)), ("a", (-1, 0)), ("a+w", (-1, 1)))}


@dataclass(frozen=True)
class Frame:
    """One line of the game's trace."""
    t: float
    room: str
    shot: str
    x: float
    z: float
    yaw: float
    cam: tuple[float, float]
    door: float      # the nearest door's angle (radians)
    door_off: float  # how far off it is (m)
    text: bool       # a line of text or the case is open

    @staticmethod
    def parse(line: str) -> "Frame | None":
        p = line.split()
        if len(p) != 11:
            return None
        return Frame(float(p[0]), p[1], p[2], float(p[3]), float(p[4]), float(p[5]),
                     (float(p[6]), float(p[7])), float(p[8]), float(p[9]), p[10] == "1")


def chord_for(cam: tuple[float, float], dx: float, dz: float) -> str:
    """The keys a player presses to go (dx, dz) as this picture shows it: the nearest of eight."""
    n = math.hypot(*cam) or 1.0
    fx, fz = cam[0] / n, cam[1] / n
    sx, sy = dx * -fz + dz * fx, dx * fx + dz * fz      # (screen right, screen up)
    a = math.atan2(sy, sx)
    return max(COMPASS, key=lambda k: math.cos(a - math.atan2(COMPASS[k][1], COMPASS[k][0])))


class Session:
    """The game on its own virtual screen, and the keys held on it."""

    def __init__(self, game: str, room: str | None, display: int, extra_env: dict[str, str] | None = None):
        self.dir = Path(tempfile.mkdtemp(prefix="play_keys_"))
        self.trace = self.dir / "trace.txt"
        self.display = f":{display}"
        self.held: set[str] = set()
        self.env = {**os.environ, "DISPLAY": self.display, "DW_PLAY_TRACE": str(self.trace), **(extra_env or {})}
        self.x = subprocess.Popen(["Xvfb", self.display, "-screen", "0", "1280x720x24", "-nolisten", "tcp"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.0)
        cmd = [game] + (["--room", room] if room else [])
        self.game = subprocess.Popen(cmd, env=self.env, stdout=open(self.dir / "game.log", "w"), stderr=subprocess.STDOUT)
        self._wait_first_frame()
        self._do("mousemove", "640", "360")
        wid = subprocess.run(["xdotool", "search", "--name", "Damned Waters"], env=self.env, capture_output=True, text=True).stdout.split()
        if wid:
            self._do("windowfocus", "--sync", wid[-1])

    def _wait_first_frame(self) -> None:
        for _ in range(600):
            if self.trace.exists() and self.trace.stat().st_size > 200:
                return
            if self.game.poll() is not None:
                raise RuntimeError(f"the game stopped: see {self.dir / 'game.log'}")
            time.sleep(0.1)
        raise RuntimeError("the game never drew a frame")

    def _do(self, *args: str) -> None:
        subprocess.run(["xdotool", *args], env=self.env, check=True)

    def tap(self, key: str) -> None:
        """Press a key as a finger does: down for a tenth of a second (at least two of the game's
        frames, or a slow machine never sees it)."""
        self._do("keydown", key)
        self.play(0.11)
        self._do("keyup", key)

    def now(self) -> Frame:
        with open(self.trace, "rb") as f:
            f.seek(max(0, self.trace.stat().st_size - 600))
            lines = f.read().decode(errors="replace").split("\n")
        for line in reversed(lines[:-1]):   # (the last may be half written)
            fr = Frame.parse(line)
            if fr:
                return fr
        raise RuntimeError("no trace")

    def hold(self, chord: str, new_first: bool = True) -> None:
        """Hold exactly these keys. new_first: the new key goes down before the old one comes up, as
        fingers do (so the stick is never at rest between them)."""
        want = {k for k in chord.split("+") if k}
        downs, ups = sorted(want - self.held), sorted(self.held - want)
        for kind, keys in (("keydown", downs), ("keyup", ups)) if new_first else (("keyup", ups), ("keydown", downs)):
            for k in keys:
                self._do(kind, {"shift": "Shift_L", "ctrl": "Control_L"}.get(k, k))
        self.held = want

    def play(self, seconds: float) -> Frame:
        """Let that much of the game's own time go by (a slow machine runs it slower)."""
        end = self.now().t + seconds
        while (f := self.now()).t < end:
            if self.game.poll() is not None:
                raise RuntimeError("the game stopped")
            time.sleep(0.01)
        return f

    def picture(self, path: str) -> None:
        subprocess.run(["import", "-window", "root", path], env=self.env, check=True)

    def frames(self) -> list[Frame]:
        return [f for f in map(Frame.parse, self.trace.read_text().splitlines()) if f]

    def close(self) -> None:
        for p in (self.game, self.x):
            p.terminate()
            p.wait(timeout=20)


def run_script(s: Session, script: str) -> None:
    """"d:1.0 d+e:0.1 d:2": hold D a second, D and E a tenth, D two more."""
    for step in script.split():
        chord, secs = step.split(":")
        s.hold("" if chord == "-" else chord)
        s.play(float(secs))
    s.hold("")


def to_door(s: Session, door: tuple[float, float], beyond: tuple[float, float], target_room: str, *, run: bool, press: str,
            react: float, limit: float = 9.0) -> bool:
    """Walk to a door and through it as a person does: aim at it by the picture on the screen, and
    change keys only a moment (react) after the picture changes.
    press: "none" (just walks into it), "near" (E as he reaches it, keys still held), "stop" (lets go,
    presses E, then walks on), "mash" (E four times a second while pushing on)."""
    t0 = s.now().t
    seen, shown, shown_at, pressed, last_e = None, None, 0.0, False, -9.0
    while (f := s.now()).t - t0 < limit:
        if f.room == target_room:
            s.hold("")
            return True
        if f.text:              # something popped up in his face: shut it
            s.hold("")
            s.tap("Escape")
            s.play(0.2)
            continue
        view = (f.room, f.shot)
        if view != shown:
            shown, shown_at = view, f.t
        if seen is None or (view != seen and f.t - shown_at >= react):   # the picture changed: it takes him a moment to see it
            seen, cam = view, f.cam
        off = math.hypot(door[0] - f.x, door[1] - f.z)
        at = beyond if off < 0.45 else door
        chord = chord_for(cam, at[0] - f.x, at[1] - f.z)
        s.hold(chord + ("+shift" if run else ""))
        if press == "near" and off < 0.75 and not pressed:
            s.tap("e")
            pressed = True
        elif press == "stop" and off < 0.75 and not pressed:
            s.hold("")
            s.play(0.15)
            s.tap("e")
            s.play(0.6)
            pressed = True
        elif press == "mash" and off < 0.9 and f.t - last_e > 0.25:
            s.tap("e")
            last_e = f.t
        time.sleep(0.02)
    s.hold("")
    return False


def tour(s: Session, stops: list[tuple[str, float, float]], react: float, shots: Path | None, limit: float = 12.0) -> bool:
    """Walk from stop to stop (room, x, z in the house's metres), pressing E at nothing: doors on the
    way open because he walks into them. A picture of the screen at each stop."""
    for n, (room, x, z) in enumerate(stops):
        t0, seen, shown, shown_at, cam = s.now().t, None, None, 0.0, (0.0, 1.0)
        while (f := s.now()).t - t0 < limit:
            if f.room == room and math.hypot(x - f.x, z - f.z) < 0.3:
                break
            view = (f.room, f.shot)
            if view != shown:
                shown, shown_at = view, f.t
            if seen is None or (view != seen and f.t - shown_at >= react):
                seen, cam = view, f.cam
            s.hold(chord_for(cam, x - f.x, z - f.z))
            time.sleep(0.02)
        else:
            s.hold("")
            print(f"STUCK on the way to stop {n} ({room} {x},{z}): {s.now()}")
            return False
        s.hold("")
        f = s.now()
        print(f"stop {n}: {f.room}/{f.shot} at {f.x:.2f},{f.z:.2f} after {f.t - t0:.1f} s", flush=True)
        if shots:
            s.play(0.3)
            s.picture(str(shots / f"tour_{n}.png"))
    return True


# From New Game's spot in the hall, into the parlour by its door, round the armchairs to the writing
# desk, back out by the same door and up the hall.
HOUSE_TOUR = [("gang", 0.75, 8.17), ("voorkamer", -1.0, 8.17), ("voorkamer", -2.6, 8.4), ("voorkamer", -2.6, 4.6),
              ("voorkamer", -2.6, 8.4), ("voorkamer", -1.0, 8.17), ("gang", 0.75, 8.17), ("gang", 1.05, 6.2)]


# The doors a player complained about: where he starts (the room's spawn), the doorway, the far side.
PLANS = {
    "parlour_door": dict(room="voorkamer", door=(-0.15, 8.17), beyond=(0.9, 8.17), to="gang"),
    "hall_to_parlour": dict(room="gang", door=(-0.15, 8.17), beyond=(-1.4, 8.17), to="voorkamer"),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True)
    ap.add_argument("--plan", choices=sorted(PLANS))
    ap.add_argument("--room")
    ap.add_argument("--gait", choices=("walk", "run", "both"), default="both")
    ap.add_argument("--keys", help='a script, e.g. "d:1.0 d+e:0.1 d:2"')
    ap.add_argument("--display", type=int, default=81)
    ap.add_argument("--png", help="a picture of the screen at the end")
    ap.add_argument("--tour", metavar="DIR", help="walk the canal house's front rooms, a picture at each stop into DIR")
    a = ap.parse_args()
    if a.tour:
        Path(a.tour).mkdir(parents=True, exist_ok=True)
        s = Session(a.game, "gang", a.display)
        try:
            return 0 if tour(s, HOUSE_TOUR, 0.35, Path(a.tour)) else 1
        finally:
            s.close()
    if a.keys:
        s = Session(a.game, a.room, a.display)
        try:
            run_script(s, a.keys)
            if a.png:
                s.picture(a.png)
            last = None
            for f in s.frames():
                if last is None or f.room != last.room or f.shot != last.shot or f.t - last.t > 0.25:
                    print(f"{f.t:6.2f} {f.room}/{f.shot:8} {f.x:6.2f},{f.z:6.2f} yaw {f.yaw:5.0f} door {f.door:+.2f} ({f.door_off:.2f} m)")
                    last = f
        finally:
            s.close()
        return 0
    plan = PLANS[a.plan]
    fails = 0
    for run in (False, True) if a.gait == "both" else (a.gait == "run",):
        for press in ("none", "near", "stop", "mash"):
            s = Session(a.game, plan["room"], a.display)
            try:
                f0 = s.now()
                ok = to_door(s, plan["door"], plan["beyond"], plan["to"], run=run, press=press, react=0.35)
                f1, cuts = s.now(), 0
                fr = [f for f in s.frames() if f.t >= f0.t]
                cuts = sum(1 for p, q in zip(fr, fr[1:]) if (p.room, p.shot) != (q.room, q.shot))
                fails += not ok
                print(f"{'THROUGH' if ok else 'STUCK  '} {'run ' if run else 'walk'} E: {press:5} {f1.t - f0.t:4.1f} s, {cuts} cuts, "
                      f"ends in {f1.room}/{f1.shot} at {f1.x:.2f},{f1.z:.2f}, door {f1.door:+.2f}", flush=True)
            finally:
                s.close()
    print(f"{fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
