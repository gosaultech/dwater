#!/bin/bash
# damned_waters/tools/dev/still.sh
# Purpose: a frame out of the game itself, with him (and whoever else) stood where you like, in the ROOM'S OWN metres.
#   tools/dev/still.sh rembrandtplein b 42.6 23.4 -95 "drowned:39.0,18.4,-70,2" out.png      yaw: 0 north, 90 west, -90 east
#   the cast: "aim" (his pistol up), "drowned:x,z,yaw,who", joined by ";", or "" for nobody. DW_GAME: the built game (default build/linux/damned_waters)
#
# ELI5: call "hold it there" in the middle of a scene and take the photograph.
cd "$(dirname "$0")/../.." || exit 1
[ $# = 7 ] || { sed -n 4,6p "$0"; exit 2; }
read -r AT CAST < <(python3 - "$1" "$3" "$4" "$5" "$6" <<'P'
import json, sys
room, x, z, yaw, cast = sys.argv[1:]
ox, oz = json.load(open(f"game/data/rooms/{room}.json")).get("origin", [0.0, 0.0])
who = []
for q in filter(None, cast.split(";")):
    if ":" in q:
        kind, v = q.split(":")
        v = v.split(",")
        q = f"{kind}:{float(v[0]) + ox},{float(v[1]) + oz},{','.join(v[2:])}"
    who.append(q)
print(f"{float(x) + ox},{float(z) + oz},{yaw}", ";".join(who) or "-")
P
)
[ "$CAST" = - ] && CAST=
DW_ROOT=$PWD xvfb-run -a -s "-screen 0 1920x1080x24" "${DW_GAME:-build/linux/damned_waters}" --size 1920x1080 --room "$1" --still "$AT" "$7" --shot "$2" --cast "$CAST" > /tmp/still.log 2>&1 && ls -la "$7" || { echo "no still: /tmp/still.log"; exit 1; }
