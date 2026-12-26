# How a real city at dusk was made, and how to do it again

This describes the flight over Las Vegas. The same steps work for any place in the USA with public lidar. Elsewhere the building outlines and streets are the same source, only the height data differs.

## 1. The idea
Take every shape from open survey data: ground, roofs, streets, trees, walls, water, ranges. Invent only what no survey holds: light, traffic, colours of fronts, who is at home. Judge every picture beside real photographs of the same place at the same time of day.

## 2. Set up a machine
Linux, Python 3.13, 4 cores, 16 GB memory.
```
bash tools/setup_cloud.sh vegas
python film/vegas/fetch.py
```
`python tools/data.py get vegas` does the second step from the store at GitHub, where that can be read.

## 3. Render
```
python film/vegas/render.py --start 850 --end 851 --step 1 --size 3840x2160 --out OUT --quality final --threads 4
python film/vegas/strip/strip.py --start 850 --end 851 --size 3840x2160 --crop .36,.72,.42,.80 --out OUT      # a part of a frame
```
- The first run makes `strip/cache/` (about 60 s): the city as meshes and the map of lamp light on the ground. It is made again when `town.py` or `shine.py` is newer.
- One render at a time. A 4K frame over the hotels takes most of a 16 GB machine.
- For long renders copy `film/vegas` and `film/spec.py` to another folder, link `film/assets` beside it and start from there. Then the code can change while it runs. Update the date of `cache/city.done` in the copy.

## 4. Make the data again
```
ONE_PETAL_WORK=/some/folder bash film/vegas/strip/prep/run.sh
```
It loads about 4 GB and writes `film/vegas/strip/data/` (90 MB). The steps, in this order, with the reason:

| Step | Script | What it does |
| --- | --- | --- |
| Map | `overture.py`, `local.py` | Outlines, streets, water and lamps from Overture Maps, then in metres round the church |
| Lidar | `lidar_index.py`, `lidar.py`, `raster.py` | Point clouds from the public USGS archive, laid on a grid: 1 m everywhere, 0.5 m along the flight. Ground and height above ground |
| Photograph | `naip.py` | Air photograph with infrared, 0.6 m |
| Ranges | `mountains.py`, `mountains_join.py` | Heights and colour out to 50 km |
| Roof levels | `levels.py` | Cuts each roof into flat levels. Lifts towers whose roof points are missing. Here buildings are changed on purpose (house rules) |
| Outlines | `house.py`, `outline.py`, `bigfar.py` | Small houses become up to four boxes with a pitched roof. Large ones get straight walls along their main direction |
| Trees | `trees.py` | Single trees with height and crown, palms apart |
| Ground colour | `sun.py`, `ground.py` | Lifts the shadows of midday out of the photograph and wipes cars and leaning towers off |
| Streets | `roads.py` | Lanes for traffic, paint, lamps, signals, parking rows |
| Small things | `yards.py`, `lakes.py` | Block walls between yards, open water |
| Pack | `pack.py` | Small files for Git. Write their new sha256 into `film/assets/SOURCES.csv` |

For another place change: the box and the centre in `common.py`, `lidar_index.py`, `lidar.py`, `naip.py` and `mountains.py`, the name of the lidar project, the boxes in `run.sh`, the table `LOOK` in `town.py`, and the hand made changes in `levels.py`.

## 5. The program
| File | What is in it |
| --- | --- |
| `town.py` | The city as arrays. `LOOK`: how the known towers look (colour, kind of front, size of a room, share of lit rooms, flood light). `fronts`: walls with modelled windows. `weld`: squares of 750 m, walls apart by eight directions |
| `shine.py` | Lamps, the light map (inverse square law, one kernel for each height of lamp), traffic, small sources, and drawing them as streaks along their true path |
| `plants.py` | Trees, palms, lamp posts |
| `scene_strip.py` | Materials and the Blender scene. `m_glass`: a room behind each window. `show`: loads only what the frame can see |
| `strip.py` | Light over time, sky and cloud, one frame |

Sky, lens and film curve are those of the church scene as it was on 25 December (`shared/scene.py`, a copy, see `shared/README.md`), so both parts meet.

## 6. What decides the look
All in `strip.py` unless named.
| Setting | Now | Effect |
| --- | --- | --- |
| `amb(t)` | .25 at 850, .42 from 936 on | Light of the sky on the ground. The most important number. Too high looks like a dull day |
| factor in `SKY` | .60 to 1 | How bright the sky itself looks against the ground |
| `POOL` | .16 | Street light on the ground |
| `CITY` | .85 | Rooms, shops, signs |
| `POINT` | .0135 | The lamps themselves. They must reach white |
| air in `Mt.finish` | 15 km, blue | Depth. Ranges without it look like cardboard |
| `tame` | saturation .62, value .50 | Colour of the air photograph under evening light |
| share of lit rooms in `LOOK` | about a third | Most rooms are dim behind curtains, few are bright |

Measure ground and lights against photographs, from the ranges down: middle level 30 to 45 of 255, blue not below red, 99.9 of 100 pixels below about 245, and a few in a thousand above 240.

## 7. The way to a good picture
1. Collect real photographs of the same place and hour, outside the project. Only look at them.
2. Get the whole route running in small size before any detail.
3. Look at crops at 100 percent beside the photographs. Write down the worst fault, repair it, look again.
4. Let someone who did not build it judge the stills, with numbers. Do that again after the repairs.
5. Look at 10 or more consecutive frames in several places. `check_motion.py FOLDER` follows the movement and names the frames that jump.
6. Check both joins through `render.py`.
7. Measure time and memory of a full 4K frame.

## 8. Handing over
1. `PRIVATE_WORDS=... python tools/public_check.py` must say 0 problems. Look at its lists.
2. Push to the branch of the scene, with `HANDOFF.md` up to date in the same push.
3. Write to the coordinator in the pull request (`QUESTION:`, `BLOCKED:`, `DONE:`, `NOTE:`). The coordinator merges.
4. Pictures and clips do not go into Git. A cloud session may not make releases, so they go as a package (zip) to the owner by hand, and from the download into the film folder of their private drive. One folder for each scene, named like `Las Vegas from the air (33.4 to 41.8 s)`, files like `35.42 s, frame 0850, Las Vegas Strip.png`. Compare the sha256 on both sides, then delete the temporary copies.
