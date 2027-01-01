<!-- damned_waters/docs/handoff/rooms_session_prompt.md -->
<!-- Purpose: the current brief (2026-12-30): bring every old room and street up to the approved ones, and build new ones to the same standard. Written so a brand-new session can pick up without the old one. The block below is the first message to paste. -->

# Every room to the standard, one picture at a time

Paste this as the first message of a new Claude Code session on `gosaultech/dwater`:

```text
Continue Damned Waters (repo gosaultech/dwater), a survival-horror game set in Amsterdam on the
night the water came: fixed cameras over pre-rendered backgrounds, in the spirit of RE9. engine/ is
C++17 / raylib 5.5; the backgrounds are built and rendered by Python in Blender. It is a demo now
and will grow: many rooms are still to be rebuilt, and new ones will be added.

FIRST: the newest work is NOT on the default branch. Run
  git fetch origin claude/vigilant-ride-9mig0k && git merge --ff-only FETCH_HEAD
on the branch this session is given. Then:
1. Start the art setup in the background; it takes a while on a new machine:
   setsid nohup tools/dev/setup_art.sh > /tmp/setup_art.log 2>&1 &
2. Read CLAUDE.md, docs/room_standard.md (the standard: every rule and every step in it is
   binding), docs/art_direction.md and docs/handoff/rooms_session_prompt.md (this brief). Read your
   memories of this project. Don't read session_memory.md through: look things up in it.
3. Look at docs/handoff/pictures: parlour_the_standard.jpg, library_the_standard.jpg and
   anker_the_standard.jpg. That is the level. interiors_2026-12-30.jpg shows how far the old rooms are from it.

THE JOB: rebuild the old rooms to the standard, in the brief's order, starting with the hotel lobby
(hotel_lobby). It has a layout and a strong idea; the brief says what is still wrong with it. Make
ONE picture of it, finish it, hold it beside the parlour, and show me both with its room card.
Then stop until I approve it. After that: its other views, into the game, tested, and on to the
next room the same way.

HOW I WORK: I'm the game director. Quality over quantity, always: never below the canal house and
the Herengracht. Short bullets and pictures, best frames out of the game itself with him in them.
Look at your own work at full size, critically, before I see it, and tell me what is still wrong:
I'd rather hear it from you. Decide small things yourself. I pay for tokens, not CPU: queue renders
in the background and wait for them. Push only to your own branch; the playtest branch
(claude/canal-house-playtest) and pull requests only when I say so.
```

## Since 2027-01-01: one build, all 43 rooms, and the action
- All six room branches are merged on `claude/project-thread-mo1idq`. The user wants a demo that is "very action oriented", "clippable, and reel-able", with nothing blocking the way from the first room to the last.
- `engine/README.md`, "The action", says how the fights, the bot that plays the route and the clip tool work. Who stands where: `tools/citygen/action.py`.
- Still to do, cosmetic: views that look onto a street rebuilt in another branch still show its old neighbour (the lists are in "The order" and in this project's memory).

## Where everything stood (2026-12-30)
- **One branch has everything:** `claude/vigilant-ride-9mig0k`. The user plays from `claude/canal-house-playtest`, which has all of the game's code and pictures up to that day.
- **Places:** 11 of 43 meet the standard (`python3 tools/dev/standard.py --all`). `docs/handoff/pictures/interiors_2026-12-30.jpg` shows all 28 interiors.
- **Him: done for now** (the user has moved on to the rooms). Face, locs, movement, gun handling, empty hands: `engine/README.md`, "How he moves" and "How he holds the guns". Leave him alone unless asked. If he is
  touched: both hands on a gun in every pose, elbows at his ribs, no muzzle ever at his own legs, no held poses; film him (`tools/dev/film_him.sh`) and measure him (`--motion`).
- **The user's words** on rooms, streets, effects and him are in your memories of this project and in `docs/room_standard.md`. They count for more than anything else written here.

## The order
The rooms off a finished street come first: walking from a finished street into an old room shows the gap most. Then each street together with its shops, so nothing is drawn twice.

| # | Place | Views | It has | For the room card (its own texts; the ideas marked ? are proposals, not yet put to the user) |
| --- | --- | --- | --- | --- |
| 1 | `hotel_lobby`, off the south Rokin | 4 | rebuilt and in the game (2026-12-30); approved by the user on 2026-12-31 ("It looks good") | below |
| 2 | `politiepost`, off the north Rokin | 3 | rebuilt (2026-12-31), waiting for the user's notes | "Five rooms, 31 December", below |
| 3 | `metro_rokin`, off the north Rokin | 2 | rebuilt (2026-12-31), waiting for the user's notes | "Five rooms, 31 December", below |
| 4 | `nieuwe_kerk`, off the Dam | 7 | rebuilt (2026-12-31), waiting for the user's notes | "Five rooms, 31 December", below |
| 5 | `reguliersbreestraat` with `bioscoop` and `apotheek` | 7, 4, 3 | rebuilt and in the game (2026-12-31); the user, 2027-01-01: "approved for now" | Premiere night: the searchlight across the red carpet and a full champagne tower; the marquee through the pharmacy's smashed front onto its wall of drawers. |
| 6 | `muntplein`; `bloemenmarkt` with `bloemenkraam` | 7; 6, 2 | rebuilt and in the game (2026-12-31); the user, 2027-01-01: "approved for now". Views that look at the Kalverstraat or Rokin may need drawing again after the merge | The helicopter in the Munttoren, the bell through the paving; the sheeted dead among the flowers, a searchlight low over them. |
| 7 | `dam`, `damrak_zuid`, `damrak_noord`, with `beurs_zaal`, `rondvaartboot` | 13, 5, 5; 6, 4 | rebuilt (2026-12-31), in the game; the user: "approved for now" (2027-01-01) | below |
| 7b | `warenhuis`, `beveiliging`, `hotel_bar` | 5, 1, 2 | nothing new | The department store that smells of roses and canal. |
| 8 | `kalverstraat`, `kalverstraat_noord`, `kalversteeg`, with `drogist`, `juwelier`, `souvenirwinkel`, `magazijn`, `wapenhandel`, `wisselkantoor` | 16, 8, 2; 1 each | nothing new | Six shops that all look like one shop now. Each needs its trade: the jeweller's open safe, the gunsmith's chained rifles. Give each 2 or 3 views, not one. |
| 9 | `stationsplein`, `centraal_hal`, `metro_centraal`, `station_noord` | 9, 6, 4, 5 | rebuilt, approved 2027-01-01 ("looks good for now") | below; "METRO 52, NOORD, 00:30. STAAT KLAAR." The demo's end. |
| 10 | `badkamer`, the canal house's attic | 2 | rebuilt (2026-12-31), waiting for the user's notes | "Five rooms, 31 December", below |

**Fewer views, each a picture.** The Dam has 26 cameras because a script placed them. The finished Rokin does 26 by 80 m with 12. Cut a place's views down when you lay it out again.

## The six small shops (`tools/citygen/{juwelier,wapenhandel,drogist,souvenirwinkel,magazijn,wisselkantoor}.py`)
Rebuilt on 2026-12-31, all six in the game, 16 views, every gate and playtest passed (but see below). The user approved all six on 2027-01-01 ("approved for now"): adjustments may still come. Each is one idea and one hard lamp:
`juwelier` its open strongroom; `wapenhandel` a stag before a lantern, and the receipts of the guns he lent; `drogist` a gaper over candles;
`souvenirwinkel` clogs over a lamp that fell; `magazijn` a bed up on a shelf; `wisselkantoor` hands on the cashiers' glass. Shared parts: `tools/blender/winkels.py`.
- **Draw again when the streets change**: `juwelier/b`, `wapenhandel/b`, `drogist/b` and `c`, `souvenirwinkel/b`, `wisselkantoor/b` look out on one (the others only at an edge).
- Still so, honestly: `juwelier/a` its left wall nearly black; `souvenirwinkel/b` he is a silhouette from behind; `drogist/c` he is dark away from the candles; `wapenhandel/b`, `c` the
  floor behind the counter close to black; `magazijn/b` the cartons mostly hide the bed.
- `--wandertest` from any room on the Damrak's side fails on `in_de_rij` and `op_de_schragen` (`beurs_zaal`), who stand inside something. Not the shops' fault.
- Leave a room's own street out of `DW_SKIP` when you draw its finals: `kalverstraat` for the first three, the Damrak for `souvenirwinkel` and `wisselkantoor`.
- A wall of glass (`winkels.helder(wall=True)`) stays out of the depth plate, so people show behind it. A showcase's lid stays in, or he seems to stand on the case.
- His shadow near a lamp comes out pitch black: that is the lamp's `shadow=`, not the draft. 0.9 is enough for a lamp he can stand beside.

## The hotel lobby (`tools/citygen/hotel_lobby.py`)
Rebuilt on 2026-12-30, four views, passing every gate and playtest. The user approved view `a` before the others were made. The idea held: the chandelier has come down and burns on in the water, so the light in
a grand hotel comes from the floor. `a` past the desk to the lift, `b` the way in, `c` the lift over the sofa, `d` the stairs shut with beds (added: `b` only saw the beds edge-on).
Still so, honestly:
- cold light only just passes (4%, 3% asked, the approved rooms 14%): red silk drinks blue light, so `b` and `d` read almost wholly warm;
- behind the desk in `b` is nearly black, and the beds up there are seen from the side;
- it was made without looking at photographs of real lobbies: Wikimedia and Openverse refused every search that day.
What it taught:
- **Settle every view in `lookdev.sh`, look at it full size, and stand him in it, before any final.** Two finals were drawn twice for a stair post with corners and a doorway with no frame round it.
- The game hangs its own door leaf: paint a surround for it (`portaal`), or it floats in a glass front.
- A lamp strong enough to be seen on red walls burns him white. Give it `people_power` (what falls on him) apart from what the painter uses.

## Centraal Station (`tools/citygen/stationsplein.py`, `centraal_hal.py`, `metro_centraal.py`, `station_noord.py`)
Rebuilt on 2026-12-31, all four, without a stop for approval (the user: "Just go through, rebuild all the remaining rooms and show me pictures"). One line down through the four: what the water did, then what it left alone.
- **The square:** a wave of 2300 bicycles stands before the station, thrown against a tram, with a way cut through it. The light is the army's floodlight, knocked over and still on.
- **The hall:** the 23:47 to Haarlem came in through the window. Its own headlamps light the room.
- **Line 52:** the last train north, warm, empty, every door open; across from it the one before, nose up in black water with its lamp on. Nine pushchairs in a row between them.
- **Noord:** 180 beds made up in still water. Nobody came.

Still so, honestly:
- no photographs were looked at (Wikimedia refused every search): the station's front is from knowledge of the building, simplified, and the hall's arches are freer than the real ones;
- the trains are a scanned London carriage repainted: a Dutch eye will see it isn't an M5 or a Sprinter;
- the bins, ticket machines and lockers are clean and plain; the evacuation boards' posts cover the ends of the words in the hall;
- Noord's water is so still that it reads as a dark floor in view d;
- the square's great window shows a café's panorama, not the station's own room;
- `damrak_noord` looks onto the square and still shows the old station: draw its views again once both are approved.
What it taught:
- A room's wall is also the back of its neighbour's front: the hall's dark window backs stood out through the station's doors. Look at a shared wall from both sides.
- Weigh a list of scans by what they are, not by their place in it: one was missing, everything shifted by three, and the wave came out blue.
- `render_rooms.py --depth-only` answers "is there enough close to the lens" in a minute, without drawing.
- A street's draft must be a multiple of 256 wide (768x432): the mist refuses anything else.
- Small drafts hide some faults, and four came out only at full size: look at the first final of a place before queueing the rest. Rails as thin rods are pipes from two metres (`"head"` on a track gives them a
  flat top and a groove). A row of houses has no side walls: where it is seen end on, a tall one's roof hangs in the air (`"solid"` on a row, `"far_solid"` on the room for the next street's houses). Water that stops at 150 m has
  an edge, and the sky smears under it: run it on for 700 m.
- The shooting test hits nothing in a room without a Drowned (`station_noord`): it has nobody to aim at. With one added, 153 of 153.

## Five rooms, 31 December: `politiepost`, `metro_rokin`, `nieuwe_kerk`, `hotel_bar`, `badkamer`
The user asked for the pictures without a stop after the first one ("Just go through, rebuild all the remaining rooms and show me pictures then i can tell you what needs to be adjusted for each"), so none is in
`APPROVED` yet. Each has a layout (`tools/citygen/<room>.py`), a test beside it, and pieces of its own (`tools/blender/`: `zakelijk` + `bureau`, `metrohal`, `kerk`, `hotelbar`, `badhuis`).
- `politiepost`: a searchlight left burning in the cells, so the bars lie in shadow over the whole office; the armoury cage with its racks empty.
- `metro_rokin`: the escalators run down into water that is still lit from below.
- `nieuwe_kerk`: camp beds under the vaults, the organ's bellows still going, WATER on the wall and in the register.
- `hotel_bar`: every glass in the house filled and set out in rings on the floor, one candle in the middle.
- `badkamer`: the bath full and still, hair on the water, wet footprints going up to it and none coming back.

- the game's own door leaf looks laid on: a flat brown one in the church, a thin black frame in the metro's and the bar's glass fronts;
- the glass wings of the metro's gates hide him as if they were solid;
- the church is very dark by the register and behind the organ;
- `playtests.sh` on `hotel_bar` fails `wander` over two people in `beurs_zaal` (`in_de_rij`, `op_de_schragen` stand inside something), as it did before; `badkamer` fails `shoot`, as its old room did (nobody there to hit).

What they taught:
- **Look at the first final at full size before the second starts.** The police desk had its lamp standing on the telephone; no draft at 640 pixels showed it.
- **Hundreds of glasses are not glass.** Refraction inside refraction goes black. `hotelbar.grachtglas` lets light straight through and adds the gloss; the scene needs 96 transparent bounces. Its Fresnel must turn round on a back face
  (`Backfacing`), or every wine glass holds a glowing egg: nobody saw it until a glass stood a metre from the lens.
- **Measure what stands near the lens before the finals** (`tools/dev/nearby.py`, 15 seconds on the draft's scene). The church's seven finals were drawn, looked right, and four failed that gate. A step back behind
  a pew or a sheeted bed mended them, and the pictures got better for it.
- Check which street a room stands on (`origin`) before leaving streets out with `DW_SKIP`: Hotel de IJ is on `damrak_noord`.

## The Dam, Damrak, the Beurs and the tour boat (`tools/citygen/dam.py`, `damrak_zuid.py`, `damrak_noord.py`, `beurs_zaal.py`, `rondvaartboot.py`)
Rebuilt on 2026-12-31 without a stop after the first picture (the user asked for that). One picture carries each place:
- **the Dam:** a funfair left running with nobody on it, and before it the evacuation queue as a line of suitcases;
- **the south Damrak:** the Beurs' gate with MORTUARIUM over it and a cold lorry standing open, lit;
- **the north Damrak:** the houses across the water with somebody standing at every lit window;
- **the Beurs:** the rows of the dead under the iron roof, numbered, one wrapping empty; hospital screens close by the lens;
- **the boat:** a lamp on every table and a life vest on every seat; handprints on the outside of the glass.

- the roundabout's horses are one statue repainted (Sketchfab gave nothing that day), and the evacuation buses are city buses, not coaches;
- De Zwerm's window has no figures in it; the ambulance is cleaner than the night it had.
- The ambulance scan had a car maker's star on its hubcaps and a name on its tyres: `hero_slim.py` takes them off now. An older cached `ambulance.blend` still has them (rerun `hero_slim.py -- ambulance`); the Herengracht's pictures were drawn with it.
- **`hidden.py` before any final.** The layout tests know the frame's edges, not what stands in the frame: an ambulance hid him in a quarter of view `i`, a tram in a fifth of `e`.
- `standard.py --drafts` can't see what is close to the lens (a draft has no depth). Render a small `render_rooms.py` draft and pack it, and it can. The Beurs' finals were drawn twice for it.
- Glass he should show through: `ob["see_through"] = True` in its builder.
- Building the Dam with all its neighbours takes more than 16 GB: `DW_SKIP` the ones a view doesn't see.

## The Kalverstraat, its lane and the department store (approved by the user for now, 2027-01-01)
Five places, 24 views (the old ones had 32), each laid out by `tools/citygen/<place>.py`. The user asked for all of them to be taken through without stopping, and will say what to adjust per room.
- `warenhuis`: the window's mannequins on the wrong side of the glass, the army's lamp on the Dam throwing them life size over the walls; the escalators still running. Its list says 28, "There are 29".
- `beveiliging`: fifteen screens, five alive. They show the store in real frames (`tools/art/camera.py` puts a drawing through a guard's camera), and camera 5 shows this room with somebody at the desk.
- `kalverstraat`: a street organ playing with nobody at the wheel, its book run out down the street; every shutter down; Christmas lamps all the way to the army's light on the Singel.
- `kalverstraat_noord`: the Dam's Christmas tree, lamps on, lying across the square.
- `kalversteeg`: a kitchen's back door standing open, the only warm light in the lane.
- **Draw again once the other branches are merged:** `warenhuis` `b` and `f` (the Dam through the glass), `kalverstraat` `c` (into the jeweller's), `e` (into the gun shop), `g` (the druggist's) and `i` (the flower market at its end), `kalversteeg` `a` and `b` (the Muntplein at its end). The army's lamp must reach the store's window: keep the Dam clear for x 33 to 56 in front of it.

## How the work goes
- **The machine:** 4 cores, 16 GB, wiped now and then, so push every piece that stands up. One Blender at a time, and nothing beside a street (it needs 14 GB free). Queue renders in the background and wait
  for the notification; don't poll.
- **What it costs in machine time:** two drafts of the hotel 9 minutes (most of it building the street outside: `DW_SKIP` leaves out what no view sees), a try in `lookdev.sh` about one, a final view 11 to 20. All playtests about 10.
- **The tools:** `tools/dev/README.md`. For a room: `draft.sh`, `lookdev.sh`, `beside.py --with voorkamer/a`, `standard.py --drafts`, `still.sh`, `playtests.sh`.
- **A new machine lacks** `numba` (`pip install numba`): only the sound tools' tests need it.
- **Models and pictures:** scans from Poly Haven and Sketchfab (CC0, CC BY) through `tools/assets`, credited in `docs/`. The network allows those, Wikimedia, Openverse, GitHub, OpenGameArt, Freesound and Zenodo.
- **Where a look comes from:** `tools/blender/manor*.py` (joinery, surfaces, furniture that know the waterline), `hero_props.py`, `library_props.py`, `deco.py` (the theatre), `gevel.py` (house fronts). A new kind of
  building gets a style file of its own, as the theatre did. Don't dress a church in a canal house's joinery.
- **Old passes to keep away from a rebuilt room:** `interiors.py`, `catastrophe.py`, `barricades.py`, `citygen/cameras.py`. A name in `by_hand.py` does that.

## Open besides the rooms
- The people behind the Rokin's flood wall "could look a bit more realistic" (the user: later).
- Painted flames, far off: the north Rokin's end house, Thorbeckeplein's. Film them (`brand.py`, `vuur.py`) when those streets are next drawn.
- The front corner of his coat creases when his thigh comes forward.
- The user asked for fluid movement: the game keeps the screen's own pace now. Nobody has seen it on a real screen yet: ask.
- Saving (the typewriter), the sound by ear, the shipping list: `session_memory.md`, "Open, in order".
