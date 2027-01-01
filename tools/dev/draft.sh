#!/bin/bash
# damned_waters/tools/dev/draft.sh
# Purpose: draw a room that is laid out but not in the game yet, small and quick, with the game's film look on it, and each picture under
# an approved one (tools/dev/beside.py: a street under the Anker, a room under the parlour, or DW_WITH=bibliotheek/a). Needs tools/dev/setup_art.sh to have run once.
#   tools/dev/draft.sh rokin_noord g                        one picture, 1024x576, 12 samples: 3 to 8 min, most of it building the street
#   tools/dev/draft.sh rokin_noord g 1536x864 32            the one the user is shown
#   DW_SKIP=muntplein,dam tools/dev/draft.sh ...            rooms no camera of this one can see (it builds faster)
# Out: pipeline_out/drafts/<room>/<shot>_color.png, <shot>_look.jpg, <shot>_beside.jpg. One at a time: a street holds 4 to 7 GB.
#
# ELI5: a pencil sketch before the oil painting, pinned next to the last painting that was any good.
cd "$(dirname "$0")/../.." || exit 1
ROOM=$1; SHOTS=$2; RES=${3:-1024x576}; SAMPLES=${4:-12}; D=$PWD/pipeline_out/drafts; mkdir -p "$D/specs"
[ -n "$SHOTS" ] || { echo "usage: draft.sh <room> <shots, comma separated> [WxH] [samples]"; exit 2; }
exec 9> "$D/lock"; flock -n 9 || { echo "another draft is running"; exit 1; }
cp game/data/rooms/*.json "$D/specs/"
for f in reguliersbreestraat bioscoop apotheek_zwarte_kat muntplein bloemenmarkt bloemenkraam rokin_zuid rokin_noord hotel_lobby juwelier wapenhandel souvenirwinkel magazijn wisselkantoor drogist; do
  DW_ROOMS=$D/specs/ python3 tools/citygen/$f.py > /dev/null || { echo "layout of $f failed"; exit 1; }; done
DW_NO_GRID=1 DW_ASSET_RES=${DW_ASSET_RES:-1k} blender -b --factory-startup -P tools/blender/render_rooms.py -- --rooms "$ROOM" --shots "$SHOTS" --res "$RES" --samples "$SAMPLES" --specs "$D/specs" --out "$D" > "$D/$ROOM.log" 2>&1 \
  || { echo "render failed: $D/$ROOM.log"; grep -aE "Error|line [0-9]+, in" "$D/$ROOM.log" | tail -5; exit 1; }
WITH=$(python3 -c "import sys; sys.path.insert(0, 'tools/dev'); import standard; print('b' if '$ROOM' in standard.OUTDOORS else 'voorkamer/a')")      # (a street beside the Anker, a room beside the parlour)
for s in ${SHOTS//,/ }; do python3 tools/art/filmlook.py "$D/$ROOM/${s}_color.png" "$D/$ROOM/${s}_look.jpg" > /dev/null; echo "── $ROOM/$s"; python3 tools/dev/beside.py "$D/$ROOM/${s}_color.png" "$D/$ROOM/${s}_beside.jpg" --with "${DW_WITH:-$WITH}"; done
echo "── the standard (docs/room_standard.md)"; python3 tools/dev/standard.py "$ROOM" --drafts || true
