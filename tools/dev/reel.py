#!/usr/bin/env python3
# damned_waters/tools/dev/reel.py
"""Purpose: short films for phones, out of the game itself, with its own sound. The bot that tests the route plays; the best
seconds are found by what could be seen to happen in them (kills, blasts, how many were in the picture with him), and played again with the camera running.

    python3 tools/dev/reel.py station_noord boss.mp4 --spawn from_metro --secs 18            the best 18 seconds from there on
    python3 tools/dev/reel.py metro_centraal boss.mp4 --at 12 --secs 20 --size 1920x1080     those seconds, wide

9:16 (1080x1920) unless asked. Needs the built game and dw_mixdown (DW_BUILD, default build/linux), ffmpeg and xvfb. A second of film
takes about a minute without a graphics card.

ELI5: the friend who films the match, watches it back, and only posts the goals.
"""
import argparse
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = Path(os.environ.get("DW_BUILD", ROOT / "build/linux"))


def read_marks(text):
    """A dict a second of the bot's run, from what DW_ROUTE_MARKS wrote."""
    out = []
    for line in text.splitlines():
        m = re.match(r"(\d+) (\S+) (\S+) kills (\d+) hp (-?\d+) near (\d+) .*shown (\d+) bottles (\d+)", line)
        if m:
            out.append({"t": int(m[1]), "room": m[2], "kills": int(m[4]), "hp": int(m[5]), "shown": int(m[7]), "blown": int(m[8])})
    return out


def best(marks, secs):
    """The second to start at: the window with the most in it. Dying ends a clip, so a window he dies in counts for little."""
    def worth(i):
        w = marks[i:i + secs]
        kills = sum(max(0, b["kills"] - a["kills"]) for a, b in zip(w, w[1:]) if a["shown"] or b["shown"])      # (one that nobody sees is no kill)
        blown = max(0, w[-1]["blown"] - w[0]["blown"])
        late = sum(b["kills"] > a["kills"] for a, b in zip(w[-4:], w[-3:]))         # (it should end on something)
        return (kills * 2 + blown * 5 + 4 * sum(m["shown"] > 0 for m in w) / secs + sum(m["shown"] for m in w) / secs + late) * (0.2 if min(m["hp"] for m in w) <= 0 else 1)
    return marks[max(range(max(1, len(marks) - secs + 1)), key=worth)]["t"]


def play(env, size, log, limit):
    cmd = ["xvfb-run", "-a", "-s", "-screen 0 1920x1920x24", str(BUILD / "damned_waters"), "--size", size, "--routetest", str(log)]
    try:
        subprocess.run(cmd, env={**os.environ, "DW_ROOT": str(ROOT), **env}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=limit, check=False)
    except subprocess.TimeoutExpired:
        pass


def main():
    p = argparse.ArgumentParser()
    p.add_argument("room")
    p.add_argument("out")
    p.add_argument("--spawn", default="")
    p.add_argument("--secs", type=int, default=18)
    p.add_argument("--size", default="1080x1920")
    p.add_argument("--at", type=int, default=-1, help="start here instead of at the best seconds")
    p.add_argument("--look", type=int, default=60, help="s of real time to let the bot play while looking for them")
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        who = {"DW_ROUTE_FROM": a.room, "DW_ROUTE_SPAWN": a.spawn}
        at = a.at
        if at < 0:
            play({**who, "DW_ROUTE_MARKS": str(tmp / "marks")}, "640x360", tmp / "route", a.look)
            at = best(read_marks((tmp / "marks").read_text()), a.secs)
        print(f"[reel] {a.room}: {a.secs} s from {at} s", flush=True)
        play({**who, "DW_REEL": f"{at},{at + a.secs},{tmp / 'film.mp4'}", "DW_SOUND_LOG": str(tmp / "sound")}, a.size, tmp / "route", 7200)
        subprocess.run([str(BUILD / "dw_mixdown"), str(ROOT / "game/assets/audio"), str(tmp / "sound"), str(tmp / "sound.wav"), "0.5"], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp / "film.mp4"), "-ss", str(at), "-i", str(tmp / "sound.wav"), "-t", str(a.secs), "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1", "-ar", "48000", "-movflags", "+faststart", a.out], check=True)
    print("[reel]", a.out)


if __name__ == "__main__":
    main()
