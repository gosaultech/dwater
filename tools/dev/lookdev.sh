#!/bin/bash
# damned_waters/tools/dev/lookdev.sh
# Purpose: draw one view of a street again in about a minute, by keeping the street built between tries (tools/dev/lookdev.py).
#   tools/dev/lookdev.sh rokin_noord g                      768x432, 10 samples; builds the street the first time (5 to 8 min)
#   tools/dev/lookdev.sh rokin_noord g 1280x720 24 [any of lookdev.py's own: --cam "x,y,z,lx,ly,lz,fov" --again metromond]
#   DW_FRESH=1 tools/dev/lookdev.sh rokin_noord g           build it anew (what isn't a prop or a house front has changed: ground, canals)
# Out: pipeline_out/drafts/<room>/<shot>_color.png, _look.jpg (the film look on), _beside.jpg (under the approved street).
#
# ELI5: draft.sh paints the whole set for every sketch; this one only moves the lamp.
cd "$(dirname "$0")/../.." || exit 1
ROOM=$1; SHOTS=$2; RES=${3:-768x432}; SAMPLES=${4:-10}; shift $(( $# < 4 ? $# : 4 ))
[ -n "$ROOM" ] || { echo "usage: lookdev.sh <room> <shots> [WxH] [samples] [more]"; exit 2; }
D=$PWD/pipeline_out/drafts; BLEND=$D/$ROOM.blend; LOG=$D/$ROOM.lookdev.log; mkdir -p "$D/$ROOM"
exec 9> "$D/lock"; flock -n 9 || { echo "another draft is running"; exit 1; }
export DW_ASSET_RES=${DW_ASSET_RES:-1k}
GEN=tools/citygen/$ROOM.py; [ -f "$GEN" ] || GEN=$(ls tools/citygen/"$ROOM"_*.py | head -1)          # (apotheek is laid out by apotheek_zwarte_kat.py)
DW_ROOMS=$D/specs/ python3 "$GEN" > /dev/null || { echo "layout of $ROOM failed"; exit 1; }
run() { blender -b --python-exit-code 1 "$@" >> "$LOG" 2>&1 || { echo "failed: $LOG"; grep -aE "Error|line [0-9]+, in" "$LOG" | tail -6; exit 1; }; }
: > "$LOG"
[ -n "$DW_FRESH" ] && rm -f "$BLEND"
[ -f "$BLEND" ] || run --factory-startup -P tools/dev/lookdev.py -- --room "$ROOM" --specs "$D/specs" --blend "$BLEND" --keep
run "$BLEND" -P tools/dev/lookdev.py -- --room "$ROOM" --specs "$D/specs" --blend "$BLEND" --shots "$SHOTS" --res "$RES" --samples "$SAMPLES" --out "$D/$ROOM" "$@"
grep -a "^\[lookdev\]" "$LOG"
if grep -aqE "^(Error|Traceback)" "$LOG"; then grep -aE "Error|line [0-9]+, in" "$LOG" | tail -6; exit 1; fi
grep -a "^\[what\]" "$LOG" && exit 0
for s in ${SHOTS//,/ } $([[ " $* " == *" --cam "* ]] && echo cam); do python3 tools/dev/beside.py "$D/$ROOM/${s}_color.png" "$D/$ROOM/${s}_beside.jpg" & python3 tools/art/filmlook.py "$D/$ROOM/${s}_color.png" "$D/$ROOM/${s}_look.jpg" > /dev/null; wait; done
