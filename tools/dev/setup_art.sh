#!/bin/bash
# damned_waters/tools/dev/setup_art.sh
# Purpose: on a clean machine, fetch and paint everything the Blender sets are made from (all of it lives outside git, in
# pipeline_out/assets, about 5 GB). Safe to run again: what is there already is skipped or simply made over.
#   setsid nohup tools/dev/setup_art.sh > /tmp/setup_art.log 2>&1 &        then wait for "SETUP FINISHED"; a step that failed says "SETUP BAD"
#
# ELI5: restocking the prop room before the first day's shooting.
cd "$(dirname "$0")/../.." || exit 1
step() { local t=$SECONDS log; log=$(mktemp); local name=$1; shift
  if "$@" > "$log" 2>&1; then echo "ok  $name, $((SECONDS - t)) s"; else echo "SETUP BAD $name: $*"; tail -n 3 "$log"; fi; rm -f "$log"; }
B="blender -b --factory-startup -P"
export DW_ROOMS=${DW_ROOMS:-$PWD/pipeline_out/drafts/specs/}          # the layouts not in the game yet: the painters read what these ask for
mkdir -p "$DW_ROOMS"; cp game/data/rooms/*.json "$DW_ROOMS"
for r in reguliersbreestraat bioscoop apotheek_zwarte_kat muntplein bloemenmarkt bloemenkraam rokin_zuid rokin_noord hotel_lobby politiepost metro_rokin nieuwe_kerk hotel_bar badkamer juwelier wapenhandel souvenirwinkel magazijn wisselkantoor drogist; do step "layout $r" python3 tools/citygen/$r.py; done
# (what waits on the network, all at once)
step "textures and models (Poly Haven)" python3 tools/assets/polyhaven.py fetch --res 2k --specs "$DW_ROOMS" &
step "photographs" python3 tools/assets/photos.py fetch &
step "scans (Sketchfab)" python3 tools/assets/sketchfab.py fetch &
wait
step "paint on the walls" python3 tools/assets/decals.py make --rooms "$DW_ROOMS"
step "the hall's coats" python3 tools/art/coats.py &
step "the canal house's pictures" python3 tools/art/dutch.py make &
for a in adem laken munt zilvermaan; do step "painted: $a" python3 tools/art/$a.py & done
wait
for a in apotheek vermist muur; do step "painted: $a" python3 tools/art/$a.py & done
step "scans unpacked" $B tools/blender/hero_slim.py &
wait
step "the great screen's tulips" $B tools/blender/beeld.py; step "painted: plein" python3 tools/art/plein.py
[ -s pipeline_out/assets/dutch/hemd.npz ] || step "a nightdress falling" $B tools/blender/hemd_sim.py
[ -s pipeline_out/assets/dutch/doek_bed0.npz ] || step "blankets falling" $B tools/blender/deken_sim.py
step "the museum's portrait" $B tools/art/allard.py -- portret; step "painted: allard" python3 tools/art/allard.py
[ -s pipeline_out/assets/dutch/doek_baar0.npz ] || for n in op0+op1 op2+plat0 plat1+plat2+baar0; do step "sheets falling: $n (the slowest)" $B tools/blender/laken_sim.py -- ${n//+/ } & done; wait
echo "SETUP FINISHED (any step that failed says SETUP BAD above)"
