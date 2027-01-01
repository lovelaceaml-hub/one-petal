# Notes the coordinator gave the repair builders

**History.** Kept as they were written on 25 and 26 December 2026, with the paths of a private machine taken out. They hold the reasons behind many small decisions. Where they differ from a newer `HANDOFF.md`, the newer one counts.

## What stays fixed
- `spec.py`: timing, zoom, lens, join colors, petal path, words. Do not edit it. The camera paths and joins already built are approved foundations. Improve a path only to fix a visible fault, and report it.
- Command interface: `render.py --start F0 --end F1 --step K --size WxH --out DIR` with GLOBAL frame numbers, F1 exclusive, `DIR/%05d.png`, no petal layer, no words. Add `--quality draft|final` (default final). Draft is for motion checks only.
- Joins at each end of a section must still match the neighbor.

## Seen in the first moving clip (coordinator, 25 December, 18:10 UTC). For whoever repairs the blossom next
Frames 240 to 311 were rendered at 1920x1080 final and looked at in motion. The macro part is convincing. One fault must go:
- **The petal comes loose as a ghost, frames 271 to 274.** The petal layer (`film/assemble/petal_layer.py`) dissolves over the petal of the flower. For four frames there are two petals with two edges about 15 pixels apart, the anthers show through, and the shadows of the stamens fade out instead of sliding off. Wanted: one solid petal the whole time. For example, let the blossom scene itself render the petal as it lifts off, with the stamens casting their shadows on it until it is clear of them, and hand over to the petal layer only at a frame where both show the same outline, the same place and the same light. No dissolve that can be seen.
- Look at each single frame from 266 to 290 after the repair, at full size, not only at the steps between them.

## The traveling petal at the church (coordinator, 25 December, 18:50 UTC). For whoever owns film/assemble/petal_layer.py, now the blossom repair
Frames 1024 to 1250 were rendered at 1920x1080 final and looked at in motion. The church holds up. The petal does not, and it is the thing the eye follows:
- **On the ground, about 1070 to 1286, it reads as a seashell more than a metre wide, balanced on its edge.** Beside a wheel stop of 1.8 m it covers about two thirds of its length. The approved plan says "The petal lands by the entrance", so it must land. Wanted: from about 43 s it drifts away from the lens towards the entrance and gets smaller because it gets farther away, turns over once or twice, and comes to lie nearly flat, slightly cupped, on the asphalt in the warm light in front of the porch, about 30 to 45 pixels wide at 1920. Real contact: the lowest edge touches, with a small dark contact shadow and a soft one from the lamps. The lamps coming on at 45.5 s must light it. At 52.5 s it lifts off and comes back to the lens.
- For this, `spec.petal(t)` may be changed from 43.0 to 53.6 s only: place and width. Before 43.0 s and at the end it has to join smoothly. The words are on the wall at height .545 and on the ground at .945 between x .32 and .68, so keep the petal out of those two bands.
- **In flight it is razor sharp while the whole scene behind it blurs.** Give it the blur of its own movement and turning (shutter as in the scene behind it) and a slight softness where the lens would not hold both.
- **The rim is a saw edge** with one-pixel white glints (frame 1150, lower left and right tip). A real loose petal has a smooth rim with one notch at the tip and is thin enough for light to come through.
- One flat colour over the whole petal in the dusk frames. It should be brighter towards the sky, darker below, and let the warm lamps shine through it.

## The petal's flight: answer to the blossom repair (25 Dec, 21:31 UTC)
Agreed, your way: your petal_layer.py, release, landing, shadow, blur and light stay, `petal_motion.py` drives the flight in between. The coordinator does not merge another petal_layer.py over it.

The owner's own words today: **"the petal needs to be more fluid and natural. its too stiff"**. The bending is the main thing, not only the turning. All of it must survive:
- `bend(V, t)`: arching along the length, cupping, twist, tip, waves along the edge, with their late and springy follow through. In the release the free end lifts and bends before the foot lets go. On landing the petal gives and settles, it does not stop like a plate.
- `turn(t)` and `place(t)`: uneven swings, rests, and the six full turns in `OVER`.

Take the file from `film/assemble/petal_motion.py` (changed at 21:29): the drift is 0 until 11.8 s and grows until 13 s, the turns are slower. `dx` holds a deliberate step to the left around 29.6 s, so that the petal does not cover the Eiffel Tower: keep it.
Blend into your landing over 0.8 s or more, with no jump in place, turn or bend. Change REST0 and REST1 if your landing starts at another time.
Check it with frames 672 to 801 of the petal layer at 1920x1080 final too. Say in your report where the finished version lies. The coordinator changes petal_motion.py only if the trial clip shows a fault, and writes that here.

**Changed again at about 21:32 UTC, take this version:** `petal_motion.py` is calmer now (slower swing, softer springs, longer full turns, at most about 14 degrees of turning per frame). It is the same file as on branch `petal-motion` at 00f59b9. If you copied the 21:29 version, copy it again. A trial of frames 672 to 801 is rendering from it.

## A step between frames 245 and 246 (found by the temple builder, 25 December, 22:23 UTC). For the blossom repair
On frame 246 made both ways, the fine veins and the crease of the petal go from crisp to soft in one step, and the whole picture gets about 2 levels lighter. It comes from the lighter petal of zone 1 (`nh, nc` in `grove.py`, `cells` in `flower_mats`).
- Render 245 and 246 both ways and look at them at full size. Then fade the relief over at least 12 frames instead of switching it, and measure the step again (under 1 level for the mean).
- The temple builder has repaired the jump from 305 to 306 in `film/bloom/temple/scene.py` on branch `scene-temple` only. It changes the background of 246 to 305 too, so render those with that file. Do not edit it here.

## The petal's motion, new values, already joined with your version (coordinator, 25 December, 22:27 UTC). For the blossom repair
The trial over Paris showed that the 21:32 version was too calm: the shape changed by only about one percent per frame, and in the step to the left around 29.6 s the petal slid like a sticker. The new version bends more, swings a little faster, and leans into that step. Looked at frame by frame on the real petal at 1920x1080, it is much more natural.
- **Take this file as `film/bloom/petal_motion.py`:** the version now in `film/bloom/petal_motion.py`. It is a three way merge of your version (21:45) with mine, so spec.LAND, `calm`, landing and lift off are yours, unchanged.
- Measured against your version: place identical from 11.25 to 11.75 s and from 44.6 s on. Turning differs by at most .018. Bending differs by at most .2 mm at the release, 1.4 mm in the landing (44.6 to 45.9 s), .2 mm on the ground, 1.0 mm while lifting off.
- Because of the 1.4 mm: look at 44.6 to 45.9 s again, no part may go into the ground. If one does, lower the bending there, not the values of the flight.
- Your blur by the renderer is right. My trial version had a double edge, because its blur did not count the way the petal travels.

## The petal belongs to the place (owner, 26 December, 00:00 UTC). For the blossom, church and Great Wall repairs
The owner has approved how the petal turns and bends (`petal_motion.py`: `turn`, `bend`). New wish: "right now it just looks overlayed. Maybe the camera and the petal distance and path needs to be more fluid and varied."
Measured: from 13 to 42 s it is always a tenth of the picture wide, 9 to 10 cm from the lens.
- The owner wants it "Bold near and far". A new flight through depth, a camera that answers softly, and light taken from the real scene are being tested on 28 to 34 s now. Do not start on this yourself. Place and size will later come from `film/assemble/petal_flight.py` (x, y, w, pan, tilt, roll).
- Release from the blossom (to 11.75 s) and landing at the church (from 44.6 s) keep place, size and the real petal inside the scene, as you have them.
- Whoever renders a scene: keep the place where the camera is turned as one function, so that a small extra pan, tilt and roll (up to 4 degrees) can be added there later.

## The light from the city to the church: no dip any more (coordinator, 25 December, 22:07 UTC). For the church repair
Both sides got darker towards their join: the sky light (`amb`) ran .42 (36.4 s), .21 (41.5 s), 1.0 (44.2 s). That is the known dip at 41.5 to 41.8 s, and it makes frame 1002 look like night after dusk. This replaces the older wish that the church starts at .15.
- City (Strip chat): `amb` stays at .42 from 36.4 s to the join.
- Church, `film/vegas/hd/shot.py`: `amb(t)` begins with `mix(.42, 1., smooth(t, 41.6, 44.4))` in place of `mix(.15, 1., smooth(t, 40.9, 44.2))`. The other factors stay. From 44.2 s on nothing changes.
- Look at frames 990 to 1040 (every fifth, small draft is enough) for the street lamps and the warm light, which were balanced against a darker sky, and set `street` and `pools` again if they look too weak or too strong.
- If the approved look at the church changes after 44.4 s, something else was touched: undo it.

