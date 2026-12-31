<!-- damned_waters/docs/art_direction.md -->
<!-- Purpose: what the game looks like and why, so every room is built to the same idea. The standard a place is built to, step by step, is in room_standard.md; this is the picture it should make. -->

# The Waterline

One idea carries every room: **the water came in the night, stood at one height, and went.** Below that
height the city is a drowned thing. Above it, it's still the evening before: lamps burning, pictures
straight, a clock on the mantel. Two worlds in every picture, with a line between them.

ELI5: a tide mark on a bath, on a whole city.

## The bar
The user (2026-12-27), on the canal house and the Herengracht: "it needs to stay at this level, or better, for the
duration of the game development", and as the example, "the painstaking attention to detail you've given the
clothes". So the four rooms of the slice are the yardstick. Before a room goes into the game, every one of its
pictures is looked at at full size beside one of theirs, and anything that would look out of place there is redone.

## The rules

1. **The line.** 0.6 m, the same in every room and on every street front (`"flood"`). Paint blisters off
   the oak below it, silk drinks the water up past it in brown scallops, velvet goes dark, tiles keep it.
2. **The mirror.** Water still lies on the floors and all over the streets, black and still, and doubles
   every light. He and the Drowned are in it too (`game_mirror.cpp`). It's this game's signature.
3. **Two lights, each with a reason.** One warm and small (a lamp someone left on, candles, a fire), one
   cold and hard (the army's floodlight outside). They meet on the person in the picture.
4. **The way on is lit.** The next door, the stairs, the street: the eye goes there first. The Dutch
   painters called the view through a lit doorway a *doorkijkje*; every room has one.
5. **Amsterdam's own things**, modelled, not implied: a kussenkast, Delft tiles drawn by hand, a
   levensboom over the front door, sash windows with their shutters in the reveal, beams with joists.
6. **Someone was here.** One thing per room says who, and what they tried: the sofa stood on bricks, the
   books and the good chairs on the table, sandbags at a door that held.
7. **Black is a choice.** Where he can walk, you can see the floor.

**The film look stays** (the game's own grade: deep blacks, vignette, grain). The user, 2026-12-27: "this is looking
great so far. I think the film look really sets it off too." Judge a picture with it on, and show it that way.

## Nothing near the lens is a smooth box
The user, on the street's first ambulance, posts and body bags: "fake claymation" beside backgrounds that
"look so good". A thing within about fifteen metres of a camera is a **hero prop**, and must have what a clay
model hasn't: seams and gaps, glass you see into, folds, stitches, lettering, chips to the metal, rain on it,
mud to the waterline.
- **Scans and detailed models first** (CC0 or CC BY, `tools/assets/sketchfab.py`), fetched with their own
  textures: the ledger entry says `"full": true` (the default download shrinks them to 1024 px, which alone
  turns a good model into clay). `tools/blender/hero_slim.py` unpacks them; `hero_props.py` wets, muddies
  and places them.
- **No maker's badge:** taken off (`strip`) or under a slap of mud (`MUD_ON`).
- **Look at each one alone first**, under the street's own light: `tools/blender/hero_studio.py`.
- **Cloth near the lens is somebody's real cloth.** Even a garment left to fall by a cloth solver read as
  melted leather. The hall's coats are scans of real ones on their pegs, cut off their wall with
  `tools/art/coats.py`, any maker's mark painted out.
- **Damp climbs a wall nearly level**, frayed, darkest a little below its edge, with a bloom of salt above.
  Peaks read as mountains, round lobes as clouds.
- **What lies on an uneven floor is draped over it** (`manor_props.floor_under`), or its corners get cut off.
- **What floats is mostly leaves** (`tools/blender/wrack.py`): brown, curled, leaf-shaped, with twigs, snapped
  boards and a few soaked sheets. Bright flat chips read as confetti.
- **One body, not parts pushed together:** a tree's trunk and limbs are melted into one skin (`street.one_skin`).
- **The tide mark is dark and broken off in places.** A pale, even stripe at one height glows like a lamp.
- **A picture people will look at is a real one**, out of copyright, in the photo ledger (the library's Rembrandt).
- Still to be done when their rooms come up: the older cars, vans, buses, trams, body bags in rows, luggage,
  barriers, stalls and tents.

## Out of doors, to the rooms' standard
**Approved as the standard for every street** (the user, 2026-12-27, on the rebuilt Herengracht: "Yes, this standard").
Its three views in the game are what each new street is compared with.

The user (2026-12-27): "the outdoor renders still don't have the same level of detail, polish and professional
atmospheric art design as the indoor rooms... still not acceptable", and of the props: "random orange vests placed in
various placements". Every street is held beside the library before it is shown.
- **A house front is joinery and masonry** (`tools/blender/gevel.py`, a facade's `"fine"`): bellied brick marked where the
  rain ran, windows a hand deep with every pane at its own angle, arches laid brick by brick, sandstone, wall anchors,
  pipes, a portal, a worn stoop, ivy; a shop is a carved wooden front with a real room behind it. Anything within about
  forty metres of a lens is one of these.
- **Light rakes along a wall**, or none of that shows.
- **One main light, hard, and one opposing colour.** The Herengracht has three spots from one tower and one fire, and nothing overhead. The Rokin had a
  22 m wide light hung over the whole street, and two thirds of the picture turned one middling grey (the user, 2026-12-28: "unfinished, unpolished and
  uncinematic"). Dark ground wants something bright to mirror, not a lamp from above.
- **Something stands within six metres of the lens**, and something is cut by the frame. A camera that only covers the street makes a plan of it, not a picture.
- **The sky is part of the picture** (`"sky": {"storm": ...}`): torn cloud, lit from below by what's burning.
- **Nothing lies about alone.** Things stand where the water jammed them or someone put them; one with no reason goes.
- **A few deep colours**, as indoors. No toy blues, no clean awnings, no bright paint.

## The three frames it was set by (2026-12)

- **The parlour:** what they saved, on the table under a lamp; Jan Asselijn's own 1651 dike breach over the
  mantel; the floodlight through three tall windows; the hall door between the two lights.
- **The hall:** marble and Delft to the front door, coats still on their pegs, the tree of life thrown down
  the corridor by the light behind it.
- **The Herengracht:** the canal come up into the street. A houseboat on the quay, an elm through a front, a
  house off its piles, another burning at the end; the bridge's lamps closing into circles in the water.

## The people in it

- **Him:** a charcoal storm shell with taped seams over a slim cream roll-neck, canvas trousers with doubled
  knees bloused into laced boots with rubber feet, fingerless gloves, a webbing harness with the torch on
  it. On his back a military pack in forest green: glossy ripstop, black webbing, bungee laced over a
  stuffed poncho on the side the camera sees, a tarp rolled below, the city's three crosses on a subdued
  patch. Soaked and silted to the waterline like everything else.
- **His locs are his signature:** black, thick, healthy, so many that no scalp shows, swept back off his
  face and falling between jaw and collar. Uneven like hair, never regular like rope.
- **The Drowned:** the canal is taking them, and each is taken differently. The office worker is opened up
  and grown over with zebra mussels; the woman in the summer dress is a nest of eels; Pieter has swollen
  through his jersey and the crayfish have had his arm to the bone. All of it lives in these canals.
- **What he carries** is real, handled and wet: worn steel, crushed card, a forged key. Makers are invented.

## How it's made

| What | Where |
| --- | --- |
| Joinery: mouldings, panelling, sashes, doors, beams, floors, the water film | `tools/blender/manor.py` (`"style": "manor"`) |
| A plain public room (tiles, plaster, concrete), and what's in the police post and the metro's hall | `tools/blender/zakelijk.py` (`"style": "zakelijk"`), `bureau.py`, `metrohal.py` |
| A Gothic church: piers, arches, tracery, vaults, its organ and screen, the camp beds | `tools/blender/kerk.py` (`"style": "kerk"`) |
| The attic bathroom under its timber; a hotel's bar and its glasses | `tools/blender/badhuis.py` (`"style": "zolder"`), `hotelbar.py` |
| Surfaces that know the waterline | `tools/blender/manor_mats.py` (`{"manor": "paint"}`...) |
| Furniture, drapes, wreckage | `tools/blender/manor_props.py` |
| The house's own pictures and tiles | `tools/art/dutch.py make` |
| The library: books, map, aviary, chandelier, garden | `tools/blender/library_props.py` |
| What stands close to the lens in a street | `tools/blender/hero_props.py`, `hero_slim.py`, looked over in `hero_studio.py` |
| The hall's coats | `tools/art/coats.py` |
| The slice's rooms | `tools/citygen/canal_house.py` |
| Bodies, guns, items | `tools/characters/sculpt.py`, `gear.py` (their README) |
| Characters reflected in the water | `engine/src/game_mirror.cpp`, the depth plate's blue channel |

A composed shot says `"zoom": 1.0`, so the following view keeps the whole picture. A light far outside a
window says where the engine should stand its own (`"stand_in"`) and how hard its shadows are (`"shadow"`).
