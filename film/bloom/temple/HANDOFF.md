# The temple and the departure (frames 312 to 549)

STATE: not finished. See the list at the end.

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
- The garden bed plants, shrubs and lamps follow the photographs in kind, not one by one. There are no cars, signs or numbers on houses.
- No sea. With the real elevation it is hidden behind ridges 6 to 8 km away until the cloud has closed, and in the morning the sun stands behind a lens that looks west, so there would be no glitter.

## Measured, looked at, not checked
- Measured: 4K final on 4 cores, frame 408 456 s and frame 456 388 s, before grass, leaves and more trees were added. New times are being measured. Peak memory 6.7 GB in frames of 960x540, not measured at 4K yet.
- Looked at beside photographs by the builder: 408, 372, 456, 492 and the cloud frames 508 to 528. The lens is fully in cloud from frame 528 (22.0 s).
- Consecutive frames 400 to 409 at 960x540: house steady, slight movement in far leaves. 505 to 514 were rendered, only a few of them looked at.
- Not done: the five final stills with the newest code, the independent review.

## Open points
- This session cannot send messages to the coordinator. State and questions stand here.
- The brief asks for a coast, sea and glitter. They are left out, for the reason above. Say so if an invented coast is wanted anyway.
- Still weak: tree trunks and ground go soft at 100 percent, far buildings share a few wall tones, the reservoir of the map west of the house is drawn as grass because it is covered.
- The other cherries still come from `bloom.py` (FAR_TREES, moved to the verge). The newer tree of the blossom builder is not used yet.
