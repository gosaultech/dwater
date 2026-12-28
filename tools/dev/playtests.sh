#!/bin/bash
# damned_waters/tools/dev/playtests.sh
# Purpose: every test the game can play by itself, before anything goes to the user's playtest branch (claude/canal-house-playtest).
#   tools/dev/playtests.sh <built game> [room ...]          the rooms that changed (shooting and wandering are tested room by room)
# Side by side, four at a time (each holds 1 to 2 GB), or one at a time while Blender is drawing: a test beside a render once killed both.
# About ten minutes on four cores. Reports in /tmp/playtests; "exit 0" on every line, then "PLAYTESTS PASSED".
#
# ELI5: a dress rehearsal with every door opened and every shot fired, before the audience is let in.
cd "$(dirname "$0")/../.." || exit 1
GAME=$(realpath "$1") || exit 2; shift
export GAME DW_ROOT=$PWD T=/tmp/playtests; mkdir -p "$T"; rm -f "$T"/*
one() { local name=$1; shift; echo 800 > /proc/self/oom_score_adj; env $PART xvfb-run -a -s "-screen 0 1280x720x24" "$GAME" "$@" "$T/$name.txt" > "$T/$name.log" 2>&1; local e=$?; echo "$name exit $e"; [ $e = 0 ] || echo "$name" >> "$T/failed"; }
export -f one
{ for i in 0 1; do echo "PART=DW_PART=$i/2 one walk.$i --walkthrough"; echo "PART=DW_PART=$i/2 one door.$i --doortest"; done
  for r in "$@"; do echo "PART= one shoot.$r --room $r --shoottest"; echo "PART= one wander.$r --room $r --wandertest"; done
  echo "PART= one people --peopletest"; } | xargs -P "$(pgrep -x blender > /dev/null && echo 1 || echo 4)" -I{} bash -c "{}"
[ -e "$T/failed" ] && { echo "FAILED: $(tr '\n' ' ' < "$T/failed")"; exit 1; }
echo "PLAYTESTS PASSED"
