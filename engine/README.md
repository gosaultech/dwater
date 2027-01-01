# Damned Waters Engine (C++ / raylib) - Milestone 1

Fixed-camera survival horror on a custom C++17 engine, built on the same stack as
Bumper Ball Maze: raylib 5.5, CMake, SQLite and GoogleTest. The Godot prototype
remains in `../game/`; its room data and pre-rendered backgrounds feed this engine directly.

## Milestone 1: what it is

The canal house: its ground floor (`gang`, the entrance hall; `voorkamer`, the front parlour;
`bibliotheek`, the library at the back), and below it the `souterrain` (the renovated half-basement)
and the flooded cellar (`kelder`), walked through room to room with no loading screens. Out of the
kelder's water gate a tunnel (`waterpoort`) runs under the street to the canal, and steps climb to
the quay outside (`herengracht`), as far as the bridge. Past the bridge the street runs on into the
city: Thorbeckeplein (`thorbeckeplein`, the street of bars and terraces) and on across onto
Rembrandtplein (`rembrandtplein`, the square with its park, its statue and a tram at the stop). West
of it lies the Munt: Reguliersbreestraat (`reguliersbreestraat`, its art-deco picture palace and its
apotheek), Muntplein (`muntplein`, the Munttoren, the way north up Rokin barred for now) and the
floating flower market (`bloemenmarkt`); three of its shops he can walk into and search: the
apotheek (`apotheek`), the cinema's lobby (`bioscoop`) and a flower stall (`bloemenkraam`). North
from the Munt runs Rokin (`rokin_zuid`, `rokin_noord`), the main road to Centraal: the basin with
its tour boats, Queen Wilhelmina on her horse, an aid post with an ambulance and a police van left
by it, an army checkpoint at the Dam; with a hotel's lobby (`hotel_lobby`), the police post and its
armoury (`politiepost`) and the flooded metro's ticket hall (`metro_rokin`) to search. Rokin ends at
the Dam (`dam`): the Royal Palace floodlit gold, the Nieuwe Kerk, the National Monument, and the
November funfair still lit and stopped (the Ferris wheel, a drop tower, the carousel, the stalls) in
the middle of the evacuation point the army made of the square (buses with their doors open, army
trucks, a field hospital, the luggage of thousands where the queues were). Inside, the Nieuwe Kerk
was the shelter (`nieuwe_kerk`: camp beds down the nave, the first aid post, the organ), and the
department store (`warenhuis`) has its security office (`beveiliging`). Parallel to Rokin runs the
Kalverstraat (`kalverstraat_noord`, `kalverstraat`, `kalversteeg`), shutters down under its
garlands, with a gun shop (`wapenhandel`), a chemist's (`drogist`) and a looted jeweller's
(`juwelier`) to search, from Muntplein up to the Dam. The army closed Damrak at the Dam; the store's
staff door, opened with the guards' pass from the security office, lets out on it behind their
barriers. Damrak (`damrak_zuid`, `damrak_noord`) runs on to the station: the Beurs van Berlage, its
hall the army's mortuary (`beurs_zaal`), the basin with its tour boats (one to board,
`rondvaartboot`) and the old houses leaning over the water, a currency exchange (`wisselkantoor`), a
souvenir shop and its stockroom (`souvenirwinkel`, `magazijn`) and a hotel's bar (`hotel_bar`) to
search. Two barriers dragged apart at its top let out onto the Stationsplein (`stationsplein`): the
army's checkpoint funnelling the crowd to the station's middle arch, the last tram, the buses left
where they stood. Through the arch is the station's hall (`centraal_hal`): the shops shuttered, every
train on the board RIJDT NIET but one, and the escalators down to line 52 (`metro_centraal`), where
the last train north waits with its doors open. It runs under the IJ to Station Noord
(`station_noord`), the end of the line and, for now, of the game: a title card comes up out of the
dark, and a press goes back to the title screen. (Like a play's last scene: the lights go down before the curtain.) The attic bathroom
(`badkamer`) is built and rendered, waiting for its stairs. And:

- **Backgrounds and depth.** Pre-rendered Cycles backgrounds, each with a painted depth map.
  Characters are hidden correctly behind painted furniture, like RE (1998).
- **Camera cuts.** The camera switches shots as you cross zones. The current shot is kept near
  the thresholds (hysteresis), so it never flickers back and forth. The streets, squares and halls
  are cut into many short shots (the camera pass below), so he's never a speck.
- **The following view** (`dw/framing.hpp`, `src/game_view.cpp`). Within each shot, the screen
  shows a window of the background that follows him, the way the GameCube Resident Evil panned
  across its paintings. He stands about 38% of the picture's height (a fifth or less before),
  never less than 22% while it can still zoom (a shot can say `"least": 0.11` to keep its whole picture
  though he's small in it: the hole in Rembrandtplein), and never more than 78%: it widens as he walks up
  to the lens. There's room ahead of the way he faces, and a still middle so a step or a turn
  doesn't swing the picture. The camera itself never moves, so the controls never change within a
  shot. The first time he walks into a big space (450 m2 and up: the squares, the church, the
  halls), the cut opens on the whole picture for a moment and then closes in on him. It holds with
  him whatever he aims at, a Drowned within reach, and a pickup nearby. It leans in a little when
  he faces a pickup, punches in on a blow, and pushes in slowly as he dies. If something painted
  into the background hides him for more than a moment (the field hospital's tent, a bus), it
  opens to the whole picture until he's out from behind it (a small copy of each plate's depth is
  kept on the CPU to tell). The plates are 720
  lines today, so a 2x window is soft; plates rendered bigger (step 2) make it sharp. Like a
  photographer standing still on a balcony with a zoom lens: zoomed in on you as you cross the
  square, wide for a moment when you first arrive.
- **The mirror** (`src/game_mirror.cpp`; a room's `"manor": {"water": level}`). Where the painting has
  water lying on a floor, he and the Drowned are drawn a second time, upside down below its surface,
  and laid over the painting before anything stands on it: rippling, with rings running out from
  whoever wades, stronger the lower the camera looks. The set builder's wet pass says where the water
  is (the blue channel of the depth plate). A quarter of the pixels of the picture, one more draw of
  each character, and nothing at all in a dry room. ELI5: the painter already painted the lamp posts
  in his puddles; this adds the people, who weren't there when he painted.
- **The live layer** (`dw/fxlive.hpp`, `src/game_fx.cpp`; a room's `"fx"`). The painting lives:
  fires burn on upright cards facing the camera (procedural flames in churning air, their tops torn
  into licks and wisps, white-hot at the root, embers carried up out of them) and breathe their
  light on the walls round them; smoke rises and spreads, lit orange from
  below; a beacon flashes its double flash and sweeps the street blue; a snapped tram wire throws
  sparks that fall, skip on the wet road and cool from white to red; a tram's last tube flickers
  and dies; a press camera left in the rain fires its flash at nobody, once every few seconds and never on the beat ("flash", `every`).
  The great screen on Rembrandtplein has fits, like a television with a loose aerial ("screen": `size` wide, `high`, `yaw`): a faint bar rolls up it, and every few seconds bands of it jump for a third of a second and the square dims with them. Each one's light is the change from the light the painting was rendered with (the
  plate shader adds it round its spot, brighter or darker), and all of it is depth-tested against
  the painted depth, so a wall still hides a fire. Like the stagehands behind a painted backdrop:
  one waving a torch behind the cut-out flames, one working the blue lamp, one striking sparks.
- **The fill.** A soft light from the camera's side on the characters, as much as the room's own
  lights leave him in the dark and none where a lamp is on him, so he never goes black against a
  dark painting (the Beurs' back wall). Like a reflector held just out of shot.
- **The survivor.** Walk and run, tank or modern controls, quick turn, and an aim pose. He sneaks,
  walks, runs and stands as real people do: motion capture (below), his arms on the gun.
- **One Verdronkene.** Its brain runs IDLE → ALERT → PURSUIT → ATTACK (0.85 s readable
  wind-up) → RECOVERY. The strike does 20 damage and knocks you back.
- **Characters built in C++ at startup.** There are no model files. Torso, arms and legs are
  swept tubes regenerated every frame through the joints, so elbows, knees and the waist bend
  without seams.
- **A horror lighting model.** Procedural surface detail, bump detail, wet-versus-dry
  specular, room lights, a cold rim, and fog. In post, one film grade over painting and people
  alike (a little less colour, cold shadows and warm lights, a gentle S-curve, a hint of lens
  fringe at the corners), then grain and vignette.
- **Rain over the streets** (`dw/rain.hpp`): out under the sky (a room with `"outdoor"`, unless it
  says `"rain": false`), it rains on the whole shot. Eight sheets of falling streaks stand square to
  the camera, from 1.2 m in front of the lens to 34 m down the street; each is drawn against the
  painting's depth and the characters (tested, not written), so the rain falls behind the houses, in
  front of him and all the way down the street. The streaks are drawn by a shader (`RAIN_FS`): each
  column of drops at its own spacing and speed, leaned by the wind; a streak thinner than a pixel
  fades rather than shimmers; and rain shows where there's light behind it (over a lit window or a
  lamp it glows, against a dark wall it all but vanishes), as it does at night. "What's behind"
  is a copy of the finished frame (characters included), so rain over him is lit by him, not by
  the empty painting behind him; reading the painting made his whole outline flicker like static.
  His own wet sheen is filtered by how fast the surface turns within a pixel (specular
  anti-aliasing), so the raindrops on his jacket glint instead of sparkling. Where it lands, rings
  spread here and there over the street (`SPLASH_FS`). Nine quads a frame and no particles, so
  nothing is allocated or simulated. It is heard too: the streets' ambience is rain
  (`amb_street_rain`, made by `tools/audio/house.py`). (It used to be a box of drops 18 m
  across that followed him, so a shot down a street showed a little rain cloud over his head.) ELI5:
  a theatre's rain: curtains of falling water hung across the whole stage at different depths, and
  the actors walk between them.

**Not ported yet:** saves (the typewriter only talks so far), the cellar's boss and the crawling
Kelderkind.

## Build and run (macOS and Windows)

The same three commands on every platform, through CMake presets (`engine/CMakePresets.json`).
The first configure downloads the pinned dependencies (raylib 5.5, nlohmann/json 3.11.3,
GoogleTest 1.14, and SQLite on Windows), so the first build takes a few minutes. Builds land in
`build/<platform>/` at the repo root.

**macOS (Apple Silicon M1 to M4, or Intel)**

```bash
xcode-select --install          # compilers (once)
brew install cmake              # CMake 3.21 or newer (once)
cd engine
cmake --preset macos            # configure
cmake --build --preset macos    # build
ctest --preset macos            # unit tests
../build/macos/damned_waters    # play (opens on the title screen)
```

**Windows 10 or 11**

Install once: Visual Studio 2022 (Community or Build Tools) with *Desktop development with C++*
(it includes CMake), and Git. Then, in a *Developer PowerShell for VS*:

```powershell
cd engine
cmake --preset windows
cmake --build --preset windows
ctest --preset windows
..\build\windows\Release\damned_waters.exe
```

The game finds its rooms through `DW_REPO_ROOT`, which CMake bakes in at configure time, so
run it from this checkout. On the Mac it draws through Apple's OpenGL 4.1 (layered on Metal);
the shaders are GLSL 3.30 core, which both platforms support.

**Tools** (swap in `build\windows\Release\` on Windows):

```bash
../build/macos/damned_waters --capture /tmp/dw   # stage the capture setups (the fight, the reloads, the status screen) and save screenshots
../build/macos/damned_waters --flashlight --capture /tmp/dw   # the same with the flashlight on
../build/macos/damned_waters --sheet /tmp/dw     # studio turnaround of every character
../build/macos/damned_waters --sheet /tmp/dw --only pieter,survivor               # just those
../build/macos/damned_waters --view drowned1@head,0,5,0.5,0,-0.05,30 face.png     # one close-up
../build/macos/damned_waters --view m92fs,0,0,2.0,0,0,8.3 pistol.png              # a gun, catalogue-lit
../build/macos/damned_waters --view r870,30,14,1.6,0.05,0,14 shotgun.png           # the 870
../build/macos/damned_waters --room voorkamer --still 3.2,4.5,163 still.png --shot a   # him standing in a room (x, z, yaw degrees), one frame
../build/macos/damned_waters --room voorkamer --still -4.5,6.4,-128 still.png --shot a --cast "aim;drowned:-2.1,8.5,52,1"   # ... with the pistol up, and a Drowned (x, z, yaw, who)
../build/macos/damned_waters --walkthrough /tmp/walk.txt   # hold the stick through every doorway and staircase, both ways (exit 2 if he ever turned back)
DW_ROOT=/path/to/tree ../build/macos/damned_waters ...   # read rooms, plates and audio from another tree (a test room)
../build/macos/damned_waters --fitgrips  # fit his hands to both guns as people hold them, write src/grips_fitted.inc, exit
../build/macos/damned_waters --fitpistol # fit the pistol in both hands (the aim: right arm, wrist, head; the low ready, standing and running: the arms), print it, exit
../build/macos/damned_waters --fit870    # fit the hold on the 870 (arms, wrists, back; aiming, the cheek on the stock; the low ready; the reload), print it, exit
```

**Playing it with real keys** (`tools/dev/play_keys.py`, Linux): starts the game on a virtual screen
and presses W, A, S, D, E and Shift as a person would, steering by the picture and reacting a third
of a second after a cut. The engine's own tests hold an exact stick, which once hid a door that no
keyboard player could walk through. ELI5: the tests drive the car on rails; this puts a driver in it.

```bash
python3 tools/dev/play_keys.py --game <build>/damned_waters --plan parlour_door   # walk and run at it, with and without E
python3 tools/dev/play_keys.py --game <build>/damned_waters --tour /tmp/tour      # hall, parlour and back, a picture at each stop
```

The long tests can be split over the cores: `DW_PART=0/4 ... --doortest a.txt` does the first quarter
of the doors (also `--walkthrough`).

`--fitgrips` takes a few minutes. `DW_FIT_ONLY=PISTOL_LEFT` (or a comma list: `PISTOL_RIGHT`,
`PISTOL_LEFT`, `SHOTGUN_RIGHT`, `SHOTGUN_LEFT`, `MAG_LEFT`, `SHELL_LEFT`, `PISTOL_RIGHT_INDEXED`,
`SHOTGUN_RIGHT_INDEXED`) refits just those grips and keeps the rest, `DW_FIT_QUICK=1` makes a fast
rough pass, and `DW_FIT_TRACE=1` reports each stage of the search. `--fitpistol` takes
`DW_FIT_ONLY=aim`, `low` or `run` (a few seconds each), `--fit870` `aim`, `low` or `reload`.

`--view` takes `who,orbit,elevation,distance,target_x,target_y,fov`. `who` is `survivor` or
`drowned0`..`drowned2` (the office worker, Sanne, Pieter). Add `@head`, `@chest`, `@pelvis`,
`@hand` or `@lhand` (the right or left wrist) to orbit that joint; the target is then an offset from it, and `@head` starts from the
face. Then any of `/pose=aim`, `/gun=1` (the 870 in hand), `/limp=1`, `/cut=3+8`, `/pitch=20` (aiming 20
degrees up; negative is down), `/grip=0..5` (one grip on its own, held out clear of the body: 0 the
pistol in the right hand, 1 the 870's wrist in the right, 2 its fore-end in the left, 3 the pistol
in both hands, 4 a magazine in the left hand, 5 an 870 shell). With `/grip`, the camera orbits the
gun (or what's in the hand) instead: orbit 90 looks at its right side, -90 its left, 0 down the
muzzle. `/reload=0.4` shows him that far through a reload (the 870's: one shell; add `/rack` for
the first shell into an empty gun, `/port` for a shell after the first; `/live` plays it there in
real time from the aim, as the game would).

`who` can also be a gun, `m92fs` or `r870`, lit like a catalogue photo so it can be held up
against reference photos: `/slide=1` works the slide or fore-end back, `/roll=20` turns the
picture, `/bg=dark` puts it on black, `/synthetic` gives the 870 a black stock, `/obj=name` writes
the meshes out as `name_fixed.obj` and `name_moving.obj` (full precision, for matching a camera
to a photo).

Dependencies are fetched on the first configure and pinned: raylib 5.5, nlohmann/json 3.11.3
and GoogleTest 1.14. SQLite comes from the macOS SDK, or from the amalgamation if the SDK copy
isn't found. The engine reads `../game/data/rooms` and `../game/assets/rooms` through
`DW_REPO_ROOT`, which CMake sets at compile time.

## How he holds the guns

The way a shooting instructor would check it, and fitted rather than posed by eye:

- **The pistol, two hands, thumbs forward.** The web of the right hand high under the tang, the
  middle finger tight under the trigger guard, ring and little fingers round the front strap,
  aiming, the pad of the trigger finger on the trigger and the rest of that finger off the frame
  (otherwise it lies along the frame: below), the thumb forward along the left of the frame. The left hand's heel fills the gap the right
  fingers leave on the left grip panel, its fingers wrap over the right ones (the forefinger
  pressed up under the guard), its thumb lies forward under the right thumb, the wrist cammed
  down. The modern isosceles: both arms out but bent about 40 degrees, never locked, the elbows
  hanging down under the gun; the gun brought up to the eye rather than the head down to it.
- **The 870.** The right hand shakes hands with the stock's wrist (thumb round it, not along
  the top), the butt in the shoulder pocket against his coat (not through it: below), the cheek
  down on the comb, and the elbows down:
  the right one dropped under the stock rather than winged out to make a pocket. The left hand holds the
  fore-end across the palm on a slant, fingers round its right side, thumb along its left, and
  goes back and forth with it when he racks the pump.

**Ready for action, until he aims** (the pose tables in `Character::targets`,
`include/dw/ready.hpp`). Holding a gun without aiming it (standing, walking, running, dodging, kicking,
knocked back) he carries it at the ready in **both hands, always**, gripped exactly as he shoots with it,
so nothing knocks it loose and bringing it up is one short move. Like a
goalkeeper waiting with his knees bent and his hands up: everything is already where it needs to
be.

- **The M92FS.** Drawn in to him, his elbows bent nearly square and in at his ribs, no wider than his
  shoulders (his sleeves may press into the coat: it's soft), the muzzle about 30 degrees down at the
  floor ahead. Running, sneaking, dodging and kicking it's at the bottom of his
  ribs; standing and walking a hand lower.
- **The 870 across him, muzzle down.** After the user's photos: the stock up by his right shoulder, that
  hand at the middle of his chest and its elbow out, the left hand low on the other side, the muzzle at the
  ground ahead of him and off to his left. "No one runs with a shotgun pointed up in the air." Only for a
  kick does it come up across his chest, out of the leg's way.
- **What a gun-safety instructor would check** is checked: the line of the barrel never comes near his own
  legs or feet, in any carry, stride, kick, dodge or change of gun (`motion_report.py`, last column).
- **How the carries were found:** `--fitcarry` (`src/character_carry.cpp`). Told roughly where the grip
  should be and which way the barrel points, it wriggles gun and elbows until his wrists, elbows and coat
  are all content, and prints the angles. `DW_CARRY="gun x y z yaw pitch cant turned bent speed;..."`.
- **Trigger discipline.** Off the trigger, the forefinger lies straight along the side of the
  frame (the 870's receiver), its pad above the trigger guard, never inside it; the rest of the
  hand doesn't move on the gun (`PISTOL_RIGHT_INDEXED`, `SHOTGUN_RIGHT_INDEXED`: the shooting grips
  refitted with the forefinger alone moving). Aiming, the gun comes up as the arms ease to the aim
  (a quarter of a second, most of the way), and only once it's 80 percent up does the finger go
  to the trigger (0.12 s); lowering, it comes off first (0.08 s), and it stays off through a
  reload, a dodge or a kick. Like holding a pen just above the paper until you know what you're
  going to write. (A shot fired before the finger gets there snaps it on: he pulled the trigger.)
- **Nothing in his hands.** The button of the gun he's holding puts it away (d-pad left or right, 1 or 2):
  the pistol behind his hip under the coat, the shotgun over his shoulder onto his pack. Aiming, reloading
  or picking a gun takes it out again. His hand really goes there (`Character::stow`), so changing guns is
  a movement too, and a gun can't fire until it's out.
- However badly hurt he is, he keeps both hands on a gun; the limp and the hunch show it.

Between one pose and the next every joint turns the short way round (`dw/flow.hpp`, "How he moves" below),
so an arm never swings through his chest on its way up. `--clearance` plays the carries and says what
touches what.

**The grips** (`--fitgrips`, `src/grip_fit.cpp`, written to `src/grips_fitted.inc`). Think of
fitting a glove in the dark. Each gun becomes a distance field (for any point near it: how far
the surface is, negative inside the steel or wood), so the fitter can feel the gun everywhere at
once. The hand is his own skin, bent by its 15 finger joints the way the engine bends it. A
search moves the gun about in the hand while the fingers close round it by themselves, the way
robot hands grasp (each joint closes until its segment touches, then the next one carries on
curling, so the finger wraps what it meets). It keeps whatever puts the instructor's check
points (the web, the trigger pad, the knuckle line, the thumb) where the technique says, with no
skin sinking more than a millimetre or two into the gun. The pistol's support hand is fitted
second, onto the first: the right hand, as fitted, is drawn into the pistol's field so the left
fingers close over it. Change a goal and run the tool again rather than editing the numbers.

**The left hand stays on the gun** (`Character::hands`, `Character::arm_to`, `src/two_bone.cpp`). The right
hand carries the gun, and the left arm is solved every frame so its hand lands exactly where its
grip says, whatever the right hand has done: aimed up or down, bucking from a shot, or (the
870) with the fore-end racked back under it. An arm is two bones, so it's solved outright, no
searching: the elbow bends until the arm is as long as the gap to the grip, and of the ways the
arm can then reach it, it takes the one with the elbow where the pose had it (down and out). It
costs a few dozen multiplications a frame. The pose tables (`--fitpistol`, `--fit870`) give the
rest: the right arm and wrist so the bore lies along the aim, the head so the right eye sits on
the sight line or the cheek on the comb, each wrist bent no further than a wrist goes.

A grip has to suit the arm as well as the gun. A hand placed however suits the fingers can leave
the wrist bent past what wrists do, so each grip is fitted against the way the forearm comes in,
elbows down (a wrist tips about 30 degrees toward the little finger, 15 toward the thumb). The
870's right hand sits level across the stock's wrist so the elbow can hang down; its half pistol
grip is raked about 45 degrees and this rig's palm is one rigid piece, so the wrist cocks hard
toward the little finger, as holding a sporting stock elbows-down does. A forearm turns the hand
by twisting along its length; this rig has no joint for that, so the wrist turns the hand and the
forearm's skin takes half the twist, the way a sleeve wrings along an arm rather than at the cuff.

## How he reloads

The hands do the work, timed to the gun's rules (`include/dw/reload.hpp`, `src/reload.cpp`):

- **The M92FS (1.4 s).** He brings the gun in close in front of his chest, about 43 cm out,
  its top canted over to his right so the magazine well faces down toward the incoming left hand
  (`Character::ReloadShape`, fitted by `--fitreload`). As the right thumb drops the empty
  magazine (it falls, clatters and lies on the floor), the left hand is already on its way to his
  coat pocket. It comes out with the fresh magazine held the way a fast reload is taught: the
  base plate in the hand, the forefinger straight up the front with its tip under the top round
  (it steers the magazine into the grip), the other fingers wrapped loosely round it. Turned
  upright on the way, it goes up into the grip; the fingers open off it and the heel of the hand
  slaps it home. Then the gun is pushed back out to the aim and the left hand rejoins it there;
  if the slide was locked open, the left thumb drops the slide stop on the way.
- **The 870 (0.5 s a shell).** Each shell comes out of the same pocket held in the fingertips,
  the brass against the thumb, goes up nose first through the loading port, levels under the
  tube and is thumbed home past the shell latch. He loads with the gun brought down to his hip,
  the stock against it and the muzzle angled up across his body, so the port is in front of his
  belly where the left hand reaches it without crossing his chest. Into an empty gun, the first
  shell is followed by the hand sliding forward onto the fore-end and racking it right there (he
  doesn't turn away to do it). He can stop to fire, or walk off, between shells.

The reload is written down like dance notation: a list of steps, each a place for the left hand
(on the gun, in the pocket, or holding the load somewhere along its way in) and the moment it
gets there. Between steps the hand travels on a smooth curve, stopping only where a step says (to
grab, to slap the magazine home); the arm is bent there by the same two-bone solve that keeps the
hand on the gun. The magazine and the shell in the hand are held by grips fitted like the guns'
(`MAG_LEFT`, `SHELL_LEFT`), so the fingers close round them rather than through them. The sounds
are timed to the steps: the release's click, the slap home, the slide slamming forward, the
magazine hitting the floor, each shell's click, the pump.

### Nothing goes through anything

A hand that goes through a coat, or a wrist bent like a broken doll's, is the first thing a player
notices. Three things keep the arms honest.

- **The torso as a stack of oval plates** (`include/dw/clearance.hpp`). At load, the body's own
  vertices are sliced every 2 cm up the chest and the pelvis. Each slice keeps how wide, how far
  forward and how far back it is, ignoring the few strays (a seam under the arm) that would make
  it look fatter than it is. Asking "is this elbow inside him?" then costs a few multiplies, like
  holding a ruler up to a tailor's dummy.
- **The elbow finds its own way** (`Character::arm_to`). Once the IK has put the hand where it
  must be, the elbow is still free to swing round the shoulder-to-hand line, the way you can lift
  or drop your elbow with your hand flat on a table. Every frame it tries that circle every 10
  degrees and takes the cheapest: out of the body first, then (in a reload, where no fitted pose
  says where the elbow goes) the wrist least bent and twisted, then the elbow kept down, never
  winged up by the shoulder. The choice is eased, so the elbow glides rather than snaps.
- **Wrists are measured the way a physio would** (`swing_twist`, `two_bone.hpp`). A wrist's turn
  is split into twist (the forearm's bones rolling round each other, fine up to about 75
  degrees) and swing (the hand tipping off the forearm's line, comfortable to about 40). Finger
  poses blend as true turns (`slerp_angles`), not angle by angle, so a finger never swings out
  sideways halfway between two grips. Flat-handed, the fingers close together (`curl`'s
  `together`), and the end of each sleeve follows the wrist a little, so a bent wrist's skin
  never pokes through the cuff.

- **The butt against the coat, not through it** (`ShotgunFit::pad_press`, `--fit870`). The
  shoulder pocket is right at the torso's edge, where the chest meets the shoulder and the collar,
  and the oval plates are trimmed there; so the 870's aim is fitted against the coat's own skin:
  its vertices round the shoulder, skinned afresh as the search moves him, held against points
  over the recoil pad and up the stock past the comb. Like pressing a stamp onto a cushion and
  looking at where it sinks. The coat is a shell over the hoodie, so each garment is judged on
  its own by its outward faces (a shell's inner face would call a point in the hollow behind it
  clear), and also by whichever face is nearest, as `--clearance` judges it; the deeper counts.
  The pad must touch (no more than 2 mm clear) and press in no more than 8 mm. The pocket the
  search is pulled toward is where the pad comes to rest (the fit reports it), just inboard of the
  shoulder, between it and the collarbone, as a real one is.

Two tools check it and tune it:

```bash
../build/macos/damned_waters --clearance    # play each way he carries a gun (standing, walking, running, raising
                                            # it, aimed and settled, lowering it) and every reload through, frame by
                                            # frame: how deep the arms, hands and gun go into the body (and each other;
                                            # for the gun, where along it and how many of its points), both wrists,
                                            # and where the trigger finger is (DW_CLEAR_ONLY=stance or reload: half)
../build/macos/damned_waters --fitreload    # search where the pistol is brought in to reload (least wrist strain,
                                            # nothing through anything); paste the result into ReloadShape
DW_CLASH=1 ../build/macos/damned_waters --view "survivor@chest/gun=0/live/reload=0.6,-30,10,1.3,0,-0.1,38" out.png
                                            # a still with every point that's gone in marked red
```

`/live` in a `--view` plays the reload up to that moment as the game does (from the aim, in real
time) instead of posing him there and letting him settle. `--fit870` also scores the loading pose
by where the reload's IK really puts the left hand, and keeps the stock out of the coat;
`DW_FIT_ONLY=aim`, `low` or `reload` fits just that one.

## The status screen

Tab (or the status button in your layout) opens the case, RE style, and time stands still. No
HUD otherwise: this is where the ammo and his condition live. Like opening a field kit on a
table: everything laid out, nothing moving until you close it.

- **ITEMS.** His figure as he stands right now (a limp shows), a heart monitor's trace and one
  word: FINE in green, CAUTION in amber, DANGER in red. The trace speeds up as he weakens. No
  numbers: you read him the way the classics make you. Beside it, the case's eight slots (each
  item's 3D model as its icon, the gun in hand marked E, rounds loaded and stack counts in the
  corner), what's in hand and its spare rounds, and the selected thing turning in 3D, with its
  description. Cross opens its actions: Equip, Use (med kits; refused at full health so none is
  wasted), Combine (spare rounds into their gun loads it on the spot), Examine (big, turned with
  the right stick or the mouse) and Discard (guns and keys stay; anything dropped lies on the floor
  and can be picked up again). Square combines and Triangle examines straight away.
- **FILES.** Every note he's read, to read again on the page.
- **MAP.** The house as far as he knows it, worked out from the room files' doors (rooms meet
  where their doorways do, so nobody draws the map): rooms he's been in, red while something is
  still lying in one, blue once it's cleared; rooms seen through a door as dashed outlines; locked
  doors in red; stairs; where he stands and which way he faces. Up and down change floor.
- **Finding something.** It glints where it lies. Cross picks it up: it turns in the light,
  "Take it?". If the case is full he can leave it, or open the case and drop something to make
  room.
- **Looking at things.** Cross by a door, the clock or the stairs says what he sees, typed out
  at the bottom of the screen, time stopped until it's read.

The buttons drawn are the pad in your hand: PlayStation shapes, Xbox letters, or key caps.
Fonts are Cinzel and EB Garamond, under the SIL Open Font License (`engine/assets/fonts`).

## The house and its doors

The rooms of a storey share one floor plan, the way a building plan does: each room file is
written in its own coordinates and says where its corner lies in the house (`"origin"`), and the
game moves it there (`RoomSpec::translate`). A doorway in one room's wall and the doorway in the
next room's wall at the same spot are one hole (`house.hpp` pairs them), so he walks from one room
into the next and the camera simply cuts to the new room's shot. Like a film set built as a real
flat: the camera crew moves room to room, nobody has to change the scenery.

- **Doors you push, RE9-style** (`include/dw/doors.hpp`, `src/game_house.cpp`). A door that leads
  somewhere is a real leaf in the room, drawn by the game over a picture painted with the doorway
  open (Blender builds the room beyond, so an open door shows it). Walk or run
  into a shut door, or press Cross at it, and it swings wide away from you. Sneak up against it and
  it only eases ajar; keep leaning on it and the camera looks through the crack (each side of a door
  can have a `"peek"` shot in the room file, rendered like any other shot), with whatever is in
  the next room moving there. Stand at an open door and press Cross, and it slams shut, and the
  Drowned hear that; pressed on the way through, or as it's still swinging, it does nothing (it used
  to shut in his face). A locked door waits for its key.
  Flat parts (a shop door's frame and pane, an iron gate) are sawn boards (`MeshBuilder::plank`): its `box` is a squashed ball, and with
  only a few segments a door made of it was slivers and half a pane.
  The leaf is double-acting: it swings away from whoever pushes it, like a saloon door with a temper.
- **The Drowned follow him through the house.** They see him only with nothing in between (a wall
  or a shut door blocks the line), hear through walls at half the distance, and keep after a noise
  for a moment, so a closed door doesn't make him vanish. One that wants him in another room heads
  for the doorway that leads there (`house::next_doorway`, breadth first through the rooms); at a
  shut door it beats on it for about a second, then shoves it open. Shots fly through an open
  doorway into the next room and stop at walls and shut doors.
- **Stairs between storeys** are a short beat in the dark (`include/dw/transition.hpp`): the
  picture fades, his steps on the stairs, the other floor is put in place, it fades up. A stage
  blackout between scenes. The cellar door under the hall's stairs opens onto painted steps going
  down; walking through it takes him to the souterrain, whose door at the far end leads on into the
  flooded kelder; the souterrain's stairs bring him back up. He arrives as he is: his hair and
  straps are laid out afresh where he stands (`Character::settle`), not swung over from where he was. The kelder's iron water gate swings
  open on the tunnel to the canal (a gate's leaf is bars, `"style": "grate"`: he can see and shoot
  through it shut), and the steps near the tunnel's mouth climb to the quay.
- **Streets run into each other** (`"kind": "passage"` in a wall's openings). A passage is a gap
  with no leaf: always open, never shut, seen and shot through. Two rooms on one storey that meet
  at a passage are one walk (Thorbeckeplein's top end is Rembrandtplein's bottom edge: he walks
  across and the camera cuts, as at an open door). A passage with no room behind it on its storey
  is a beat to another storey, like the stairs: the Herengracht is on the house's storey, the city
  beyond the bridge is its own (`"storey": 10`, "THE CITY" on the map). Like crossing from one film
  set to the next on the same sound stage, or being driven to another studio.
- **Shops he can walk into.** A shop is a room of its own behind its street's shopfront: its door is
  a glass one (`"style": "glass"`: a dark frame with a push bar, the pane drawn so only what it
  reflects is added, so the lit shop shows through it; the Drowned see through it too), pushed
  open like any other, and the camera cuts inside. What he finds there (ammunition, field
  dressings, first aid kits) lies where it was left: on the counter, behind the till, on the wall.
- **The city's districts.** Each district of the city is a storey of its own (10: Rembrandtplein, 11:
  the Munt, ...), so the game holds one at a time: its streets, its shops, its Drowned (eight at
  most). Crossing into the next is a short beat, like the stairs; within a district the streets and
  shops run into each other with no beat. The map shows every district on one page, THE CITY,
  as a street plan does. The beat is a door interactable with a `"target_room"` standing in the
  gap (within 1.6 m of its middle); one that stands anywhere else never fires, and the way on is a
  wall, so a test checks every one in the city.
- **No waiting at a door.** The plates of every shot he could step into within a few seconds
  (`dw/streaming.hpp`: within 14 m of its zone, through doors and down stairs too) are decoded on a
  worker thread and uploaded a couple per frame (`src/plates.cpp`); one is let go only once he's
  22 m from it. So the cut is instant, and the GPU holds a dozen or so plates, not whole
  districts. A stage crew setting up the next backdrops in the wings.
- **The dead lie still** (`"lying"` on one of the Drowned in a room file): laid out among the
  bodies, it stays down until he comes within 4 m and it can see him, or a shot goes off, or it's
  hit; then it gets up the way a knocked-down one does. **Keys** (the cellar key, the store's staff
  pass) are used at their doors and never thrown away (`is_key`).
- **What the house remembers** (`status::WorldState`, keyed `"room/id"`): what he took, read and
  unlocked, which rooms he's been in, which Drowned are dead (they stay dead), and what has happened
  (flags). Taking the cellar key sets `heard_thud`: a bang at the front door, and the two Drowned
  that were waiting for it come into the hall after him. In the cellar the Drowned wait under the
  water (`"emerge"`) and rise when he comes near or a shot goes off.
- **Try again** after dying puts him back on the threshold of the room he last walked into, as he
  was then (his case, his health, what the house remembered).
- **He starts with the M92FS and 30 rounds.** The Remington 870 lies in the parlour.

## How the rooms are built (Blender, from the RoomSpecs)

Each room file is the single blueprint: Blender paints the plates from it, the game walks on it.
`python3 tools/pipeline/build_backgrounds.py --quality final --gpu` fetches the assets, renders
every shot of every room and packs the plates into `game/assets/rooms/<room>/`.

- **Pictures behind windows sit in boxes.** A lit window or shop front shows a photo card of a
  room set back behind the glass (`room_card` in `tools/blender/street.py`). Each card sits in a
  closed box, dark outside and faintly warm inside, so from behind a facade with no back wall (a
  "stage flat") or from across a square you see a dark box, never the photo floating in the street.
  ELI5: a diorama in a shoebox; look round the back and you see cardboard, not the painted scene.
- **Modelled to match photos.** The director's reference photos set the look: a room is built to
  match a photo's architecture and furniture, and its main shot copies the photo's framing.
  `tools/photo/camera_match.py photo.jpg --overlay lines.png` finds the camera that took a photo
  from its straight edges (vanishing points give the lens and the angle), like reading where a
  photographer stood from where the kerbs meet on the horizon.
- **CC0 materials and models.** A room file names Poly Haven textures and models as `"ph:<id>"`
  (or `{"ph": id, "tint": [...]}`); `tools/assets/polyhaven.py fetch` downloads them once into
  `pipeline_out/` (outside git) and records who made them in `tools/assets/manifest.json`. Wallpaper
  sold by the metre: each texture is hung at its true size. The furniture kit
  (`tools/blender/kit.py`) builds bevelled sofas, panelled kasten, a carved marble mantel, arched
  steel windows and the like from the props' sizes.
- **Photographed stock.** Where modelling can't compete (a shelf of shampoo, a wall of wine,
  clothes on a rail), the shops show photographs of the real thing: a prop names
  one (`"photo": "wine_rows"` on a shelving unit, a `photo_layer`, a `clothes_rail`) and Blender puts
  each shelf's row of it on a card just behind the shelf's edge, so the real edge throws its shadow
  on it. Like a stage set's painted backdrop behind real furniture: from the stalls you can't tell.
  The photos are CC0, CC BY or public domain only (`tools/assets/photos.json` keeps each one's author
  and licence; `tools/assets/photos.py fetch` downloads them, `credits` writes
  `docs/photo_credits.md`). `tools/citygen/interiors.py` is the pass that dresses the shops with them.
- **Tulips, modelled.** Flowers on a card looked like what they were, so the flower stalls' tulips
  are built (`tools/blender/flowers.py`): each bloom six petals in two layers, green where it meets
  the stem, a little light through it; stems bending out of the bucket into a domed bunch; broad
  leaves over the rim. One mesh per colour, so a stall of a thousand blooms builds in a blink.
- **Night colours.** The brick, road and paving scans were photographed under sunnier skies and
  all sat orange or tan. `GRADE` in `tools/blender/surfaces.py` turns and drains each one (`"hue"`,
  `"sat"`, which any RoomSpec material can also set): the brick red-brown, the clinker road a dark
  purple-brown, the pavement and cobbles grey. Like a photographer's colour profile per camera: the
  same scene, its colours as they really are. The moon does the rest: a cool sky, warm-white lamps.
- **Cordons through the wide rooms** (`tools/citygen/barricades.py`). The big squares and
  boulevards (the Dam, the Stationsplein, Rembrandtplein, Muntplein, Thorbeckeplein, Rokin, Damrak)
  were too open to film: a shot that holds 90 x 70 m of the Dam holds him as a speck. As the
  PlayStation-era survival horrors walled their streets with wrecks and barricades, the evacuation
  left lanes of crowd barriers (dranghekken, police tape along the top) through each one: he walks a
  lane ten or so metres wide past every door, item and Drowned, and sees the rest of the square
  through the bars. Each room's lanes are rectangles; a line of barriers stands wherever a lane's
  edge crosses open floor. Tested (`tools/citygen/tests/test_barricades.py`): everything in a room is
  on one walkable network, nothing outside the lanes can be walked, and the lanes meet across the
  seamless passages between rooms. ELI5: a festival's stewards' fences: the field is still there,
  you just walk where the fences let you, and so the cameras know where to point.
- **The camera pass** (`tools/citygen/cameras.py`). The wide rooms' shots are planned by rule, the way
  the PlayStation survival horrors cut their cities into many short shots: each shot holds a stretch
  of floor about ten metres long (a lane, cut along its length), and from it a 1.75 m man stands
  about a fifth to a third of the picture's height (the old wide shots held him at 5 to 10 percent),
  never under 17 percent typically, and wholly in the picture anywhere in the zone. The cameras look
  the way he travels through the room, so "forward" stays forward on the stick across a cut; from a
  little above (about 20 degrees down) with the game's lenses (40 to 60 degrees), alternating sides;
  never in a tree, a lamp, an awning or a prop, and with a clear view of the floor they hold. What
  hides him is judged by shape, not by footprint: a tent or a platform canopy only by its roof (he
  is seen beneath it), the National Monument by its pillar, lions and curved wall (not its steps).
  `python3 tools/citygen/cameras.py report` prints every shot's numbers; the tests
  (`tools/citygen/tests/test_cameras.py`) check them all. Like a crew blocking a walk-and-talk: not
  one camera on a rooftop, but one every ten metres, each looking the way the actor walks.
- **The catastrophe pass** (`tools/citygen/catastrophe.py`; the brief is `docs/city_aftermath.md`).
  What the night did to each street in its `STORIES` (Rokin first): set pieces (the derailed tram,
  a burned-out car, the dead by an ambulance, shops boarded and written on), the room's live
  effects (`"fx"`), and what the night left, placed by what each place was (`dress()`, scanned CC0
  models from Poly Haven): the water's line of litter at the facades' foot and along the quay
  railings, heaps against what stood in its way (a car, a tram, a lamp's foot), a café's chairs and
  tables knocked over in front of it, a looted shop's stock dropped by its door, a bin toppled by a
  lamp, belongings dropped near the doors people left by; indoors, what the hall's use that night
  left by its beds, counters and shelves. Never a scatter, never one thing on another, never street
  litter in a church. Like a set dresser's notes: every object answers "why is this here?".
  (A model knocked over falls piece by piece where it stood: `kit.model`'s "tip" lays a pair of
  bins side by side, never one stood on the other.)
  Blender's side is `tools/blender/ruin.py` (decals, boards, body bags, a snapped wire, soot, the
  silt) and `builders._wear` (a tide line, silt, streaks, splashes and rust on every material, set
  per room from its flood height); the words on the walls are drawn by `tools/assets/decals.py`
  (`make`, into the asset cache). Tested (`tools/citygen/tests/test_catastrophe.py`,
  `tools/assets/tests/test_decals.py`). Like a crime-scene photographer's list: what's where, and
  why, street by street, before the cameras roll.
- **The grand hotel's bones** (`tools/blender/grand.py`; its furniture in `hotel.py`, its layout in
  `tools/citygen/hotel_lobby.py`). A plaster ceiling in gilded coffers (`"manor": {"ceiling": {"kind":
  "coffers", "grid": [3, 5], "torn": [1, 2]}}`: which coffer the chandelier tore out of), columns where its
  beams cross (`zuil`, or `"half"` sunk in a wall), and what fell with the rose (`stucwerk`). One torn-out
  bulb (`losse_lamp`) is the hard light: near the floor, so a chair's shadow stands three times its height on
  the wall. Like a torch under your chin at a campfire: the same face, lit from the wrong side.
  Tested (`tools/citygen/tests/test_hotel_lobby.py`).
- **Centraal Station, square to last stop** (`tools/blender/centraal.py`, `stationshal.py`, `lijn52.py`,
  `noord.py`; layouts in `tools/citygen/` under each room's name). `stationsgevel` is the front with its two
  towers, one of them a clock. `fietsgolf` stacks a wave of bicycles (`"count"`, a `"gap"` cut through it) over a bank of silt,
  so no daylight shows between them. `halwand` is a wall of the hall by its list of holes: a shop, a window, a
  way through, a broken one. `metrotrein` is one carriage used twice, tail to tail, each door open or shut
  (`"open"`); `treinstel` is the same body in the railway's yellow, nose down (`"dip"`). `veldbedden` makes up beds by the hundred
  from seven, one of them slept in. Like a stage crew with few flats and many lamps: turn one round, relight it, and
  it is another place.
  Tested (`tools/citygen/tests/test_stationsplein.py` and one for each of the other three).
- **The six small shops** (layouts `tools/citygen/{juwelier,wapenhandel,drogist,souvenirwinkel,magazijn,wisselkantoor}.py`; the parts
  they share in `tools/blender/winkels.py`, each trade's own in a file beside it). Every shop is one idea and one hard lamp: a strongroom's
  light over smashed cases; a stag's head with a lantern before it, its antlers thrown over the empty gun rack; a carved gaper lit from under
  the chin by candles; clogs on strings over a lamp that fell; a torch shining down through a mesh shelf; a cashier's lamp behind glass full
  of handprints. Shadow puppets, in short: the thing you see on the wall is bigger than the thing that makes it, and how much bigger is a
  division (lamp to wall over lamp to thing), so the tests check it. The gaper (`gaper.py`) is carved in code: balls melted together, holes
  scooped out of them, then paint; Blender's OpenVDB turns that block of numbers into a surface. `winkels.getint` repaints a scan (one clog,
  six colours) without a second copy of its shape. What every shop's test asks is one list: `tools/citygen/tests/shop_checks.py`.
  The handprints (`afdruk.py`) are pictures made of numbers: pads that press hard, joints that hardly touch, a stamp that never prints evenly.
  Material `doorzicht` marks a wall of glass: the depth plate leaves it out, so the game draws people behind it instead of hiding them.
- **The vehicles** (`tools/blender/vehicles.py`; look-development in `tools/blender/vehicle_studio.py`).
  Cars, vans, the bus, the army truck and the trams are modelled the way a car designer's clay is:
  cross-sections along the body (sill, shoulder, window line, roof), lofted and smoothed with the
  character lines held sharp, the glass, pillars, doors and livery laid on the body's own faces,
  wheels (tyre, rim, brake) in arches cut out of it, lights, Dutch plates, mirrors, a taxi's sign,
  a light bar, Battenburg blocks; burned out on request. Like slicing a loaf of bread into the
  car's shape, lining the slices up, and stretching a skin over them. The site's lighting towers are
  built the same way (a lofted canopy with its doors and louvres, a telescopic mast, floodlights
  turned at what they light, outriggers on pads), and the Dam's kermis stalls (`fair.py`) have
  arched crests of bulbs, scalloped awnings, soft toys on strings, targets, claw machines lit inside.
  The studio's sets: `--set vehicles|heavy|trams|plant`.
- **The dead** (a room's `"dead"`; `Game::build_corpses`). The cast's own bodies, posed where they
  fell (face down, flat, an arm reaching on and the cheek to the street; on the back, arms flung
  out; or sat slumped against a shop front or a car's flank, the head fallen aside, one knee drawn
  up: `"sitting"`, placed by `catastrophe.slumped` clear of doors and props and where a shot sees
  them), half of them sprawled the other way round (`mirror_targets`, tested in `test_pose.cpp`), never rising (unlike a `"lying"` Drowned, which does: from the
  doorway you can't tell which is which), their blood spread under them; drawn over the painting
  within 40 m of the camera. Placed by the catastrophe pass, clear of every door.
- **The whole floor at once.** To render a room, Blender builds every room on its storey at its
  origin (`tools/pipeline/house.py` agrees with the engine on the floor plan), so an open doorway
  shows the real room beyond. A shared wall is built half by each room; a door the game swings is
  left out of the picture (the game draws it); each room's lamps light only that room, so a fire
  next door never spills through a doorway the game may show shut. Beyond the cellar door, steps
  go down into the dark.
- **The room files are tested too** (`tools/pipeline/tests/test_house.py`), as a stage manager
  walks the set before the show: every beat stands in its gap, every pickup has somewhere to stand
  within reach of it (his body a circle 0.28 m in radius on the floor, his reach 1 m), and a model's
  collider lies the way the model does (the manifest keeps each model's size), so a parked car is
  never an invisible wall across the quay. An aid post's tent is walked into: only its table, its
  stretchers and what lies under the sheets are solid.
- **What the kit builds now.** The hall's carved open-tread stair (or a solid one with a plastered
  half wall, the souterrain's), floor-to-ceiling bookcases with a library ladder, a brass bird cage
  full of stuffed parrots, a round pedestal table; a black steel-glazed wall (`"steel_grid"`) onto a
  planted lightwell, tall windows onto a night garden; and for the attic a gabled roof
  (`"roof"`: knee walls under the eaves, the gables up to the ridge, rafters, collar ties, king
  posts, purlins and a glazed roof light), a roll-top bath on claw feet (full of still, black
  water), a pedestal basin and a towel horse. Seen from upstairs, the canal and the houses across it
  drop away below (`"exterior": {"drop": 10.5}`), like looking down from a theatre's balcony.
- **Outside: the street kit** (`tools/blender/street.py`). A room marked `"outdoor"` has no walls or
  roof of its own: it stands on ground slabs beside the canal, between rows of real canal-house
  fronts. Each front is laid out like an architect's elevation (`tools/pipeline/facade.py`,
  unit-tested: the outline of a neck, bell, step or spout gable or a cornice, the grid of sash
  windows and the door, the brick cut around them), then built in brick with white sashes, stone
  sills, a stoop, a hoist beam, a few windows lit. Our own house's front goes on as a thin skin over
  the rooms' real walls, with holes where their windows are, so its parlour glows from the street.
  The kit also has the Amsterdammertjes (the brown bollards with three crosses), black upright
  bikes (some knocked over), bare elms, quay railings, a houseboat, a swamped rowing boat, and a hump
  bridge with a bulb every 40 cm round its arches. The street is built whichever room on its storey
  is rendered, so every window onto it shows the same street.
- **Made to look like the photographs.** Like the rooms, the street is matched to reference photos
  of the canals at night (openly licensed, kept out of the repo) and dressed in CC0 scans: old Dutch
  brick (five kinds, a little different house to house), painted window frames and doors, bluestone
  sills and stoops, grey roof tiles, plane-tree bark, mossy brick at the waterline, and wet
  herringbone pavers. `"wet"` on any scan darkens it and makes it glossy, with still puddles
  (`"puddles"`) that mirror the lamps, as the streets are after rain.
- **The sky** is a CC0 night-sky panorama (`"sky": {"hdri": ...}`), clouds lit from below by the
  city. How bright it looks and how much light it gives are set apart, the way a film set lights a
  painted backdrop for the lens and not for the actors.
- **Lit windows show real rooms.** Behind each lit window is a patch of a CC0 interior panorama (a
  bar, a fireplace, an office), a different patch for every window, so the street looks lived in;
  the dark ones show the same rooms, unlit. The glass reflects the sky and the lamps.
- **Shops, cafés and coffeeshops** (`"shop"` on a front): a glazed front on a stall riser, the shop
  inside, its name lit on the fascia, a blade sign over the pavement, an awning, and its light
  falling out onto the terrace. The power is still on all over the city; nobody is there. Terraces
  use CC0 café tables and chairs, chalkboards, planters, and patio heaters still burning.
- **Lamps** (`"outdoor": {"lamps": [[x, z], ...]}`): CC0 street lamps with their lanterns alight
  and their light; the game reads the same list, so he is lit by the lamps you see. Six lamps light him at a
  time: the room's first four, whose shadows are measured, and the two that reach him best (`light_at`: how strong,
  how far, and which way it points; the torch at your back is no help, however bright). A lamp may be hung for one
  view alone (`"for_shot": "d"`, with `"people_power"` and no `blender_power`): it lights him in that view, always
  has a place there, and the painting never sees it (`lamps_on`). ELI5: each camera brings its own soft lamp for
  the actor, and it's never the one left in the van. A bloom in the
  compositor makes lamps and signs glow as they do in a photograph at night (never in the depth
  map).
- **The city kit** (`tools/blender/city.py`), for the squares: neon lettering bent from glass tube
  (`"neon": true` on a bar's or coffeeshop's shop) and big neon signs on the roofs
  (`"rooftop_signs"`), strings of bulbs slung between the trees over the terraces (`"strings"`:
  from, to, sag, bulb spacing), tram rails let into the street (`"tracks"`) and a tram stopped at
  its stop with its lights on and its doors open, benches, a bronze statue on a floodlit plinth,
  kiosks, terrace windbreaks, and a park (`"parks"`: a lawn, gravel paths, low iron fences).
- **Landmarks** (`tools/blender/landmarks.py`), built from a few measurements each: the Munttoren
  (brick base with sandstone quoins, the octagon with its four clock faces lit and stopped at 11:47,
  the open lantern with its bells, a lead ogee dome, a gilded ball), an art-deco picture palace's
  front (`"deco"` on a front: tiled towers with copper domes, a stained-glass window, a marquee
  ringed with bulbs, floodlights, a vertical THEATER sign), the Bloemenmarkt's glasshouse stalls on
  their pontoons (buckets of tulips, boards of bulb packets, shutters part way down), a pharmacy's
  green neon cross (`"cross"` on a shop), police crowd barriers with tape.
- **Shop interiors** (`tools/blender/shops.py`): shelving stocked with packets and bottles in the
  shop's colours (gaps where things were grabbed, a few knocked to the floor), counters with a till,
  glass display cases, velvet ropes on brass posts, lit posters, a ticket booth, a cloakroom rail
  with the coats still on it, strip lights, a gun shop's wall rack (long guns stood on a felt ledge,
  most of the slots empty, the last two chained). A thousand packets are one mesh per colour. A
  shop's front wall is its street's (`"facade": true` on that wall): the street builds the shopfront
  there with its door bay open (`"enter"` on the shop), and the room builds no wall.
- **What the evacuation left** (`tools/blender/aftermath.py`, `docs/city_aftermath.md`): the city
  was emptied in a hurry, and every street says so. Hand-sprayed EVACUATIEROUTE boards pointing to
  Centraal, an aid post (a tent, stretchers, a floodlight on a generator, someone under a sheet),
  suitcases and bags and a pushchair dropped in the road, evacuation leaflets everywhere, cars and
  vans left with their doors open and their lights on (a taxi, an ambulance, a police van, an army
  truck), sandbag walls at the doors, a fire pump with its hose down into the canal, shop windows
  put in by looters (the glass on the pavement), and a tide line where the water came up the house
  fronts (`"tide"`: below it the brick is dark and still wet). Like a stage after the audience
  fled: the coats are still on the seats.
- **The Dam's kits**: the palace (`landmarks.palace`: rusticated ground floor, two storeys of
  pilasters, the pediment, the cupola with its ship), a gothic church front (`gothic_front`: the
  great window lit from inside, buttresses, the ridge turret), the National Monument; the funfair
  (`tools/blender/fair.py`: Ferris wheel, drop tower, carousel, stalls, all steel and bulbs); the
  church inside (`tools/blender/church.py`: clustered piers, pointed arcades, the wooden vault, the
  organ, a pulpit, gothic windows, brass chandeliers); buses, mobile light towers and camp beds for
  the evacuation (`aftermath.py`).
- **Lived in, then left** (`builders.weather`; the dressing itself is in the room files): every
  built surface renders with its edges rounded (a bevel at render time) and dirt worked into its
  creases (ambient occlusion), so nothing keeps a toy's clean sharp edges. Shops and offices get a
  suspended ceiling of 600 mm tiles (`drop_ceiling`: some water-stained, a few fallen open onto the
  dark above), a lit NOODUITGANG over the doors, an extinguisher by the way in, a camera in a
  corner, paper on the floor (and in offices and lobbies a chair knocked over); stockrooms and halls
  get galvanised ducts and a sprinkler main (`duct`). Streets get bin bags, wheelie bins, boxes,
  planters and bikes along their house fronts, and a third of their shops have the shutter down (a
  photo-scanned one). A scan lying on its side is `"tip"`. ELI5: a film's art department "breaking
  down" a brand-new set: scuffing, staining and cluttering it until it looks used.
- **The great hall** (`tools/blender/halls.py`): the Beurs's brick arcades with the gallery over
  them, steel trusses and the glass roof; and the mortuary the army made of it: body bags in rows
  (some on trestles, one unzipped and empty), an ammunition crate, work lights on tripods, hospital
  screens, the registration's tables with their laptops still on, a refrigerated container at the
  gate. A landmark's shell can "enclose" a room (`"encloses"` on the prop): rendering that room
  leaves the shell out, so from inside, the hall's own walls are the building (the back of a stage
  flat is not the set; the room built behind it is). The Damrak shops' pieces are `shops.py`'s
  (clogs, cheeses, the exchange's board of rates, the cashiers' glass, the safe), and a tour boat
  can be boarded (`canal_boat`'s `"door"`, `"aisle"` and `"draught"`).
- **The second look (2026-11): flat and sharp reads as metal, round and soft reads as rubber.** The
  streets' own vehicles were lofted and smoothed, which is why they looked like soap. Three changes:
  - **The tram is Amsterdam's** (`tools/blender/combino.py`): the five-section low-floor car, built
    hard and square from flat sheets like the real one, measured off CC BY photographs (reference
    only: no photo pixels). White, a blue skirt, the blue roof line that steps up to a blue cap over
    the cab, one black band of see-through glass with the lit saloon behind it, plug doors, pleated
    bellows, roof gear, a pantograph, an amber display. The operator's name is invented.
    `tools/pipeline/tram_layout.py` is the one tape measure for the model and the colliders.
  - **Vehicles and street furniture are hired, not home-made** (`tools/blender/licensed.py`,
    `tools/assets/sketchfab.py`, `tools/assets/models.json`, `docs/model_credits.md`): CC BY models
    from Sketchfab (a licence gate lets in CC0 and CC BY only). Each "vehicle" prop gets a real car,
    van, army truck or burnt wreck: nose to the prop's front, scaled to its footprint, resprayed,
    its windows swapped for the set's glass, the set's weather laid over its own materials. Makers'
    badges are capped (a small flat cap in the neighbouring paint, pressed onto the body); police
    and ambulance vans get Dutch striping, lettering and a roof bar pressed on the same way (each
    point dropped onto the body along a ray, like a sticker smoothed on by hand). Bins, crowd
    barriers, body bags and bicycles come out of packs by material name (`"model": "sf:bin_green"`).
  - **Paint from a can** (`tools/assets/decals.py`, `tools/assets/fonts/`): the words on the walls
    are written in real hand lettering (OFL/Apache fonts) and put through a spray pass: a soft-edged
    core, thinner where the hand moved fast, a mist flecked with droplets, runs where it went on
    thick.
  - **The metro's train** is built by the same hand as the tram (`combino.metro`): three long cars,
    plug doors open at the platform's own doorways, a lit saloon, the tram's own white and blue. Bendy buses become the licensed
    rigid bus.
  - **Silt settles, it is not painted on** (`builders._wear`): thick at the foot of things, thinning
    to the tide line, whole stretches left almost clean, and matt where it dried, whatever shines
    under it. (Textures stay at 1k: a street at 2k ran the container out of memory; `DW_ASSET_RES=2k` asks for it on a bigger machine.)
  - **People stand in the same street** (`CHAR_FS`): folds in every garment, wear and stains in
    hand-wide patches, the flood's mud up the legs, denim worn pale, a harder light, cloth's nap at
    grazing angles, and in the rain whatever faces the sky is wet. A doll is one clean colour under
    a soft light; a person out all night is not.
  - A room joins the second look (`catastrophe.LOOK2`) in the commit that brings its re-rendered
    plates, as rooms joined the stories before it. Look-dev: `vehicle_studio.py --set
    trams|vehicles|lineup|street [--day] [--views 0,2]`; `model_probe.py` measures a new download.
- **One light that belongs to the picture** (the Rokin's metro mouth, `tools/blender/metro.py`, 2026-12-28). A street lit from everywhere is a
  street lit from nowhere, so its main lamp stands where the story puts it: under the station's own water, behind a glass flood wall that holds
  that water a metre over the street. ELI5: a torch under the bedclothes; what stands in front of it ends up on the wall, ten times its size.
  - A lamp in a room's file can shine through moving water (`"water": {"scale", "depth"}`, `render_rooms.through_water`: the dancing net on a
    swimming pool's ceiling), and leave alone what stands so close that it would burn out (`"spare": ["lamel", ...]`; it still casts its shadow).
    `"spare": ["air"]` keeps its beam out of the mist: a boat on fire lights the street, but not like a projector.
  - `"render": {"beyond": 0.35}` turns down the lamps and bulbs of the districts past a street's end, so the funfair doesn't outshine what the
    street is about.
  - The drowned behind the glass are the game's own cast, posed once (`tools/blender/drenkeling.py`, `tools/characters/posing.py`).
- **The next district down the street.** Rendering a district also builds the streets of the
  districts beside it (within 40 m), so the end of a street shows the city going on, not a void.
- **One ground per street.** Rooms on one storey are built together, and each room's lights only
  light its own things; so two streets' ground slabs must meet edge to edge and never overlap,
  or the other street's slab, unlit, shows through as a black patch.
- **A row ends where it says.** A row of houses is laid out house by house at random widths; the
  last one takes whatever is left of the row (never a sliver, never a house standing out in the
  next street). A terrace ends at the corner plot, whatever its size.

## The cast up close (skin, hair, the Drowned, guns, things)

Everything drawn live over the paintings goes through one shader (`CHAR_FS`). What makes it read
as people and objects rather than smooth clay:

- **Sculpted, then baked** (`tools/characters/sculpt.py`; his README says how). Him, the Drowned, the
  guns and everything in the case are modelled dense in Blender (half a million points each: real cloth
  dropped onto the body, pores, stitches, wounds with depth), painted there, and photographed down onto a
  light mesh as three pictures: colour, which way the surface faces, and how it takes light.
  - ELI5: a wax museum's method. Make one figure with every pore, then take a thin printed skin off it
    that a puppet can wear.
  - The shader knows a baked part by its material number (100 and up) and lights it with the same
    formula the painter used for the room, so he and the wallpaper answer to one lamp.
  - Seen from afar, detail finer than a pixel would sparkle. The averaged-down facing map says how much
    its normals disagree, and the shader reads that as roughness instead (Toksvig's trick).
  - Low latency: one draw per part as before; three textures bound per character, loaded once and shared
    by everyone built from it (`Character::shared_maps`). Four samples a pixel, no noise functions.
- **People stand in the painting's mist** (`<shot>_mist.png`, `tools/pipeline/mist.py`, `CHAR_FS`). A headlamp's beam hangs in the damp air of the
  picture; somebody drawn over it was a black cut-out. The painter saves that hanging light by itself, 256 x 144, with how far off the set is
  behind it, and the shader lays over each of them the share that is in front of them (cubed: the glow is mostly the air by the lamp). ELI5: fog drawn on tracing paper; who stands behind the
  sheet goes pale, who stands before it doesn't. One small texture read a pixel. For a room whose plates exist already:
  `render_rooms.py -- --rooms <id> --mist-only` (a minute and a half a view), then pack as usual. The render's grain is smoothed out of it
  (`mist.smooth`), but never across the outline of something nearer, or a statue's dark would glow.
- **A fire is burnt, filmed and played back** (a room's `"film"` fx; `dw/film.hpp`, `src/game_film.cpp`). Painted flames look painted. So a boat
  is set alight in a small fluid simulation (`tools/art/brand.py`: hot air lifted, fuel burning for about a second, soot left over, in metres and
  seconds), and `tools/art/vuur.py` films that volume from each of the street's own cameras: the flames, the smoke they light from below (the
  tank smears its billows, so round puffs that climb with it eat them back into its edge), and both again in the canal's moving ripples, with
  the hull's dark mirror image before them. The game plays the film on a sheet that stands along the boat, and its mirror image on the water, so
  a railing, the hull or he himself stands in front of it as he should. It never goes round and round: now and then it skips to another
  place in the reel behind a short fade. Its light on the houses breathes with the very flames on the screen, and its embers are live.
  Each view has two reels, a sharp one of the flames (`<shot>_vlam.jpg`) and a coarse one of the smoke (`<shot>_rook.jpg`: its firelight over how
  much it hides). A pixel is a number, not a colour: the shader mixes that (`VUUR_FS`).
  ELI5: a zoetrope of real fire behind a hole in the backdrop. Low latency: two or four small reads a pixel; about 15 MB on the card a view; the sheets go up a megabyte a frame.
  To make one: `brand.py --out <sim>`, put the prop in the room (`"burning"`, a name) with its `"film"` fx, render the plates, then
  `vuur.py --sim <sim> --room <id> --prop <NAME>`; `--still 20` lays one moment over a plate to judge it first.
- **Blood lies in the picture, not on it** (`Effects::draw_stains`, `MAT_STAIN`). A pool used to be a red shape laid on the painting, flat and
  hard-edged. It is a glaze now: the shader answers twice for each pixel, the blood's own light and how much of the floor still shows through it,
  colour by colour, and the card multiplies the two (dual-source blending, one draw as before). So a street lamp's reflection goes on through
  the pool, red. Thick in the middle, thin at a ragged rim, washed wider and fainter in the rain. ELI5: red varnish on a photograph instead of a red sticker.
- **Drawn at twice the size, then shrunk** (`Game::RW/RH`): edges come out smooth. `DW_SCALE=1` on a slow
  machine; `--size 1920x1080` sets the window.
- **How far the painted depth runs** (`"render": {"reach": metres}` in a room's file; 32 unless it says). Each background
  carries a second picture: how far off everything in it is. Past the reach it all counts as "at the reach", so anyone
  further off is hidden behind the picture of the street. Rooms and small streets never notice; the squares ask for 64.
  An effect that stands further still (a lit sign over the roofs) is drawn just inside the reach, smaller, on the same line
  of sight (`depth::within`). `render_rooms.py --depth-only` paints the depth again and leaves the picture alone.
- **People drawn large, then printed small** (`src/game_people.cpp`, maths in `include/dw/people.hpp`). The paintings are
  averaged from dozens of samples a pixel; a body drawn once a pixel looks cut out with scissors beside them, and from
  across a square it was all speckle. So each person goes onto a side canvas at up to four times the size (sixteen
  samples a pixel), behind whatever the painting puts in front of them, and is averaged down over the picture. Someone far
  off covers few pixels, so they get the most samples, where they need them; a close-up fills the canvas and gets fewer.
  People whose boxes touch share a tile (they may be in each other's arms). Each tile's depth range closes in on its
  bodies: with the room's own range, his jumper flickered through his coat at fifteen metres. *Like sketching a tiny figure
  large on scrap paper and shrinking it onto the painting.*
  - A machine that keeps missing its frames (half of 120 in a row) is asked for one step fewer, and stays there:
    `people::Governor`. `DW_AA=1..4` sets the most to start from.
- **Detail maps** (`dw/detail.hpp`, `engine/assets/detail/`, built by
  `tools/assets/detail_maps.py`). Six small tiling images: leather, denim, cotton and walnut cut
  from CC0 Poly Haven scans (in the ledger, `tools/assets/manifest.json`); skin (furrows and pores)
  and worn gun metal (scratches, pits, rubbed patches) generated by rule. Each holds the surface's
  slope, how much lighter or darker it is than the material's own colour, and its gloss.
  - ELI5: a rubber stamp. The body is smooth clay; a stamp of real leather grain is rolled over
    it wherever there is leather, so close up it has the small truth that noise never gets right.
  - The cast has no UVs, so the stamp is laid on by where a point sits in the rest pose, down
    each axis, and blended by which way the surface faces. Its slope bends the light (a surface
    gradient, so it works on skinned bodies without tangents).
  - Low latency: the six textures are bound once to texture units 8 to 13 and stay there. Nothing
    is rebound per draw; a pixel costs three lookups, in its own material's branch only.
- **Skin** lets light in. Red travels furthest, so the edge of every shadow on him glows warm
  instead of going grey. Its sheen is broken up by the pores. The upper lid shades the eyeball.
- **Locs** (`dw/strand_tube.hpp`, tested). The physics moves 14 points per loc; the drawing
  threads a smooth curve through them and strings rings along it.
  - ELI5: beads on a bent wire. The wire is the curve, each bead a ring, and its size is how thick
    the rope is there: slimmer new growth at the scalp, swelling and thinning as hand-rolled hair
    does, a rounded tip.
  - The rope's surface is a picture of matted coils (`tools/art/locs.py`): thousands of hairs, each a tight
    spring, over the uneven lumps and half-lost winding that palm-rolling leaves. Regular winding reads as
    ship's rope. The tile wraps round every loc; its height frays the outline, so only the hairs that
    stand highest reach the edge.
  - Where each one lies is worked out in `dw/loc_style.hpp` (tested): two hundred of them, rooted a
    thumb's width apart and closer at the hairline and the parting, swept back over the ears, ending
    between jaw and collar. The lowest-rooted take their places against the neck first, the rest go
    over them in layers, so nothing shares a place and no scalp shows. A test measures how much would.
    - ELI5: thatching a roof. Start at the eaves, overlap every row, and no rain gets in.
  - Each point also knows how much of the rest of his hair lies over it, and is that much darker: the
    shadow between one loc and the next is most of what makes a head of hair look full.
  - Hair holds its style only while the head is upright: on a body lying down it falls and lies
    on the floor. Sanne's long hair uses the same tubes drawn to a point: wet rat-tails.
- **The Drowned.** Skin swollen and wrinkled (the skin stamp at twice its size, cut deep), waxy
  in patches, livid where blood settled, green going to black over the belly and neck, veined,
  spotted with mould, silt in every crease, and a hard wet glint only where it weeps. Their
  clothes are soaked, silted, streaked and green with weed, and blood from the scream runs from
  the chin down the chest. The scream itself drags the jaw down and leaves the face above the
  mouth a face (`tools/characters/drowned.py`); the teeth are a row with gaps, brown and black. The shader knows true height on the standing body (`vRest`), which is
  also what puts the flood's mud on the survivor's legs and not on his collar.
- **Guns** (`tools/characters/gear.py`, `gear.hpp`). Their metalwork starts from two licensed models (CC
  BY, credited in `docs/model_credits.md`; only the shapes, never their textures, which carry real makers'
  marks), refinished here: satin stainless slide, grey alloy frame, black controls; blued steel and oiled
  walnut with cut checkering.
  - `cast_guns.cpp`'s own guns, built from drawings, stay the jig the castings are checked against: the
    grips were fitted to them, the clearances use them, and a test holds the sculpted ones to their size.
  - Their makers are invented, on the roll marks and on the status screen (a test holds the
    rule): the pistol is an Armi Corvo C9, the shotgun a Halvorsen Model 79.
- **The things in the case** are sculpted the same way (`engine/assets/gear`): crushed card with a tide
  mark, a crinkled sachet, a zipped pouch, a forged key. `cast_items.cpp` still holds the plain ones and
  draws them only where a sculpted one is missing.
- **Looking at them:** `--view survivor@head,25,5,0.55,0,-0.03,30 out.png`, `--view drowned1,...`,
  `--view drowned0@face,0,0,0.6,0,-0.08,30 out.png` (square to the face however the head hangs),
  `--view r870/bg=dark,20,12,1.25,0,0,30 out.png`, `--view item4/bg=dark,25,25,0.45,0,0,30 out.png`
  (an Item id), and in a room `--room voorkamer --still -3.38,5.17,20 out.png --shot a` (the
  position is in WORLD metres: the room's `origin` plus the spot in the room).
- **Libraries the tool uses:** numpy (the maths), scipy (nearest-neighbour search for the skin's
  cells, blurs), Pillow (scans in, PNGs out), sqlite3 (a run log in `pipeline_out/assets/`).

## How he walks (motion capture)

His legs, hips, spine, neck and head move as real people's did: gait cycles from the 100STYLE motion
capture dataset (CC BY 4.0, `docs/motion_credits.md`), a tactical "Swat" walk for the sneak, a
hurried walk and run, a standing idle. `tools/anim/bake_mocap.py` finds the actors' strides nearest
each of his speeds, averages them into one loop, mirrors it so neither leg is favoured, sets the
average lean and gaze (the actors hurried and crouched; he stays upright, eyes ahead), and writes the
loops for his rig into `src/mocap_clips.inc`. The capture faces +z and the rig -z; both turn a joint
Y then X then Z, so a captured turn seen from behind is the same turn with its X and Z reversed.

`dw/mocap.hpp` plays them: each loop starts with the left foot down, the stride's phase moves on as
far as his feet carry him (so they plant instead of sliding), the loops either side of his speed are
mixed at the same phase, and faster than a loop's own speed its stride lengthens and its step
quickens a little each. Setting off, the loop begins where his feet are together; stopping, he finishes
the step he's in and settles into the idle loop. What his chest, shoulders and arms do is the next section. ELI5: a flip-book of a real
person walking for each pace; walk faster and you flip faster, and between two paces both books are
traced over each other.

The Drowned shamble the same way, each in its own gait (its variant): one drags a leg, one staggers
like a drunk, one lurches bent double; those loops are kept lopsided (not mirrored), and their
reaching arms, lolling heads and twitches stay the game's own.

Re-bake: `python3 tools/anim/bake_mocap.py --src <folder holding 100STYLE/>` (`--only aside_l,back,limp,arms`: just those) (the 1.5 GB dataset from
Zenodo record 8127870). A filmstrip of a stride: `--view "survivor/pose=walk/speed=1.9/t=0.3,90,4,3.2,0,0.95,30" out.png`
(`t`: seconds further on).

## How he moves (all of him)

The user's words for it: "the upper body looks extremely stiff when he's running", "fix it for all poses, armed and unarmed", "Leon always
runs with both hands on his gun", and "I have general concerns about the fluidity". Six things answer them:

- **His upper half** (`dw/stride.hpp`, laid on by `Character::live`). His shoulders turn against his hips, ride up and down with each step and
  each breath, and his head undoes it, so his eyes stay ahead. A gun in both hands has weight: it swings across him, drops just after he
  lands, and drags behind when he sets off, brakes or turns, and his elbows follow it (a little: a captured actor's hands move 2 cm against
  his chest, and the rest is his torso). Empty hands swing as captured actors' do (`mocap::arms`), held a little off his
  thick coat, the hand trailing the forearm, both arms left behind for a moment when he sets off or stops.
  After a run he's out of breath, and it shows. Aiming, all of it is held small. ELI5: a full mug of tea: your hands never let go, but your
  elbows and shoulders are busy the whole time.
- **One movement into the next** (`dw/flow.hpp`). He follows a smooth movement exactly; when what's asked for jumps, the speed he had is
  kept and runs out like a damped spring. (He used to be eased toward each pose, which starts with a jerk and then drags.) ELI5: changing
  trains by jumping across while both are moving.
- **His steps.** With the gun up he steps ahead, aside, back or between two of them as people do with a gun up (`mocap::toward`; the capture's
  "Swat" actor), his chest staying on what he aims at. Badly hurt, his walk is a real limp.
- **His feet** (`Character::feet`). A foot that's down stays where it is while he goes over it; left too far behind, or turned too far
  under him, it takes a step. The legs are then solved to reach them, as his arms are to a gun.
- **Kick, dodge, blow** (`dw/moves.hpp`). Movements in time, not poses: a kick loads, lifts the knee, drives from the hip, snaps back and
  comes down in front, and as in a door breach the gun comes up level in front of his chest, over the leg, his
  elbows lifting with it; a dodge pushes off the far foot, reaches with the near one and lands low on it, any way he goes.
- **The screen sets the pace** (`main.cpp`). The game used to wait for the screen and for a 60-a-second timer of its own, which dropped or
  doubled a frame now and then, and held a 144 Hz screen to 60. Now only the screen counts, the clock is as even as it is
  (`flow::steady`), and his locs and gear behave the same at any rate.

Film it: `tools/dev/film_him.sh build/linux/damned_waters out.mp4` (the whole routine from ahead and from the side, over a grid, 5 minutes).
Measure it: `--motion out.csv` plays a routine and `python3 tools/dev/motion_report.py out.csv` says how far his feet slid and how hard any
joint was jerked. Feet sliding on the ground, in under two seconds each: a walk 47 cm before,
under 1 now; a run about 3 now (before, its feet weren't held at all; there is no figure by the same measure). Look at it: `--view "survivor/gun=1/pose=dodge/way=1:0/at=0.2,20,4,3.4,0,0.95,32" out.png` (`gun` -1, 0 or 1; `at`: seconds into a
kick, a dodge or a blow; `way`: right, ahead; `swap=0:0.4`: that far through taking up the pistol).

## What his face does

He used to stare. Now every small move of a face (brows, lids, nostrils, each corner of the mouth, lips, jaw, neck: 27 of them) is a shape his head can take, and
`dw/face.hpp` decides how far each goes from what is happening to him:

- **Feelings, not expressions.** Pain, fear, focus, strain, reading, wariness, weariness, and three that come and go as he explores: wonder,
  doubt, a closer look. Each comes on and wears off at its own pace, several at once; the strongest has first say. Aiming narrows the eye that
  isn't on the sights. A shot makes him wince whatever he means to do.
- **The mouth tells it too.** Every feeling has a mouth of its own (a jaw set hard over the sights, one corner up in doubt, teeth bared at a blow), and between
  them his does what mouths do: it purses, swallows, bites its lip, lets out a breath; reading, it follows the words. `test_face.cpp` holds it to that.
- **Under them, life.** He blinks (seldom with the gun up, often when it's bad), breathes harder with effort, and nothing in his face ever keeps
  quite still.
- **He looks at things.** Whoever he aims at, whatever is coming, a thing worth picking up; otherwise his eyes wander. The eyes hop there
  first and his head comes after, as a person's does.

ELI5: a puppeteer with two dozen strings and a list of what each feeling pulls. Several pull at once; fear pulls first.

**His head** is a sculptor's: Nick Scott's "African Male Bust" (CC BY 4.0, `docs/model_credits.md`), with its real skin at 4K. `tools/characters/head.py`
fits it to his body and presses it into him (leaner, a clear jaw, a slimmer nose), opens its mouth along the fold between the lips and gives it an inside,
draws in its neck to his collar, and grows his short beard hair by hair. It has maps of its own (`survivor_head_*.png`, 0.2 mm to a pixel).
`tools/characters/portrait.py` takes his picture in a studio light: judge a change there first, beside a reference.

The shapes are MakeHuman's expression units, carried over by `tools/characters/faces.py survivor` (ten seconds; run it after `head.py --write`): the plain face
is laid over his by some fifty matching spots, and each point of his moves as the spot of the plain one it lies on, each lip with its own lip. They are played
bigger than life where a face can take it (`character_face.cpp`). The lids don't slide, they swing round the eyeball. The lines a brow folds into, the shade in
the whites of his eyes and his teeth are in the shader. Running, he looks where he runs: only his eyes stray. Cost: a few hundredths of a millisecond a frame.
A portrait: `--view "survivor@face/face=focus,18,2,0.62,0,-0.01,30" out.png` (`/face=` any of `dead pain fear focus strain read wary worn wonder doubt intent`; `/move=smile_r:1+mouth_open:0.3` pulls single strings, `/calm` is his face at rest).

**His locs** (`dw/loc_style.hpp`) lie close: each leaves its root with a little lift, follows his skull and falls with its own weight, in toward his neck, the
ends uneven, two a side loose beside his face. A test holds them to it (no wider than half as much again as his skull). ELI5: rope over a ball, not a lampshade.

## How he handles

His weight (`dw/handling.hpp`, tested in `tests/test_handling.cpp`). The rule: he answers on the very next frame, always; the weight is in how he
gets there, never in waiting for him to start.

| | Before | Now |
|---|---|---|
| Standing to a run | 0.16 s | about 0.5 s, leaning into it |
| Stopping from a run | 0.12 s | about 0.3 s and half a metre, back on his heels |
| Turning at a run | on the spot | bends round, slower the faster he goes, his chest ahead of his hips |
| Turning about at a run | a spin | plants a foot, sinks, comes round and drives off: half a second |
| With the gun up | rooted | walks any way, his eyes and the gun on what he aims at; slowest backwards |
| Reloading | rooted | walks on, slower |

A walk still stops under him and turns on the spot, so doorways and tight rooms are as easy as they were. ELI5: a loaded shopping trolley against an
empty one. Both move the moment you push; only one of them you have to steer early.

His steps are captured from a real walk and run, but an actor's skeleton isn't his: copied straight across, its angles turned his thighs out and bent his
knees sideways, and he ran bow-legged. `bake_mocap.py`'s `hinged()` keeps where each foot goes and rebuilds the leg over it, each knee a hinge that points
where he is going.

With the gun up he steps any way on steps captured for it (above).
Film him by a script (seconds, the stick, what is held or pressed):
`--room rokin_zuid --shot d --clip x,z,yaw,0,0,200,2 out --script "0.8:-1,0,run;0.8:1,0,run;0.3:0,0;0.6:-1,0,aim"`.

## How it sounds

What each sound is and why is in `docs/sound_design.md`. This is the machinery.

**Events.** The game asks for things that happen (`"pistol_fire"`, `"hit_head"`, `"step_run"`), never for files.
One table (`src/sound.cpp`) says what each is made of: up to eight recordings, each with its level, its delay to
the sample, how far its pitch and level may wander, and how much of it goes to the room. ELI5: a recipe book;
nobody serves the same plate twice running.

**The mixer** (`dw/mixer.hpp`) is our own, and raylib only carries it to the sound card:

- **Latency.** The card asks for 5 ms at a time with three in hand: 15 ms, where it was 30. Everything is in
  memory from the start; playing a sound reads no disk, allocates nothing and takes no lock (the game drops a note
  in a queue, the audio thread picks it up). A heavy fight costs about 0.1 ms of each 5.
- **Distance.** Further off is quieter, duller, and more of it is the room. Behind a wall or a shut door only the
  low end comes through, so you hear one groan before you open it.
- **Spaces.** `space_of` calls a room small, a hall, vast, a tunnel or a street from its size and floor. Each has
  its first echoes and its own ringing; the guns' tails are baked per space, in stereo.
- **Ducking.** A shot pushes the rain down for a moment; a hit pushes the shot's own tail down, so it's heard.
- **Voices.** Forty at once. When a forty-first comes, the least important gives way, the one nearest its end first.
- **Headroom.** A limiter looks 1.3 ms ahead; nothing passes -1 dBFS, however much goes off together.

ELI5: a sound desk. Somebody leans on the crowd's fader when the big drum goes, and a careful friend stands by the
last switch before the speakers.

**On the frame** (`src/game_sound.cpp`). Sounds are read off the bodies after they're posed, so they land where the
eye sees them:

- **A foot** is heard when it stops over the ground. (Not when the ankle is low: walking, it skims the floor for half
  its swing. The test plays the motion capture and checks every step.) It works for limps, dodges and dragged feet too.
- **A body** falls when its chest passes knee height; a crawler's hand slaps when it starts to pull; brass and hulls
  sound at each bounce you see.
- **The trigger.** On a pad, the slack coming out of it, then the sear on the frame it breaks and the bang 5 ms
  after (the hammer falling); letting go, the click of it coming back. A mouse has all but the slack.
- **His breath** comes up as he runs and settles when he stands; aiming, he holds it. Badly hurt, it never settles.
- The Drowned hear him as before (`footfall`, by distance walked): none of this changes the balance.

**Checking it.** `DW_SOUND_LOG=<file>` writes down everything asked for, frame by frame, sound card or not;
`dw_mixdown game/assets/audio <file> out.wav` turns that into the very mix the player gets.
`python3 tools/audio/reel.py --mixer <build>/dw_mixdown --before <git rev> --out <dir>` makes the audition reel (old, then new)
and a fight in the hall.

## The grab

A walker with a hand left doesn't swipe at him: it takes hold (`dw/grab.hpp` the rules and both bodies' movements, `src/game_grab.cpp` the playing).
It goes still, falls forward off its feet, and its hands close on his coat (4 health, every time). Tap interact (Cross/A, E): six taps in two
seconds throw it off; hammering faster wins nothing more. The pause menu's *Break free of a grab* changes tapping into holding. Too slow (2.4 s) and it bites before he tears loose.
One arm shot off, its hold is weaker. A dodge or a counter kick before the hands land still works. While one has him the others close in, and wait.
ELI5: arm wrestling; stop pushing and the arm comes back.

- **He is frightened first.** `Held::panic` starts at 1 (he leans away, his head turns from side to side, he breathes fast) and falls as the taps win him
  room. Bitten, he screams and folds over the place, and nurses his neck for a moment afterwards.
- **Three ways out** (`grab::Counter`), never the same one twice running: the forehead (it is dazed for 2.2 s), the shove (it flies back into those behind
  it) and the kick (it goes down on its back).
- Both bodies are worked out from one state, so a push on the one is always seen on the other. The palms are put on the coat by two-bone arms
  (`Character::palm_to`, `arm_to`), its hips and back follow its mouth to his neck (`grab::Seek`), and everybody's feet stay down and step after them.
- His voice (`him_gasp`, `him_strain`, `him_scream`, `him_roar`) is made by `tools/audio/him.py`.
- `--grabtest report.txt`: every walker, both guns, won and lost: hands on the coat (20 mm), bodies out of each other (30 mm), feet not sliding, its mouth
  at his neck. `DW_GRAB_HOW=0|1|2` picks the way out, `DW_GRAB_STRIP=/tmp/g/f` saves pictures of one.
- To film one in a room, the route bot: `DW_ROUTE_LET=1 DW_ROUTE_STAGE="x,z x,z"`, and `DW_ROUTE_HOW=0|1|2` (`2b`: bitten first, then the kick).

**The other kinds** (`dw/holds.hpp`) play by the same rules, each with its own hold. ELI5: the same dance with four partners.

| Who | How it has him | Too slow | His way out |
|---|---|---|---|
| Runner | round the waist, driving him 1 m back | it bites his side | a shove, or his knee in its face (it goes down) |
| Giant | under the arms, off the floor | it bites his neck | his forehead, or both boots |
| Canal Prince | the same, higher | it hurls him across the room (30 health, never his last) | his forehead, or both boots |
| Crawler | by the ankle | it bites his leg | his other boot on its head |

- The runner, the big ones and the crawlers don't always take hold: some of their attacks are a swing of the arm (`swipe`) or a snap of the jaws.
- No two bodies are the same size, so the fit is found as it goes (`Snug`): where its hands were a frame ago says how much nearer it has to come.
- `--grabtest` measures all five; `DW_GRAB_KIND=0..4` picks one. `DW_ROUTE_KINDS=124` dresses the Drowned of a staged film (4: a crawler).

## How the Drowned move

No two alike, and nobody quite in charge of their own body (`dw/manner.hpp` the numbers, `src/character_drowned.cpp` the body).
ELI5: a puppet whose strings are of different lengths, carried by somebody tired.

- **Its own manner** (`Manner`, drawn from its name, so it is the same one each time): which of the captured walks it uses and how much of a second one is
  mixed in, whether that is mirrored, its pace, its hunch, which shoulder hangs, how far the head lolls.
- **It heaves** (`heave`): it gains ground on the good leg and nearly stops on the bad one. Its speed over the floor follows that, so the feet don't slide.
- **The arms hang** (`Hang`, a pendulum) and swing late. They only come up when he is near, and not both as far.
- **Nerves** (`Fit`): a short burst of twitches now and then, from the neck outward.
- **A hit throws the part it hits** (`struck`): a shoulder spins it, a leg folds it, the head snaps back. Each blow goes through a spring (`Spring`) over
  about 60 ms, so nothing jumps.
- `--shambletest report.txt` walks each of them in a row: feet not sliding (0.10 m/s), nothing jerking, and no two in step. `DW_SHAMBLE_STRIP=/tmp/s/f`
  saves pictures.

## The action

About 300 Drowned stand between the front door and the last stop of line 52. ELI5: a fight is a concert with a running order.
Stepping onto the stage starts it, each act waits for the one before to thin out, and nobody plays before their turn.

- **Who** (`include/dw/fights.hpp`, `Breed`): the walker (60 hp, slow), the runner (`loper`, 45 hp, 2.3 m/s: weak, and on him in
  seconds), the giant (`reus`, 260 hp: a pistol doesn't stagger it) and the Canal Prince (`grachtenvorst`, 850 hp), who keeps the
  platform under Centraal. No more than two lunge at once, and no more than 40 are on a storey.
- **Fights** (a room file's `"fights"`): a zone that starts it, then waves; each comes once no more than `left` of the last still
  stand, and `after` seconds more. They walk in from where the camera isn't looking; if there is no such place, they come up
  through the water. `holds` names what he can't use until it's over (the train), and `hold_text` what he says to that. After four
  minutes it lets him go whatever happens, so a fight can never lock the game.
- **The way round** (`include/dw/way.hpp`): the floor in 25 cm squares, numbered outward from him four times a second. Whoever hunts him
  walks down the numbers, so nobody runs into the side of a bus. ELI5: number the ripples round a stone dropped in a pond.
  One that walks and gets nowhere (shoved in behind a bollard) turns off to a side for a moment, then to the other, until it's out (`Wedge`).
- **Gas bottles** (`"gas"`): shoot one, or let him aim at it by himself when two or more stand round it and he's far enough off.
  4.2 m, and it sets off the next one.
- **What they leave**: the less he carries, the likelier the next body has some on it, and never more than four kills without. He
  sweeps up ammunition, and dressings on the ground, by walking over them. *Try again* gives him back at least 75 health, 45
  rounds and 12 shells, and a fight that is won stays won.
- **Where it all stands** is `tools/citygen/action.py`: `PLAN` says who and what per room, `action_spots.json` holds the exact spots.
  After changing a room's layout or the plan: `python3 tools/citygen/action.py <room>`, then `build_city.py`.

**The bot that plays it** (`src/game_route.cpp`): `--routetest report.txt` plays the whole story through the same stick and buttons a
player has, and says per step how long it took, what it cost and what was left. `DW_ROUTE=all` adds every side room,
`DW_ROUTE_FROM=<room>` starts there, `DW_ROUTE_PEACE=1` leaves the Drowned out. ELI5: a friend who plays badly, never gives up, and keeps a diary.

**Clips for phones**: `python3 tools/dev/reel.py station_noord out.mp4 --spawn from_metro --secs 18` lets the bot play, finds its best
seconds and films them upright (1080x1920) with the game's own sound. The picture is cut round him and what he fights, never
stretched (`framing.hpp`, `Fit`); a screen wider than 16:9 gets bars.

## The death screen

When he goes down, the picture drains into a deep red-black and blood seeps in from the edges;
YOU DIED rises out of the dark in IM FELL English (a 17th-century typeface, SIL OFL), blood red,
settling as it comes, and drops gather at the letters' feet and run. Then the choice: Try again
or Quit. Like a curtain coming down in a set order: lights, words, then the house lights.
The timing lives in `include/dw/death.hpp` (pure, unit-tested); `Game::draw_death` draws it.
`--capture` has it twice: `you_died_falling` (the words coming up) and `you_died` (all of it).

## The title screen

The game opens on black: DAMNED WATERS comes up out of the dark in the same lettering as the
route's end, then the choice under it, New Game or Quit, with the title drone underneath. New Game
brings the dark down and he wakes in the hall, fresh; the route's end comes back here. A theatre
before the play: house lights down, the name on the curtain, then the usher's question. For now
it is only that: no picture behind it, no Continue until there are saves. `--room id` skips it,
straight into that room. The timing lives in `include/dw/title.hpp` (pure, unit-tested);
`Game::draw_title` draws it, and `--capture` has it as `title_screen`.

## Controls

Controller first: any DualSense, Xbox or Switch Pro controller (USB or Bluetooth) on both
macOS and Windows, with the keyboard and mouse working alongside. Pick the layout in the pause
menu (Options/Start or Esc); it's saved in `damned_waters.db` with the other options. Buttons
are named by position (PlayStation / Xbox):

**Type D (RE Requiem) is the default** since 2026-12-29, after Leon's layout there: aim L2, fire R2, run L3 (held), crouch R3 (here: sneak, on and
off), reload Square, interact Cross, quick turn Circle (also stick back + Circle), status Triangle, out of the way L1 (where Leon parries), kick R1
(where he swings), weapons on the d-pad (left, right, up for the next), flashlight d-pad down. Options saved before that day give way to it once;
whatever is chosen after stays. The other three:

| Action | Type A (RE Remake) | Type B (Souls) | Type C (Shooter) | Keyboard / mouse |
|---|---|---|---|---|
| Move (a light touch: sneak, half: walk, all the way: run) | Left stick | Left stick | Left stick | WASD walks, Ctrl sneaks, Shift runs |
| Run, with a Run option that walks by default | L3 (held, or clicked), or hold R2 | L3, or hold R1 | L3, or hold R2 | Shift |
| Aim (locks on) | L2 | L1 | L2 | Right mouse / K |
| Walk with the gun up (it stays on what he aims at) | Left stick | Left stick | Left stick | WASD |
| Aim over the body (head, arms, legs); turn, with nothing locked on | Right stick | Right stick | Right stick | Mouse |
| Switch target | Flick the right stick | Flick | Flick | Mouse wheel |
| Fire | R2 | R1 | R2 | Left mouse / J |
| Dodge | R1 | Circle/B | Circle/B | Space / C |
| Kick (counter, or a staggered one) and interact | Cross/A | Square/X kicks, Cross/A interacts | Square/X kicks, Cross/A interacts | E |
| Quick turn | Circle/B | R2, or stick back + Circle/B | L1, or stick back + Circle/B | Q |
| Reload | Square/X | Triangle/Y | R1 | R |
| Status screen | Triangle/Y | Share/View | Share/View | Tab |
| Flashlight | L1 | L2 | D-pad down | L |
| M92FS / Remington 870 / next (the one he holds: put it away) | D-pad left / right / up | D-pad left / right / up | D-pad left / right, Triangle/Y | 1 / 2 / F |
| Pause and options | Options/Menu | Options/Menu | Options/Menu | Esc |
| In the case: select / back | Cross/A / Circle/B | Cross/A / Circle/B | Cross/A / Circle/B | Enter / Esc |
| In the case: combine / examine | Square/X / Triangle/Y | Square/X / Triangle/Y | Square/X / Triangle/Y | C / X |
| In the case: change tab / turn the item | L1, R1 / right stick | L1, R1 / right stick | L1, R1 / right stick | Q, R / mouse drag |

**Sneak, walk, run** (`include/dw/controls.hpp`). The stick reads how hard you push, like a car's
accelerator rather than a light switch. Ease it about a quarter of the way and he sneaks: 0.8 m/s,
shorter placed steps, knees bent and the gun drawn in, and so quiet that only a Drowned at arm's
length hears him. Half way he walks (1.9 m/s, heard 2.5 m off); all the way he runs (3.8 m/s, heard
across the hall). Each change of gait has a little slack (hysteresis: up at its mark, back down
only a bit below it), so a thumb resting on the edge never makes him stutter between two. The
d-pad has no pressure on any pad and holds the weapon shortcuts, so it doesn't move him. The keys
have no pressure either, so Ctrl and Shift say it for them.

**Run** (pause menu): how running is asked for. *Hold L3 in* (the default, as in RE Requiem); *Push the
stick all the way*; *Click L3*, running until the stick comes back to the centre (or a second click); or *Hold
the fire trigger*, R2 (R1 in Type B). Every comfortable button already has a job, and that trigger
fires only while aiming, when he never runs, so running and firing never want it at once. In all
but the stick's own, full tilt walks, and a light touch still sneaks. The keys always walk, with Shift
to run.

**Quick turn on stick back + Circle/B** (pause menu, on): RE3's turn. Back means behind him: down
on tank controls, and on modern ones whichever way is behind him on screen (down when he faces into
the picture, up when he faces you), so after the turn the stick already points where he faces and
he walks on. In Type B and C, where Circle/B dodges, it still dodges alone or with the stick pushed
any other way. Two thumbs never land on the same frame, so the stick counts if it was back up to
0.1 s before the press, or gets there up to 0.05 s after; a dodge with the stick centred waits
those three frames to see which it is, like a doorbell that waits a beat to hear whether you're
also knocking. While aiming, Circle/B always dodges (back + Circle is the dodge out backwards). In
Type A, Circle/B turns him on its own anyway.

**Skill.** Dodge in the last moment of a lunge (a perfect dodge) and the Drowned bites air and
stumbles past, open to a kick, and your next shot does double damage; slow motion on a perfect
dodge is an option. Kick in the last moment of a lunge (a counter) and it's thrown back and
floored; kick too early and you eat the bite.

Movement is camera-relative, and a cut never turns you round (`HeldFrame` in `controls.hpp`):
for as long as the stick stays pushed, he goes by the camera you set off on, through any number
of cuts and through a thumb correcting his line. Let go and the new camera's directions take over;
a correction also takes them at once when the new camera looks within 45 degrees of the old one.
A thumb slipping through the centre for up to half a second (a re-grip) doesn't count as letting
go, and pushing the same way again within 1.5 s of a cut keeps the old camera's directions, so a
nervous thumb at a doorway can't send him back through it. Rooms and shots also hold on for 0.35 m
past their edge (hysteresis), so standing on a boundary never flickers between two cameras. ELI5:
a driver steers by the road, not by whichever camera is filming the car.

**Shooting.** Aim locks on the nearest Drowned in front within 25 m (and re-locks while you hold
aim if a nearer one steps in). A shot waits until his arms have actually turned onto the target
(he turns fast, 14 rad/s, while off it), so a shot fired mid-turn is not wasted on air. `--shoottest`
checks it: 6 distances × 5 bearings × 3 trigger timings × 3 aim styles, every one must hit.

**Impact.** Each hit adds force to the Drowned's impact meter (pistol 1, head 1.4, a shotgun
pellet 0.35), which drains at 0.6 a second. Every hit shoves it back a little and makes it flinch
to the side it was hit; at 2.4 the meter tips over and it is driven back and reels for a moment,
which with the pistol is the second or third quick hit. ELI5: pushing a stalled car; one push
rocks it, three in a row get it rolling.

**Wandering.** About three in five idle Drowned shuffle about their spot (within 3.5 m, at
0.4 m/s, pausing 1.5–4.5 s), the rest stand; which ones is fixed per Drowned so a room plays the
same each visit. They never walk into anything, and never within 1.4 m of a doorway or a door (one
standing in a doorway shut him out of the next room; one left that near a door just stands).
`--wandertest` measures both (`DW_FLAGS=heard_thud` wakes the hall's).

**The people** (`--peopletest report.txt`): every staged scene drawn twice, the people straight into the picture and by
way of their side canvas, and the two compared in blocks of sixteen pixels. Smoother edges average out; someone standing in
front of a tree they should be behind does not. It exits non-zero if a scene differs. Everyone is drawn plain white for
it (in a dark room nobody would see the difference); `DW_DUMP=<scene>` saves that scene's two pictures instead. *Like laying two tracings of one
drawing over each other and holding them to the light.*

**The doors** (`--doortest report.txt`): at every door he walks up from straight ahead and 35
degrees either side, from 1.5 m and 3 m back, presses the button through the same input a pad's
press takes, and walks on through. Each try must open the door (or say it's locked, or take him
up or down the stairs) and get him into the next room. `DW_DOOR_KEYS=1` steers like a keyboard
(eight directions, a beat between keys); `DW_DOOR_ENEMIES=1` leaves the Drowned about.

**Collision.** Besides the walls in the RoomSpec, every solid prop (bins, crates, railings, gates,
barriers, cars) gets a box collider from its footprint in the asset ledger
(`room_spec.cpp: solid_footprint`). A box that would cover a spawn point or an enemy is left out.

**The walk-through** (`--walkthrough report.txt`, `src/game_walk.cpp`) checks this on every
doorway, passage and staircase in the game: it holds the stick through each one both ways,
walking, running, and with a 40-degree correction just after the cut, and writes a line per try:
OK, BOUNCED (back where he came from), STUCK (no headway: something stands in the way), and FLIP
where letting go and pushing the same way again walks him back (the cameras either side face each
other). Run it under `xvfb-run` like `--capture`. Classic tank controls are in the options
(or T). Rumble arrives with the switch to raylib's SDL3 backend. F3 shows a debug line.

## Architecture

| File | Role |
|---|---|
| `include/dw/core.hpp` | Pure logic: depth codec, shot selection, movement maths, 2D collision, enemy brain. Header-only and unit-tested. |
| `include/dw/room_spec.hpp`, `src/room_spec.cpp` | Parses the RoomSpec JSON into colliders, shots, lights and spawns. It is the same file Blender renders from. |
| `include/dw/mesh_builder.hpp`, `src/mesh_builder.cpp` | Ellipsoids with sculpt bumps, drapes and chains, plus `Sweep`, the per-frame tube along a Catmull-Rom curve with parallel-transport frames. |
| `include/dw/strand_tube.hpp`, `src/strand_tube.cpp` | A loc's shape from its simulated points: a smooth curve, rings along it, a rounded tip. Pure maths, unit-tested. |
| `include/dw/detail.hpp` | The table of detail maps: file, shader uniform, metres per tile. |
| `include/dw/character.hpp`, `src/character.cpp` | Joint forward kinematics, the cast, the pose tables, and the hands put on the gun (and through a reload) each frame. |
| `src/grip_fit.cpp`, `src/grips_fitted.inc` | The grip fitter (`--fitgrips`) and what it wrote: where each gun (and the magazine and shell the left hand loads) sits in each hand and how the fingers wrap it. |
| `include/dw/two_bone.hpp`, `src/two_bone.cpp` | The two-bone arm solve that keeps the left hand on the gun, the aim fitters' arm measures (elbow hanging down, its bend), a wrist's swing and twist, and blending joint turns the short way. Pure maths, unit-tested. |
| `include/dw/clearance.hpp`, `src/clearance.cpp` | How far one surface sinks into another, and the torso as stacked oval slices for the elbows to keep out of. Pure, unit-tested. |
| `src/character_clearance.cpp` | The clearance check on the posed body (`--clearance`: the carries and the reloads) and the pistol's reload-position fitter (`--fitreload`). |
| `include/dw/ready.hpp` | Trigger discipline: how far up the gun is, and when the trigger finger may go on and must come off. Pure, unit-tested. |
| `include/dw/reload.hpp`, `src/reload.cpp` | The reloads' steps: where the left hand goes and what it holds, and when the magazine drops, goes home and the slide runs forward. Pure, unit-tested. |
| `include/dw/status.hpp`, `src/status.cpp` | The status screen as rules: condition, what each item can do, loading from the case, what the world remembers, and the screen's state machine (browse, act, combine, discard, read, pick up, make room). Pure, unit-tested. |
| `include/dw/world_map.hpp`, `src/world_map.cpp` | The map, laid out from the rooms' origins (or, without them, from their doors) and storeys. Pure, unit-tested. |
| `include/dw/house.hpp`, `src/house.cpp` | The house's floor plan per storey: doorways paired across rooms, which room a point is in, sight lines across walls and shut doors, the way through the doors. Pure, unit-tested. |
| `include/dw/doors.hpp` | A door leaf: pushed, leant on, slammed, shoved; its collider follows its swing. Pure, unit-tested. |
| `include/dw/transition.hpp` | The beat between storeys: fade, dark, swap, fade up. Pure, unit-tested. |
| `src/game_walk.cpp` | The walk-through (`--walkthrough`): the stick held through every doorway and staircase, to prove a cut never turns him round. |
| `src/game_house.cpp` | The house in the game: loading every room, each storey's walls and Drowned, walking into the next room, the doors and their peeks, the Drowned following through doorways, the cellar's risers, the stairs, the retry checkpoint. |
| `src/plates.hpp`, `src/plates.cpp` | The plates of the shots near him, decoded in the background and uploaded a few a frame. |
| `include/dw/mocap.hpp`, `src/mocap.cpp`, `src/mocap_clips.inc` | The motion-captured gait loops and how they're played by his speed. Pure, unit-tested. |
| `include/dw/streaming.hpp` | Which plates to keep: every shot he could step into within a few seconds; one let go only once he's well away. Pure, unit-tested. |
| `src/status_view.cpp` | The status screen on screen: fonts, the 3D previews and icons, his figure, the tabs, the button glyphs. |
| `include/dw/death.hpp` | The death screen's timing: the fade, the words, the drips, the choice. Pure, unit-tested. |
| `include/dw/title.hpp` | The title screen's timing and its menu (New Game, Quit). Pure, unit-tested. |
| `src/game_world.cpp` | Pickups, notes, things to look at and doors in a room; carrying out what the screen asks for. |
| `src/cast_items.cpp` | The case's items as 3D models (the guns are `cast_guns.cpp`'s). |
| `include/dw/mixer.hpp`, `src/mixer.cpp` | The mixing desk: voices on the sample, distance and direction, the room's echo, ducking, the voice limit, the limiter. No device, no allocation while it runs. Unit-tested. |
| `include/dw/sound.hpp`, `src/sound.cpp` | The table of sound events and the bank that plays them; takes, spaces and floors, feet and falls, breath, whose noise may cut off whose. Pure, unit-tested. |
| `src/audio.hpp`, `src/audio.cpp` | The mixer plugged into the sound card, and the sound log. |
| `src/game_sound.cpp` | Which sound when: feet, falls, brass, breath, triggers and voices, off the bodies as posed. |
| `src/mixdown.cpp` | `dw_mixdown`: a sound log into a WAV through the game's mixer. |
| `src/effects.cpp` | Blood, brass and spent shells, limbs that come away, the empty magazines he drops, the muzzle flash. |
| `src/character_combat.cpp` | Hit capsules, wounds, severing, the guns in hand, and the aim and ready fitters (`--fitpistol`, `--fit870`). |
| `src/shaders.cpp` | All GLSL, embedded. |
| `src/game.cpp` | Room, cameras, input, AI, and render order. |
| `include/dw/framing.hpp` | The following view: the window over a shot's background that follows him, its frustum, the establishing view and the push-ins. Pure, unit-tested. |
| `include/dw/fxlive.hpp` | The live layer's timing: a fire's breath, a beacon, a failing tube, a wire's sparks. Pure, unit-tested. |
| `include/dw/film.hpp`, `src/film.cpp`, `src/game_film.cpp` | A filmed fire: which frames to show, its light, its embers; and putting it back where it burns. |
| `include/dw/face.hpp`, `src/face.cpp`, `src/character_face.cpp`, `src/game_face.cpp` | His face: what he feels and where he looks (pure); on the mesh; what the game tells it. |
| `include/dw/stride.hpp`, `include/dw/flow.hpp`, `include/dw/moves.hpp` | His upper half in his stride; one movement running on into the next; the kick, the dodge and the blow. Pure, unit-tested. |
| `src/character_carry.cpp`, `src/motion_check.cpp` | Tools: how a gun is best carried in both hands (`--fitcarry`); how fluid he is, in numbers (`--motion`). |
| `include/dw/handling.hpp` | His weight: how he gathers speed, stops, turns, plants a foot, and what his body shows of it. Pure, unit-tested. |
| `src/game_fx.cpp` | The live layer drawn over the painting (flames, smoke, sparks, halos) and its light on the plate. |
| `src/game_view.cpp` | The game's side of the following view: him, his target, a threat and a pickup as the shot sees them; each shot's starting zoom. |
| `src/main.cpp` | Entry point, capture mode, and telemetry. |

**Render order per frame:**

1. The background is drawn through the window (`dw/framing.hpp`), writing `gl_FragDepth` from its
   painted depth.
2. Characters are drawn depth-tested against the painting, through the same window: the camera's
   frustum cropped to it, so they stand exactly where the painting has their floor.
3. Blob shadows are drawn.
4. The post pass (the film grade, grain and vignette) goes to the window.

**Pose convention (character axes):**

- Downward limbs swing forward with +x, and knees bend with -x.
- The spine leans back with +x, so a forward lean is -x.
- Rolling with +z moves a hanging limb's tip toward the character's right.

## Telemetry

Every run is logged in `damned_waters.db` next to the binary. The `sessions` table records
start and end times, mode, room, status, runtime, frame count and the worst frame time.

```bash
sqlite3 build/damned_waters.db "SELECT mode, status, runtime_s, frames, worst_frame_ms FROM sessions ORDER BY id DESC LIMIT 5;"
```

## Next milestones

Done in the C++ engine: combat (both guns, kick, dodge, counters, gore), the reloads, the
status screen (items, files, map, pickups), the death screen, a title screen. Still to come, in order:

1. **The city.** The house is in (hall, parlour, library, souterrain, kelder; the attic bathroom
   waits for its stairs), and out of it the Herengracht, Thorbeckeplein and Rembrandtplein, the
   Munt (Reguliersbreestraat, Muntplein, the Bloemenmarkt), Rokin, the main road north (its water
   and tour boats, the Wilhelmina statue, the flooded metro), the Dam (the Palace, the Nieuwe Kerk,
   the National Monument, the funfair, the evacuation point) and the Kalverstraat beside it, and
   Damrak (the Beurs's hall made a mortuary, the basin and its boats, the leaning houses), two to
   five places to search in each, then the station, its hall and line 52 under the IJ to Station
   Noord, where the route ends. Next, what lies past Noord. All pre-rendered backgrounds
   from RoomSpecs (`docs/handoff/session_memory.md`: where the work stands).
2. **Polish pass over the shop interiors**, under way (`tools/citygen/interiors.py`): photographed
   stock on the shelves, the fixtures and signs each kind of shop is crowded with. Still to do: each
   room's camera and light matched to a reference photo of a real shop of its kind, checked side by
   side. Only CC0 / CC-BY photos go into a picture; the rest are for layout only.
3. Saves (the typewriter), and a Continue on the title screen.
4. **#27 (polish, deferred): a palm arch joint**, so the 870's right wrist cocks less (about 49
   degrees toward the little finger now). A rig change: rebuild `survivor.dwc`, then refit the
   grips (`--fitgrips`) and the poses (`--fitpistol`, `--fit870`).
5. Reload tuning from play-testing (timing, the 870's hip load).
6. Rumble and the SDL3 backend; the cyclist and the other creatures.
