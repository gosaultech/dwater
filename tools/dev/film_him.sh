#!/bin/bash
# damned_waters/tools/dev/film_him.sh
# Purpose: films him going through his routine (standing, walking, running, stopping, turning, aiming, kicking, dodging, changing guns) in the
# studio, from ahead and from the side, to look at how he moves.   tools/dev/film_him.sh <game binary> out.mp4   (needs ffmpeg)
set -euo pipefail
game=$1 out=$2 dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
mkfifo "$dir/frames"
ffmpeg -loglevel error -y -f rawvideo -pixel_format rgb24 -video_size 1280x720 -framerate 30 -i "$dir/frames" -c:v libx264 -pix_fmt yuv420p -crf 20 "$out" &
DW_ROOT=${DW_ROOT:-$PWD} xvfb-run -a -s "-screen 0 1280x720x24" "$game" --film "$dir/frames" > /dev/null
wait
