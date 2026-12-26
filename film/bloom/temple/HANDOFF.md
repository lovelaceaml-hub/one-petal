# The temple and the departure (frames 312 to 549)
State: not finished. The repairs of the second independent review are looked at in test frames 456 and 408 (1920x1080): the shape that read as a cross is gone. Final stills and consecutive frames with this code are rendering. The stills measured below are from before.

## What is here
| File | What it makes |
| --- | --- |
| `__init__.py`, `scene.py` | connect the scene to `bloom.py` without changing it, haze, finishing of the frames |
| `house.py` | the temple: glass, bars, fins, rooms, gate, steps, letters, roof, tower, frame, blade |
| `yard.py` | forecourt, walls, planted beds, shaped pines, street, kerbs, markings |
| `land.py` | ground, buildings, streets, woods |
| `plants.py` | pines, woodland trees, shrubs |
| `cloud.py` | the cloud the lens flies into |
| `core.py` | mesh collector, slab walls, scattering, materials |
| `prep.py` | made the files in `data` from public maps. A render does not need it |
| `scale.py` | writes `../temple_scale.json` for the bar "10 METERS" |

Changed outside this folder: two lines in `film/bloom/render.py` (the connection), new lines in `tools/sources.csv` and `film/assets/SOURCES.csv`, the new file `film/bloom/temple_scale.json`.

Command: `python film/bloom/render.py --start 312 --end 549 --size 3840x2160 --out DIR --quality final --threads 4`, after `python tools/data.py get bloom`.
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

## Measured
3840x2160, final, 4 cores, all five from one version: 408 582 s, 372 596 s, 348 603 s, 456 455 s, 492 608 s. Peak memory 7.6 GB. The scene takes about 45 s to build.

## Looked at, and by whom
- First independent review, before the repairs: 15 faults, none of the five stills passed fully. No forbidden shape, plate or brand.
- Repaired and looked at by the builder: woods in April colours, slimmer letters, cars without plates, kerb, base wall, pots, signs, lintel without crossing bars, far ridge, cloud edges, lawn. The roof edge corner was rendered but not looked at closely.
- Second independent review of the five stills: 408 and 372 nearly pass, 348 nearly passes in motion only, 456 and 492 fail. Worst: window bars of the roof room in 456 read as a white cross. The room now has panes from floor to roof. Also changed: letters, tower thickness and colour, edges of the haze, glass, planting, stone, one car.
- Its remark on the height of the tower was not followed: both photographs give 55.8 m at both upper corners.
- Consecutive frames 400 to 409 at 960x540, before the repairs: house steady, slight movement in far leaves. Being repeated, with 505 to 514.
- Not rendered: the frames between the stills at full size. The join to the blossom frames (305 to 306) and to the world flight (22.3 to 22.7 s) was not looked at.

## Decided by the coordinator
No invented coast, sea or glitter. The cars may stay. The other cherries stay as they are.

## Not real enough yet
- The middle distance at 492 looks like a model, and near towers lose their windows in the blur.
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
