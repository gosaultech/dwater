<!-- damned_waters/docs/handoff/polish_session_prompt.md -->
<!-- Purpose: the brief for the next session (take the game to a standard people would buy), written so a brand-new session can pick up without the old one. The block below is the first message to paste. -->

# From prototype to a game people would buy

Paste this as the first message of a new Claude Code session on `gosaultech/dwater`:

```text
Continue Damned Waters (repo gosaultech/dwater), a survival-horror game set in Amsterdam on the
night the water came: fixed cameras over pre-rendered backgrounds. engine/ is C++17 / raylib 5.5;
the backgrounds are built and rendered by Python in Blender.

FIRST: the newest work is NOT on the default branch. Run
  git fetch origin claude/bold-planck-j88j0x && git merge --ff-only FETCH_HEAD
on the branch this session is given. Then read CLAUDE.md, docs/handoff/session_memory.md and
docs/handoff/polish_session_prompt.md (this brief: what I want, an honest list of what looks
cheap today, and the order of work).

THE GOAL: polish and redesign the game until it looks and plays like a professional game someone
would pay for. You are strong at 3D modelling: use it. You may rebuild any model, room, light,
camera or material, and redesign what isn't good enough, instead of touching up what's there.
It must have its own identity: a classic fixed-camera survival horror, not a copy of one.

DO IT IN THIS ORDER:
1. Fix the parlour door (the brief says what is known). Prove it by playing through it.
2. Show me the art direction before building everything: a short list of what you'd change and
   why, and 2 or 3 finished target frames. Wait for my OK on those once.
3. Build one vertical slice to final quality: the canal house (hall, parlour, library) and the
   Herengracht outside it, with him, one Drowned and the pistol in frame. No other rooms yet.
4. When I approve the slice, roll that standard out room by room, then do the shipping list.

HOW I WORK: I'm the game director. Show before/after images at each checkpoint and keep replies
to short bullets. Decide small things yourself. Say plainly what you did not test or what still
looks wrong: I'd rather hear it from you than find it while playing. Commit and push each piece
as soon as it stands up. I pay for tokens, not CPU: queue renders in the background and review
once per batch. Open a PR and merge only when I ask.
```

## 1. First: the parlour door

- **The report** (2026-11-22, keyboard): in the hall and parlour "the door opens, but I can't go
  through". It was never reproduced. The user has not confirmed whether the last push fixed it.
- **Known failure:** in `--doortest`, three approaches to `voorkamer` / `door_gang` from inside the
  parlour never reach the door: straight on from 1.5 m, straight on from 3 m, and 35 degrees to one
  side from 1.5 m. As he nears it the shot cuts from `a` to `c` and he turns away. Before the bug
  pass (8dc245f) only the 35-degree one failed, so the two straight-on failures are new. Suspects:
  `HeldFrame` (`GRACE` 0.5 s, `AFTER_CUT` 1.5 s) and the 0.35 m `STAY`. The test re-aims the stick
  by the new camera at the cut, so check how much is the test and how much is the game.
- **An untested lead that fits the words of the report:** walking into a door already swings it
  open (`game_house.cpp`, `L.push`), and `use_door` shuts a door that is passable (1.2 rad or more).
  So walking up and pressing the button may shut it in his face.
- `DW_DOOR_TRACE=door_gang` prints every fourth frame of the walk-up. `DW_DOOR_KEYS=1` steers like a
  keyboard, but only once the door is open: the walk-up is still an exact analogue stick. A real
  keyboard walk-up, with W/A/S/D held through the cut, has never been tested.

## 2. What looks cheap today (from 16 plates looked at on 2026-12-26)

Judge again with fresh eyes; these are first impressions of each room's shot `a`.
- **Too dark to read.** The hall, kelder, metro and parlour lose most of the frame to black, with
  no clear way in or out. Dark should be a choice, with a lit subject and a readable path.
- **Empty floors.** The Dam, Rembrandtplein, Muntplein and Stationsplein shots are mostly bare
  ground, with thin litter scattered evenly over it. No focal point, no foreground.
- **Shops look like a level editor.** Apotheek and warenhuis: the same shelf unit repeated, stock on
  flat photo cards, glossy box counters, flat even light, bare walls.
- **Boxy or simple models.** Body bags like black pillows, sofas and armchairs with no sag or
  seams, plain walls with no skirting, cornices, pipes, sockets or damage.
- **Surfaces at one scale.** Brick and floor textures tile evenly; little grime where walls meet
  floors, water lines, chips or leaks. For a flood story, the water has left too little behind.
- **Characters** are better since November, but his hands and hoodie, the pistol's shape and the
  Drowned's torn mouth corners were left as they were.

## 3. The standard for a finished room

(Grown since into `docs/room_standard.md`, which is the one in force.)

A room is done when all of these hold, judged on in-engine stills with him standing in it:
- You can tell in one second what the place is, where to go and what is dangerous.
- There is a focal point, a foreground, and a light with a reason to be there.
- Hero props are modelled (bevels, seams, thickness, wear where hands and feet go), not boxes
  with a texture. No two copies of a prop sit side by side unturned and unworn.
- One detail tells what happened to the people there. The flood's height shows on the walls.
- He and the Drowned sit in the picture: same light direction, same grain, feet on the ground.
- No floating, clipping, or anything seen from the side it wasn't built for.
- `--walkthrough`, `--doortest` and `--wandertest` pass for the room.

## 4. How the modelling works here

- Everything is Python in `tools/blender/` run by Blender 4.5.9 with no window: `builders.py`,
  `kit.py`, `street.py`, `shops.py`, `halls.py`, `licensed.py`. Rooms are JSON in `game/data/rooms`;
  the game walks on the same JSON, so moving a solid prop changes collision too.
- Look at one model at a time before a room: `vehicle_studio.py`, `model_probe.py`; for characters
  and guns `--sheet` and `--view` (see `characters_session_prompt.md` for the full file map).
- **Look-dev small, render once.** 640x360 at 16 samples to judge; 2048x1152 only when approved.
  A full shot takes about 6 minutes here, a whole city about a day.
- **Final quality needs the user's Mac (M4 Pro):**
  `python3 tools/pipeline/build_backgrounds.py --quality final --gpu`. Everything so far is
  "preview" quality. Ask for this run for the slice, so the standard is judged at its real quality.
- Changing a gun's shape means refitting the hands (`--fitgrips`, `--fitpistol`, `--fit870`,
  `--fitreload`, then `--clearance`).
- Only CC0, CC BY or public-domain sources, recorded in the ledgers. New models we make are ours.

## 5. The shipping list (after the slice is approved)

Missing today, checked in the code on 2026-12-26:
- **No way to ship it.** The game finds its data through a path baked in at build time
  (`DW_REPO_ROOT`), and there is no packaging for Windows or macOS. It only runs from a checkout.
- **No credits screen.** The CC BY photos, models and motion capture require credit; today it is
  only in `docs/`. This is needed before anyone outside gets a copy.
- **No saves** or Continue (the typewriter is there but does nothing yet).
- **Nearly all sound is synthesized** (`tools/audio/build_sounds.py`; `docs/sound_design.md`): one real
  recording (a 9 mm shot, CC0), no voices, and very little music. The sound libraries refuse automated
  downloads, so real layers wait for files the user fetches by hand (the list is in `docs/sound_design.md`).
- **The licensed cars** follow real makes, with badges covered. Have someone qualified check this
  before selling, or replace them with our own designs.
- **The ending** is a "to be continued" card at Station Noord. Decide what the paid game contains.
- Also: a first-ten-minutes tutorial, difficulty, rumble (SDL3), accessibility options, automated
  checks on every push (none now), and a memory and frame-time budget on a modest PC.
- **The repository is 2.8 GB** and each full re-render adds about 1 GB of plates. Move plates to
  Git LFS or a release download before the rollout; ask first.
- **Known small bugs:** two Drowned in the Beurs hall and one on the Rembrandtplein terrace stand
  partly inside scenery; a lit cafe window at the edge of Thorbeckeplein `c` lost part of its room.

## 6. Decisions already made (don't reopen)

Fixed cameras stay, over-the-shoulder is on hold. The big squares stay channelled with barriers.
Real places keep their names; every business is invented. The bodies stay MakeHuman-based, made
better, not swapped for licensed characters. Amsterdam's own colours on a spooky night. Open for the
user: whether the kelder and water gate keep their strong teal.
