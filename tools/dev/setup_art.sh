#!/bin/bash
# damned_waters/tools/dev/setup_art.sh
# Purpose: on a clean machine, fetch and paint everything the Blender sets are made from (all of it lives outside git, in
# pipeline_out/assets, about 5 GB). Safe to run again: what is there already is skipped or simply made over.
#   setsid nohup tools/dev/setup_art.sh > /tmp/setup_art.log 2>&1 &        then wait for "SETUP DONE" (or "SETUP BAD <step>")
#
# ELI5: restocking the prop room before the first day's shooting.
cd "$(dirname "$0")/../.." || exit 1
bad=0
step() { local t=$SECONDS; echo "== $1"; shift; "$@" > /tmp/setup_step.log 2>&1 || { bad=$((bad + 1)); echo "SETUP BAD $*"; tail -n 3 /tmp/setup_step.log; }; echo "   $((SECONDS - t)) s"; }
B="blender -b --factory-startup -P"
export DW_ROOMS=${DW_ROOMS:-$PWD/pipeline_out/drafts/specs/}          # the layouts not in the game yet: the painters read what these ask for
mkdir -p "$DW_ROOMS"; cp game/data/rooms/*.json "$DW_ROOMS"
for r in reguliersbreestraat bioscoop apotheek_zwarte_kat muntplein bloemenmarkt bloemenkraam rokin_zuid rokin_noord hotel_lobby; do step "layout $r" python3 tools/citygen/$r.py; done
step "textures and models (Poly Haven)" python3 tools/assets/polyhaven.py fetch --res 2k
step "photographs" python3 tools/assets/photos.py fetch
step "scans (Sketchfab)" python3 tools/assets/sketchfab.py fetch
step "scans unpacked" $B tools/blender/hero_slim.py
step "paint on the walls" python3 tools/assets/decals.py
step "the hall's coats" python3 tools/art/coats.py
step "the canal house's pictures" python3 tools/art/dutch.py make
for a in adem laken munt zilvermaan apotheek vermist muur; do step "painted: $a" python3 tools/art/$a.py; done
step "the great screen's tulips" $B tools/blender/beeld.py
step "painted: plein" python3 tools/art/plein.py
step "the museum's portrait" $B tools/art/allard.py -- portret
step "painted: allard" python3 tools/art/allard.py
[ -s pipeline_out/assets/dutch/doek_op0.npz ] || step "sheets falling over the dead (half an hour)" $B tools/blender/laken_sim.py
[ $bad = 0 ] && echo "SETUP DONE" || echo "SETUP FINISHED with $bad steps failed"
