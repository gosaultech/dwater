<!-- damned_waters/docs/handoff/rokin_session_prompt.md -->
<!-- Purpose: the current brief (2026-12-29): bring every street and room up to the approved ones, one picture at a time (the Rokin is done). Written so a brand-new session can pick up without the old one. The block below is the first message to paste. -->

# The Rokin, one picture at a time

**Done, and no longer the current brief: that is `rooms_session_prompt.md`.** Kept for what the Rokin taught, and for the user's words on it and on him.

Paste this as the first message of a new Claude Code session on `gosaultech/dwater`:

```text
Continue Damned Waters (repo gosaultech/dwater), a survival-horror game set in Amsterdam on the
night the water came: fixed cameras over pre-rendered backgrounds. engine/ is C++17 / raylib 5.5;
the backgrounds are built and rendered by Python in Blender.

FIRST: the newest work is NOT on the default branch. Run
  git fetch origin claude/vigilant-ride-9mig0k && git merge --ff-only FETCH_HEAD
on the branch this session is given. Then read CLAUDE.md and docs/handoff/rokin_session_prompt.md
(this brief), and look at docs/handoff/pictures/anker_the_standard.jpg. Don't read
session_memory.md through: look things up in it when you need them.

THE JOB: both halves of the Rokin are done and in the game. Next is the hotel on it (hotel_lobby):
its second draft and what is wrong with it are in the brief. Bring it up to the parlour and the
library, finish its views, put it in the game, and show me the best. My go-ahead (2026-12-29):
"let's keep it for now and keep moving".
```

## What the user said
2026-12-28, on the Rokin's first pictures: "when I compare to the screenshot of eetcafe het anker, the Rokin area pales in
comparison and looks unfinished, unpolished and uncinematic. there's a notable dip in quality that concerns me."
That screenshot is the Herengracht's view `b`: `docs/handoff/pictures/anker_the_standard.jpg`. The two side by side:
`docs/handoff/pictures/rokin_beside_herengracht.jpg` (left the approved street, right the Rokin).

## Why it fell short
| | The Anker | The Rokin |
| --- | --- | --- |
| Light on the set | three hard spots from one tower, one fire. Nothing overhead | a dozen soft lamps, and one 22 m wide light over the whole street |
| Of the picture that is one middling grey | 31% | 64% |
| Lens to the middle of the zone | 11 to 17 m | 15 to 25 m |
| Closest things | bikes and litter at 2 to 6 m, an ambulance cut by the frame | bare wet road |
| How the camera was placed | by eye | by a script, for coverage |

And two street halves and a hotel lobby were built at once, so no single picture was ever finished. The overhead light has
been taken out of both layouts already. That took the gladiator's picture from 64% to 47% grey and gave it back some mood, but it is still flat, empty at the
lens and well short of the Anker: `docs/handoff/pictures/rokin_k_without_the_overhead_light.jpg`. Everything else is still to do.

## The first picture made by these rules (2026-12-28; the user, 2026-12-29: "looks good. let's keep it for now and keep moving")
The metro's mouth, `rokin_noord` view `g`: `docs/handoff/pictures/rokin_mouth_beside_anker.jpg` (the Anker on top). The
user calls the flooded station "very cool". **For later, their words:** the people in it "could look a bit more realistic". What it settled, for the views after it:
- **The set piece:** the station's glass flood wall is shut, and the water it was meant to keep out came up behind it, a metre over the street, lit from
  below. The people who were still down there are up against the glass (`"gate"` on the `metromond` prop; its `"crowd"` are the game's own cast).
- **The light:** one hard lamp under that water (`lights[0]`). The roof's posts and one woman with her arms up are thrown up the row across
  the street. Against it: the end house on fire (`"burning": "flames"`). The first drafts had a second lamp for the road; it washed the row flat, and drawing
  each lamp alone (`lookdev.sh ... --only 0`) showed it at once. Do that first when a street looks grey.
- **Where the Anker is still ahead, by the numbers:** 43% middling grey against its 31% (it reads darker than it measures), a little less detail near the lens.

## The rest of the north Rokin (2026-12-29, in the game on `claude/vigilant-ride-9mig0k`)
All twelve views by the same rules, judged small on one sheet, then drawn in full (12 min a view, 24 samples). Every playtest passed. View `d` out of the game, under the Anker:
`docs/handoff/pictures/rokin_station_beside_anker.jpg`. What it settled:
- **Main lights, one to a part of the street:** the station's; the queen's floodlight, torn loose (horse and rider thrown up the blank wall); the muddy wreck's headlamps at the
  south end; the police car's along the names; the army's at the north end.
- **Look at every view in the game with him in it** (`still.sh`), at full size. It showed four things no draft could: he was a black cut-out wherever the main lamp was
  behind him (each view now has a lamp of its own for him: `"for_shot"`), white in the queen's floodlight (`"people_power"` on a lamp the picture needs strong), the dead showing
  black in bright mist, blood pools in stripes from a low lens.
- **People stand in the mist now** (`<shot>_mist.png`, the engine's README): new renders of a street make it along with the plates; `--mist-only` makes it for old ones.
- **A sheet over somebody is dropped, not modelled** (`laken_sim.py`: `baar0` on a stretcher, `op0..2` on the ground).

## The south Rokin (2026-12-29, in the game on `claude/vigilant-ride-9mig0k`)
`tools/citygen/rokin_zuid.py`, twelve views. View `e` out of the game, under the Anker: `docs/handoff/pictures/rokin_gladiator_beside_anker.jpg` (contrast .174 against
.162, middling grey 55% against 31%, most of it headlamp mist). `rokin_noord` view `a` was drawn again to match. What it settled:
- **Main lights:** the museum's own, out of its open doors; the taxi's headlamps at the gladiator's back; a tour boat burning across the water, with an elm between it and the
  hotel; the army's at the north end.
- **Stand him in every view before calling the paintings done.** Four faults only showed that way: the quay under the coffin too dark to walk on (view `j`, now under its
  lamp), blood like red paper, mist maps full of grain (people came out blotched), and glass doors that had been slivers and half a pane in every shop.
- **Never playtest beside a render:** 16 GB doesn't hold both. The people test draws everybody two ways and compares: it caught blood drawn over who lay in it.

## The boat on fire, his face, his weight (2026-12-29, on the same branch)
The user, on the south: "that boat on fire looks HORRIBLE because the flames don't look real at all. volumetric plumes, smoke and participle effects etc ..don't
halfway commit to something like this. the rest of the render looks pretty darn good". And on him: a "weird expressionless face like he's just blank staring ... think
Leon's dynamic expressions in RE9 ... I really want the controls to feel like I'm playing RE9 in Amsterdam".
- **The fire** is simulated (`tools/art/brand.py`, 25 minutes), filmed from each view (`tools/art/vuur.py`, 5 minutes a view; `--still 30` first) and played live with its reflection and embers.
  In the game in all five views that see it; shown to the user on 2026-12-30, no answer yet. No painted flames on anything
  near the lens again. Still painted, further off: the north's end house (`"burning": "flames"`), Thorbeckeplein's; the older rooms' `"fire"` fx is a shader. Next in line.
- **His face** (`dw/face.hpp`; brows and beard combed in by `tools/characters/hairs.py`) and **his weight** (`dw/handling.hpp`), Type D controls by default: the engine's README has all three. Not there: RE9's own camera (over the
  shoulder), which painted backgrounds can't give; and captured sidesteps, starts and stops (100STYLE has them: zenodo.org was blocked in the cloud container).
- **Then (2026-12-30)**: "honestly the new face looks horrible. he looks like a cave man especially his mouth. his eyes change and his mouth does not. it is
  unsettling", and "why is he running bow legged? his knees bend to the sides". Done since: his features reshaped, lips, teeth, a short beard, a mouth that takes part in
  every feeling (`faces.py`, `hairs.py`, `face.cpp`); his legs rebuilt over the captured steps (`bake_mocap.py` `hinged()`). Look at him from the front and the side, whole.
- **And again (2026-12-30)**, with a photo of a man with long locs and a short full beard: "are you serious with his face? his mouth doesn't look good ... the main character needs to
  be attractive and proportionate"; "his head is also weirdly tilted to the side/right when running"; his locs "look too wide ... they need to fall more naturally on his head. the very
  first iteration of the character landed this look well". So: a new head from a sculptor's bust (`tools/characters/head.py`), locs that lie close (`loc_style.cpp`), a head that stays
  square when he runs. **Don't patch a poor face: start from a good one**, judge it in `portrait.py` beside the reference, and show it before it goes on the playtest branch.
- **On how he moves (2026-12-30)**: "head is much better. the upper body looks extremely stiff when he's running"; "fixed for all poses, armed and unarmed"; "he also doesn't need to
  run with free hand pumping when he has a pistol. that is not tactical ... Leon always runs with both hands on his gun"; "work on animating that kick and dodge better. both look
  really stiff"; "I have general concerns about the fluidity of the character movement. they are not at the quality I am expecting from a professional polished game". Done since: see
  "How he moves" in `engine/README.md`. Then, with two photos: "no one runs with a shotgun pointer up in the air, it should be
  pointed toward the ground and off to the sides a bit when running. what would a gun safety instructor say about these movements, or a police instructor teaching a door breach with
  a kick?"; "the elblows don't move at all when he kicks". Then: "his walking animation unarmed looks weird mostly due to arm positioning they look limp, stiff
  and unnatural, positioned oddly a bit too close to his body", and "the elbows are entirely too flared out when holding the pistol!?" (now: elbows at his ribs; empty arms off his
  coat, swinging from the shoulder). **Both hands stay on a gun in every pose, its muzzle low and never at his own legs; in a kick it comes up over the leg.** Every action is a movement in time with a beginning and an end, never a held pose; measure it
  (`--motion`) and look at it frame by frame from the front and the side.
- **One heavy thing at a time**, again: four renders died on 2026-12-29 because something ran beside them. A street at full size takes over 13 GB of the 16; the queue now waits until 14 are free.

## The rules now
1. **One picture first**, finished, beside the Anker (`tools/dev/beside.py` makes the pair). The user approves it before any other view.
2. **Compose by eye.** A lens 1.2 to 2 m up, something within 2 to 6 m of it, a line leading in (the Anker's quay edge), something cut by
   the frame. `tools/dev/cameras.py` only checks.
3. **One main light and one opposing colour.** The main one is hard (a spot, `radius` 0.08 to 0.12) and falls across the fronts at a slant,
   so its edge and its shadows show. If the ground is dark, give it something bright to mirror, never a lamp from above.
4. **Look, then measure.** Aim for the Anker's third of middling grey, but judge by eye.
5. Never tell the user a street is "close" before that comparison.

## What stays
The museum with its empty lit plinths, the stone women in the canal, the coffin, the drowned station with somebody at the
bottom, Queen Wilhelmina and her balloon, the wall of names, the hotel lobby lit by its fallen chandelier.

## Where everything stands
- **In the game, tested, on `claude/canal-house-playtest`:** hall, parlour, library, Herengracht, cellar, souterrain, water gate, Thorbeckeplein,
  Rembrandtplein. Both halves of the Rokin are in the game on `claude/vigilant-ride-9mig0k` only: they go there when the user says so (asked 2026-12-29). The user hasn't said yet how Rembrandtplein plays: ask. He's lit by the lamps that reach him since 2026-12-28, not the ones pointing away: he was a
  black shape in places on all three streets.
- **Laid out, not in the game:** `hotel_lobby`; the premiere street `reguliersbreestraat` with `bioscoop` and
  `apotheek_zwarte_kat`; `muntplein`; `bloemenmarkt` and `bloemenkraam`. Hold each to the same comparison. `muntplein`, `reguliersbreestraat` and
  `bloemenmarkt` still have a light over the roofs (1000 to 1400; the Rokin's was 4200, the approved Herengracht has none): try each without it.
- **The hotel lobby, second draft** (2026-12-28): the stair, the keys, the lift's lamp and the wine-red chairs came right, and view `c` (the cage lift, two lamps, one
  pool of light) is the best of the three. Still wrong: a farmhouse beam ceiling in a grand hotel (it wants plaster and coffers), the sofa too clean and pink, view
  `a` crossed by the trolley's hoops, bare floor, and little of the street's light coming in at the front.
- **Thorbeckeplein was drawn again** (2026-12-28): its views onto Rembrandtplein show the new square and its big screen, the leaves are leaf-shaped, people are drawn
  to 64 m, and view `g` stands past the street lamp that the new square put in its lens. When a street is rebuilt, draw its neighbours' views into it again.
- **The parlour is done** (the user, 2026-12-27: "please move on from this room"). The pictures in the game have its corrections already.
- **Still open from before:** the user's ears on the sound, or real recordings from them; saving; the shipping list.

## The tools (`tools/dev/README.md` has them all)
```bash
setsid nohup tools/dev/setup_art.sh > /tmp/setup_art.log 2>&1 &        # once on a new machine: scans, textures, painted pictures
tools/dev/draft.sh rokin_noord g                                       # one picture, film look on, beside the Anker
tools/dev/lookdev.sh rokin_noord g                                     # the same in about a minute: the street stays built between tries
python3 tools/dev/cameras.py rokin_noord from_rokin_zuid               # does each camera have him everywhere?
tools/dev/still.sh rembrandtplein b 42.6 23.4 -95 "drowned:39.0,18.4,-70,2" out.png     # a frame out of the game
tools/dev/playtests.sh build/linux/damned_waters rembrandtplein        # everything, before the playtest branch
```
Putting a finished room in the game: run its generator without `DW_ROOMS`, `python3 tools/pipeline/depth_pack.py --src <folder of finals> --prune`, add its
name to `tools/citygen/by_hand.py`, check that `tools/citygen/build_city.py` (with `DW_ROOMS` a copy of `game/data/rooms`) changes nothing, look at every view with `still.sh`, with him at two or three spots in each (is he lit?), then `playtests.sh`.

## Working with the user
Short bullets, before and after pictures, small things decided without asking, untested things said plainly. They're often on a phone, and they pay for
tokens, not processor time: queue the renders, wait for one notification, look once per batch. PRs only when they ask.
