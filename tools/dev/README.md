<!-- damned_waters/tools/dev/README.md: the helper scripts for working in the cloud container. -->
# tools/dev

Scripts for the container, kept in git because its scratch folder is wiped when the container is
replaced.

- `render_queue.sh <specs dir> <queue file>`: renders the queued rooms one by one at 2048x1152,
  packs each, copies its spec into `game/data/rooms`, and resumes after a restart (only the shots
  still missing are rendered). Start it detached (see the script's header).

- `play_keys.py`: plays the game with real key presses on a virtual screen, steering by the picture
  as a person does (`--plan parlour_door`, `--tour <pictures>`, `--keys "d:1 d+e:0.1"`). For bugs a
  player reports that the engine's own tests walk straight past. Needs `xdotool` (apt).

ELI5: the night shift's checklist, pinned to the wall instead of kept in someone's head.
