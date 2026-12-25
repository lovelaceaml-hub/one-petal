# Las Vegas from the air, 33.4 to 41.8 s

State: NOT FINISHED. The whole route renders and looks real in the frames looked at. Final 4K stills are being made, then an independent review and the check of consecutive frames.

## Command
`python film/vegas/render.py --start F0 --end F1 --step K --size WxH --out DIR --quality draft|final --threads N`, as before. render.py calls `strip/strip.py` for every frame before 41.8 s. The first run on a machine makes `strip/cache/` in about one minute.
`strip.py --crop x0,x1,y0,y1` renders a part of a frame, for tests.

## Files
- `town.py` the city as arrays. `shine.py` lamps, traffic, light map, the sources drawn as streaks. `plants.py` trees, palms, lamp posts. `scene_strip.py` materials and the Blender scene. `strip.py` the frames.
- `data/` prepared open data, 90 MB. `prep/` how it was made, not needed to render. Order: overture, lidar_index, lidar (boxes in the notes below), naip, mountains, raster, local, levels, house, outline, trees, bigfar, ground, roads, yards, lakes, mountains_join, pack. The work folder is ONE_PETAL_WORK. It needs duckdb, rasterio, laspy with lazrs, shapely, mapbox_earcut.
- lidar.py arguments: `-3500 -7000 9200 3500 1 0 10 WORK/lid1m.npz`, `4300 -6600 7700 800 .5 0 11 WORK/strip.npz`, `-900 -1400 4300 800 .5 0 11 WORK/sahara.npz`.

## Changed outside this folder
- `film/vegas/render.py`: one line, the flight now comes from `strip/strip.py` and gets `--quality`.
- `film/assets/SOURCES.csv`: lines for `vegas/strip/data/`.

## Measured
4K final frame on 4 cores: 372 s, peak 10.9 GB (frame 850). The goal for memory is 10 GB, so this is a little above.

## True and changed on purpose
Plans, heights, roof levels, streets, trees, yard walls, water and ranges are the real ones (lidar 2022, map data of December 2026, air photographs of May 2024). Left out or changed: the observation sphere, the half size iron tower, the painted globe, statues, all names and logos. Two hotel towers whose plan reads as a sign from above lost one and two wings. Colours of fronts, lit rooms, traffic and lamp colours are invented after photographs.
The dark crest at 33.4 to 34.2 s does not exist at that place. It belongs to the approved join with the world scene and is kept.

## Notes for the coordinator
- `python tools/data.py get vegas` stops here because GitHub releases cannot be read from this machine. `python film/vegas/fetch.py` loaded the same scans.
- The church scene is much darker at 41.5 to 41.8 s (amb .078) than the city before it and than itself at 43.9 s. This part sinks toward it, so there is a short dip of light. If the church builder starts at about .15, the dip gets smaller.
