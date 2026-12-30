<!-- damned_waters/docs/handoff/session_memory.md -->
<!-- Purpose: the memory between sessions: where the work stands, how it is made, what was learned, what is open. Update it at the end of each session. -->

# Where Damned Waters stands (last updated 2026-12-30)

The current brief is `rooms_session_prompt.md`, the standard for every place `docs/room_standard.md`; this is the record behind them.

**The current brief is `docs/handoff/rokin_session_prompt.md`. This file is the long record: look things up in it.**

## The Waterline pass (2026-12-26 on: read this first)
Branch `claude/confident-lamport-95dbap` (not merged). **The user plays from `claude/canal-house-playtest`** (they asked
for a branch of its own): push to it only what has been built and passed every engine test. The brief is `docs/handoff/polish_session_prompt.md`: door,
art direction, one vertical slice (hall, parlour, library, Herengracht), then roll out.
- **The parlour door: fixed and played through with real keys** (`tools/dev/play_keys.py`; 16/16, was
  stuck). Cause: walking into a door only leaned it ajar and braced him. Walking and running open doors now;
  only sneaking leans.
- **In the game (2026-12-27):** the hall, parlour, library and Herengracht. Next: the basement
  (`tools/citygen/canal_cellars.py`), then Thorbeckeplein (`tools/citygen/thorbeckeplein.py`: a glass canal boat on the
  square, moored to Thorbecke), then the rest in play order. The user (2026-12-27): "please move on from this room. it
  looks good enough and theres still so much work to do". So: don't polish a room past good; keep the rooms coming.
- **The rebuilt Herengracht is the approved standard for every street** (the user, 2026-12-27: "Yes, this standard").
  How it is made: `"fine"` fronts (`tools/blender/gevel.py`), `"storm"` skies, spots raking along the fronts, clear dark
  water, scans that take the light (`hero_props.lit`), and no prop without a reason (they singled out "random orange vests").
  A street costs about 11.3 GB and 17 to 18 min a shot at full quality; a room without the street beside it, under 4 GB.
- **Show every picture with the film look** (the user asked for nothing else to change about it): `python3 tools/art/filmlook.py
  in.png out.jpg` puts the game's own on a draft or a studio photo. In-game stills have it already.
- **Thorbeckeplein is in the game** (2026-12-27), and drawn again on 2026-12-28 once Rembrandtplein was in: real leaves (`street.Acc.leaf`), people to 64 m.
  Rebuilding a street changes its neighbours' views into it: Rembrandtplein's new street lamp had landed 2 m in front of view `g`, over the evacuation sign.
- **Rembrandtplein is in the game** (`tools/citygen/rembrandtplein.py`, 2026-12-28; every engine test passed, on the playtest branch). The power never went, so neon,
  tram 4 (`tram.py`), a hole into the garage (`kuil.py`), a birthday in a cafe window, a queue's luggage (`koffers`), the great screen.
- **The Rokin, south** (`tools/citygen/rokin_zuid.py`, `tools/blender/museum.py`): the Allard Pierson (the real museum) tried to leave by tour boat. She sank at the quay
  with her lamps on, stone women standing on her deck in the green water; a gladiator on a trolley, crates, an Egyptian coffin afloat. Ten scans, four of them the museum's own
  (it publishes CC BY scans on Sketchfab). Paint first: `blender -b --factory-startup -P tools/art/allard.py -- portret`, then `python3 tools/art/allard.py`.
- **The Rokin, north** (`tools/citygen/rokin_noord.py`, `tools/blender/metro.py`): the metro's mouth full to the street with its lamps on, the river's finds in glass cases between
  the escalators (the real station has them), somebody at the bottom; umbrellas; Queen Wilhelmina (`hero_slim.koningin`: a bronze horseman given her build, scarf and hat);
  the wall of the missing (`tools/art/vermist.py`: the rain has washed the faces off). Both halves drafted; the user (2026-12-28): it "pales in comparison" with the Herengracht. Staging and light to be redone: `rokin_session_prompt.md`.
- **The Rokin, north, is in the game** (2026-12-29, twelve views, on `claude/vigilant-ride-9mig0k`; the user on its first picture: "looks good. let's keep it for now and keep moving").
  See the brief for what it taught. Laid out by hand now (`by_hand.py`). Settling a room: run its generator, then `build_city.py` on a copy of the rooms, and keep the copy's version.
- **The Rokin, south, is in the game** (2026-12-29, twelve views, same branch), with it: a mist map for every view of both halves, blood as a glaze (`Effects::draw_stains`,
  drawn before anybody), true boards for glass doors and gates (`MeshBuilder::plank`). The engine's README has each.
- **The Rokin's metro mouth, staged again** (2026-12-28, view `g`): see the brief. Tools that came of it: `tools/dev/lookdev.sh`
  (a picture again in a minute; `--only` one lamp, `--what` stands there, `--cam` anywhere), `drenkeling.py` (the game's cast posed in a set), a lamp through moving
  water, `"spare"` and `"beyond"` (engine/README.md). A house on the Dam overlaps the Rokin's west row at z 0 to 9: view `g` carries it off with `"clear"`.
- **`opgebaard` needs the fallen sheets** (`laken_sim.py`, op0 to op2, 12 minutes), so the north Rokin does too, not only the flower market.
- **Compose a street's cameras by eye, then check them** (`tools/dev/cameras.py`). Given to a fitter first, the Rokin's all backed off to 15 to 25 m and
  the street went flat. Fence a wide street's corners off with things that have a reason to be there, so a near camera can hold him.
- **Reguliersbreestraat** (`tools/citygen/reguliersbreestraat.py`): premiere night at Theater de Zilvermaan. The cinema is `paleis.py`, its
  artwork `tools/art/zilvermaan.py`; carpet, ropes, searchlights and press cameras are `premiere.py`; the star's car is `showcar` (an invented make).
  Drafted once, changed after. Leave `rembrandtplein` and `bloemenmarkt` out (`DW_SKIP`): nothing looks that way and it peaks at 9.6 GB as a draft.
- **Its two rooms**: the lobby (`tools/citygen/bioscoop.py`, `deco.py`: "style": "deco") and the pharmacy (`apotheek_zwarte_kat.py`, `apotheek.py`,
  lettering in `tools/art/apotheek.py`). Both drafted and good; a final needs the street built too (you see it through the glass).
- **Rembrandtplein, second round** (the user, 2026-12-28: the hole is "a gold idea but it looks unfinished and unpolished"; the martini glass, star and arrow
  "look corny, but the lighting is great"; "I would love to get that big screen drawn in"). So: `kuil.py` (the street broken brick by brick into a garage you can
  see into, scanned rubble `puin_*`), `reclame.py` (names in neon script and box letters, bulbs, awnings, the club with the screen), `tools/art/plein.py` and
  `tools/blender/beeld.py` (what's on the screen), a scanned police car (`politie_v70`), the engine's `"screen"` effect. Keep the lights as they were; no pictogram neon.
- **What made a street slow to assemble** (fixed 2026-12-28): anything that makes Blender recount the whole scene. No `bpy.ops` and no `view_layer.update()` in a builder
  (or do it in a scene of its own: `reclame.wide_of`, `hero_props.pieces`); no `ob.users_collection` in a loop. `py-spy dump --pid` on the running Blender shows where it sits.
- **Muntplein** (`tools/citygen/muntplein.py`, laid out 2026-12-28): people climbed the Munttoren and rang for help; the coastguard's helicopter
  hit the lantern and came down with the great bell. `heli.py` breaks a CC0 model (`heli_king`; its own paint, `tools/art/munt.py`), `klok.py` is
  the bell and the ring of paving it threw up, `landmarks.munttoren` takes `"struck"` and `"sheets"`. A glass tour boat ashore is Thorbeckeplein's: don't repeat it.
- **Bloemenmarkt** (`tools/citygen/bloemenmarkt.py`) and **stall four** (`bloemenkraam.py`), laid out 2026-12-28: the army laid its dead along the shopfronts and
  the flower sellers covered them; fourteen of thirty sheets lie flat. `bloemen.py` makes stalls, tulips, petals, candles, wreaths; the sheets really fell
  (`laken_sim.py`, 6 min each, into `pipeline_out/assets/dutch/doek_*.npz`: run it once in a fresh container). Stall four is `"outdoor"` with `"rain": false`: its glasshouse is the street's.
- **A fresh container has none of the art**: `tools/dev/setup_art.sh` fetches and paints all of it. Wikimedia and Sketchfab turn away a rush of requests (429); the fetchers wait and ask again, and the five public-domain paintings from Wikimedia are kept in `tools/assets/photos/`.
- **People are drawn on a side canvas** (`engine/src/people.cpp`, `game_people.cpp`): up to 16 samples a pixel, averaged down over the painting. What went wrong
  on the way, so it isn't repeated: `EndMode3D()` turns depth testing off (switch it back on for every tile, and before any 2D draw that needs it); cloth flickered
  through cloth until each tile's depth range closed in on its bodies. `--peopletest report.txt` stages 97 scenes both ways in plain white and compares them
  (`DW_DUMP=<scene>` saves the two pictures); white because a dark body wrongly drawn in front of a dark tree went unnoticed. `DW_AA=1..4` sets the sampling.
- **A square says how far its painted depth goes**: `"render": {"reach": 64.0}` (32 if it says nothing). Past the reach nothing is drawn, so a far Drowned pops in.
  A room rendered at another reach needs its depth again: `render_rooms.py --depth-only`. The room file, the generator and the plates must agree.
- **Before showing a set piece, shoot it from the game's own camera** (`hero_studio.py`, `kuil_rand`): the hole's roof looked fixed in the studio's angle and like cloth in the game's.
- **Beside a street final run one small thing, never two**: a studio photo and an engine test together killed a view 20 minutes in.
- **A door at his elbow answers** (`Game::spot_in_reach`, 0.75 m) when nothing in front of him does; the old `board_train_1` failure is gone.
- **Rooms laid out by hand are listed in `tools/citygen/by_hand.py`** once their pictures are in the game: `build_city.py`'s automatic passes and
  their tests then leave them alone.
- **`kit.lathe` puts a lid on both ends**: a ring needs `caps=False` (or `premiere.hoop`), or it's a disc.
- **An indoor lamp needs `unseen=True`**, or its panel is mirrored in the water as a white square.
- **A shot can have the next room's things carried off the set** (`"clear": [[x, z, radius]]`, `render_rooms.clear_the_lens`).
- **In-game stills**: `--still` wants the storey's metres: the room's own plus its `origin`, nothing else. (An older note here took (3.0, 0.3) off; it stood him 3 m west,
  inside a café.) A picture he mustn't pull in on says `"least": 0.1` (how small he may be in it): the follow camera had cropped the hole out of its own view.
- **Check his light in every view with a still, at two or three spots in it**, before a street goes in. He was a black shape in places on three streets until 2026-12-28:
  the engine gave a place to the strongest lamps near him, whichever way they pointed. It asks what reaches him now (`light_at`, `engine/src/room_spec.cpp`).
- **What lies under a street (`under_*`) belongs at -0.07**, below any dip in the next street's paving: at -0.02 it came up through it, black, for a room's lamps light only that room.
- `tools/citygen/tests/walked.py` walks any hand-laid street on paper: ways through, reach, camera cover, his place in the frame.
- **Compare like with like.** The user compared a bare plate with an approved in-game frame and rightly found it worse.
  Send frames from the game (`--still ... --cast`), staged like the approved one, and put each new plate beside the
  approved one before it goes in: five regressions had crept into the parlour that way.
- **Sound (2026-12-27):** `engine/src/mixer.cpp`, `sound.cpp`, `game_sound.cpp`; `tools/audio`; `docs/sound_design.md`.
  All modelled but one real 9 mm shot. The user will try to download sound packs later (they were on a phone).
- **Walk every zone in the frame:** a composed camera's zone must hold him in the picture from end to end
  (`test_cameras.py`); the Herengracht's `c` lost him for six metres by the front door.
- **The new street props are approved** (the user, 2026-12-27: "mostly" great, then "fine for now"). The level of
  the slice is now the bar for the whole game: `docs/art_direction.md`, "The bar".
- **He and the three target frames are approved** (the user, 2026-12-26: "Approve him and frames"): parlour `a`,
  hall `b`, Herengracht `c`.
- **The slice** is `tools/citygen/canal_house.py`: it takes the four rooms' specs and dresses them; running it on
  its own output changes nothing. `build_city.py` runs it last. To try something without touching the game, set
  `DW_ROOMS=<dir>/`. New: the library (a wall of books, a wall map with the water's hours in crayon, stuffed
  parrots, and the Rembrandt stolen in Boston in 1990, a real one out of copyright), the hall's other two cameras,
  the parlour's `b` and `c`, and three street cameras that all look west, so left and right never flip.
- **The user on the street's props:** the first ambulance, posts and body bags looked "like fake claymation".
  They are now `hero_props.py` (scans fetched `full`, real livery, seams, glass) and `wrack.py` (what floats).
  The rule is in `docs/art_direction.md`, "Nothing near the lens is a smooth box". **Every older vehicle, tram, bus,
  stall, tent and barrier in the other districts is still the old kind: replace them as each room comes up.**
- **ONE BLENDER AT A TIME, and nothing else beside a street.** A street peaks at 12 GB of the 15; a second Blender
  killed two final renders, three engine tests beside one killed a third. Take a lock (`flock <file> blender ...`). Pictures are capped at 2048 px for the same reason, and a
  tree or a curtain down the street is built coarse (`street.FAR`). From the library `DW_SKIP=herengracht` leaves the
  street out: it can't be seen from there.
- **What a final costs here** (2048x1152, 44 samples, 4 cores): a street shot 11 to 13 min, a library shot 20, a
  light grid 3 to 7 a room. `DW_NO_GRID=1` skips the grid while looking.
- **Memory: 14 GB kills a render** (15 in the machine). From indoors, `spare_the_rest` (render_rooms.py) halves the
  pictures of everything beyond the room: the hall went from 13.6 GB to 10.5. The street itself still needs 11 to 13,
  so beside a street run nothing bigger than a unit test. Building the street takes five minutes before the first
  sample: it isn't stuck. Render a room's shots in one run.
- **The hall's coats** are two scans off Sketchfab: `sketchfab.py fetch clothes_hanging jackets_wall`, then
  `python3 tools/art/coats.py` (`--look <prefix>` draws a scan flat with a grid, to see where to cut).
- **The save desk** (`save_desk`, hero_props.py) is three models: `sketchfab.py fetch writing_desk typewriter
  bankers_lamp`, then `blender -b --factory-startup -P tools/blender/hero_slim.py -- writing_desk typewriter bankers_lamp`.
- **Pictures on the walls are real paintings out of copyright** (`photos.py fetch`): the 1651 dike breach over the
  parlour's mantel, an Italian ruin over its door. Wikimedia blocks you after a handful of quick requests: fetch once.
- **Pale sheets in a puddle** are a fill light's reflection: seen low it is the water's shine, from high up a flat pale
  sheet, so such a shot says `"film_fills": false`;
  **pale shapes on the silk** were the wall showing through it. Look for both when a new manor room is drafted.
- **Look at finals at full size before packing:** the pale tide line, the split trunk and the confetti only showed there.
- **Plates are JPEG now** (`<shot>_color.jpg`, quality 95, 4:4:4; about a quarter of the PNG): the engine reads
  either, JPEG first. `depth_pack.py --png` for lossless, `--prune` drops what the spec no longer names.
- **Rooms light people for real** (`"lighting": "physical"`, `engine/src/game_light.cpp`): the painter's own
  lamps, a probe per shot and a light grid per room (`render_rooms.py --light-only`). `people_power` on a
  lamp: it lights people but not the painting (a window that only glows in the picture).
- **Bodies, guns and items are sculpted in Blender and baked** (`tools/characters/README.md`): `sculpt.py`,
  `recipes.py`, `recipe_survivor.py`, `gear.py`. The user asked for his clothes to be redesigned (stylish,
  practical for this) and his locs redone; both are.
- **The user on him (2026-12-26):** the Drowned and the items "look great". His first new hair was "HORRIBLE"
  (looked bald, unhealthy), the bag dull and yellow, the trousers too tight at the crotch, the rolled neck
  goofy at his chin. Now: about two hundred full black locs at the ORIGINAL length (jaw to collar), a
  forest-green military pack with bungee facing the camera, trousers with room, a slim plain cream roll-neck
  ending mid-neck. The locs are his signature look: judge every change to them first.
- **Reference photos are direction, not something to copy** (the user's words: "don't take my reference
  photos so literally"). Change what they ask for; leave the colour and the rest alone.
- **Lessons:**
  - Blender's cloth solver stalls on clothes close to the skin; `sculpt.hang` is our own (seconds).
  - A bake that shades with the neighbours' light meshes must draw them in first (black flakes otherwise).
  - Skip nothing silently: a gear file the loader refused just showed the old model. It logs an error now.
  - The painting's normals must be measured over the depth plate's own pixels, or shadows come out striped.
  - Two bakes at a time is what four cores take; him at 3072 px is 14 minutes, a Drowned 5.
  - A body region is a name: never interpolate it (`dwc.set_regions`). A licensed gun is never quite the
    size of the one the grips were fitted to: overlay the outlines first (`gunfit.py`).
  - Measure distance to a surface, not to its corners: his bald crown was a hairline test against a coarse
    patch's points. A shadow baked under a hanging arm stays when the arm lifts (`paint.finish(shade=)`).
- **Tests at this point:** `dw_tests` 234 passed. On the slice's final layouts: `--walkthrough` 255 trials, 0 failed,
  0 flips; `--doortest` 956 tries, 1 failed (`metro_centraal board_train_1`, a train door untouched by this pass);
  `--wandertest` clean.
- **State before this pass** (branch `claude/bold-planck-j88j0x`, contained in this one): the notes below.

## The bug pass (2026-11-21: read this first)
The user's list: "controls glitch and change direction between rooms, aimed shots don't register,
shots need impact (pushed back after 2-3 pistol hits like RE2), enemies should patrol, he looks
covered in static in the rain, a café interior picture floats outside, he walks through gates and
bins". Each was worked on and has a checker (the user has not yet confirmed them in play):
- Controls: `HeldFrame` (`controls.hpp`) holds the old frame through 0.5 s re-grips and a re-press
  within 1.5 s of a cut; rooms/shots have 0.35 m hysteresis. `--walkthrough`: 255 trials, 0 failed,
  0 flips (was 65), 1-3 cuts a trial (JITTER if more than 4).
- Shooting: a shot waits for him to be on target (`fire_wait_`), fast turn while off it, AIM_RANGE
  25 m, re-lock while aiming. `--shoottest`: 100% hits (was 38%).
- Impact: `Impact` meter (`core.hpp`), `EnemyBrain::knock_back`, `Character::flinch`. Pistol drives
  them back on the 2nd-3rd hit, about 1.5 m in all (it stood 4.7 m from him before the volley, 6.3 to
  6.7 m after).
- Wander: `Wander` (`core.hpp`), 3 in 5 idle Drowned by hash of their key. `--wandertest`.
- Rain static: `RAIN_FS` reads a copy of the finished frame (`scene_`), not the plate; specular
  AA and drop AA in `CHAR_FS`; splats pulled toward the eye.
- Collision: `solid_footprint` (`room_spec.cpp`) gives props boxes from the asset ledger
  (`tools/assets/manifest.json`); never over a spawn/enemy. `tests/test_props.cpp`.
- **Play-test after (2026-11-22): "the doors open but I can't go through" (hall and parlour,
  keyboard).** The hall's Drowned that the thud wakes (`pieter`, `buurman`) stand about a metre
  from the parlour door in a 2.1 m hallway; wandering, one shuffled into the doorway. Fixed:
  `Wander::clear_of` (no wander point or path within 1.4 m of a doorway or door). Also found by ASan:
  `ledger_sizes()` looped over `.items()` of a destroyed temporary (heap corruption, a crash at
  exit; prop sizes possibly garbage). `--doortest` added (it had never been tested: the
  walk-through stands doors open in advance). **This was a guess at the cause: the report was never
  reproduced, and the parlour door still fails from inside. Open.**
- **Lesson: read a test's failures line by line against the old build before reporting.** The user was
  told the parlour door passed when three of its approaches had failed, and that all six failures were
  old when two were new.
- Backgrounds: `room_card(..., shell=)` in `street.py` boxes every window/shop card (dark outside,
  warm inside); the Munttoren door is a card + glass + frame. Found by a contact sheet of all 181
  street plates. Every street was rendered small (320x180, 8 samples) with the old and new builder
  and only shots that changed (>=0.2% of pixels, max >= 80) re-rendered at 2048x1152.

## The cast pass (2026-11-16, merged in PR #8)
All engine-side (no background re-rendered). The user saw the before/after sheets (survivor, the
Drowned, guns and items, then the second pass) before it was merged.
- **Done:**
  - Locs: `dw/strand_tube.hpp` (a smooth lumpy rope per loc, rounded tip), a frayed outline and a
    half shadow in `CHAR_FS` (mat 35). Sanne's hair: the same tubes drawn to a point (rat-tails).
    Hair lets go of its style when the head lies down, and lies on the floor.
  - Detail maps: `tools/assets/detail_maps.py` -> `engine/assets/detail/*.png` (7.7 MB, in git),
    `dw/detail.hpp`, `stamp()` in `CHAR_FS`. Skin, leather, denim, cotton, walnut, gun metal.
  - Skin: light bleed (`bleed`), pores, the lid's shadow on the eye.
  - The Drowned: mat 2 repainted (wax, livor, rot, veins, mould, silt, slippage), a blood bib,
    fouled clothes (`u_drowned`, `soak`), milky bloodshot eyes, darker mouths and guts.
  - Guns: edge wear from how sharply the surface turns (`edge`), walnut scan, invented makers
    (Armi Corvo C9, Halvorsen Model 79: roll marks, status screen, a test). Items rebuilt with
    `crate()` and `cast::print_text`; `MAT_CARD`; `--view item<N>`.
- **Second pass (2026-11-17, at the user's ask: "get the pistol, the drowned faces and hairstyle
  where you want"):**
  - The Drowned's faces: `drowned.stretch_down` draws the jaw down and leaves the face above the
    mouth (it had made the upper lip a snout); the three `.dwc` files are rebuilt. Teeth have gaps
    and rot; dead flesh is dark and clotted. The MakeHuman fetch works from the container
    (`build_characters.py` clones it in seconds, and rebuilds are byte-identical).
  - The pistol: brushed stainless slide (a sheen across the brushing), a matte anodised alloy
    frame a shade darker, black checkered grips (mat 26 is now checkering, not stipple).
  - His hair: swept back off the brow and layered (`cast_survivor.cpp`: `away`, `frontness`,
    `upstream`, and a hug that keeps each loc lying on the head), so from above it is thatch, not
    spokes round the crown.
  - `--view <who>@face,...` frames a face squarely however the head hangs.
- **Left:** the pistol's shape is unchanged (only its finishes); the Drowned's torn mouth corners
  are still painted a bright red in the body files; his hands and hoodie are untouched;
  `cast_drowned.cpp` (the procedural fallback) and the ribbon path in `Character::step_strands`
  are unused.
- **Lessons:**
  - `--still x,z,yaw` takes WORLD metres: the room's `origin` plus the spot in the room. With
    room-local numbers he stands somewhere off screen and the still shows an empty room.
  - In `CHAR_FS`, `p` (`vSurf`) carries a random offset per part (so no two parts share a pattern):
    never read height from `p.y`. Height on the standing body is `up` (`vRest.y`, skinned parts
    only). The old "mud up the legs" read `p.y` and never worked until this session.
  - Texture lookups inside the material branches must use `textureGrad` with derivatives taken
    before any branch (`gQx`, `gQy`), or mip levels break at material borders.
  - Detail maps sit on texture units 8 to 13 for the whole run (`Game::bind_detail`); raylib's
    materials and batches use 0 to 4.
  - A "bug" over his head in a Rokin still was a graffiti tag in the plate. Before chasing a
    stray shape, render with him somewhere else: if it stays put, it is painted.
  - A flat blued face goes uniformly pale in the catalogue view at some angles (it mirrors the
    softbox): judge gun finishes from two angles.
  - A worker restart mid-session kept the tree, the build and the scratchpad; a replaced
    container does not. Each step was committed and pushed as it stood up.

## The look overhaul (2026-11-11 onward, merged in PR #6)
The user's verdict on the whole city at 2048x1152: "far from a polished product"; the debris was
"trash cans in random places" (floating ones "especially bad": "you must be a professional"); cars,
trams and graffiti look "blocky/procedural"; "most things in the world just look too smooth and
rubbery, including the characters"; the target is "an Amsterdam based RE3". And on the tram: "make
this look like an Amsterdam tram... it will look goofy and out of place otherwise".
- **The plan** (tasks #19 to #23): (1) the tram as Amsterdam's own; (2) licensed vehicles and street
  furniture from Sketchfab instead of lofted ones; (3) materials and render settings that keep
  surface detail; (4) characters that are not rubber dolls (engine shading, light, grain);
  (5) graffiti that looks sprayed; then one re-render of every street with all of it, which also
  finishes the re-dress (#18: 20 told rooms still show the old scatter).
- **Done and pushed:**
  - `tools/blender/combino.py`: the five-section tram (a Siemens Combino in all but the maker's
    plate), built hard-surface from CC BY photo reference (layout reference only, no photo pixels):
    white, blue skirt, the blue roof line stepping up to the cab's blue cap, a continuous black band
    of see-through glass, plug doors, bellows, roof gear, pantograph, amber display. Operator
    "SVA" is invented; the three crosses are the city's arms. `"plain": true` (or a metro's
    `"underframe"`) keeps the old body. Look-dev: `vehicle_studio.py --set trams [--day] [--views]`,
    `--set trams_before` for the old one.
  - `tools/pipeline/tram_layout.py`: the five sections' lengths and hinge chain (tested).
  - `builders._wear`: a material's `"silt"` (default 1) scales the flood's mud; gloss paint and
    glass use about 0.4, or the livery drowns in brown.
  - `tools/assets/sketchfab.py` (search, licence gate, fetch, credits, SQLite run log),
    `tools/assets/models.json` (23 CC BY models), `docs/model_credits.md`,
    `tools/blender/model_probe.py` (measure and photograph a model).
- **Also done and pushed (2026-11-15):**
  - `tools/blender/licensed.py`: the `"vehicle"` prop takes a licensed model when the cache has one
    (`"lofted": true` keeps the old body): cars (Punto, Focus, Octavia, Yaris, V70), a Sprinter van
    (ambulance yellow / police white, with projected Dutch striping, lettering, roof bar), a
    delivery van, an army Unimog, two burnt shells and two wrecks. De-badge caps at positions read
    off flat elevations (in metres: `MODELS[...]["badges"]`). `"model": "sf:<key>"` in the kit's
    model prop places a pack piece at its real size (`REAL`), `"tip"` knocks it over. Bikes and
    single body bags use the licensed models. Gotchas: a turned object's `bound_box` over-reaches,
    so sizes come from the vertices (`_extent`); packs' things touch, so pieces are picked by
    material name; `ray_cast` fails on hidden objects, so projection uses `BVHTree.FromPolygons`.
  - `catastrophe.LOOK2` (empty so far) + `DW_LOOK2`: five-section tram colliders
    (`tram_sections(tram, five)`) and wheelie bins (`BINS`) for rooms in it. Scratch build:
    `DW_ROOMS=<dir>/ DW_LOOK2=rokin_noord,rokin_zuid python3 tools/citygen/build_city.py`.
  - `tools/assets/decals.py`: sprayed words in real hands through a can (`HANDS`, `_sprayed`);
    `DRAWN` bumps redraw the cache without renaming decals.
  - Engine: cloth folds in `CHAR_FS` (after the soaked-cloth block), an unsharp pass in `POST_FS`.
  - `tools/dev/render_queue.sh <specs dir> <queue file>`: restart-safe queue (renders only missing
    shots, packs, copies the spec in). `render_rooms.py --samples N --filter W` for look-dev.
- **The rollout is DONE (2026-11-16 16:00): all 27 story rooms re-rendered at 2048x1152 with the
  second look, each committed with its spec and set membership (`catastrophe.DRESSED` and `LOOK2`
  now hold every story room).** It ran about 22 h, through four container reboots.
  - Lessons from the run: a pass that changes a thing after the story placed its dead must keep
    the old shape for the story (`"size0"`, like barriers' `"pos0"`), or the generator is not
    idempotent (the Dam's bendy buses); `commit_room.py` takes several rooms at once (the tests read
    every spec on disk); the tour boat is an outdoor room with a shelter's use (`CABINS`: belongings
    on its landing stage, never in its one-person aisle). Keep-awake waiters must only read log
    lines written after they start.
  - To render again: `tools/dev/render_queue.sh <specs dir> <queue file>` and
    `tools/dev/auto_commit.sh <queue log> "<what>"`, detached with `setsid nohup`, plus one tracked
    background waiter (2 h limit; re-arm it). A replaced container loses `pipeline_out/`: refill it
    with `polyhaven.py fetch`, `photos.py fetch`, `sketchfab.py fetch`, `decals.py make`,
    `python3 tools/art/coats.py`.
- **Still open:** Dutch number plates (the licensed cars carry foreign ones); the city bus says
  "TOWN BUS"; abandoned cars along the streets (RE3 has them everywhere); the Beurs mortuary's rows
  of bags are still our own; the army truck's badge cap is unverified; textures at 2k need a
  machine with more than 15 GB. (Characters: see "The cast pass" above.)
- **Lesson, the hard way:** after a long idle the container is replaced: everything uncommitted,
  the scratchpad and /opt are gone (a whole tram model was lost once). Commit and push work in
  progress as soon as it stands up; keep tools in the repo, not the scratchpad. The environment
  "dwater" now has a setup script (apt packages, SciPy, Blender 4.5.9), unproven until a fresh
  container starts. Refill the caches with `polyhaven.py fetch`, `photos.py fetch`,
  `sketchfab.py fetch`.
- **Network:** `commons.wikimedia.org` is blocked and `upload.wikimedia.org` rate-limits quickly
  (use Openverse's API and Flickr's `live.staticflickr.com` files). The Sketchfab token is a
  network secret on the environment (never in code).


## In one paragraph
The route runs end to end on pre-rendered backgrounds, from the canal house through central
Amsterdam to Station Noord, where a "to be continued" card returns to a new title screen. The
session of 2026-11-08 answered the user's playtest ("controls reverse at room transitions"; "the
camera shots outside and in the big halls are way too wide; think RE3's city"):
- **Controls:** a held stick never turns him round at a cut (`HeldFrame`, `controls.hpp`);
  `--walkthrough <report.txt>` proves it on every doorway and staircase (255 tries, none turn
  back). Without the report file it starts the game and waits for input forever. On the whole
  city at 2048x1152 (2026-11-10): 255 trials, 0 failed, 65 flips on a re-press.
- **The wide rooms are cordoned** (user's choice, over "keep open with ~430 shots"): crowd-barrier
  lanes through the Dam, Stationsplein, Rembrandtplein, Muntplein, Thorbeckeplein, Rokin and
  Damrak (`tools/citygen/barricades.py`).
- **Their cameras are planned by rule** (`tools/citygen/cameras.py`): 254 shots in 27 rooms where
  there were about 95; he stands about a fifth of the picture high (5 to 10 percent before).
- **Plates stream by shot** (`dw/streaming.hpp`), not by room.
- **Rain on the whole shot** (`dw/rain.hpp`, `RAIN_FS`, `SPLASH_FS`): eight depth-tested sheets from
  1.2 to 34 m in front of the camera, not a box following him; brighter where it's lit from behind.
- **Motion capture** (`tools/anim/bake_mocap.py`, `dw/mocap.hpp`, `docs/motion_credits.md`): his
  sneak (Swat), walk and run (Rushed) and idle (Neutral), and the Drowned's three shambles
  (DragRightLeg, Drunk, BentForward), from the 100STYLE dataset (CC BY 4.0). The dataset isn't in the
  repo: re-bake from Zenodo record 8127870 (1.5 GB). Next for it: turning on the spot, starts and
  stops, a limp from LimpLeft/LimpRight, foot IK on slopes and steps.
- **State at the end of the session:** every new shot is rendered (preview), packed and pushed on
  `claude/bold-ritchie-dow5ha`; tests, tools tests, the walk-through and the 97-setup capture pass.
  Not merged yet: open the PR when the user asks to play it.
- **"Tight camera overall" (the user, after playing):** measured his height in every shot over the
  floor it covers: about a fifth of the picture in the city and big halls (212 of 282 shots under
  a quarter); the canal house, which feels right, about two-fifths. Pickups 15-20 px tall. The
  user chose the following view (REmake-style window over each fixed shot, `dw/framing.hpp`):
  **step 1 done** (engine only, on today's 720-line plates, soft when zoomed), plus a fill light
  on the characters in the dark. **Step 2 waits on the user:** re-render all 282 plates at
  2048x1152 (about 12-16 h of container CPU; plates 0.4 GB to about 1 GB, maybe JPEG colour), and
  fix the spots where something hides him (Dam shot l, behind the field-hospital tent).

Earlier sessions: the city (areas 2 to 8), the shops' interior pass, the colour pass (Amsterdam's own
colours on a spooky night), modelled tulips, a basic title screen. Everything up to PR #5 is merged
into `claude/inspiring-turing-gl0kys`. All backgrounds are preview quality at 1280x720 (Cycles on
the container's CPU).

## The catastrophe pass (2026-11-09, the user asleep: "keep building, professional game polish")
- The user's direction: "lived in, dirty, run down, like a real catastrophic event happened";
  RE3's Raccoon City; vehicles must not be blocks; "bodies in the pre-rendered environments do a
  lot of story telling". Brief: `docs/city_aftermath.md` ("The night itself").
- Rokin is the hand-told slice (`catastrophe.rokin_zuid/noord`); the Dam and Stationsplein are
  hand-told on top of `auto_story`; every other street and hall is told by rule (`auto_story`).
- **Commit rule:** a room joins `catastrophe.ACTIVE` (hand-told) or `AUTO` (by rule) in the same
  commit as its re-rendered plates, so a room's cameras and pictures always agree. The overnight
  queue renders from a scratch copy built with `DW_ROOMS=<scratch>/rooms_next/ DW_STORIES=<ids>`
  and copies each room's spec into `game/data/rooms` beside its packed plates
  (scratchpad `tools/qcity.sh`, `qcity.txt`, `qcity.log`).
- Renders are now 2048x1152 (the following view's step 2), about 6 minutes a shot on the
  container: the whole city is about a day.
- **Vehicles:** `tools/blender/vehicles.py` (cars, vans, bus, army truck, trams, the metro);
  Poly Haven has no vehicles; Sketchfab has CC BY ones but downloading needs the user's API token
  (a network secret for api.sketchfab.com on the "dwater" environment): not asked overnight.
- **The dead** are engine bodies (the room's "dead"), not Blender figures: the skin-modifier
  figures in `characters.py` looked like inflated mannequins.
- **Props remodelled overnight** (studio-tested: `vehicle_studio.py --set plant|boats`): the
  lighting tower (`vehicles.light_tower`), the kermis stalls (`fair.stall`), the canal boats'
  hull (`landmarks.canal_boat`), the kiosk (`city.kiosk`). Rooms rendered before a remodel keep
  the old model in their plates (Rokin zuid's three boats).
- **Camera occluders by shape** (`cameras._occluders`): a tent or a platform canopy hides him only
  by its roof, the National Monument by its pillar, lions and curved wall. This fixed Dam shot l
  (16% seen), Station Noord (every shot "0% seen" under its canopy) and moved Rokin noord e and g
  and Stationsplein l. Rokin noord's e and g are re-rendered after its run (scratchpad
  `tools/qafter.sh` pauses the queue, renders them, restarts it); until its new spec and plates
  are committed, `test_catastrophe` fails on rokin_noord (its committed shots predate the rule).
  The rule also covers the Kalverstraat's garlands (only their hanging lights) and the
  Bloemenmarkt's stalls (their glasshouse stands behind their spot).
- **The dead, polished (engine-side, no re-render):** face-down bodies lie flat (they did
  push-ups: the face-up limb pose on a prone root); half are mirrored; one or two a street sit
  slumped against a shop front or a vehicle (`catastrophe.slumped`, the pipeline's last pass, it
  touches no props); every body lies on its pavement's height (`ground_y`); their blood is pooled
  when you arrive. The fire shader churns, tears into licks and throws embers.
- **Committing a rendered room:** scratchpad `tools/commit_room.py <room> "<line>"` adds it to
  `catastrophe.ACTIVE` (hand-told) or `AUTO`, runs the story and camera tests, commits its
  plates, spec and the set, and pushes. (`test_catastrophe`'s room left alone is the canal
  house's voorkamer.)
- **The whole city is at 2048x1152 (finished 2026-11-10 17:54):** the 25 told rooms (Rokin zuid
  and noord, the Dam, Stationsplein ACTIVE; every other street, hall and shop AUTO) and the 16
  untold interiors (their plates only: `commit_room.py <room> "<line>" --plain`). Re-check a room's stills in-engine with scratchpad `tools/rk_stills.py <tag> <room>`.
- **Known, left as is:** some rule-placed dead on the Dam lie where no shot sees them (moving them
  would shift the silt's seed and the plates with it); Rokin zuid's canal boats keep the old hull;
  Centraal hall's shots m and p look over a low wall at their floor (they see it; not pretty).
  (Fixed: Centraal hall's n and o, the Nieuwe Kerk's b, by `cameras.AVOID`.)
- **Container restarts** (one at 01:23 on 2026-11-10, mid-Dam) kill the queue and the render in
  flight. The queue (`qcity.sh`) now resumes a room it started and never finished: it renders only
  the shots missing a colour or depth file (`--shots`), and logs `<room> resume [ids]`. To restart:
  put the room back at the head of `qcity.txt` and launch `setsid nohup bash tools/qcity.sh`.
- **Lessons:** the depth pass's emission override made every triangle a light (a street's
  light tree went past 12 GB and was killed): its emission sampling is off now. The camera
  planner took the least-bad camera when none of its cheapest sixty saw him (a shot with 0%
  visible); story streets now look further and split only when both halves can be filmed.
  Building a room file from a story must happen before the cordons (barriers fence what stands).

## Merged PRs (gosaultech/dwater, base `claude/inspiring-turing-gl0kys`)
1. #1: the city route from the canal house to Damrak, the realism pass, rain, the ending.
2. #2: the route to its end (the Stationsplein, Centraal's hall, metro line 52, Station Noord),
   Centraal rebuilt, roof fixes.
3. #3: the interior pass: photographed stock (CC BY, credited) and denser fixtures in twelve shops.
4. #4: Amsterdam's colours on a spooky night, modelled tulips, the title screen; 33 rooms re-rendered.

## The game now
- **Rooms by storey** (`game/data/rooms/*.json`; the storey is in each file):
  - Canal house: -1 kelder, souterrain, waterpoort; 0 gang, voorkamer, bibliotheek, herengracht
    (the street outside); 2 badkamer (built, waiting for its stairs).
  - 10: thorbeckeplein, rembrandtplein.
  - 11: reguliersbreestraat, muntplein, bloemenmarkt, plus apotheek, bioscoop, bloemenkraam.
  - 12: rokin_zuid, rokin_noord, plus hotel_lobby, politiepost, metro_rokin.
  - 13: kalverstraat, kalverstraat_noord, kalversteeg, plus drogist, juwelier, wapenhandel.
  - 14: dam, plus nieuwe_kerk, warenhuis, beveiliging.
  - 15: damrak_zuid, damrak_noord, rondvaartboot, plus beurs_zaal, hotel_bar, magazijn,
    souvenirwinkel, wisselkantoor.
  - 16: stationsplein, centraal_hal. 17: metro_centraal. 18: station_noord (the "end"
    interactable).
- **Engine features:**
  - Combat: both guns, reloads, kick, dodge, counters, gore.
  - Screens: the status screen (items, files, map), the death screen, the end card, the title
    screen.
  - Movement and options: seamless doorways on a storey; a short dark beat between storeys; the
    pause menu with options saved in SQLite next to the telemetry (`damned_waters.db`).
- **Title screen** (basic, by the user's choice for now):
  - Black screen; "DAMNED WATERS" in IM FELL English, then New Game / Quit, with the
    `title_drone` loop underneath.
  - New Game fades to black and runs `reset_fight()`. The end card returns to the title on a press.
  - `--room <id>` skips the title.
  - Code: `include/dw/title.hpp` (pure, tested in `tests/test_title.cpp`) and
    `Game::open_title/update_title/draw_title`. Capture stage 96 is `title_screen`.

## How the city is made
- **Generators** (`tools/citygen/area3.py` .. `area8.py`) write the RoomSpecs.
- **`build_city.py`** runs, in order:
  1. the generators, in ORDER;
  2. `aftermath13` (the evacuation's leavings, applied once);
  3. the KEPT rooms (thorbeckeplein, rembrandtplein, herengracht), which carry hand edits and are
     dressed in place: sky set to `common.SKY`, the clinker road re-tinted to `common.BRICKS`;
  4. the interior pass, `tools/citygen/interiors.py`. It is idempotent: what it adds is marked
     `"interior"` and replaced on every run. It also sets each shop's wall paint from `PAINT`.
  5. the cordons (`barricades.py`: LANES per room, barrier lines generated where a lane's edge
     crosses open floor, MOVES puts Drowned/items/spawns into lanes; idempotent, marked
     `"barricade"`), then the camera pass (`cameras.py`: replaces "shots" of every room in its
     ROOMS; `python3 tools/citygen/cameras.py report` prints each shot's numbers). Both tested.
- `area2.py` is reference only: its rooms carry hand edits.
- **Doors between storeys:** a "door" interactable within 1.6 m of the doorway (a test enforces
  this), or `"board": true` for interact-only beats such as the train doors. Seamless doorways on
  the same storey are paired 0.3 m apart.
- **Blender** (`tools/blender/`) builds each room from its spec:
  - `builders.py`, plus kits: `street.py` (facades, lamps, `FRONTS` paint), `landmarks.py`,
    `city.py` (trams), `station.py`, `shops.py`, `photos.py` (photo cards behind shelf edges),
    `flowers.py` (modelled tulips), `surfaces.py` (Poly Haven PBR scans).
  - Neighbouring streets within 40 m are built for outdoor rooms. A prop's `"encloses"` drops a
    landmark when the room inside it renders.
- **The look** (keep to it): Amsterdam's own colours on a spooky night.
  - `surfaces.GRADE` corrects each scan's hue and saturation (they were all orange or tan):
    red-brown brick, a dark purple-brown clinker road, grey pavements and cobbles. Any material
    can also set `"hue"` and `"sat"`.
  - `common.SKY` is cool moonlight; street lamps are warm-white; exit signs glow green.
  - Each shop's walls are painted on a neutral plaster (`common.plaster`, `interiors.PAINT`).
  - The engine's post grade lives in `engine/src/shaders.cpp` (`POST_FS`): saturation 1.05, blue
    shadows, a gentle S-curve, a vignette. Judge renders through it.
- **Photos:** `tools/assets/photos.json` lists 11 CC BY photos, cropped onto cards.
  `python3 tools/assets/photos.py fetch` downloads them; `credits` rewrites
  `docs/photo_credits.md`. Flowers are modelled, never photographed (the user rejected flat flower
  photos).

## Working in the cloud container
- **Setup in a fresh container:**
  - `apt-get install -y libxrandr-dev libxinerama-dev libxcursor-dev libxi-dev libgl1-mesa-dev
    libsqlite3-dev xvfb ninja-build libgtest-dev`, and `pip install numpy scipy pillow`.
  - Blender 4.5 LTS:
    `mkdir -p /opt/blender && curl -L -o /tmp/b.tar.xz https://download.blender.org/release/Blender4.5/blender-4.5.9-linux-x64.tar.xz && tar xf /tmp/b.tar.xz -C /opt/blender`.
  - Texture and model caches (outside git): `python3 tools/assets/polyhaven.py fetch` and
    `python3 tools/assets/photos.py fetch`.
- **Memory and CPU:** the container has 15 GB and 4 cores, and a street peaks at about 6 GB.
  Run one Blender at a time: two at once ran out of memory and one was killed.
- **The render queue** (keep it in the scratchpad):
  - Rooms are popped off `queue.txt`, one at a time, each waiting for 9 GB free.
  - Start it detached with `setsid nohup ./qlane.sh 999999 > lane.log 2>&1 < /dev/null &`, so the
    tool's two-hour limit can't cut it off.
  - Wait on it with one background `until grep -q LANEDONE lane.log; do sleep 30; done`, and
    re-arm that waiter if it times out.
  - A container restart kills the render in flight. Find the room whose log lacks "Blender quit"
    and put it back at the front of the queue.
  - The script:
    ```bash
    #!/bin/bash
    S=/tmp/claude-0/<project>/<session>/scratchpad   # this session's scratchpad
    Q=$S/queue.txt
    cd /home/user/dwater
    while true; do
      r=$(flock $Q.lock sh -c "head -1 $Q; sed -i 1d $Q"); [ -z "$r" ] && break
      while [ $(awk '/MemAvailable/ {print int($2/1048576)}' /proc/meminfo) -lt 9 ]; do sleep 15; done
      /opt/blender/blender-4.5.9-linux-x64/blender -b --factory-startup -P tools/blender/render_rooms.py -- \
        --rooms $r --quality preview --res 1280x720 --out pipeline_out/renders > $S/full_$r.log 2>&1
      echo "$r $? $(date +%T)"
    done
    echo LANEDONE
    ```
- **Timings:** shops take 2 to 5 minutes each, streets 6 to 17. A full city re-render (33 rooms)
  took about 4 hours.
- **Packing:** pack only the rooms that were re-rendered. Symlink them into a directory and run
  `depth_pack.py --src` on it. Unchanged depth plates come out byte-identical.
- **Before committing:** run the four Python suites, `dw_tests`, and a full `--capture`. Then
  commit the plates and push.

## Gotchas learned
- `fan_prism` sweeps along its frame's W axis from 0 to depth. A negative depth put roofs beside
  their buildings.
- Light linking: a ground surface lit only by its own room's lights rendered black inside the hall.
- `| tail` hides a failing exit code; use `set -o pipefail`. One commit went in with a failing
  pipeline test this way.
- A generator with its own hard-coded output path ignored `DW_ROOMS` (now fixed in area2 and area3).
- The engine lights characters with only the first 8 room lights.
- After a merge, the local `origin/<default>` ref can be stale. A post-merge fetch was once denied
  by the permission classifier; check PR state with the GitHub tools instead, and don't work
  around a denial.
- `merge_pull_request` wants the full 40-character head SHA.
- **Cameras, learned from the pilot renders:** a camera planned on floor maths alone stood under
  stall canopies, over a van's floodlight and against shop awnings. The planner now keeps clear of
  everything standing (solid or not, at its own height), of lights in 3D, of walls except along a
  passage's own span (a whole side once counted as open because one passage was on it). Contact
  sheets of in-game stills (`--still` per shot) are the review; a dark wall filling half a small
  thumbnail can look like a bug when it's only an unlit facade, so look at the full frame.
- **Flips at thresholds** come from the cameras either side facing each other, not from either
  one alone: making the first shot past a door "look the way he walks in" made it worse. Rooms
  along the route share a travel direction, so their cameras agree; entry zones hold close to it.
- **The container sleeps when the session is idle** (about five minutes after the last turn ends)
  unless a tracked background task (a Bash `run_in_background` waiter) is still running, and that
  kills a detached render queue too. A `send_later` check-in does not keep it awake. Keep a waiter
  armed for the whole render: one that returns at a milestone (the next N rooms done) under the
  two-hour limit, then arm the next.
- **Render queue and plans:** a Blender run reads the room files when that room starts, so
  changing the planner mid-queue leaves rendered rooms on the old shots. Freeze the planner first;
  compare a room's shots with a saved copy to find the few to re-render (`--shots a,b`).
- `depth_pack.py --prune` removes plates of shots a room no longer has; pack re-rendered rooms with it.
- The camera planner only knows its own room's props: a camera standing out through a passage can
  hang over the next street's kiosk (Rembrandtplein m, n did; fixed with `AVOID`). The general fix,
  not yet done: read the neighbours' props near passages into `_avoid`.
- A fresh container's asset fetch: the shelf-stock scans (shops.py's `SCANS`) and "ph:<id>" textures
  named in kit code were both missed or mis-fetched before this session's fixes; if a render stops on
  a missing or map-less asset, `polyhaven.py fetch` again (it now asks Poly Haven what each asset is).

## Decisions the user made
- **The big squares are channelled** with the evacuation's crowd-barrier lanes (chosen over keeping
  them open with ~430 shots, or looser framing in the squares), for RE3-style framing.
- **Fix the fixed-camera bugs before** the over-the-shoulder camera.
- The gun shop (`wapenhandel`) stays as it is ("ignore the gunshop becoming a regular shop for
  now"). Weapons can also be hidden in ordinary shops; the police post has an armoury.
- The title screen stays basic for now: no background image, and no Continue until there are saves.
- Don't render more than the change needs (the user is careful with credits).

## Open, in order (ask before starting the big ones)
0. **The user's playtest notes** (they are writing them up): more bugs in the fixed cameras and
   controls are coming. The over-the-shoulder camera with an on-the-fly toggle (R3 / V) is on hold
   by the user's choice until the bugs are done; the plan for it is in the 2026-11-08 session (a
   box-room prototype first, then real room geometry, then baked lighting).
1. **Waiting on the user:** should the cellar (`kelder`) and the water gate (`waterpoort`) lose
   their strong teal, cold-lit look? It predates the colour pass.
2. **Task #20: the interior pass, part 2.** Match each shop's camera and light to a reference
   photo of a real shop of its kind, and check them side by side.
3. **Saves** (the typewriter), then a Continue on the title screen.
4. **What lies past Noord** (the README's next area).
5. **Final-quality backgrounds** on the user's M4 Pro:
   `python3 tools/pipeline/build_backgrounds.py --quality final --gpu`.
6. **Deferred items:**
   - #27, a palm arch joint for the 870's right wrist (a rig change, then refit with
     `--fitgrips`, `--fitpistol`, `--fit870`);
   - reload tuning from the user's playtests;
   - rumble and SDL3; the cyclist and other creatures.
