# Lower Hudson | Journey

[Journey outline](../README.md) · [Latest lighting](#late-city-lighting) · [Reference views](#reference-index) · [Restore](#recovery-and-setup) · [Blender](#blender-build-and-edits) · [Render](#render-and-finish) · [Artist checks](#artist-checks-and-illustration-crops) · [Probes](#shot-probes-and-render-cost)

This is a refinement of the [West lens and waterfront](../../west/README.md), built over the [approved Lower Manhattan survey](../../harbor/README.md). Keep both prior generations. The scene clock is film frames at 24 fps in local east, north, up metres. The deliverable is the original 1920 by 1080 film. Small samples here are look tests only.

## What changed in this iteration

1. Inspected the prior master in motion and as nine independent test frames. The prior Liberty view lost the far shore. The original city set stopped east of the statue. After the swing, similarly sized points of window light obscured the difference between curved glass, granite and the tapered tower. No old triangles occupied the mapped ferry terminal.
2. Used a [Google-hosted map of Lower Manhattan](https://www.google.com/maps/d/thumbnail?mid=14Ah2ACc-OZodEFtND3b-8xJAmU4), the [marina photograph](https://www.dockwalk.com/superports/north-cove-marina-at-brookfield-place--319) and the public views below for proportions and light hierarchy. [Open the cove on Google Maps](https://www.google.com/maps/@40.7136,-74.0163,17z) to recheck the footprint. Live map interaction was unavailable in this workspace. The film uses geometry and shaders. No maps, screenshots, watermarks or photographs are projected into the scene.
3. Recovered the western shore using a small numerical shape extract. The municipal Manhattan data and the original distributed tower meshes stay untouched. This includes their original source acknowledgments.
4. Preserved the tracked camera and shutter timing. The moving ferry, splash, glazing location, foreground petal and east-to-west voice use the same clock. The journey's glass matte remains in alpha from frame 1660. The last two alpha frames must be opaque.
5. Built seven additional Blender meshes for the two shores. Matched the large window openings and mullions to the west-facing wall used for the transition. The opposing bank and river appear again in the moving reflection.
6. Found a roof apparently floating east of Ellis Island in the first test. Traced the pixel into the 3D scene, identified the source footprint and excluded western building extrusions over open water. Added a regression check for this patch.
7. Reduced the hot upper lights on One World Trade Center, cooled the copper roof edges, varied groups of neighboring rooms and added a warm low haze on the distant shore. The window through which the camera flies has a subtle second seal and a reflective coating.
8. Refined the late city lighting after a second comparison against the blue-hour marina and daytime waterfront references. The [final lighting settings](#late-city-lighting) affect the Manhattan approach only. Reuse the approved Atlantic and island prints.

## Late city lighting

**2026-12-28, OP.journey.harbor.lens.v04.** The bent warm reflection in the curved tower and the distinct blue triangular elevation of One World Trade Center are the visual anchors. The daylight view shows a stronger difference between the sunlit wall and the shaded return than the previous lighting pass. The film takes place at night, so use the photograph to judge the arrangement and variation of light across adjoining facades. Do not match the daylight exposure.

The 1120 × 630 eight-sample study at frames 1558, 1643 and 1660 used the full adjustment. The blue facet became legible but masked too many room lights. At frame 1643 the lower atrium mean luma fell from 171 to 127 on an 8-bit scale, which exposed the shadow between its bright lobby and cool roof. For the production settings use **72 percent** of the window adjustment and **80 percent** of the Winter Garden and Oculus adjustment. The measurements describe the full study against downsampled previous plates. They are separate from the production images.

[patina.hpp](patina.hpp) declares these weights as `windows` and `landmarks`. In `pane`, the wall normal and reflected direction drive the highlight. The room and tenancy indices remain fixed to the glass. Retain the cooler ID 28 center, stronger contrast on the returned planes of IDs 25 and 26 and a bowed amber highlight on ID 101. `garden` acts on the actual curved ID 295 glazing. `station` shades the two fans of the existing ID 414 ribs in the plaza mesh. All three changes are applied before atmospheric perspective and lens integration. No objects, camera animation or frame masks were added.

`amount` uses two smoothstep gates evaluated at each shutter sample. It rises from frame 1536 to 1563, holds through 1652 and falls to zero at 1681. Use the same weights on direct and reflected facade hits. Evaluate the comparison on a frame strictly outside both gates, since half of a shutter can cross a key. At 1643 inspect the station in (1110, 824) to (1240, 900) along with the adjacent warm vaulted roof. The white structure is distant and partly hidden by the surrounding buildings. Its ribs can have less than a pixel of coverage.

The original island worker used the v03 library. The city worker uses the newly compiled `river.so`. Preserve the island frames through 1535. Force fresh plates from 1536 through 1681 inclusive. Previous review files in this range have the earlier lighting and the recovery writer skips files it finds. For a complete fresh build the v04 source can cover both ranges because the change is inactive outside them.

The same camera was tested against both binaries at 128 × 72 with eight samples. All 27,648 RGB values matched at 1535, and all 36,864 RGBA values matched at 1682. The maximum difference was zero in both cases. These small tests verify the transition gates. Recheck the assembled sequence around the two joins at full size.

## Reference index

| View | What to retain |
|---|---|
| [Blue hour from across the Hudson](https://www.etsy.com/listing/1390062973/lower-manhattan-new-york-city-skyline) | Warm curved glass left of the central spire. Mismatched office bands and sparse residential lights. A coherent, bright shore with broken reflections. |
| [Architect of One World Trade Center](https://www.som.com/projects/one-world-trade-center/) | Tapered facets, repeating glass modules, two broad luminous upper levels and a narrow mast. |
| [World Financial Center architects](https://www.adamson-associates.com/project/world-financial-center/) and [Brookfield Place](https://pcparch.com/work/brookfield-place) | Granite piers and mullions, setbacks and individual crowns around a public basin. |
| [Winter Garden study](https://culturenow.org/site/world-financial-center) | Steel radial structure, separate bays and a curved vault. |
| [Ferry operator](https://www.nywaterway.com/worldfinancialcenterterminal.aspx) and [terminal lighting design](https://www.renfrodesign.com/page/battery-park-city-ferry-terminal) | Peaked canopy panels, oblique braces, pale diffused surface, dark fenders, clear glazed gangways. No sign graphics. |
| [Jersey waterfront from the eastern shore](https://commons.wikimedia.org/wiki/File:Sunset_over_NewYork_from_Brookfield_Place.jpg) | Staggered tall silhouettes, a low dark strip of land and reflected warm window bands. |
| [Liberty State Park master plan](https://www.wxystudio.com/projects/liberty_state_park_master_plan/) and [island crossing aerial](https://unsplash.com/photos/an-island-in-the-middle-of-a-body-of-water-with-a-city-in-the-background-xqwQADOeeXw) | Keep the river lawns open, trace the service paths and place the densest canopy inland. Preserve the visible sky between the far buildings. |
| [Ellis Island service crossing](https://www.govinfo.gov/content/pkg/GOVPUB-I29-PURL-LPS122113/pdf/GOVPUB-I29-PURL-LPS122113.pdf#page=100) | Low, narrow crossing from the park, a deck on piles. Match its direction to shore and island. |
| [OpenFreeMap](https://openfreemap.org/) · © [OpenMapTiles](https://openmaptiles.org/) · © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0 | Public building outlines and available elevations, coast, woods and pier references. Keep attribution with this build. |

## Survey recovery

Use the saved `nyc/survey.zip` in the private source package. It contains only projected outlines, feature classes, numeric heights, credits and the hashes of the 22 original vector tiles. Its shape payload SHA-256 is `36f61e268edaaef54284af4b7504909ae9203d1e62dec7e498fd5405e879369e`. To reproduce the capture if the named public tile release still exists, use [survey.py](survey.py) in the regular Python environment with mapbox-vector-tile 2.3.0, protobuf 6.33.6, pyclipper 1.4.0 and Shapely 2.1.2. Regenerate in a fresh scratch folder and verify the digest before using it. Keep the original capture for reproducibility across dataset updates.

## Recovery and setup

Work from the repository root. Set `ONE_PETAL_WORK` to a fresh private working directory outside the source tree. The opening, petal, voice, city, TV and Strip are independent assets. Preserve the original packages and the licensed attribution text with the archive.

1. Follow [West city recovery](../../west/README.md#private-city-recovery) for the exact city subset. The original [harbor guide](../../harbor/README.md) explains the data and geometry conventions. Journey uses the later West city digest below. Use the West flight layers and [Liberty insert](../liberty/HANDOFF.md) for this cut.
2. Restore `nyc/survey.zip`. For a direct render, restore `nyc/cove.npz` and keep `nyc/cove.blend` for future edits. The three checked files total 41,534,461 bytes. A round trip requires a separate output file of about 15.1 MB. Never regenerate into the only copy of the source set.
3. Place Embree 4.4.0 under `stage/film/world/ext/embree` in the work directory. The C++17 compiler uses the matching `include` and `lib` directories, TBB and x86-64-v3. The checked compiler was g++ 14.2.0. Place the two terrestrial sky archives under `stage/film/world/pc/cache`. Pass `--stage` to select another staging root. The module imports the work environment at startup.
4. In both Python environments add the repository and its film directory to the import path. Keep the Blender and regular Python package directories separate.

```sh
export PYTHONPATH="$PWD/film:$PWD${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export COVE="$ONE_PETAL_WORK/nyc"
```

| Work-relative input | Checked SHA-256 |
| --- | --- |
| `ny/city.npz` | `18a29f2c3c1e4d120404c89323628aba87c8042355c3d87cbe0ff55aee8e69af` |
| `ny/ferry.npz` | `fbdbc47de2bbfdaf41915eea44dbe0f62dca4dd557230f56c2cd88a0122af0bf` |
| `ny/plaza.npz` | `76ca5f449d9f060a7e8dbc1887a1fb440bb2b149aa81fa8937b97cdaf1cb1e22` |
| `liberty/journey.npz` | `7e7075591cf83e3674dd0a06f540dab31a6251ccbfdf0dde1d1d9f1813f56132` |
| `liberty/garden.npz` | `b40970773bb9b660a9340c10b316a893c3fff3a35ccf3bd62404315a56683ec8` |
| `stage/film/world/pc/cache/sky_industrial_sunset_02.npz` | `56e07774e0936cf762fe8e594ced8bc35746116614794e919adcd5d5e7b41b29` |
| `stage/film/world/pc/cache/sky_belfast_sunset.npz` | `17803d86b23140cbf4007db83d1e93fd39bdb908dd599464710999822b3bc3ed` |

## Blender build and edits

The checked source environment used Python 3.13, Blender 5.3.1 through bpy, NumPy 2.5.5, SciPy 1.18.1, Shapely 2.1.2 and OpenCV 5.1.0. Set `BLENDER_PYTHON` to that interpreter. Bind it to a single available CPU during source preparation if the host is shared.

1. To rebuild from the shape extract and authorized city, run the following command once in a fresh directory containing those inputs. Skip this step when restoring an existing insert.

```sh
"$BLENDER_PYTHON" film/heart/journey/harbor/cove.py
```

2. Inspect the saved Blender source in solid view with vertex color. At frame 1462 look at the park behind the position of the figure. At 1558 use the pier at the left and spire as guides. At 1643 inspect the tower edges, opposite roof caps and glazed atrium. At 1689 inspect the metal returns. The file contains the keyed 24 fps camera and exterior insert. It omits the other approved meshes and the production lighting. Expect isolated ribbons and profiles in this view. Their positions fit the occupied city in the combined render.
3. To keep an edit, save the adjusted source under a distinct name. Preserve the face attributes `harbor_m`, `harbor_id`, `harbor_glow`, `harbor_r`, `harbor_g` and `harbor_b`, and the point attributes `bay` and `floor`. Vertex color is an inspection aid. Shading uses the face values and local coordinates. Hidden render objects drop out of the evaluation. New meshes need the same attributes. Changing the Blender preview camera does not change the final lens. Use the [West camera](../../west/harbor.py) for camera revisions and recheck the petal, joins and glass.
4. Use this optional command only in the fresh edit directory. It replaces its local `nyc/cove.npz` by evaluating the saved insert.

```sh
"$BLENDER_PYTHON" film/heart/journey/harbor/cove.py --export "$EDITED_INSERT"
```

5. Verify the default source by reopening the file, checking eight camera keys, re-exporting into a fresh file and comparing every field. To compare a modified source, substitute the file used in step 4 in the `--open` argument. For a geometry-only check in regular Python skip both optional arguments.

```sh
"$BLENDER_PYTHON" film/heart/journey/harbor/geometry.py "$COVE" \
  --open "$COVE/cove.blend" --roundtrip "$COVE/verify/cove.npz"
```

The geometry check validates finite values, unit normals, winding, indices, arrays, source credits, alignment and camera framing. The recorded source evaluation produced 792,811 vertices and 793,361 triangles. The reopened evaluation matched all eight arrays and the compressed geometry checksum. A fresh Blender save can have a different file hash even with identical evaluated data.

| Archived file | Bytes | Checked SHA-256 |
| --- | ---: | --- |
| `nyc/cove.blend` | 24,370,564 | `b42ba3581be9e791e5b51724a4e35e3b7872f1945c30c9234ea92e9a66496a7f` |
| `nyc/cove.npz` | 15,138,393 | `d86e93174467387513e6b58827b1e6ac25781f836c07226bdf0d5e02e350317d` |
| `nyc/survey.zip` | 2,025,504 | `8c4a5e8310b65227d3edc271346de248171b229c9a4a7921238f8811eb26254e` |

## Geometry and look controls

| Blender object | Triangles | Controls in [cove.py](cove.py) |
| --- | ---: | --- |
| Ferry terminal | 5,028 | `terminal` anchors the mapped deck at the north pier. Six fabric saddles span a braced frame with pilings and two boarding ramps. |
| North Cove and Winter Garden | 6,572 | `north_cove` recovers the previous boat placements with seed 5084. Keep rigging on only part of the fleet. The atrium has recessed spokes and a ribbed vault. |
| Crown sections | 9,060 | `slice_outline` and `crowns` take level sections of the inherited towers. Match the eight vertices of the taper at the middle cross section before extending metal edges. |
| Office returns | 13,792 | `mullions` uses the west face of building 106, bay spacing 2.27 m and floor spacing 3.80 m. Keep the final pane open and check both early and late coverage. |
| Liberty State Park and banks | 448,169 | `survey_shore` handles waterline, wooded areas and rail lighting. `park_paths` uses the grass and paths with seed 7763712. Keep broad river lawns clear. |
| Jersey skyline | 252,669 | `survey_shore` combines source parts by mapped top and bottom, discards open-water extrusions and builds 12,233 parts. Seed 943815 sets design variation. Taller blocks get parapets, rooftop screens, fins and beacons. |
| Piers and overpasses | 58,071 | `service_bridge` creates 1,162 triangles for the low crossing. Other decks, lamps and piers follow the selected survey layers. |

The sky, harbor, two shores, statue, moving ferry and reflected surfaces share one camera and accelerated ray scene. [render.py](render.py) extends the frozen [harbor renderer](../../harbor/bay.cpp) at unique checked source fragments in memory. A changed hook intentionally fails the build. Inspect the source difference before adapting the hook. Mesh keys in order are Liberty, original city, island, moving ferry, plaza and Blender waterfront insert. Keep their order when replacing geometry.

[estuary.hpp](estuary.hpp) controls three levels of lighting variation in `rooms`. The top level sets a warmer or cooler family per structure. Shared floor groups and neighboring rooms produce broader areas of light. Individual panes add partially lowered blinds, lamps, room divisions and desk edges. Facet normals drive directional highlights. Keep the curved wall warm and the tapered tower cool, and check the mast for clipped highlights. `fittings` separates masonry, patinated roof panels, lights, cables and reflective metal. `estuarySky` controls the high clouds and warm low clouds. Distant-bank haze is configured in `render.py`. `harborWind` rotates and advects the secondary ripple field. `harborWater` limits isolated light peaks before temporal integration. `harborPane` controls the window seal and coating. Glass rays test the bank and the river at their actual distances. Water under the reflected skyline can reflect the same buildings. Recursion stops at a reflected facade.

This is a cinematic reconstruction. Open map outlines and elevations, inherited city meshes and manual placement have different levels of precision. Ground level, lighting, offices, roof details, fittings, canopy spacing, heights missing from the survey and the proportions of the landing canopy are design estimates. An advancing camera compresses a real distance into seconds. Neither window occupancy nor the exact twilight represents a dated observation.

## Render and finish

The tested renderer environment used Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, OpenCV 5.1.0 and Shapely 2.1.2. Run each example at the repository root with the work environment already set. Use the same interpreter to render and finish each group.

1. Make a small proof in a dedicated review location. This writes the three color channels and glass coverage separately. Never feed the review directory to the compositor.

```sh
python film/heart/journey/harbor/check.py --build --library "$COVE/review.so" \
  --out "$COVE/review" --width 1920 --samples 3 1462 1558 1643 1689 1704
python film/heart/journey/harbor/check.py --library "$COVE/review.so" \
  --out "$COVE/coverage" --width 384 --samples 12 1660 1674 1696 1707 1722 1723
```

2. Check any modified shot against the same camera, time and sampling count. For control renders choose a separate binary path, pass `--build --base-statue --base-city --garden ny/garden` to [render.py](render.py), and use another output directory. Never mix proof frames or prior geometry libraries into the new plate folder. The plate writer skips existing files.
3. For an integrated build call `render.configure(library=render.DEFAULT/'river.so',compile_lib=True)` once, or run the following command without frame arguments. A new process loads the library for each worker with `render.configure(library=render.DEFAULT/'river.so',compile_lib=False)`. Use the returned class to open one lens per process. It owns the Embree scene and its shared buffers. Call `lens.picture(i,1920,48)` and then `lens.close()` on completion. A lens must stay in one process. Rebuild after a shader, compiler or stage change.

```sh
python film/heart/journey/harbor/render.py --build --garden liberty/garden \
  --library "$COVE/river.so"
```

4. The two planned production ranges are `1296:1536` and `1536:1724` at 1920 × 1080, 24 fps, 48 temporal and spatial samples per pixel. Frame numbers are zero-based, and range end is exclusive. To recover a single missing plate, run a command such as the following into a clean private destination. A full production run can stream into the compositor to avoid retaining a second set of uncompressed plates.

```sh
python film/heart/journey/harbor/render.py --garden liberty/garden --library "$COVE/river.so" \
  --width 1920 --samples 48 --threads 1 --out "$COVE/recovery" 1643
```

5. The in-memory output is RGB until 1660, then RGBA. The fourth channel is the proportion of the Strip to let through. The PNG writer converts RGB or RGBA to BGR or BGRA for OpenCV. Preserve alpha with an unchanged read. Pass the resulting near plate and BGR Strip layer together through the [West focus and transmission curve](../../west/city.py) and [premultiplied glass blend](../../route.py) or its Journey successor. Apply the original foreground and the grade once. Check neighboring frames 1295 to 1297, 1535 to 1537, 1659 to 1661, 1688 to 1690, 1703 to 1705 and 1721 to 1724 at normal speed. Check the first directional cue near frame 1626 with the spire in view, and the second near frame 1700 as the city lights appear in the panes.
6. Keep the three source files listed above, the West package, the Liberty insert, sky assets and source credits with the private build. The checked source version, guide and public reference links belong with the code. After verifying the backup the temporary libraries, round trips, measurements and review renders are disposable. Never publish the footage or a source archive in the repository.

## Artist checks and illustration crops

Coordinates below are suggested padded crops at 1920 × 1080. Read each pair as left, top and right, bottom in source pixels. The measured subject positions follow the West camera at the middle of the exposure. Use the public views above for light hierarchy and arrangement. Their lens positions and daylight differ. Keep the pictured skyline and waterline together when judging depth. Use the ungraded plate first, then the complete image in motion with the petal and mix.

| Film frame | Crop | Look for and adjust |
| --- | --- | --- |
| 1462 | (965, 525) to (1810, 850) | The Jersey towers recede into rose haze behind the statue. Compare the park photograph and the aerial with the open strip of lawn. Adjust `sunset`, `veil`, `farbank` and `fall` in the key 5 western-bank branch in render.py. Leave the nearer bronze and the Atlantic join unchanged. |
| 1508 | (190, 750) to (750, 866) | A low crossing spans the water as the camera turns. Compare the service bridge with the island aerial. Watch the preceding and following frames to separate intentional shutter streaks from broken piles or hovering structures. |
| 1558 | Full frame or (254, 135) to (1614, 900) | Establish the river, the ferry, the low illuminated bank and the tapered tower. The spire is near x 912. Compare the warmer curve to its left and cooler offices to its right against the dusk reference. Inspect the open water above the passing foreground roof. |
| 1643 | (825, 91) to (1100, 520) | Check the eight sloping faces, luminous high bands and mast. Use `tower`, `high` and `reserve` in rooms and the ID 28 branches in fittings. Compare architectural sections before editing light. Reduce beacon or rim gain first if cyan or magenta pixels appear. |
| 1643 | (450, 488) to (945, 900) | Check the amber cylindrical tower against the darker granite and weathered copper roof. ID 101 controls the warm wall. IDs 27, 106, 109 and 112 frame the basin. The glass and roof materials have separate branches. |
| 1643 | (1150, 396) to (1580, 940) | IDs 25 and 26 carry the cooler broad glass buildings. Keep service levels dim. Vary `power` for exposure and `kelvin` for color. The variable `kelvin` controls a normalized blend from cool toward warm. |
| 1643 | (215, 855) to (491, 1035) | The ferry landing is north of the inlet. Match the position and tensioned roof profile with the ferry and lighting references. The folded fabric is material 18, the underside light material 15. Watch for a bright rectangle masking its silhouette. |
| 1643 | (704, 829) to (1112, 1036) | The lit Winter Garden meets moored boats and staggered masts. Compare the mapped slip arrangement and round eastern edge. Use `north_cove` for rigging and rings, ID 295 for inherited glass and ID 605 for the new ribs. |
| 1689 | (360, 330) to (1560, 850) | The west bank and moving reflections should be visible beneath the approaching office lights. Check the moving lower edge of the glass before and after the Strip blend. At 1704 the far lights should become easier to read as the near rails lose focus. |

To brighten offices, first adjust the structure's `power` gain by a small fraction with lighting and grade held fixed. Inspect a bright floor, a dim floor and the reflected light in motion. Raising `lit` instead changes how many bays carry light. Adjust `horizontal`, `groups`, `cluster` or `partition` only when the pattern is the issue. Keep `id`, `row`, `bank` and `bay` fixed between frames so offices stay attached to the moving architecture.

For a reflection change, compare the ungraded 1689 near layer with the final composite. In [render.py](render.py) the water below the reflected skyline mixes 71 percent of a bounded secondary ray with a deep blue tint. Adjust that mix before changing the glass focus curve. Use the inherited `curtain` reflection gain for the whole reflected world, `harborPane` for the seal and local coating, and the West compositor for near focus. Never grade the fourth channel. Coverage must be zero on frame 1660 and fully open on 1722 and 1723.

## Shot probes and render cost

**2026-12-28, OP.journey.harbor.lens.v03.** The supplied Blender insert and latest Liberty meshes passed independent source checks. The 1080p three-sample review included shutter integration and the lens finish. It excludes compilation, initial scene setup and PNG writes. Peak resident memory was 775.2 MiB for a single renderer process. These measurements do not establish delivery or playback of the complete edit.

The separate native-pitch 48-sample timing pass evaluates 16 evenly distributed 64 × 36 regions, or 1,769,472 camera rays per frame. [sparse.py](sparse.py) times only the C++ exposure calls with the original field of view and pixel pitch. It excludes geometry refits, bloom, post-processing, encoding and disk work. Its estimates scale by the area ratio of 56.25. Always put its instrumented library in an isolated timing directory.

```sh
python film/heart/journey/harbor/sparse.py --out "$COVE/timing" \
  --samples 48 1318 1416 1462 1508 1558 1643 1689 1704
```

| Region | Frame | Measured 3 spp full-frame CPU seconds | Measured 48 spp sparse CPU seconds | Projected 48 spp full exposure CPU seconds |
| --- | ---: | ---: | ---: | ---: |
| Atlantic | 1318 | | 1.077 | 60.6 |
| Island | 1416 | | 0.973 | 54.7 |
| Statue | 1462 | 4.973 | 0.677 | 38.1 |
| Turn | 1508 | | 0.827 | 46.5 |
| Hudson wide | 1558 | 6.675 | 1.264 | 71.1 |
| Downtown | 1643 | 5.639 | 0.900 | 50.6 |
| Glass reveal | 1689 | 11.560 | 2.461 | 138.4 |
| Close reflection | 1704 | 10.562 | 2.149 | 120.9 |

Using each area's average across 240 opening frames, 124 skyline frames and 64 transition frames gives about 7.73 core hours for exposure alone. Budget from the first finished production frames when available. Sparse regions underrepresent the cost of busy details. The 288 × 162 native-pitch spot checks at 48 samples on the moving glass measured 2.002, 2.095 and 2.026 CPU seconds per million camera rays at 1688, 1689 and 1690. That is higher than the evenly distributed grid. Check cost against the actual mix of sky, buildings, reflected water, camera motion and competing workloads.

The final glass optimization skips obscured interiors and hidden sky and traces the river below the reflected skyline. In the 384 × 216 twelve-sample check the matte matched the prior version exactly at frames 1660, 1674, 1696, 1707, 1722 and 1723. The opening matte was all zero. Both ending mattes were all 255. Check the same endpoints on the finished plates before the final blend.

### Repeat the lighting join test

Keep the old local library for this comparison, or build the previous source revision into a separate path. Change `harbor.so` in this example only if the retained reference has a different name. The geometry and sky inputs must be identical in both runs. The code renders in memory and leaves production frames untouched.

```sh
python - <<'PY'
import numpy as np
from heart.journey.harbor import render

def ends(name):
    lens = render.configure(library=render.DEFAULT / name, compile_lib=False)(1)
    try:
        return {i: lens.picture(i,128,8) for i in (1535,1682)}
    finally:
        lens.close()

reference = ends('harbor.so')
late = ends('river.so')
for i in reference:
    np.testing.assert_array_equal(reference[i], late[i])
    print('Exact match',i,reference[i].size)
PY
```
