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
- Measured at 3840x2160, final, 4 cores, with the code before the first review: 408 519 s, 372 579 s, 348 609 s, 456 496 s, 492 598 s. Peak memory 7.4 GB.
- First independent review done: 15 faults, no forbidden shapes, readable plates or brands. Passing: gate, main shape, light, upper glass, forecourt pines. None of the five stills passed fully.
- Repairs seen in a test frame of 408 at 1920x1080: spring colours of the woods, slimmer letters, no roof house over an edge, base wall, pots, kerb, signs and bins.
- Repairs written, not looked at yet: cars, air on the far ridge (492), shape and edges of the clouds, lawn (372, 348), manhole under a lane mark, solid lintel over the doors, roof edge corner.
- Consecutive frames 400 to 409 at 960x540, before the repairs: house steady, slight movement in far leaves. To be repeated.

## Open points
- This session cannot send messages to the coordinator. State and questions stand here.
- The brief asks for a coast, sea and glitter. They are left out, for the reason above. Say so if an invented coast is wanted anyway.
- Not done: five final stills with the repaired code, second and last review.
- The cars come from `film/vegas/data/cars.npz` (CC BY 4.0, credited there): this scene needs that file in the checkout.
- The other cherries still come from `bloom.py` (FAR_TREES, moved to the verge). The newer tree of the blossom builder is not used yet.
