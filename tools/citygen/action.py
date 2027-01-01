#!/usr/bin/env python3
# damned_waters/tools/citygen/action.py
"""Purpose: who attacks him, where, and what he finds to fight them with. PLAN says it per room; place() picks the exact spots
(floor he can reach, in the camera's picture, clear of doorways) and keeps them in action_spots.json; apply() is the last pass
over every room and writes them into its file.

    python3 tools/citygen/action.py [room ...]      pick the spots again (after a layout or the plan changed), then build_city.py

ELI5: PLAN is the set list, action_spots.json the tape on the stage that says where everyone stands.
"""
import json
import math
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPOTS = HERE / "action_spots.json"
KINDS = {"w": "verdronkene", "l": "loper", "r": "reus", "p": "grachtenvorst"}      # walker, runner, giant, the Canal Prince
MOST = 40                                                                          # Drowned on one storey (dw/fights.hpp)


def wave(who, left=0, after=0.0):
    """One wave: "wwl" is two walkers and a runner. It comes `after` seconds after no more than `left` still stand."""
    return {"left": left, "after": after, "who": [KINDS[c] for c in who]}


def fight(view, *waves, flag="", holds=(), says=""):
    """Waves that begin when he steps into this view's part of the floor (and, with a flag, once that is so). `holds`: what he
    can't use until it's over, and what he `says` to that."""
    return {"view": view, "waves": list(waves), "flag": flag, "holds": list(holds), "says": says}


# Per room: "roam": the ones already about, "lie": the ones who get up; "fights"; "gas": a view per bottle; "find": what lies about.
PLAN = {
    "voorkamer": dict(fights=[fight("*", wave("w", after=1.2), wave("w", 1, 3.0), flag="voorkamer/shotgun")], find=["shells 6"]),
    "gang": dict(fights=[fight("*", wave("l", after=6.0))]),
    "bibliotheek": dict(find=["shells 6"]),
    "herengracht": dict(roam="ww", fights=[fight("b", wave("ww", after=0.4), wave("ll", 1, 1.0))], gas="bc", find=["rounds 20", "shells 6"]),
    "kelder": dict(roam="l", find=["rounds 15"]),
    "souterrain": dict(fights=[fight("*", wave("w", after=3.0))]),
    "waterpoort": dict(find=["shells 4"]),
    "thorbeckeplein": dict(roam="ww", lie="w", fights=[fight("c", wave("www", after=0.3), wave("ll", 1, 0.8)), fight("e", wave("lll", after=0.3))],
                           gas="bce", find=["rounds 30", "shells 8", "aid"]),
    "rembrandtplein": dict(roam="wwwl", lie="w", fights=[fight("c", wave("wwww", after=0.2), wave("lll", 1, 0.8), wave("rll", 1, 1.5))],
                           gas="abccd", find=["rounds 30", "rounds 30", "shells 10", "shells 8", "aid", "dressing"]),
    "reguliersbreestraat": dict(roam="ww", lie="w", fights=[fight("e", wave("lll", after=0.3), wave("ww", 1, 0.8))], gas="bce", find=["rounds 30", "shells 8", "aid"]),
    "bioscoop": dict(roam="w", fights=[fight("a", wave("ww", after=0.5), wave("ll", 1, 0.8))], find=["shells 8", "rounds 20"]),
    "apotheek": dict(find=["rounds 15"]),
    "muntplein": dict(roam="ww", lie="w", fights=[fight("c", wave("www", after=0.2), wave("lll", 1, 0.8), wave("rl", 1, 1.5))],
                      gas="acc", find=["rounds 30", "shells 10", "rounds 20", "aid"]),
    "bloemenmarkt": dict(roam="w", lie="w", fights=[fight("d", wave("lll", after=0.3))], gas="bd", find=["rounds 30", "shells 8"]),
    "bloemenkraam": dict(find=["rounds 15"]),
    "rokin_zuid": dict(roam="www", lie="w", fights=[fight("e", wave("www", after=0.3), wave("lll", 1, 0.8))], gas="bef", find=["rounds 30", "shells 8", "aid", "shells 8"]),
    "hotel_lobby": dict(roam="w", fights=[fight("*", wave("ll", after=2.0))], find=["rounds 20", "shells 6"]),
    "rokin_noord": dict(roam="ww", lie="ww", fights=[fight("b", wave("www", after=0.3), wave("rl", 1, 1.0)), fight("f", wave("lll", after=0.3))],
                        gas="bcf", find=["rounds 30", "shells 10", "rounds 20", "aid"]),
    "politiepost": dict(fights=[fight("*", wave("ww", after=2.0))]),
    "metro_rokin": dict(fights=[fight("*", wave("www", after=1.5))], find=["rounds 20", "shells 6"]),
    "kalverstraat": dict(roam="www", lie="ww", fights=[fight("c", wave("www", after=0.3), wave("ll", 1, 0.8)), fight("g", wave("llll", after=0.3))],
                         gas="cdgh", find=["rounds 30", "rounds 30", "shells 10", "shells 8", "aid"]),
    "kalverstraat_noord": dict(roam="w", fights=[fight("c", wave("www", after=0.3), wave("ll", 1, 0.8))], gas="bc", find=["rounds 20", "shells 8"]),
    "kalversteeg": dict(roam="l", find=["shells 4"]),
    "wapenhandel": dict(fights=[fight("*", wave("ww", after=3.0), wave("ll", 1, 1.0))], find=["shells 10", "rounds 30"]),
    "drogist": dict(find=["rounds 10"]),
    "juwelier": dict(find=["shells 6"]),
    "dam": dict(roam="www", lie="ww", fights=[fight("b", wave("wwww", after=0.2), wave("lll", 1, 0.8), wave("rl", 1, 1.5)), fight("f", wave("llll", after=0.3))],
                gas="bbhkf", find=["rounds 30", "rounds 30", "rounds 30", "shells 10", "shells 10", "aid", "dressing"]),
    "nieuwe_kerk": dict(lie="w", fights=[fight("a", wave("www", after=0.5))], find=["rounds 20", "shells 8"]),
    "warenhuis": dict(roam="ww", fights=[fight("a", wave("lll", after=0.3), wave("ww", 1, 0.8))], gas="ab", find=["rounds 30", "shells 10", "aid"]),
    "beveiliging": dict(find=["shells 10"]),
    "damrak_zuid": dict(roam="ww", lie="w", fights=[fight("c", wave("www", after=0.3), wave("lll", 1, 0.8))], gas="bcd", find=["rounds 30", "shells 10", "aid"]),
    "damrak_noord": dict(roam="ww", lie="w", fights=[fight("b", wave("www", after=0.3), wave("lll", 1, 0.8), wave("r", 1, 1.0))],
                         gas="bbd", find=["rounds 30", "rounds 30", "shells 10", "aid"]),
    "beurs_zaal": dict(lie="ww", fights=[fight("b", wave("wwww", after=0.3), wave("lll", 1, 0.8))], gas="bc", find=["shells 10", "shells 8"]),
    "hotel_bar": dict(fights=[fight("*", wave("ll", after=2.0))], find=["shells 6"]),
    "rondvaartboot": dict(roam="w", find=["rounds 15", "shells 6"]),
    "souvenirwinkel": dict(find=["rounds 15"]),
    "magazijn": dict(find=["shells 8"]),
    "wisselkantoor": dict(find=["shells 6"]),
    "stationsplein": dict(roam="www", lie="ww", fights=[fight("b", wave("wwwww", after=0.2), wave("lll", 1, 0.8), wave("rrl", 1, 1.5))],
                          gas="iibbe", find=["rounds 30", "rounds 30", "rounds 30", "shells 10", "shells 10", "aid", "dressing"]),
    "centraal_hal": dict(roam="w", lie="ww", fights=[fight("a", wave("wwww", after=0.3), wave("lll", 1, 0.8), wave("r", 1, 1.0))], gas="aaf", find=["rounds 30", "shells 10", "rounds 20", "aid"]),
    "metro_centraal": dict(fights=[fight("a", wave("p", after=0.6), wave("lll", 1, 11.0), wave("www", 1, 11.0), wave("lll", 1, 11.0), holds=["board_train_4"], says="Not with that thing on the platform. It would be in the carriage before the doors shut.")],
                           gas="abbcc", find=["rounds 30", "rounds 30", "shells 10", "shells 10", "shells 10", "aid", "aid"]),
    "station_noord": dict(lie="ww", fights=[fight("a", wave("wwww", after=0.5), wave("lll", 1, 0.8), wave("rww", 1, 1.2), wave("lll", 1, 1.0), wave("rlll", 1, 1.5), holds=["the_end"], says="They're still coming. Not yet.")],
                          gas="caab", find=["rounds 30", "rounds 30", "shells 10", "shells 10", "aid", "dressing"]),
}
ITEMS = {"rounds": "handgun_ammo", "shells": "shotgun_shells", "aid": "first_aid", "dressing": "med_small"}


def crowd(room):
    """How many Drowned PLAN adds to a room, the ones in its fights among them."""
    p = PLAN.get(room, {})
    return len(p.get("roam", "")) + len(p.get("lie", "")) + sum(len(w["who"]) for f in p.get("fights", []) for w in f["waves"])


def apply(spec, spots=None):
    """The last pass over a room. Takes its own work away first, so that run twice it's there once."""
    spots = (spots if spots is not None else json.loads(SPOTS.read_text(encoding="utf-8"))).get(spec["id"], {})
    spec["enemies"] = [e for e in spec["enemies"] if e.get("by") != "action" and e["kind"] != KINDS["p"]] + [dict(e, by="action") for e in spots.get("enemies", [])]
    spec["interactables"] = [i for i in spec["interactables"] if i.get("by") != "action"] + [dict(i, by="action") for i in spots.get("find", [])]
    for k in ("fights", "gas"):
        spec.pop(k, None)
        if spots.get(k):
            spec[k] = spots[k]
    return spec


# ── Picking the spots ────────────────────────────────────────────────────────────────
def _view(made, view):
    b = made["bounds"]
    return next((s["zone"] for s in made["shots"] if s["id"] == view), {"min": [b["min"][0], b["min"][-1]], "max": [b["max"][0], b["max"][-1]]})


class Floor:
    """The floor of a room he can reach, with what each spot is like."""

    def __init__(self, room):
        sys.path[:0] = [str(HERE / "tests"), str(HERE), str(HERE.parent / "dev")]
        import by_hand  # noqa: F401  (every room's maker)
        import canal_house
        import hidden
        import standard
        import walked
        spec = json.loads((canal_house.ROOMS / f"{room}.json").read_text(encoding="utf-8"))
        self.walk = walked.Walk(room, next(iter(spec["spawns"])))
        self.made, self.taken, self.framed = self.walk.made, [], walked.framed
        self.step, self.hidden, reach = walked.STEP, hidden, self.made.get("render", {}).get("reach", self.made.get("reach", 30.0))
        self.depths = {s["id"]: standard.depths(standard.PLATES / room, s["id"], reach) for s in self.made["shots"]}
        self.cells = sorted((i * self.step, j * self.step) for i, j in self.walk.way)
        self.doors = [(s["pos"][0], s["pos"][2]) for s in self.made["spawns"].values()]
        self.things = [(i["pos"][0], i["pos"][2]) for i in self.made["interactables"] if i.get("by") != "action"]
        self.others = [(e["pos"][0], e["pos"][2]) for e in self.made["enemies"] if e.get("by") != "action"]
        self.dead = [(d["pos"][0], d["pos"][2]) for d in self.made.get("dead", [])]
        self.small = [(p["pos"][0], p["pos"][2]) for p in self.made["props"] if not p.get("size") and p.get("pos") and p["pos"][1] < 1.5]
        self.wide = min(self.made["bounds"]["max"][0], self.made["bounds"]["max"][-1])

    def roomy(self, x, z, r):
        """Whether a body could stand anywhere within r of here."""
        return all(self.walk.free(x + r * math.cos(a), z + r * math.sin(a)) for a in (k * math.pi / 4 for k in range(8)))

    def seen(self, x, z, low):
        """Whether the camera that has this spot shows it: by the frame's edge and by what's drawn in front."""
        cams = [c for c in self.walk.cameras(x, z) if self.framed(c, x, z)]
        if not cams:
            return False
        cam = max(cams, key=lambda c: c.get("priority", 1))
        d = self.depths.get(cam["id"])
        if d is None:
            return True
        kept, self.hidden.HEIGHTS = self.hidden.HEIGHTS, (0.15, 0.3) if low else (0.5, 0.9, 1.3, 1.65)
        part = self.hidden.seen_part(cam, d, x, z)
        self.hidden.HEIGHTS = kept
        return part >= 0.75

    def lens(self, x, z):
        """How far the camera that shows this spot stands from it."""
        cams = [c for c in self.walk.cameras(x, z) if self.framed(c, x, z)]
        return min((math.dist((c["pos"][0], c["pos"][2]), (x, z)) for c in cams), default=0.0)

    def spot(self, zone, doors, apart, roomy, low=False, keep=(), off=0.0):
        """A spot in this zone: far from the doorways, apart from what's there, as spread out as it goes."""
        (x0, z0), (x1, z1) = zone["min"], zone["max"]
        here = [c for c in self.cells if x0 + 0.3 < c[0] < x1 - 0.3 and z0 + 0.3 < c[1] < z1 - 0.3]
        rng = random.Random(f"{self.made['id']}{len(self.taken)}{zone}")
        for ease in (1.0, 0.7, 0.45, 0.25, 0.1):
            good = [c for c in here if all(math.dist(c, d) > doors * ease for d in self.doors) and all(math.dist(c, t) > apart * ease for t in [*self.taken, *self.others, *self.things, *keep])]
            good = rng.sample(good, min(len(good), 400))
            good = [c for c in good if self.roomy(*c, roomy * (1 if ease > 0.3 else 0.5)) and (ease < 0.2 or self.seen(*c, low))]
            good = [c for c in good if off == 0 or self.lens(*c) > off]
            if good:
                best = max(good, key=lambda c: min([math.dist(c, t) for t in [*self.taken, *self.others]] or [0]) * rng.uniform(0.7, 1.0))
                self.taken.append(best)
                return [round(v, 2) for v in best]
        return None


def place(room):
    plan, floor = PLAN[room], Floor(room)
    out, all_over, far = {}, _view(floor.made, "*"), min(8.0, floor.wide * 0.5)
    who = []
    for n, (c, lying) in enumerate([(c, False) for c in plan.get("roam", "")] + [(c, True) for c in plan.get("lie", "")]):
        at = floor.spot(all_over, far, 4.0 if floor.wide > 8 else 1.6, 0.3, keep=floor.dead)
        if at is None:
            raise SystemExit(f"{room}: no floor left for a {KINDS[c]}")
        who.append({"id": f"meer_{n}", "kind": KINDS[c], "pos": [at[0], 0.0, at[1]], "yaw": (n * 137) % 360, **({"lying": True} if lying else {})})
    fights = []
    for n, f in enumerate(plan.get("fights", [])):
        z = _view(floor.made, f["view"])
        fights.append({"id": f"f{n}", "zone": [z["min"][0], z["min"][1], z["max"][0], z["max"][1]], **({"flag": f["flag"]} if f["flag"] else {}), "waves": f["waves"],
                       **({"holds": f["holds"], "hold_text": f["says"]} if f["holds"] else {})})
    # (a metre and more clear all round: a bottle is never what shuts a passage)
    gas = [g for v in plan.get("gas", "") if (g := floor.spot(_view(floor.made, v), 4.0, 3.0, 0.75, keep=floor.small + floor.dead, off=6.5))]      # (and none right before the lens)
    find, views = [], [s["id"] for s in floor.made["shots"]]
    for n, what in enumerate(plan.get("find", [])):
        item, _, count = what.partition(" ")
        fought = [f["view"] for f in plan.get("fights", [])]
        order = [v for v in [*(fought[n % len(fought):][:1] if fought and n < 2 else []), views[(n * 2 + 1) % len(views)], "*"]]
        at = next((a for v in order if (a := floor.spot(_view(floor.made, v), 2.5, 1.8, 0.1, low=True))), None)
        if at is None:
            raise SystemExit(f"{room}: no floor left for {what}")
        find.append({"id": f"vondst_{n}", "kind": "pickup", "item": ITEMS[item], "count": int(count or 1), "pos": [at[0], 0.06, at[1]], "radius": 1.0})
    for k, v in (("enemies", who), ("fights", fights), ("gas", gas), ("find", find)):
        if v:
            out[k] = v
    if len(gas) < len(plan.get("gas", "")):
        print(f"  {room}: {len(gas)} of {len(plan['gas'])} bottles fit")
    return out


def main(rooms):
    spots = json.loads(SPOTS.read_text(encoding="utf-8")) if SPOTS.exists() else {}
    rooms = rooms or list(PLAN)
    with ProcessPoolExecutor(3) as pool:
        for room, got in zip(rooms, pool.map(place, rooms)):
            spots[room] = got
            print("[action]", room, crowd(room), "Drowned")
    SPOTS.write_text("{\n" + ",\n".join(f"{json.dumps(r)}: {json.dumps(spots[r])}" for r in PLAN if r in spots) + "\n}\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
