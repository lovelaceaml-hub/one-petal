# Paris, ocean, Grand Canyon, plateau: frames 672 to 818 (28.0 to 34.1 s)

**Review update, 26 December 2026.** The first eighteen frames of the Paris reveal now share a smooth curve with the cloud at the end of Giza. Flight 1 turns the lens in the shared world path. The mean brightness step in the 960x540 reveal fell from 56.4 to 8.7 levels. A joined HD review follows. The notes below give the earlier state.

The 1080p motion check is complete. See [the full review](../../../docs/studio/archive/STATUS-HISTORY.md).

## Earlier scene notes

**This is how the scene stood when work paused on 26 December 2026.** The 1080p film was finished and checked after that. Use the lists below only if the scene is rebuilt.

The Grand Canyon is only in the early cuts. Clear goes from Paris over the sea to Liberty Island. Every frame renders. The near walls are merged. The calm cloud passage (724 to 759) and the slower evening (773 to 801) are new, looked at small by the builder only, and wait for a render in HD.

## How to render it, and what was open at the pause
1. One picture: `python film/world/render.py --start 744 --end 745 --size 1920x1080 --out DIR --quality final` (`--end` is not included). The clip of the new parts: the same with `--start 720 --end 802`. Small and quick: `--size 480x270 --quality draft`, about 1.6 s a frame on 4 cores.
2. The first run on a new machine fetches about 1 GB and builds the scene files (3 GB in `cache/`, minutes). Later runs load the canyon in about 16 s. Memory at 4K: 4.4 GB for the tracer (measured at 790).
3. Everything that changes over time stands in `look.py`. A change there needs no new build. Changes in `pc.cpp`, `canyon.py` and `clouds.py`: see `film.py`, which builds tracer and canyon again by itself, but not the clouds: delete `cache/clouds` after a change of the cover in `clouds.py`.

**Open, in this order:**
1. Render 720 to 801 in HD, final, and watch it as a clip. The final code of the two passing clouds was seen as stills and in small only (480x270 every frame, 960x540 ten frames), never at 1920x1080 or 4K and never in motion. Memory and time of `bank()` at 4K are not measured.
2. The shutter over the canyon (`shut` in `look.py`, 4.5 degrees from 32.25 to 33.25 s): never decided, and no longer needed unless the canyon returns to the film.
3. The sky at the top of the picture falls by 8, 9 and 8 levels at 791, 792 and 793, a little over the wanted 7, because the camera turns up there. Curve: `belfast_sunset` in `SK`, keys 32.88 to 33.04.

**Stills in the owner's folder:** nine at 3840x2160, final: 690, 706, 722, 738 from before `7d61e9b`, and 770, 782, 790, 797, 802 from `1fcc748`. The light of 738, 782, 790 and 797 has changed since then, so these four are out of date. No newer 4K stills exist.

What does not look filmed yet stands under "Still not real enough". Command, from the project folder: `python film/world/render.py --start 672 --end 818 --step 1 --size 3840x2160 --out DIR --quality final --threads 4`

## How it is made
- `film.py` is started by `../render.py` in its own process. The first call fetches Embree, Open Image Denoise, 14 scans and 3 sky photographs (CC0, about 1 GB, every file checked against `tools/sources.csv`), compiles `pc.cpp` and builds the scene files in `cache/` (about 3 minutes, 3 GB).
- `pc.cpp` is `../wg/wg.cpp` with additions: water with a wave spectrum, riveted iron, zinc, slate, cut stone, window glass, survey rock with its formations, a visible sun, haze light of its own.
- `look.py` holds light, sky, haze, exposure, shutter and cloud over time.
- `eiffel.py` tower, `city.py` buildings, `land.py` ground, river, bridges, trees, cars, `canyon.py` canyon, plants, ocean, `clouds.py`, `waves.py`.
- `film.py` keeps a fingerprint of `pc.cpp`, `canyon.py` and the files they use, and builds again when one has changed. Changes to the Paris files are not watched: delete `cache/paris/scene.txt` after them.
- `prep_paris.py` and `prep_canyon.py` made the two files in `data/` from the open downloads. They are not needed for a render.

## What is real
- Tower: outer profile measured from the lidar survey, platforms at 57.6, 115.7 and 276 m, top at 324 m. Lattice, belts, arch ornament after photographs. The names on the fascia are left out. No lamps.
- City: 161,000 real outlines with their heights, roof tops from lidar near the tower, real ground plan, trees where the survey sees them. Windows, dormers, chimneys and cars are placed by rule. Churches are plain low roofs, so no spires.
- Canyon: USGS survey near 36.10 N 112.16 W, 1 m near the path, 4 m and 10 m farther out, colour from the NAIP air photograph with its sunlight taken out. **One scene unit stands for 3.6 real metres**, so that the approved path fits between river and rim. The flight looks towards compass 220. No survey was moved or joined with another place. Beyond 13 km the plateau is made by rule.
- **Near walls** (`cliffs()` and `relief()` in `pc.cpp`): the survey has one height for each metre of ground, so a vertical wall holds only a few points. Each steep cell within 520 units of the flight path is cut into pieces of about one to two pixels and pushed out by up to about 5 m: beds of uneven thickness, blocks between upright joints, gaps, small faces, at five sizes from 14 m to 18 cm. Massive limestone gets weaker beds than sandstone and shale. The same function makes the shading, so detail smaller than the mesh continues in the light. It is made by rule, not surveyed. It is built while the scene loads, nothing is stored.
- The survey is roughened: steep ground gets broken faces of a few metres by rule (`carve`), because a survey from above sees walls edge on. Plants stand where the photograph is dark, the low scrub is scattered.
- The end is the real plateau behind the South Rim with juniper and low scrub, not a creosote plain with washes.

## Joins
- 28.0 s (frame 672): plain colour (238, 233, 226), the same as `WHITE` in `../wg/look.py`. Height 892, speed 6507 m/s, heading -17.2 degrees, from `path.py`. The picture is free from frame 678. It comes out over Paris: the short piece of open sea before the city is not shown.
- Frame 730: Paris gives way to the ocean behind a passing cloud (it closes from 724, covers 729 to 731, is open again by 735). Frame 753: the ocean gives way to the canyon behind a second one (closes from 748, covers 751 to 754, gone by 759). The ocean can be read from 735 to 749. The two clouds are `BANKS` and `bank()` in `look.py`: they are laid over the traced picture in scene light, before the film response, and move with it.
- Over the sea the light reads a slower clock (`light()`: 30.40 to 31.36 s of film see the light of 30.72 to 30.93 s), so the sun stays on the horizon. The camera path is unchanged.
- From 32.2 s the evening falls evenly until 33.4 s (`SK`, `JOIN`, `skyw`, `envk`). From `DUSK` on (frame 802) the old curves are used untouched, because Las Vegas is matched to them.
- 33.55 to 33.95 s: the sky has the colours of `join_sky`, taken from `../../vegas/flight.py`, and the glow starts at the plateau's own horizon. Compared with frames 806 and 814 of `../../vegas/flight.py` at 640x360: the sky agrees within about 20 of 255 levels in the rows measured. The land goes dark over the join, because Las Vegas opens on dark ground.
- `path.py` and `spec.py` are unchanged.

## Checked and not checked (25 December 2026)
- Reviewed twice by fresh agents against photographs. First: five stills "nearly", 802 "no". Second: 690, 706, 722, 770 "nearly", 738 and 802 "no". Repairs followed both times. **The last repairs were looked at by the builder only.**
- All 146 frames rendered once at 480x270, draft: none missing, blank or broken. Brightness steps only at the three cloud seams and in the pass under the tower.
- Consecutive frames at 960x540, final: 700 to 709, 736 to 742, 768 to 777, 796 to 803, before the last repairs. After following the motion the canyon is steady (95 percent of the picture changes by less than 6 of 255 levels), the tower less so (10 to 15; two seeds of one frame already differ by 12, so much of it is noise at this small size). Not measured at 4K, and not repeated after the new walls and the shorter shutter.
- Time per 4K final frame on 4 cores: 690 182 s, 706 185 s, 722 430 s, 738 185 s, 770 280 s, 802 103 s, tracing and denoising only. Peak memory 4.05 GB. With the near walls 790 took 183 s and 4.43 GB, and loading the canyon now takes about 16 s once for each run (64 million mesh points), so give one run many canyon frames. The first frame on a new machine also builds the scene. Whole runs of one 4K frame each, loading included, after the new walls: 770 411 s, 782 365 s, 797 162 s, 802 140 s.
- After the new walls 770, 782, 790, 797 and 802 were rendered at 3840x2160, final, and looked at whole and in part at 100 percent by the builder: layered rock, no spikes. Flicker between consecutive frames was left to the coordinator's new render of 742 to 818.
- Clean clone on the same machine, nothing fetched or built before: frames 722, 738 and 802 at 960x540 came out identical to the working copy. The first frame took 128 s with all downloads and the Paris scene, all three 203 s. Not tried on another machine or processor. `tools/setup_cloud.sh` was not run again after shapely was added to its list.
- Cloud passage and evening (26 December 2026): every frame from 723 to 763 and 773 to 803 rendered at 480x270, draft, looked at and measured. Largest step of mean brightness from 725 on: 10 (737 to 738, a near cloud leaves the picture). 722 to 724 rises by 31 a frame, that is the way out from under the tower and unchanged. Sky at the top of the picture from 777 to 802: at most 9 a frame. Frames 718, 720, 722, 723, 764, 773, 802, 803, 810 and 817 differ from before by at most 1 of 255 levels (the tracer was compiled again).
- After the merge with `world-flight`: frames 722 and 802 at 960x540 identical to before. The compiled program with AVX-512 and one built for AVX2 only gave the same picture (722 identical, 802 at most 1 of 255 levels apart), both on the same Intel processor. Not tried on AMD.
- The join with Giza was not seen with the real frame 671 beside it, only the agreed plain colour.

## Still not real enough
1. 690: the large modern buildings at lower left stay plain, with repeated windows.
2. 802: the forest at lower left is very dark.
3. 770: the smooth slope at lower left lacks gullies and boulders; the river is flat, its rapids barely show, a faint line crosses it at the bottom edge.
4. 722 and 706: cars stand too close at the far end of the bridge. The platform's underside shows few beams.
5. 738: the bank of cloud along the horizon is rather even.
6. Tower: no stairs, no lift cabins, no names on the fascia. The halls on the first floor are plain dark glass.

## For the coordinator: the petal in front of the tower, frames 709 to 719
**A small turn of the camera cannot free the view.** Calculated from `path.py`, `spec.py` and the measured outline of the tower, and compared with the rendered frames:
- The petal covers x .42 to .52 at mid height. The tower at that height begins at .46 in frame 709, .37 in 712, .29 in 714, .09 in 717, and from 718 on it is wider than the picture.
- Turning the camera 8 degrees farther to the left clears only frames 709 and 710. Frame 712 would need about 12 degrees, and from about 714 on no small turn helps, because legs and arch fill the width.
- Such a turn has to swing back within about 8 frames to pass through the middle of the arch. That would be seen as a jerk, right at the best moment of the scene. The joins at 672 and 801 would not move.
- From frame 721 the petal lies in front of the arch opening and the sky behind it, without any change.

Advice: leave the camera. The petal is nearer than the tower, so passing in front of it is what a lens would see. If the tower must stay free, only the path or the size of the petal between 29.4 and 30.0 s can do it, and that is the decision of the owner.

## Changed outside this folder
`film/world/render.py` (one block: frames from 672 on go to `pc/film.py`; since the merge with `world-flight` the old Blender code is gone), `tools/setup_cloud.sh` and `tools/lock/world.txt` (shapely 2.2.0), `tools/sources.csv`, `film/assets/SOURCES.csv`, `.gitignore` and `tools/gitignore.txt`.

## For the wg builder
`npy()` in `../wg/wg.cpp` maps a file exactly to its size. Embree reads a few bytes past the end of a vertex buffer, so it can crash when a file ends near a page border. `npy()` in `pc.cpp` maps one more page behind it.

## Lessons
| What happened | Why | What helps |
| --- | --- | --- |
| Near cliffs were soft, with streaks running down | A height map has only a few points on a vertical wall, so every detail is pulled long between them | Real geometry pushed out from the wall, with a pattern in three dimensions. Detail only in the shading disappears on steep ground |
| They stayed soft at 4K even with the new rock | The shutter smeared the nearest rock by about 36 pixels (calculated) | Work out the blur in pixels at the final size before adding detail. The shutter over the canyon is now 4.5 degrees |
| Pale spikes like small spires stood in the wall | The coarser ground poked through the fine one. It lay 7 units lower, the cliff is 40 high | Lower a coarse layer by more than the highest cliff. Colour each layer once to see which one shows |
| Fins along the cliff edge | Teeth of the 1 m raster | Average the heights along the wall, never across it (`comb` in `canyon.py`) |
| A crash at the start | The noise table was filled only after the scene had been read | Build with `-fsanitize=address` once: it named the line in a minute |
| The real canyon did not fit the approved path | 1300 m deep, and the path climbs only 430 | One scene unit stands for 3.6 m, and a search over place, direction and scale found where river, gorge and rim lie under the path. Camera and survey both stay as they are |
| Dark triangles on cliffs and a dark line across the river | An air photograph holds its own shadows, and the computed ones miss them by a few metres | Fit the sun of the photograph, divide the light out, then find and fill the seams. On steep walls take the colour from a wide patch: a photograph from above sees a wall edge on |
| Rock looked like painted stripes | Beds of one thickness, colour only | Give each formation its own colour and strength of bedding, uneven thickness, and real relief in the ground, not only in the shading |
| Clouds glowed on the side turned away from the sun | On the small stand-in globe the sun direction points below the local horizon | Light inside clouds with the sun height the eye expects. Open water needs the same, or it gets no glitter path |
| The ornament of the arch turned into grey ghosts | At this speed the shutter smeared thin level bars | A shorter shutter close to fine ironwork (6.5 degrees). The lattice looked torn before for the same reason |
| A kiosk became an obelisk | Its lidar height was the tree above it | Cap the roof height by the size of the footprint |
| Chimneys floated over a flat roof | Placed by the survey height, not by the roof that was built | Place things on the surface that was made |
| Grey slab in the river | The coarse far ground came through under the fine ground | Lower coarse layers far below fine ones |
| The dusk glow was half as bright as in the next scene | A high plateau hides the lowest, brightest part of the sky | Start the gradient at the horizon that is seen, and compare the join with rendered frames of the neighbour, not with its formula |
| A cut inside a cloud looked like a flash | The cloud opened in one frame | Four frames on each side were still a flash. See the next line |
| The cloud between two sets still flickered: dark, bright, dark, bright, dark in 0.6 s | The camera covers over 300 m from one picture to the next, so a cloud standing in the world shows other lumps in every frame and averages to one flat, bright colour. The set between was on screen for four frames | Let the cloud move with the picture, with billows and holes, over about six frames each way. Give it the brightness of what lies behind it. Measure the mean brightness of every frame: no step over 12 |
| The first moving cloud looked like folded cloth | Noise bent strongly by other noise makes long threads | Billows of several sizes, bent only a little, shaded by the cloud that lies towards the light |
| The sun behind the cloud broke into a small rainbow with a grey disc | The cloud was mixed in after the film response | Mix in scene light, before it, and blur what lies behind the cloud |
| The passing cloud looked different when a clip was rendered in pieces | Mean and spread of its noise came from whichever frame was rendered first | Take them from one fixed piece of the noise (`_norm`). Test one frame alone against the same frame after others |
| Two suns above each other over the sea | The drawn disc went down with the clock, the sun in the sky photograph stayed | Put the disc at the height of the photographed sun |
| A pale strip between sea and clouds | From inside a cloud layer on a small globe a flat ray leaves the layer and enters it again farther out. The second part was not followed | Follow both parts |
| Night fell within nine frames | Several curves changed at the same time while the camera turned up to the sky | Measure the top of the picture frame by frame and fit the curves to an even fall. Raise the sky as a lamp meanwhile, so that rock keeps its colour |
| Two fresh reviews found faults the builder had looked past | One gets used to a picture | Ask for the worst fault first and for places in the picture. Do not tell the reviewer what you think of it |
| The scene would have failed on a new machine | Two libraries lay there from an earlier step | Render from a clean clone and compare the pictures number by number |
| Picture indexes refused further requests | Too many in a short time | Few, slow requests, and stop when asked to. Twelve photographs were enough |

Worked well: open map and lidar data in place of invented buildings, real trees and roof heights with it; measuring the tower from lidar; sky photographs turned so that their own sun stands where ours does.

## How to repeat this for another place
1. Fix place, direction and scale first: lay the approved path over the survey and look where river, walls and rim fall.
2. Fetch survey and air photograph (`prep_canyon.py`), write each file with address, checksum and licence into `tools/sources.csv` and `film/assets/SOURCES.csv`.
3. Take the sunlight out of the photograph, fill the seams of its shadows, take the colour of walls from a wide patch.
4. Build fine, middle and coarse ground, each coarse one far below the finer one. Then near walls, then plants where the photograph is dark.
5. Light, haze, clouds and shutter from `look.py` as functions of film time. Work out blur in pixels.
6. Test small: `python film/world/pc/shot.py west 790:24:900,1500,2300,2160` renders a piece of the 4K picture in about a minute. After a change in `canyon.py` run `python film/world/pc/canyon.py` first (about 45 s), after a change in `pc.cpp` run `build.sh`.
7. Look at 4K at 100 percent beside photographs, at consecutive frames, and at the joins. Then `render.py` in final quality.
8. Before each push `python tools/public_check.py`. Pictures and clips go to the owner's Drive, never into the repository.
9. Bringing stills to the Drive from a cloud session: name them `32.92 s, frame 0790, Grand Canyon walls.png`, put them in one zip, note the sha256 of each. The owner downloads the zip by hand, because a cloud session may not make a release and cannot copy files to their computer. Unpack into the folder of the scene, compare sha256, wait until the Drive has uploaded every file, only then remove the zip. Rendered clips are brought by the coordinator, and only the coordinator puts further files into the film folder.

## Messages
To the coordinator: comments in the pull request of this branch. The owner has allowed them on 25 December 2026. The coordinator decides about merging.

## 4K review

The canyon camera keeps flight 1 and uses a small pitch correction between 32.71 and 33.35 seconds. The new sky follows the same display palette as the Strip. Add the 2.2 degree elevation offset before clamping to the light table. Applying it to the palette itself gives a flat strip near the ridge. Check the skyline in motion at 806 to 814.
