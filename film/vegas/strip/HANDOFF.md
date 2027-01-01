# Las Vegas from the air, 33.4 to 41.8 s

The 1080p flight from the canyon through the Strip and up to the church has been checked in motion. The lower left glass at 826 and 850 shows broken reflections moving with the camera. The transition at 996 to 1004 keeps the moving traffic and the increasing light. See [the measurements](../../../docs/studio/archive/STATUS-HISTORY.md).

## Earlier aerial review

**This is how the scene stood when work paused on 26 December 2026.** The 1080p film was finished and checked after that. Use the lists below only if the scene is rebuilt.

The code is complete and every frame can be rendered.
How it was set up, how it works and how to do it again: [HOWTO.md](HOWTO.md).

## Open at the pause
1. **An outside look at 850 and 826 with the crooked glass** (commit 496792e). Give it to someone who has not seen the work. The fifth review passed 826, 906, 962 and 1002 and failed 850, only for its lower left quarter (x 0 to 1200, y 1600 to 2160 of 3840x2160): pale columns, the mirror images of lit hotels in flat glass. They are now broken up, but a faint column is left at about x 60, y 1950 and x 320, y 1770. If it still fails: `m_glass` in `scene_strip.py`, the size of `tilt` (.20), `Roughness` (.16) and the mirror strength (.30 to .46).
2. **The clip.** Frames 802 to 1011 at 960x540, final quality, do not exist yet for this light and glass. Render, then `python film/vegas/strip/check_motion.py FOLDER`, look at each place it names, and play it at normal speed. Look above all at: the join to the world scene 802 to 823, the glow at the horizon 826 to 845 (if it flares up, stretch it over twice as many frames, table `SKY_K` in `strip.py`. If it reads as the camera tilting to the light, leave it), the crossing at 858, the join to the church 990 to 1010.
3. **The join to the church** needs one line in the church's own code, which its builder makes: in `film/vegas/hd/shot.py` the light becomes `mix(.42, 1., smooth(t, 41.6, 44.4))`. See "The light" below. On 26 December main still has the old line `mix(.075, 1., smooth(t, 41.2, 43.9))`. Until it changes, the ground jumps in brightness at the join.
4. **The data script from nothing.** `prep/run.sh` ran in a new folder through all `overture_*` steps and `lidar_index`. The steps from `lidar_wide` on were run one by one while building, never in one go in a new folder. Run it when no render runs (up to 16 GB memory, 12 GB disk).
5. Pictures and clip into the film folder of the owner's drive, see step 4 of chapter 8 in HOWTO.md. Nothing has been put there yet. Then `DONE:` in the pull request.

## Stills
3840x2160, final quality, 28 samples. They were given to the owner in the chat of this scene, they are not in Git. Any of them can be made again with the command below.

| Frame | Code | Looked at |
| --- | --- | --- |
| 826, 850, 962, 1002 | 496792e, the newest | By the builder only. The versions of ec25d1f went to the fifth outside look: all passed but 850 |
| 906 | ec25d1f, before the crooked glass | Fifth outside look, passed. To be made once more, so that all five have the same glass |

## Command
`python film/vegas/render.py --start F0 --end F1 --step K --size WxH --out DIR --quality draft|final --threads N`, as before. render.py calls `strip/strip.py` for every frame before 41.8 s. The first run on a machine makes `strip/cache/` in about one minute.
One picture: `python film/vegas/render.py --start 850 --end 851 --step 1 --size 3840x2160 --out OUT --quality final --threads 4`, 6 to 7 minutes.
The clip: `python film/vegas/render.py --start 802 --end 1012 --step 1 --size 960x540 --out OUT --quality final --threads 4`. Never timed as a whole.
`strip.py --crop x0,x1,y0,y1` renders a part of a frame, for tests, 1 to 2 minutes. A large crop can need more memory than the whole frame, because it is not cut into tiles.

## Files
- `town.py` the city as arrays. `shine.py` lamps, traffic, light map, the sources drawn as streaks. `plants.py` trees, palms, lamp posts. `scene_strip.py` materials and the Blender scene. `strip.py` the frames.
- `check_motion.py` finds frames that jump.
- `data/` prepared open data, 90 MB. `prep/run.sh` makes it again, not needed to render. The steps are listed in HOWTO.md. The run from start to end in a new folder is only partly tested, see Open.

## Changed outside this folder
- `film/vegas/render.py`: one line, the flight now comes from `strip/strip.py` and gets `--quality`.
- `film/assets/SOURCES.csv`: lines for `vegas/strip/data/`.

## Measured
Final quality, 3840x2160, 28 samples, 4 cores:

| Frame | Seconds | Peak memory | Code |
| --- | --- | --- | --- |
| 826 | 361 | 9.53 GB | 496792e |
| 850 | 418 | 9.37 GB | 496792e |
| 906 | 374 | 6.26 GB | ec25d1f |
| 962 | 624, half the cores | 5.31 GB | 496792e |
| 1002 | 626, half the cores | 5.08 GB | 496792e |

962 and 1002 ran side by side with 2 threads each. Frame 802, the heaviest, 9.75 GB, measured earlier with only 2 samples. One render at a time for early frames. Making the city once per machine: about 55 s.

## Reviews
1. First review: 826, 850 and 906 failed. Ground too bright and brown, no real highlights, all rooms alike, no haze on the ranges. All repaired.
2. Second review: 906 and 962 passed. 826, 850 and 1002 failed. Hotels without cornices or lit ground at their feet, a melted roof and a solid band of light at 1002, a black lake, a sign in the form of a T. All repaired, nobody but the builder has judged the result.
3. Third look, by someone who had not seen the work, at the five 3840x2160 stills: 906 and 962 passed. 826, 850 and 1002 failed. Rooms were far too bright and alike, so towers dissolved into dashes. Light strips on the hotels were bent. The rest of a bell tower looked like a steeple. A green tower beside red tail lamps. A sagging pale roof and flat windows at 1002. Repaired: see the lessons below. The new stills are rendering and will be judged again.
4. Fourth look: 906, 962 and 1002 passed, 826 narrowly failed, 850 failed. Roof lights crossed in an X, flood light was blotchy, the haze and the sky changed too fast. Repaired in aa70034, 2eea59a and ec25d1f.
5. Fifth look, by someone new: 826 (narrowly), 906, 962 and 1002 passed, 850 failed for its lower left quarter. No house rule broken. Repaired in 496792e, not judged again. Smaller remarks left as they are: far roads look wavy (true relief of the survey, 3.5 m, seen at a very flat angle), two equal pink screens at 850 (x 1740, y 1988 and x 1927, y 2040), nearest hotels at 826 are plain, equal rows of lamps at 906, a wedge shaped building at 962 (its real plan).

Consecutive final frames at 960x540 looked at, all before the newest light and glass: 842 to 851, 850 to 859, 930 to 939, 984 to 993. No flicker or popping seen. The join to the church (994 to 1008) was looked at in draft quality, the join to the world scene only from this side.

## What is still not real enough
- Low roofs and drives of the resorts are plainer than the real ones, which are full of plant, canopies and signs.
- Dark glass towers at 826 show mostly their lit rooms and little of the wall.
- The ranges are smooth at 100 percent (50 m survey).
- Fronts are types with true size and plan, not copies of each building.

## True and changed on purpose
Plans, heights, roof levels, streets, trees, yard walls, water and ranges are the real ones (lidar 2022, map data of December 2026, air photographs of May 2024). Left out or changed: the observation sphere, the half size iron tower, the painted globe, statues, all names and logos. Two hotel towers whose plan reads as a sign from above lost one and two wings. Colours of fronts, lit rooms, traffic and lamp colours are invented after photographs.
The dark crest at 33.4 to 34.2 s does not exist at that place. It belongs to the approved join with the world scene and is kept.

## The light, as agreed with the coordinator
- `amb(t)`: .25 at frame 850, .40 at 906, .42 from 936 to the church. It no longer sinks. The church starts at .42 and rises to 1 between 41.6 and 44.4 s.
- The top of the sky (upper 7 percent, red, 0 to 255) rises evenly: 32 at 817, 39 at 826, 57 at 850, 73 at 874, 93 at 898, about 119 at 936, never more than 22 a second. Table `SKY_F`, `SKY_K`.
- Haze and street colour change from 37.8 to 41.8 s.
- Measured in small drafts at frame 1003, this side against the church: top of the sky 158 and 158, lower sky 195 and 195, ground 37 and 40. The mixed frames 996 to 1010 are not checked at final quality.

## Notes for the coordinator
- `python tools/data.py get vegas` stops here because GitHub releases cannot be read from this machine. `python film/vegas/fetch.py` loaded the same scans.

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
| Pale columns stood in dark towers, another tower seemed transparent | Perfectly flat glass mirrors a lit hotel as one clean picture | Tilt every pane a little at random and make the glass a little rough |
| Two copies of one render ran at once | A background command ended with `&`, so the first went on unseen | Let the tool put it in the background, and look at the running programs before a new start |

## 4K review

The horizon band now rolls with the lens. The church approach uses the same road geometry and the same cars until frame 1027. Plan traffic through 43 seconds including the shutter, so car lights stay on their own lanes. The shared road lights are gradually hidden by the church neighbourhood.
