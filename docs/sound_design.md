<!-- damned_waters/docs/sound_design.md -->
<!-- Purpose: what the game sounds like and why, how a sound is made and mixed, how to put a real recording in, and what still wants one. The engine's side is in engine/README.md, "How it sounds". -->

# The sound of it

**You hear weight, then wet.** The gun hits you in the ribs. What it hits gives. The boots carry a man and
a pack. The Drowned are throats with water in them: never bubbles.

ELI5: a foley artist's room next to the cinema. Every noise in the picture is somebody dropping, tearing or
stepping on something, on time.

## What was wrong (the sounds before 2026-12-27, measured)

| Sound | What it was | What was wrong |
| --- | --- | --- |
| Pistol, shotgun | A click of noise, a 55 Hz tone, a tail | One spike with nothing behind it: -26 LUFS at full scale, where a real 9 mm at the same peak reads -8.5. **The pickup chime was 11 dB louder than the gun.** One take, every shot alike, the same echo in a parlour and a street. |
| Hits | 0.2 s of dull noise, the same for head, chest and buckshot | Buried under the shot. Nothing for a miss at all. |
| The Drowned | A sawtooth through two filters, and "bubbles" | The bubbles were sine tones sliding up from 250-700 Hz to nearly double, 20 a second: a cartoon fish tank. One voice for all three. |
| His steps | A 2 ms hiss (marble), a thump (wood), a wash (water) | Marble had next to nothing under 1 kHz. One take each. **Played by distance walked, not by the foot.** Streets sounded like marble. |
| Pump, reloads | Short clicks | The pump was one file for both strokes: after a shot, each clack came 30 ms or so before the fore-end stopped. |
| Brass, hulls, falls, breath, cloth | None | He fired into silence. Only a dropped magazine was heard. |
| Mixing | raylib's own | Four copies of one file per name, no echo, no limiter, no priority. A stream sat in the middle loses 3.3 dB. |
| Timing | On the frame, already | The shot's sound did start on the trigger's frame. The card's buffer was 30 ms. |

## How a sound is put together

An **event** (`engine/src/sound.cpp`, one table) is a stack of recordings, each with its own level, delay,
wander in pitch and level, and share of the room. A pistol shot:

| When | Layer | What it is |
| --- | --- | --- |
| 0 ms | `pistol_sear` | The trigger breaking: steel, dry, on the frame he pulls |
| 5 ms | `pistol_crack` | The blast wave and the gas, into a microphone that can't take it (a hammer needs about this long to fall) |
| 5 ms | `pistol_body` | 120-600 Hz: the ribs |
| 5 ms | `pistol_thump` | 150 falling to 52 Hz, with its overtones |
| 9 ms | `pistol_slide` | Back, a beat, home, as the slide on the gun moves |
| 14 ms | `pistol_tail_{space}` | What the place gives back, in stereo |
| 0.3-1.2 s | `brass_{floor}` | At every bounce of the casing you see |

- **Takes.** Each layer has several, dealt so the last (and the one before) never comes again at once.
- **Hits** have their own event at the wound, on the frame of the blood. The slap is under the crack; the tear
  comes 60-85 ms later, when the bang has passed, and the shot's own tail leans back 10-12 dB to let it through.
  Head: a skull. Buckshot: ribs and a coat. A corpse: duller. A miss: plaster, brick, stone, wood or water.
- **The Drowned** have one throat each. A groan never talks over anything; the climb to the bite always sounds,
  and is exactly as long as the lunge takes to come; nothing follows a death.
- **Steps** are on the foot: it's heard when it stops moving over the ground.
- **Low layers carry their overtones** (`dsp.heft`), so a phone, which can't play 50 Hz, still has the weight.

## The three of them

| Who | Throat | What lives in it |
| --- | --- | --- |
| The office worker | A man's, worn to gravel | Shells grinding, a few snapping shut |
| The woman in the summer dress | Higher, all breath and gargle | Something long turning over in something wet |
| Pieter | A cellar, slow, half of it water | Tight skin creaking, a bellyful shifting |

## How they're made

Nobody recorded these. `tools/audio` models them, in Python (numpy, scipy, numba):

- **Shots** (`guns.py`): a blast wave's real shape, turbulent gas whose top dies first, the ground's answer,
  overload; tails from modelled spaces. One real 9 mm recording (CC0) is in both guns.
- **Steel**: dozens of close notes, all dead in a few ms, a different handful at each blow.
- **Throats** (`throat.py`): two vocal folds that no longer match, which is what a growl is, blown through a
  pipe of flesh with water closing it and being blown open.
- **Flesh, water, cloth** (`wet.py`): films tearing hundreds of times a second in pockets that move; drops too
  short to have a note; bone as celery.

`tools/audio/build_sounds.py` makes everything in under a minute and brings each sound to its own loudness;
`measure.py` draws and measures; `reel.py` makes the audition reel through the game's own mixer.
`prototype.py` keeps the Godot demo's old names alive.

**They have been measured, not listened to:** nobody building them here can hear. The ear is the director's.

## Putting a real recording in (no code to change)

1. Put the file under `pipeline_out/assets/sounds/` (git ignores it; pack folders are fine).
2. Name it in `tools/audio/sounds.json`, with title, creator, licence and address **read on its own page**.
   Only CC0, CC BY or public domain; the build refuses anything else.
3. Say where it goes:

```json
"close_mic_9mm": {
  "title": "...", "creator": "...", "license": "CC0", "license_url": "...", "landing": "...",
  "file": "firearms/pistol/close_03.wav",
  "layers": [{"sound": "pistol_crack", "mode": "replace", "from": 0.12, "sec": 0.3}]
}
```

   - `"mode"`: `"add"` lays it on the modelled layer, `"replace"` takes its place.
   - `"split": true` cuts a row of steps or blows into one take each. `"db"`, `"cents"`: louder, higher.
   - Several recordings in one sound are dealt over its takes.
4. `python3 tools/audio/build_sounds.py --only pistol_crack`, then `--credits` (writes `docs/sound_credits.md`).

## What to download, by importance

By hand, in a browser: these sites turn automated visitors away, so no script fetches from them.
**Not seen by us: check each page's licence.** Titles marked * are from memory.

| | What | Where | Into |
| --- | --- | --- | --- |
| 1 | The Free Firearm Sound Library*: pistol and pump shotgun, close and distant microphones | opengameart.org | `pistol_crack`, `pistol_body`, `shotgun_crack`, `shotgun_body`, the tails |
| 2 | Zombie throats: 445983, 634699, 235796; Zombies Sound Pack* (artisticdude) | freesound.org; opengameart.org | `mussel_*`, `eel_*`, `pieter_*` |
| 3 | Meat: 641046 (a heart squeezed), 234236 (a carcass torn) | freesound.org | `flesh_slap`, `flesh_tear`, `buck_tear`, `limb_off` |
| 4 | Boots: 521590 (stone), 878006 (marble); anything in boots on boards and in shallow water | freesound.org | `step_{floor}_walk`, `_run` with `"split": true` |
| 5 | Pump and hull: 55341, 99217, 436070 | freesound.org | `pump_back`, `pump_home`, `hull_{floor}` |
| 6 | Squelch: 575332 (wet sponges), 433827 (slime) | freesound.org | `squelch`, `eel_move`, `drag_{floor}` |

(Freesound addresses are `freesound.org/s/<number>/`.) A man's own voice, for `him_hurt`, `him_death` and the
breaths, is worth more than any pack: ten minutes with a phone in a quiet room.
