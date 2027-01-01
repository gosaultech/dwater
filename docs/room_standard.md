<!-- damned_waters/docs/room_standard.md -->
<!-- Purpose: the standard every room and street is built to, new or rebuilt, and the way there, step by step. The look itself is in art_direction.md; this says how to reach it and when a place is done. `tools/dev/standard.py` measures it. -->

# The standard for every place in the game

The user (2026-12-30): "we need to set firm standards in place for building any new room and improving the existing ones to meet the new standards."

ELI5: a kitchen's recipe card. The chef's taste still decides, but nobody forgets the salt.

**The yardstick** is what the user approved: the canal house (parlour, hall, library, souterrain, cellar, water gate) and five streets (Herengracht, Thorbeckeplein,
Rembrandtplein, both halves of the Rokin). A room is held beside `voorkamer` view `a` or `bibliotheek` view `a`, a street beside `herengracht` view `b` (the Anker).

**Where it stands (2026-12-30):** 11 of 43 places meet it: 6 of 28 interiors, 5 of 15 streets. `python3 tools/dev/standard.py --all --board board.jpg` gives today's list, with a picture of each.

## Why the old ones look old
Measured over all 43 places. The usual numbers (contrast, greyness, detail) do **not** tell old from new. These do:

| | The approved ones | The old ones |
| --- | --- | --- |
| Main light | one hard spot, radius 0.03 to 0.12 (in a room it comes in from outside, some 1000 times as strong as the rest) | a soft panel on the ceiling, or a weak sun |
| Lens | eye height: rooms 0.9 to 2.4 m, streets 1.2 to 2.2 m | up in a corner: 2.4 to 4 m |
| It looks | across a room (about 7 degrees down), level or a little up in a street | down on it, 10 to 30 degrees |
| Close to the lens | half of a room's picture is within 3 m, things cut by the frame at its edges | nothing: bare floor |
| Warm and cold light | both in the picture (14% of it at least) | one of them (2%) |
| The water | its line on every wall, and lying on the floor | it was never there |

The old ones were dressed, lit and filmed **by rule** (`interiors.py`, `catastrophe.py`, `cameras.py` in `tools/citygen`). Nothing made by rule passes. Every place is laid out by hand.

## The rules
1. **One idea, told in one second.** What is this place, what happened here tonight, where do I go? If the room card (below) can't say it in a sentence, don't build yet.
2. **One hard main light with a reason**, from outside the room or from the set piece: a spot, radius 0.06 to 0.12, slanting across things so its edge and its shadows show.
   Against it **one small warm lamp somebody left on** (a point, 20 to 70 W, radius 0.05 or less). Soft area lights only fill (under 100 W each in a room). A ceiling of tubes is dead, or one tube is dying.
   Draw each lamp alone first (`lookdev.sh ... --only 0`): a grey picture always has a lamp too many.
3. **Composed by eye.** Eye height, looking across. Something within 2.5 m, something cut by the frame, a line leading in. Every shot `"zoom": 1.0`. One view of a place may stand high, if that is its picture.
4. **The way on is lit.** The next door or the stairs is where the eye goes first (the *doorkijkje*). Where he can walk, you can see the floor.
5. **The water was here.** `"flood": 0.6` (more in a cellar), its line on wall, cloth and furniture; a film of it on the floor to double the lights; leaves, papers and silt where it left them.
6. **Someone was here.** One thing they did about it, seen in the picture and said in a text. Nothing lies about without a reason.
7. **Nothing near the lens is a smooth box.** Within 3 m in a room (15 in a street) it is a scan or a modelled hero prop: seams, thickness, wear, wet. No shelf unit twice in a picture, no stock on
   flat cards near the lens, no bare wall without joinery, pipes, damage or a picture on it. **Look at each hero prop alone first** (`hero_studio.py`).
8. **Amsterdam, and its trade.** The building's own bones (beams, tiles, sashes, stoops, shopfronts) and the tools of whoever worked here. Real landmarks keep their names and their real shape; every business is invented.
9. **He belongs in it.** Stood in every view at two or three spots, in the game: lit by the same lamps, feet on the floor, reflected, big enough to read.
10. **Effects in full or not at all** (fire, smoke, water, screens): simulated or filmed, never painted cards.

**Don't repeat a set piece.** Taken: the fallen chandelier (hotel), the glass boat ashore (Thorbeckeplein), the hole in the street (Rembrandtplein), people behind the flood wall (Rokin), the
burning tour boat (Rokin), the queen and her balloon (Rokin), the museum in the canal (Rokin), the crashed helicopter and the bell (Muntplein), the sheeted dead (Bloemenmarkt), premiere night (Reguliersbreestraat),
the searchlight among the cells (police post), the lit water under the escalators (Rokin metro), the shelter in the church (Nieuwe Kerk), the floor of filled glasses (Hotel de IJ), the still bath (attic).

## The gates (`tools/dev/standard.py`)
Every approved place passes all of them and none of the 32 old ones does. **Passing is not approval.** It means nothing is plainly wrong; only an eye beside an approved picture sees what is good, and only the user approves.

| Gate | A room | A street |
| --- | --- | --- |
| Lens, the middle of its views | under 2.45 m | under 2.3 m |
| Looking down, the middle of its views | under 14 degrees | under 5 degrees |
| No view higher than 3.6 m or steeper than 20 degrees | but one | but one |
| Main light | a spot, radius 0.12 or less | the same |
| All soft light together | under 0.45 of the main one | the same |
| `"flood"` set, `"zoom": 1.0` on every shot, something to read | yes | yes |
| Close to the lens, in every view | 9% of it within 3 m | 4% within 6 m |
| Cut by the frame, in every view | 12% of its edges | 3% |
| Warm light and cold light, the middle view | 3% of what's lit, both | the same |
| Middling grey, contrast | 55% at most, 0.12 at least | the same |

If a picture is better for breaking a gate, say so to the user and show it both ways. Don't move a gate to let a picture through.

## The way there
Never skip a step, and never build the next view before the last step it depends on.

0. **The room card**, before any code. Show it to the user in one short message with step 3's picture, not before.
   ```text
   Place, and the door you come in by:
   Tonight, in one sentence:                        (what happened here; the texts already in its file are canon)
   The set piece:                                   (one; not on the list above)
   Main light, and what it is:                      Against it, the lamp someone left on:
   The way on, and what lights it:
   Who was here, and what they tried:
   Close to the lens, view by view:                 (what is cut by the frame)
   Its trade, its Amsterdam:                        (five things only this place has)
   What he can find; what can find him:
   ```
1. **Look at the real thing.** Two or three photographs of real rooms of its kind (web search), for bones and proportions. NC, ND and SA photographs and the user's own are for looking only, and never committed.
2. **Lay it out by hand**: `tools/citygen/<place>.py`, as `hotel_lobby.py` does (it joins `canal_house.MAKERS`), keeping its ids, doors, items and texts. Its test beside it
   (`tests/test_<place>.py`, with `walked.Walk`): everything in reach, nobody behind the counter, a camera on every step, he stands big enough. Then `standard.py <place> --drafts`: the plan's gates cost seconds.
3. **ONE picture**, its best view: `tools/dev/draft.sh <place> <view>`, then `lookdev.sh` until it is right (a minute a try). Ask of it, honestly, at full size:
   1. Could it hang beside the parlour? What gives it away first?
   2. What do I see in the first second? Is that the idea?
   3. Where do the light's edges fall? Take each lamp out: is the picture worse?
   4. What is within 2.5 m, and would it hold up in a close-up?
   5. Is anything floating, clipping, repeated, clean, or there for no reason?
   6. Where does he walk, and can I see the floor there?
4. **Show the user that one picture beside the approved one** (`draft.sh ... 1536x864 32`, then `beside.py`). **Stop. Build nothing else of it until they approve.**
5. **The other views**, by the same rules, judged small on one sheet, then one by one. `standard.py <place> --drafts` passes every gate, and `tools/dev/nearby.py` the two it can't measure on a draft (what stands near the lens).
   Without a draft's `_depth16.png` beside it, the two gates on what stands near the lens are left out, not passed: look for their lines. (The store failed both on its finals.)
6. **Finals** at 2048x1152 (24 samples in a street, 44 in a room), queued, one Blender at a time, nothing beside a street. Look at every one at full size before packing it. A street's neighbours see it: draw their views of it again.
7. **Into the game:** the generator without `DW_ROOMS`; `depth_pack.py --prune`; its name in `tools/citygen/by_hand.py`; `build_city.py` on a copy changes nothing.
8. **He stands in every view** (`still.sh`, two or three spots each). This has found a fault in every place so far: he was black, blood was like paper, mist was grainy.
9. **Every test**: `tools/dev/playtests.sh`, and `standard.py <place>`. Then commit, push, and show the user the best frames **out of the game**.
10. **They approve:** add it to `APPROVED` in `standard.py`, say here what it taught, and ask before it goes on the playtest branch.

## A place that doesn't exist yet
The same, and first:
- **Its file** `game/data/rooms/<id>.json`: copy a finished one's shape (`voorkamer.json`; a street: `rokin_zuid.json`). It needs `id`, `display_name`, `storey`, `origin`, `bounds`, `height`, `footsteps`,
  `ambience`, `spawns` (a `from_<place>` for each way in), `interactables`, `enemies`.
- **Its place in the city.** Rooms on a storey share one floor plan: a doorway in this room's wall and one in its neighbour's at the same spot are one hole (`engine/README.md`, "The house and its doors"). Give both sides
  the door. The map on the status screen draws itself from the doors.
- **What it is for:** something to find, something to read, and a reason to be afraid. A room that is only pretty is a corridor.
- **Its hero props first**, each looked at alone: five things only this place has.

## What the finished rooms taught
- **Hotel lobby** (2026-12-31): settle every view small, look at it full size and stand him in it *before* any final; two finals were drawn twice (a stair post with corners, a doorway with no surround).
  Paint a surround (`portaal`) where the game hangs its own door in glass. Red walls drink cold light: count on it when choosing a wall. A lamp that must be strong for the painter gets `people_power`, or it burns him white.
- **Kalverstraat, its lane, the department store** (2026-12-31): a doorway you look into needs its house empty behind it: ask Blender what the light hits (a ray from the lamp), a neighbour's side wall stood in the kitchen.
  A street of thirty-four fine fronts fills 16 GB: leave out what no view sees (`DW_SKIP`) and draw three views to a run. Fog in a long street eats the main light: 0.0017 did what 0.003 spoiled.
- **The six small shops** (2027-01-01): one idea and one hard lamp each is enough, if what it throws on the wall is bigger than the thing itself. Stand him *behind* every counter and pane, not
  only in front: he vanished behind glass and threw his shadow through a counter. Draw finals with the room's own street in (`DW_SKIP` left it out once: two finals wasted).

## What the user has said, so it isn't learned twice
- "the Rokin area pales in comparison and looks unfinished, unpolished and uncinematic": twenty views built at once, cameras placed by a script, a light over the whole street. *One picture first.*
- "fake claymation" (an ambulance, posts, body bags). *Scans, seams, glass, mud.*
- "random orange vests placed in various placements". *Nothing without a reason.*
- "that boat on fire looks HORRIBLE because the flames don't look real at all ... don't halfway commit". *In full or not at all.*
- "a gold idea but it looks unfinished and unpolished" (the hole in Rembrandtplein). *A set piece gets the most finish of anything in the picture: look at its edges, inside it, from the game's own camera.*
- "please move on from this room. it looks good enough and theres still so much work to do" (the parlour, once it was right). *Don't polish past good.*
- "Don't take my reference photos so literally." *A photo is direction, not a thing to copy.*
