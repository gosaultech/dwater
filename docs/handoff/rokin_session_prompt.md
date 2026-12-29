<!-- damned_waters/docs/handoff/rokin_session_prompt.md -->
<!-- Purpose: the current brief (2026-12-28): bring the Rokin up to the approved street, one picture at a time. Written so a brand-new session can pick up without the old one. The block below is the first message to paste. -->

# The Rokin, one picture at a time

Paste this as the first message of a new Claude Code session on `gosaultech/dwater`:

```text
Continue Damned Waters (repo gosaultech/dwater), a survival-horror game set in Amsterdam on the
night the water came: fixed cameras over pre-rendered backgrounds. engine/ is C++17 / raylib 5.5;
the backgrounds are built and rendered by Python in Blender.

FIRST: the newest work is NOT on the default branch. Run
  git fetch origin claude/confident-lamport-95dbap && git merge --ff-only FETCH_HEAD
on the branch this session is given. Then read CLAUDE.md and docs/handoff/rokin_session_prompt.md
(this brief), and look at docs/handoff/pictures/anker_the_standard.jpg. Don't read
session_memory.md through: look things up in it when you need them.

THE JOB: the Rokin fell short of the Herengracht. Keep its ideas and its pieces, redo its staging
and its light. Make ONE picture of it, finish it, hold it beside the Anker picture, and show me
both. Build nothing else until I approve that one.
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
- **How it was drawn:** `lookdev.sh rokin_noord g 1920x1080 32` (10.5 min). It's a look-development picture: not packed for the game, and he hasn't stood in it yet.
- **The other nine views of `rokin_noord` stand in the new light but haven't been looked at.** They get the same treatment now: composed by eye, drawn small in one batch, judged on one sheet, then finished.

## The rules now
1. **One picture first**, finished, beside the Anker (`tools/dev/beside.py` makes the pair). The user approves it before any other view.
2. **Compose by eye.** A lens 1.2 to 2 m up, something within 2 to 6 m of it, a line leading in (the Anker's quay edge), something cut by
   the frame. `tools/dev/cameras.py` only checks.
3. **One main light and one opposing colour.** The main one is hard (a spot, `radius` 0.08 to 0.12) and falls across the fronts at a slant,
   so its edge and its shadows show. If the ground is dark, give it something bright to mirror, never a lamp from above.
4. **Look, then measure.** Aim for the Anker's third of middling grey, but judge by eye.
5. Never tell the user a street is "close" before that comparison.

## Where to start
Two views were already nearest to a real picture. Pick one:
- **The metro's mouth** (`rokin_noord`, view `g`): green light up out of the water, the red umbrella near the lens, the big wheel behind. Main
  light: the station. Opposing colour: something orange and burning down the street.
- **The gladiator** (`rokin_zuid`, views `k` and `e`): strapped to a trolley in a taxi's headlamps. Main light: the headlamps. Opposing colour:
  the tour boat on fire (built, in the layout, seen only in rough drafts).

What stays: the museum with its empty lit plinths, the stone women in the canal, the coffin, the drowned station with somebody at the
bottom, Queen Wilhelmina and her balloon, the wall of names, the hotel lobby lit by its fallen chandelier.

## Where everything stands
- **In the game, tested, on `claude/canal-house-playtest`:** hall, parlour, library, Herengracht, cellar, souterrain, water gate, Thorbeckeplein,
  Rembrandtplein. The user hasn't said yet how Rembrandtplein plays: ask. He's lit by the lamps that reach him since 2026-12-28, not the ones pointing away: he was a
  black shape in places on all three streets.
- **Laid out, not in the game:** `rokin_zuid`, `rokin_noord`, `hotel_lobby`; the premiere street `reguliersbreestraat` with `bioscoop` and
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
