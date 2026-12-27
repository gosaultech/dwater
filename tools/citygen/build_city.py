# damned_waters/tools/citygen/build_city.py
# Purpose: regenerate the city's room files (game/data/rooms) from the area generators, in the order
# they depend on each other (each later area opens its way in through an earlier one's rooms).
# area2 (Thorbeckeplein, Rembrandtplein) is kept for reference only: its rooms carry later hand edits.
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = ["area3", "area4", "area5", "area6", "area7", "area8"]


KEPT = ["thorbeckeplein", "rembrandtplein", "herengracht"]   # rooms made before the generators: dressed in place


def main(argv=None):
    sys.path.insert(0, str(HERE))
    for name in argv or ORDER:
        print(f"[citygen] {name}")
        runpy.run_path(str(HERE / f"{name}.py"), run_name="__main__")
    import json
    import common
    import aftermath13
    for rid in aftermath13.STORIES:
        f = Path(common.R) / f"{rid}.json"
        spec = json.loads(f.read_text())
        aftermath13.apply(spec)
        f.write_text(json.dumps(spec, indent=2, ensure_ascii=True) + "\n")
    for rid in KEPT:
        f = Path(common.R) / f"{rid}.json"
        spec = json.loads(f.read_text())
        common.dress_street(spec)
        if spec.get("outdoor"):
            spec["ambience"] = "amb_street_rain"
        if "sky" in spec:
            spec["sky"] = dict(common.SKY)
        for g in spec.get("outdoor", {}).get("ground", []):
            if isinstance(g.get("material"), dict) and g["material"].get("ph") == "herringbone_brick":
                g["material"]["tint"] = list(common.BRICKS["tint"])   # the road the same clinker as the generated streets'
        f.write_text(json.dumps(spec, indent=2, ensure_ascii=True) + "\n")
    import interiors
    for rid in interiors.ROOMS:   # the interior pass: the shops' stock, fixtures and signs
        f = Path(common.R) / f"{rid}.json"
        spec = json.loads(f.read_text())
        interiors.apply(spec)
        f.write_text(json.dumps(spec, indent=2, ensure_ascii=True) + "\n")
    import barricades
    import cameras
    import catastrophe
    for rid in list(barricades.LANES) + [r for r in cameras.ROOMS if r not in barricades.LANES]:
        f = Path(common.R) / f"{rid}.json"   # the cordons through the wide rooms, what the night did there,
        spec = json.loads(f.read_text())    # the cameras that film them, and something by each lens
        catastrophe.apply(spec)
        barricades.apply(spec)
        catastrophe.leavings(spec)
        cameras.apply(spec)
        catastrophe.foreground(spec)
        catastrophe.slumped(spec)
        f.write_text(json.dumps(spec, indent=2, ensure_ascii=True) + "\n")
    import canal_cellars  # noqa: F401  (the basement under it, added to its makers)
    import canal_house   # last, over all of that: the canal house and its street, dressed by hand
    canal_house.main([], common.R)


if __name__ == "__main__":
    main(sys.argv[1:])
