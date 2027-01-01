# The temple and the departure (frames 312 to 549)
State: in the finished 1080p film. See [the checks](../../../docs/studio/archive/STATUS-HISTORY.md#earlier-verified-1080p-cut).

**This is how the scene stood when work paused on 26 December 2026.** The 1080p film was finished and checked after that. Use the lists below only if the scene is rebuilt.

The scene renders from start to end. Every fault the second review named has been worked on, except one remark on the tower height that the photographs contradict, but nobody except the builder has looked at the newest stills. No build work is half done. See "Open at the pause".

## What is here
| File | What it makes |
| --- | --- |
| `__init__.py`, `scene.py` | connect the scene to `bloom.py` without changing it, haze, finishing of the frames |
| `house.py` | the temple: glass, bars, fins, rooms, gate, steps, letters, roof, tower, frame, blade |
| `yard.py` | forecourt, walls, planted beds, shaped pines, street, kerbs, markings |
| `land.py` | ground, buildings, streets, woods |
| `plants.py` | pines, woodland trees, shrubs |
| `cloud.py` | the cloud the lens flies into |
| `flick.py` | flicker check for a folder of consecutive frames |
| `core.py` | mesh collector, slab walls, scattering, materials |
| `prep.py` | made the files in `data` from public maps. A render does not need it |
| `scale.py` | writes `../temple_scale.json` for the bar "10 METERS" |

Changed outside this folder: two lines in `film/bloom/render.py` (the connection), new lines in `tools/sources.csv` and `film/assets/SOURCES.csv`, the new file `film/bloom/temple_scale.json`.

Commands are under "Open at the pause".
`data.py` asks GitHub first. Where that is not allowed, set `ONE_PETAL_STORE` to a folder.

## How the house was measured
Two photographs from opposite corners were solved together: both camera places and the building at once. The points fit to 0.7 and 0.4 pixels. The width of the front, 53 m, is the only size taken as given.
- Radius of the front 82.5 m. 40 panes across, 1.33 m each. The front is open under the roof between 13.3 m left and right.
- Glass from 3.0 to 37.9 m, 18 white bars at uneven heights. The simple version had 2.8 to 38.8 m: its height holds within a metre.
- The "mast" of the official photograph is a thin stair tower, 8.4 m wide and 56 m high, with openings, seen edge on. The lift room in front of its foot is ours: it keeps the tower and the roof edge from crossing in the open.

## Where the film differs from the place
- The cherry tree and its lawn stand where the real street bends north, because the lens path needs them there. So the street runs on straight behind the tree. One apartment block and a few houses under the lens path are left out.
- The garden bed plants, shrubs and lamps follow the photographs in kind, not one by one. The parked cars are invented. There are no numbers on houses.
- No sea. With the real elevation it is hidden behind ridges 6 to 8 km away until the cloud has closed, and in the morning the sun stands behind a lens that looks west, so there would be no glitter.

## Open at the pause
1. **Independent look at the five stills.** 456 and 492 failed in the second review and were changed a lot since. Give one reviewer who did not build the scene only the pictures and real photographs of the place. The scene passes when a viewer would believe it was filmed.
2. **Stills 348, 372 and 408** come from commit `a82b6cd`, before the last repair in `scene.py` (pale specks along far woods). They should look the same, but that was not checked. About 37 minutes to render again.
3. **Frames 505 to 514** with the new woods were not rendered. Render them at 960x540 (command below), run `python film/bloom/temple/flick.py DIR` and look at them. Numbers of the older code are under "Looked at". Frames 400 to 409 were also rendered before the last change of woods and walls.
4. **Frame 305 at 3840x2160**: time and memory not measured. Since `647c04d` the frames 246 to 305 hold the woods too, so they need more than before.
5. **Frames 246 to 305** must be rendered again by the coordinator, because the woods and the tone of the lawn now stand there too.
6. The frames between the stills were never rendered at full size.

Commands, from the top of the repository, after `python tools/data.py get bloom`:
- One picture: `python film/bloom/render.py --list 492 --start 0 --end 1 --size 3840x2160 --out DIR --quality final --threads 4`
- A clip, `--end` is not included: `python film/bloom/render.py --start 505 --end 515 --size 960x540 --out DIR --quality final --threads 4`
- A detail: add `--crop x,y,w,h`, as fractions of the picture. A detail has no blur on the cloud, so hard dots along a skyline there mean nothing.
- Without motion blur: add `--shutter 0`.
- Frames already in DIR are passed over. One render at a time.

## The stills
All 3840x2160, final. They are not in Git. They were sent to the owner in the chat of the builder.
| Frame | Code | Time | Start of the sha256 | Looked at by the builder |
| --- | --- | --- | --- | --- |
| 348 | `a82b6cd` | 939.8 s | `e0ebdddcb5a278c0` | yes, blossom still streaky |
| 372 | `a82b6cd` | 704.9 s | `1d07ba980f3f4270` | yes |
| 408 | `a82b6cd` | 530.7 s | `78ccdb3e6bb2188a` | yes |
| 456 | `9be6659` | 492.9 s | `48b5037233f7e176` | yes, sky clean, no shape like a cross in the roof room |
| 492 | `9be6659` | 689.9 s | `b529201f4621ae8c` | yes, specks gone, tower windows still smear |

## Measured
3840x2160, final, 4 cores: see the table. Mean of the five 672 s, so a little over the guide of 10 minutes; 348, 372 and 492 are above it. Peak memory 7.64 GB, measured with `a82b6cd`. The scene takes about 45 s to build.

## Looked at, and by whom
- First independent review: 15 faults, none of the five stills passed fully. No forbidden shape, plate or brand.
- Second independent review: 408 and 372 nearly pass, 348 nearly passes in motion only, 456 and 492 fail. Worst: window bars of the roof room in 456 read as a white cross. Repaired since: roof room, letters, tower, edges of the haze, glass, planting, stone, one car, the rod on the tower, tower walls, woods on the hills.
- Its remark on the height of the tower was not followed: both photographs give 55.8 m at both upper corners.
- A third look by fresh eyes was asked for and has not been done.
- Join 305 to 306, builder, frames 303 to 308: no jump. The steps there are as small as between other frames. Against the same frame built the other way, at most about 7 levels remain in a small strip.
- Join to the world flight, builder, frames 526 to 549: the cloud closes evenly, from 532 the mean colour is 226, 232, 239, the agreed colour. The world side was not looked at here.
- Join 245 to 246 belongs to the repair of the blossom: the fine veins of the petal go from crisp to soft in one step and the picture gets 2 levels brighter.
- Flicker, 960x540: 400 to 409 largest step in brightness 0.18 levels, nothing popped in 9 of 10 frames looked at (before the last change of woods and walls). 505 to 514 with the old woods 2.16 levels, evenly spread, nothing popped in 9 of 10.
- The corner of the roof edge was rendered but not looked at closely.

## Decided by the coordinator
No invented coast, sea or glitter. The cars may stay. The other cherries stay as they are.

## Not real enough yet
- Windows of the near towers at 492 smear into slanted dashes (`land.py`, the window shapes).
- Cherry blossom turns to streaks when the lens is fast (348, 372).
- Trunks and ground of the woods go soft at 100 percent.
- Far buildings share a few wall colours and window patterns.
- Leaves of the woods and grass are single blades only near the house, farther away the ground is a scanned photograph.

## Lessons
| What happened | Why | What helps |
| --- | --- | --- |
| Frames took ten times too long | A haze shader in every material looked up the sky at each hit | Lay the air over the finished light, by the depth of each pixel. One frame fell from 47 s to 5 s |
| White grain on glass that no denoiser setting removed | It was not in the render. The averaged distance (mist) is noisy behind glass and went into the haze | Use the plain depth pass. Save each layer alone before turning knobs |
| A band like a river along the far ridge, three wrong guesses | Rays that met no cloud had cloud distance 0, so the blur treated them as 30 m away | Print the numbers of a few pixels through each step. It took two minutes |
| Hard edges with blur made from depth | Things in front cannot spread over what is behind them | Open the shutter in the render. When only the lens moves it costs little |
| Memory above 12 GB | 15 single pines with every needle, and windows modelled 2 km away | Six pines used several times, tens of thousands of trees as copies, drawn windows beyond 950 m |
| The size of a building nobody publishes | | Solve two photographs from opposite corners together: camera places and building at once. It fitted to below one pixel |
| Woods looked like October | Brown and rust leaves chosen for "early spring" | Few warm tones, pale green and grey twigs. Ask someone who does not know the intention |
| A borrowed car model kept traces of markings and a plate | Seen only at 300 percent | Zoom into every borrowed model |
| A pale pane stood in the sky above the tower in frame 456, and two reviews missed it | A 2.6 m rod, 5 cm thin, on the tower: a fast pan smears a thin upright thing into an even pane. No photograph shows the rod | Rod removed. Look at the bare sky beside tall things in fast frames, with the contrast turned up |
| Near towers looked like pine cones at 492 | A grid of windows on every narrow wall, smeared by the turn of the lens | Look at the same frame with `--shutter 0` first. The walls were fine, the pattern was the trouble: plain end walls, glass in bands on the long sides |
| Hills in the middle distance looked like a model | Beyond 620 m thin trees stood wide apart and the ground showed through | The same full trees as near the house, as copies. No more memory, and it looks like woods |
| Background jumped at 306 | Two ways to build the same place on both sides of a join: no woods and a flat lawn before it | Render one frame in both ways (move `Z2` by one) and subtract. Put the missing things in before the join, let tones run over many frames |
| Lost renders | Two renders at once went over the memory of 16 GB | One render at a time |
| Pale specks along the far hill at 492 | Single depth samples of sky between treetops. The cloud step widens each one to a block | A pixel much farther than its surroundings takes their middle value before the cloud is laid. Far woods only |
