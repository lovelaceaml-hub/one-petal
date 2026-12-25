# Las Vegas from the air, 33.4 to 41.8 s
State: not finished. All frames render. Two independent reviews are done and repaired, the repairs were looked at by the builder only. The five final stills are done. The clip of the whole flight for the check of every frame is rendering, then an outside look follows.
How it was set up, how it works and how to do it again: [HOWTO.md](HOWTO.md).

## Command
`python film/vegas/render.py --start F0 --end F1 --step K --size WxH --out DIR --quality draft|final --threads N`, as before. render.py calls `strip/strip.py` for every frame before 41.8 s. The first run on a machine makes `strip/cache/` in about one minute.
`strip.py --crop x0,x1,y0,y1` renders a part of a frame, for tests.

## Files
- `town.py` the city as arrays. `shine.py` lamps, traffic, light map, the sources drawn as streaks. `plants.py` trees, palms, lamp posts. `scene_strip.py` materials and the Blender scene. `strip.py` the frames.
- `data/` prepared open data, 90 MB. `prep/run.sh` makes it again, not needed to render. The steps are listed in HOWTO.md. The run from start to end in a new folder is being tested.

## Changed outside this folder
- `film/vegas/render.py`: one line, the flight now comes from `strip/strip.py` and gets `--quality`.
- `film/assets/SOURCES.csv`: lines for `vegas/strip/data/`.

## Measured
Final quality, 3840x2160, 28 samples, 4 cores, one frame alone after the city is made:

| Frame | Seconds | Peak memory |
| --- | --- | --- |
| 826 | 399 | 10.22 GB |
| 850 | 417 | 9.88 GB |
| 906 | 336 | 6.34 GB |
| 962 | 330 | 5.40 GB |
| 1002 | 331 | 5.12 GB |

After that the walls were grouped in eight directions instead of four, which loads 10 to 12 percent fewer faces in the early frames and leaves the picture the same. Measured at 3840x2160 with only 2 samples: frame 802, the heaviest, 9.75 GB, and 826 9.69 GB. Making the city once per machine: about 55 s.

## Reviews
1. First review: 826, 850 and 906 failed. Ground too bright and brown, no real highlights, all rooms alike, no haze on the ranges. All repaired.
2. Second review: 906 and 962 passed. 826, 850 and 1002 failed. Hotels without cornices or lit ground at their feet, a melted roof and a solid band of light at 1002, a black lake, a sign in the form of a T. All repaired, nobody but the builder has judged the result.
3. Third look, by someone who had not seen the work, at the five 3840x2160 stills: 906 and 962 passed. 826, 850 and 1002 failed. Rooms were far too bright and alike, so towers dissolved into dashes. Light strips on the hotels were bent. The rest of a bell tower looked like a steeple. A green tower beside red tail lamps. A sagging pale roof and flat windows at 1002. Repaired: see the lessons below. The new stills are rendering and will be judged again.
Consecutive final frames at 960x540 looked at: 842 to 851, 850 to 859, 930 to 939, 984 to 993. No flicker or popping seen. The join to the church (994 to 1008) was looked at in draft quality, the join to the world scene only from this side.

## What is still not real enough
- Low roofs and drives of the resorts are plainer than the real ones, which are full of plant, canopies and signs.
- Dark glass towers at 826 show mostly their lit rooms and little of the wall.
- The ranges are smooth at 100 percent (50 m survey).
- Fronts are types with true size and plan, not copies of each building.

## True and changed on purpose
Plans, heights, roof levels, streets, trees, yard walls, water and ranges are the real ones (lidar 2022, map data of December 2026, air photographs of May 2024). Left out or changed: the observation sphere, the half size iron tower, the painted globe, statues, all names and logos. Two hotel towers whose plan reads as a sign from above lost one and two wings. Colours of fronts, lit rooms, traffic and lamp colours are invented after photographs.
The dark crest at 33.4 to 34.2 s does not exist at that place. It belongs to the approved join with the world scene and is kept.

## Notes for the coordinator
- `python tools/data.py get vegas` stops here because GitHub releases cannot be read from this machine. `python film/vegas/fetch.py` loaded the same scans.
- The church scene should start at about .15 (amb) at 41.5 to 41.8 s. This part ends at .20.

## Lessons
| What happened | Why | What helps |
| --- | --- | --- |
| A whole city became real within a day | Free lidar, building outlines and air photographs fit together | Take shape from the survey first. Invent only light and colour |
| Flat roofs with steps came out melted | They were taken for curved roofs | Cut roofs into levels, give each level a straight outline, keep the scan surface only for low curved roofs |
| Everything looked like a dull day with lamps | The ground was as bright as the sky | Measure pictures against photographs: middle level of the ground about 30 to 45 of 255, a few tenths of a percent above 240 |
| A mast and dark slabs stood in front of hotels | Trees measured up to 152 m high, because walls leaked into the tree scan | Look at the largest values of every measured list |
| A solid white band at the horizon | Outside the modelled area nothing hid the lamps | Give each far lamp its own angle from which it is seen |
| The lake was black | The filled ground lay above the water | Press the ground down under mapped water |
| A seam in the cloud | The noise picture repeated one pixel early | Test the join of every repeating picture with numbers |
| Memory over 10 GB. Smaller picture parts saved only 0.5 GB | The city itself was the load, not the picture | One mesh for each square and each of eight directions, and load only what the camera can see |
| Two heavy jobs at once were killed | One frame of this scene takes most of the memory | One render at a time. Test from a copy of the folder, so the code can change meanwhile |
| A preparation script could no longer run from nothing | Its download line was lost when it was copied from the work folder | Keep the scripts in the project from the start, with one file that runs all steps in order |
| Towers looked like a swarm of gold dashes | A few rooms were up to eighty times as bright as the others, and glass showed only a dark room | Many quiet rooms, no blazing ones. Coated glass mirrors the sky by a third. Flood light drowns the rooms behind it |
| A flat roof looked like a cloth | Trees and gaps at its edge bent the scan, so it was taken for a curved roof. True for 545 roofs | If the middle half of all heights lies within 0.7 m the roof is flat: one level, straight walls |
| A steeple stood in front of a hotel | A tower that had been cut away left 96 m high points on a 15 m roof | Take away narrow peaks from measured roofs |
| Painted windows repeated on every short wall | Each wall began the pattern again | Give every wall its own part of the pattern and only whole windows |
| The builder had looked at these stills and found them good | After many hours one sees what was meant, not what is there | Someone new judges every final still, before the clip is rendered |
