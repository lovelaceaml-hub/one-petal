# Paris, ocean, Grand Canyon, plateau: frames 672 to 818 (28.0 to 34.1 s)

STATE: see the last section. Command, from the project folder: `python film/world/render.py --start 672 --end 818 --step 1 --size 3840x2160 --out DIR --quality final --threads 4`

## How it is made
- `film.py` is started by `../render.py` in its own process. The first call fetches 14 scans and 3 sky photographs (CC0, 0.95 GB), compiles `pc.cpp` and builds the scene files in `cache/` (about 3 minutes, 3 GB).
- `pc.cpp` is `../wg/wg.cpp` with additions: water with a wave spectrum, riveted iron, zinc, slate, cut stone, window glass, survey rock with its formations, a visible sun, haze light of its own.
- `look.py` holds light, sky, haze, exposure, shutter and cloud over time.
- `eiffel.py` tower, `city.py` buildings, `land.py` ground, river, bridges, trees, cars, `canyon.py` canyon, plants, ocean, `clouds.py`, `waves.py`.
- `prep_paris.py` and `prep_canyon.py` made the two files in `data/` from the open downloads. They are not needed for a render.

## What is real
- Tower: outer profile measured from the lidar survey, platforms at 57.6, 115.7 and 276 m, top at 324 m. Lattice, belts, arch ornament after photographs. The names on the fascia are left out. No lamps.
- City: 161,000 real outlines with their heights, roof tops from lidar near the tower, real ground plan, trees where the survey sees them. Windows, dormers, chimneys and cars are placed by rule. Churches are plain low roofs, so no spires.
- Canyon: USGS survey near 36.10 N 112.16 W, 1 m near the path, 4 m and 10 m farther out, colour from the NAIP air photograph with its sunlight taken out. **One scene unit stands for 3.6 real metres**, so that the approved path fits between river and rim. The flight looks towards compass 220. No survey was moved or joined with another place. Beyond 13 km the plateau is made by rule.
- The end is the real plateau behind the South Rim with juniper and low scrub, not a creosote plain with washes.

## Joins
- 28.0 s (frame 672): plain colour (238, 233, 226), the same as `WHITE` in `../wg/look.py`. Height 892, speed 6507 m/s, heading -17.2 degrees, from `path.py`. The picture is free from frame 678. It comes out over Paris: the short piece of open sea before the city is not shown.
- 30.62 s: Paris gives way to the ocean inside a cloud (frames 733 to 737, fully closed at 735). 31.0 s: the ocean gives way to the canyon inside a second cloud (742 to 746, fully closed at 744).
- 33.55 to 33.95 s: the sky has the colours of `join_sky`, taken from `../../vegas/flight.py`, and the glow starts at the plateau's own horizon. Compared with frames 806 and 814 of `../../vegas/flight.py` at 640x360: the sky agrees within about 20 of 255 levels in the rows measured. The land goes dark over the join, because Las Vegas opens on dark ground.
- `path.py` and `spec.py` are unchanged.

## Checked and not checked (25 December 2026)
- Consecutive frames at 960x540, final quality: 700 to 709, 736 to 742, 768 to 777. After following the motion, the canyon changes by 6 of 255 levels at the 95th percentile between frames, the tower pictures by 10 to 17. Two seeds of the same tower frame differ by 12 at the 95th percentile, so much of that is sampling noise at this small size. Paris now gets 40 percent more samples. Not measured again since.
- The whole range 672 to 818 was never rendered in one go. The traveling petal over the tower was not looked at.
- Time and memory per 4K final frame on 4 cores, with other jobs running beside it: 1.2 to 6.4 minutes, at most 4.0 GB. Paris will take longer with the added samples.

## Changed outside this folder
`film/world/render.py` (one block: frames from 672 on go to `pc/film.py`, the old Blender code below it is no longer reached), `tools/setup_cloud.sh` and `tools/lock/world.txt` (shapely 2.2.0), `tools/sources.csv`, `film/assets/SOURCES.csv`, `.gitignore` and `tools/gitignore.txt`.
