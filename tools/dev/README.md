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

- `setup_art.sh`: once on a new machine: fetches every scan and texture and paints every picture the sets are made from.
- `draft.sh <room> <shots> [WxH] [samples]`: draws a room that isn't in the game yet, small and quick, with the film look on and each picture under the
  approved one.
- `lookdev.sh <room> <shot> [WxH] [samples] [...]`: the same picture again in about a minute. It keeps the street built between tries and only swaps
  what changed in the room's file: a lamp, a lens, a prop, a front. Also `--only 0` (by that one lamp alone: what does it do?),
  `--what "0.4,0.5"` (what stands at that spot of the picture?), `--cam "x,y,z,lx,ly,lz,fov"` (any lens: a close look at a set piece),
  `--again metromond` (that prop's builder changed). `DW_FRESH=1` when the ground or a canal changed. ELI5: the set stays standing between takes.
- `beside.py <picture> <out.jpg> [--still] [--with voorkamer/a]`: a picture under an approved one (the Herengracht's view b if you don't say), and a few numbers on how the two differ.
- `standard.py <place> [--drafts]`: does it meet `docs/room_standard.md`? Every gate, what it got and what it wants. `--all --board out.jpg`: every place in the game, and a picture of each.
- `nearby.py <room> [a,b | cam:x,y,z,lx,ly,lz,fov ...]` (run inside Blender on the draft's scene, see its header): how much of a view stands within 3 m
  of the lens, and how much of its edges. `--drafts` can't measure these two gates, so run it before the finals. ELI5: feeling for the furniture before the photograph.
- `cameras.py <room> <door> [--nudge a,b]`: does each camera have him at every spot of its zone, and how far off does it stand? A check, not a composer.
- `still.sh <room> <shot> <x> <z> <yaw> <cast> <out.png>`: a frame out of the game, in the room's own metres.
- `hidden.py <room> <spawn>`: where scenery stands between him and the camera, read from the drawn depth: share of each view's floor, and the spots.
- `playtests.sh <built game> [room ...]`: every test the game plays by itself, side by side. Run before anything goes to the playtest branch.

ELI5: the night shift's checklist, pinned to the wall instead of kept in someone's head.
