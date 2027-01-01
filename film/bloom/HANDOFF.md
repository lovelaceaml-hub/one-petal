# The cherry blossom, the tree and the ending (frames 214 to 311 and 1700 to 1889), and the traveling petal

At 1080p the fine veins fade across 245 and 246 as the flower comes into view. The release still leads into the approved turns and bending. The complete flight and the 170-frame ending have passed the picture and sound checks. See [the current status](../../docs/studio/archive/STATUS-HISTORY.md).

## Earlier blossom review

**This is how the scene stood when work paused on 26 December 2026.** The 1080p film was finished and checked after that. Use the lists below only if the scene is rebuilt.

Repair round 1 was done and looked at by the builder. No second independent review of the 4K stills was made.

### Shadow at release

The camera, its lens, the flying petal, its shape and the falling petals now set linear interpolation on the stored keys. In Blender 5.3.1 the editor preference alone left curves bent between samples. The quarter-frame center of the flying petal could move by several pixels when the same picture was requested alone. The 27 shutter samples in `tools/test_release.py` now agree between the continuous release and isolated jobs. Separate checks of the two camera setups agreed at 21 samples each.

The preparation test stopped when the attached petal tried to use a screen position before frame 270. The flower now supplies the shadow position through the first slide. The existing blend with the free flight starts at frame 271.6. The screen trajectory, rotation and bending are unchanged. With the blossom packages installed, run `python tools/test_release.py`. The check covers 200 positions from frame 257 through 306.75, including times inside the shutter. `tools/data.py` runs it before building the scene data.

How the picture is made, in one line: real geometry and Cycles for everything one can see, own textures computed from vein and cell patterns, a film curve and the motion of the lens in the finished light.

    python film/bloom/render.py --start F0 --end F1 --step K --size WxH --out DIR --quality draft|final --threads N
    python film/assemble/petal_layer.py --start F0 --end F1 --size WxH --out DIR --threads N

Both take `--list 222,252` and `--spp N`. `render.py` also takes `--crop x,y,w,h` (parts of the frame, for a close look at 100 percent), `--shutter 0` and `--save FILE.blend`.

| File | What it makes |
| --- | --- |
| `ptex.py`, `skin.cpp` | textures of ten petals: veins in three orders with a closed net, cells, relief, colour. C++ is compiled on first use |
| `flora.py` | shapes: petals with a real edge, stamens, pistil, cup, sepals, hairs, stalks, buds, scales. `flower()` keeps parts at least 0.3 mm apart |
| `look.py` | materials: thin tissue that light passes through, anthers, green parts, bark |
| `cherry.py`, `tree.py` | the tree: trunk, limbs, twigs, bark, whole spurs as instances, petals on the ground. `cherry.asset()` writes the tree for other scenes |
| `near.py` | the hero blossom, its umbel and the branch around it |
| `grove.py` | puts the scene together for each of three zones (frames up to 245, 246 to 305, from 306), lawn, falling petals, gaps in the crown |
| `flight.py` | the one petal in the air: place, turning, curling, landing at the church. Used by the scene and by the petal layer, so both show the same petal |
| `petal_motion.py` | how the petal swings, turns over and bends in the air: springs pushed by the air, the same numbers on every machine. `place(t)` is the calm path of `spec.petal(t)` with the drift; `film/assemble/assemble.py` reads it too |
| `bloom.py` | lens path, focus, light, join with the cells |
| `ending.py` | the blossom of the ending with the lamp inside |
| `shot.py`, `film.py`, `post.py`, `common.py` | render passes, film curve, haze, motion blur, grain, 8 bit output |
| `temple/` | the temple and the departure, see its own HANDOFF.md |

## True and chosen
| Part | True | Chosen for the picture |
| --- | --- | --- |
| Blossom | Somei-yoshino: 30 to 32 mm across, 34 stamens, outer filaments 4.5 to 6 mm, sepals 5 to 6 mm with fine teeth, 3 to 4 flowers on hairy stalks of 2 to 3 cm | the hero flower turns its face to the lens |
| Tree | trunk clear to the first limbs, spurs 5 to 12 cm apart, about 65,000 spurs | gaps in the crown let the background show |
| Young leaves | none. The film is early April and the plan forbids leaves on the cherry | a few spurs carry closed bronze leaf buds of some millimetres |
| Petal at the church | a real one is 13 mm wide and would be 2 pixels in the picture | it is shown 27 cm wide, 30 to 44 pixels at 1920, leaning 23 degrees to the lens so that it does not turn into a line |
| Shadow of the petal on the asphalt | with a lens 10 cm over the ground it would be hidden | its ground is tilted 7 degrees toward the lens |
| Ending | the blossom | two lamps: a small one in the cup and a soft one under the petals. They beat with the music, 16 percent at most. No emission in the veins |

## Shared files that were changed
- `film/spec.py`: only the part of the petal, 43.0 to 53.6 s: `LAND`, `_church()`, `_held()`, `petal()`. It reads the lens from `film/vegas/path.py`. If that path changes, the petal pictures 1032 to 1287 must be made again.
- `film/assemble/assemble.py`, function `petal()`: the place of the petal comes from `petal_motion.place(t)`, the painted shadow and the fade at 53.1 s are gone, because the petal pictures bring their own shadow and the petal leaves the frame by itself.
- `film/bloom/render.py` contains the two lines that connect `temple/`.
MEASURED
## Lessons
| What happened | Why | What helps |
| --- | --- | --- |
| Petals read as cut paper with a dark outline | The rim was a wall at a right angle with its own normals | Rounded rim, normals of the rim taken from the sheet beside it, and light through the rim |
| The petal came loose as a ghost with two edges | A picture of the petal was faded in over the petal of the scene | One path in `flight.py` for both. The scene leaves out its own petal in the same frame in which the layer shows it, in the same light, and keeps its shadow |
| A tree of 127,000 flower groups did not fit in memory | Every group was its own instance | One instance for each spur, 36 different ones, saves 1.3 GB |
| Flowers looked like sleeves around the twigs | Too many, evenly spread | Look at photographs of a branch first: bare stretches, clusters on spurs, stalks that hang |
| Blossoms cut through each other | Shapes were placed by eye | A distance check of every pair of parts with a small push until 0.3 mm is free. It takes seconds |
| Cells looked like matte plaster | One relief was used for shine and for diffuse light | A soft relief for the light inside the tissue, a sharp one only for the shine, darker walls |
| Veins glowed like wires | They had emission and even width | Veins only change how much light passes. Light comes from behind |
| Fine stripes in the dark of the ending | Half a level of noise | A full level of triangular noise in each colour, plus light grain, and 10 bit film |
| Blossoms and petals flashed blue and green like satin when seen from behind | The Fresnel node of Cycles takes the back of a sheet for the inside of a glass body, which is a mirror | Give it one divided by the index on the back side |
| The petal in the air looked stiff, like a sticker | It turned but kept its shape | Soft springs for arching, cupping, twist and tip, pushed by the air, so the shape follows late and swings past. The shapes just before, at and after each frame are keys, so the blur bends too |
| A step between frames 245 and 246 | The second zone used a coarser petal and coarser veins | The same mesh and the same fine veins in both zones. Compare one frame made both ways before calling a join good |
| Smeared rows at the edge of the frame | Motion blur had nothing to take from outside the picture | Render 8 pixels more on each side and cut them off |
| A petal lying on the ground looked like a dark bowl | Its true resting place shows only the shaded inside to a low lens | Lean it to the light and say so |

## Native review

Camera coordinates are in route.py so the flight can read them without Blender. The lens turns before tracing the flower and temple. Run temple/scale.py again if the path changes.
