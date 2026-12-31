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

## Where everything stands (2026-12-30)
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
| 5 | `reguliersbreestraat` with `bioscoop` and `apotheek_zwarte_kat` | 8, 4, 2 | layouts and builders (`paleis`, `premiere`, `deco`, `apotheek`) | Premiere night; Zaal 1 chained from the inside, the film still running. The two rooms look out on the street: draw them together. Try it without its light over the roofs first. |
| 6 | `muntplein`; `bloemenmarkt` with `bloemenkraam` | 12; 11, 2 | layouts and builders (`heli`, `klok`, `bloemen`) | The helicopter in the Munttoren; the sheeted dead among the flowers. The same light over the roofs: try each without it. |
| 7 | `dam`, `damrak_zuid`, `damrak_noord`, with `beurs_zaal`, `warenhuis`, `beveiliging`, `hotel_bar`, `rondvaartboot` | 26, 9, 15; 10, 5, 1, 2, 2 | nothing new | Body bags in the Beurs, one unzipped from the inside. The department store that smells of roses and canal. |
| 8 | `kalverstraat`, `kalverstraat_noord`, `kalversteeg`, with `drogist`, `juwelier`, `souvenirwinkel`, `magazijn`, `wapenhandel`, `wisselkantoor` | 16, 8, 2; 1 each | nothing new | Six shops that all look like one shop now. Each needs its trade: the jeweller's open safe, the gunsmith's chained rifles. Give each 2 or 3 views, not one. |
| 9 | `stationsplein`, `centraal_hal`, `metro_centraal`, `station_noord` | 17, 16, 8, 16 | nothing new | "METRO 52, NOORD, 00:30. STAAT KLAAR." The demo's end. |
| 10 | `badkamer`, the canal house's attic | 2 | rebuilt (2026-12-31), waiting for the user's notes | "Five rooms, 31 December", below |

**Fewer views, each a picture.** The Dam has 26 cameras because a script placed them. The finished Rokin does 26 by 80 m with 12. Cut a place's views down when you lay it out again.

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

## Five rooms, 31 December: `politiepost`, `metro_rokin`, `nieuwe_kerk`, `hotel_bar`, `badkamer`
The user asked for the pictures without a stop after the first one ("Just go through, rebuild all the remaining rooms and show me pictures then i can tell you what needs to be adjusted for each"), so none is in
`APPROVED` yet. Each has a layout (`tools/citygen/<room>.py`), a test beside it, and pieces of its own (`tools/blender/`: `zakelijk` + `bureau`, `metrohal`, `kerk`, `hotelbar`, `badhuis`).
- `politiepost`: a searchlight left burning in the cells, so the bars lie in shadow over the whole office; the armoury cage with its racks empty.
- `metro_rokin`: the escalators run down into water that is still lit from below.
- `nieuwe_kerk`: camp beds under the vaults, the organ's bellows still going, WATER on the wall and in the register.
- `hotel_bar`: every glass in the house filled and set out in rings on the floor, one candle in the middle.
- `badkamer`: the bath full and still, hair on the water, wet footprints going up to it and none coming back.

Still so, honestly:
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
