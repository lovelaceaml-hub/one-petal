# Journey | Las Vegas camera and set

Scope is the existing East to West lake pass. Keep the west bank left, the street running north, the replica tower to the right of the wheel, then the elevated turn toward the original aerial. The lettering, music, spoken tracks, Manhattan glass and foreground petal are separate.

## Reference decisions

For the lake perimeter, road bend and viewing side, compare the [published Google Maps view](https://www.gatechecked.com/balcony-strip-view-rooms-return-to-las-vegas-9294) with a [view from above the lake](https://www.forbes.com/sites/larryolmsted/2019/07/11/the-cosmopolitan-las-vegas-hotel-is-now-better-than-ever/). The floor plan in the camera atlas comes from the set geometry. The source images stay outside the render. For a future live check [open the map](https://www.google.com/maps/@36.1126,-115.1742,1067m/data=!3m1!1e3).

Reviewed [the balcony view](https://www.maxwellfineart.com/photo/the-heart-of-the-strip-las-vegas-fine-art-print/) beside the West master. The silhouette and spherical display already read correctly. The photographic view has separate warm and cool pools of light along the east frontage, a bright amber launch line, much dimmer falling water, moving traffic in uneven groups and a bright cluster at Flamingo. Use the camera turn to bring those details forward. Keep the balloon free of logos and leave out advertising boards.

The [tower base and nearby roof](https://www.paulreiffer.com/2018/09/las-vegas-capturing-the-strip-in-ultra-hd/) show lit soffits under a dark observation deck, pale stone, a ribbed cupola and a deep red awning. [The rooftop terrace](https://www.beerpark.com/f-1) shows exposed beams and hanging strings of lights. [The view across the lake](https://parkmgm.mgmresorts.com/en/entertainment/upcoming-park-mgm-events.html) shows the central round rack, crossing arcs, two smaller rings and irregular feathered crowns against the towers. [A second high view](https://blog.wheeltheworld.com/wheelchair-accessible-experiences-las-vegas/) shows broad soft plumes, light falling away near the upper terrace and a dark margin between the promenade and water. Compared the existing plan with the [map at the lake](https://www.google.com/maps/@36.1127,-115.1744,17z). Keep the large ring to the west of the curved supply line. Public photographs and map views are for visual review only. Scene geometry, textures and lights do not use their pixels.

## Camera

The inherited glass shutter holds through frame 1712. The new spline is joined in position and first derivative at frame 1712.5 and at 82.47 seconds. The small early move left starts on the descending camera before “Las Vegas” so a single pan no longer carries all the travel. The longest turn belongs to open water. Keep the full tower and balloon during the place name, clear of the petal. The source camera and its velocity take over at 83.25 seconds, using the same timing as West.

`python -m heart.journey.strip.camera` validates the lens and writes the survey transform for the editable Blender shot. The first curve to pass the framing test held both landmarks for 5.42 seconds and gave a minimum projected petal clearance of 333.3 pixels at 1920 wide. This is a geometric test. Review the moving cut before approving the edit.

## Set construction and source maintenance

1. Use [the existing West setup](../../west/README.md) to restore the Strip package, the metric survey, original diffuse maps, the Embree libraries and the twenty aerial plates. Use the same coordinate space and plate clock. If restoring from a second checkout, the stage with the restored maps and extension libraries must precede the source checkout on `PYTHONPATH`. Put the Journey module under that stage's `film/heart` as well. Use a fresh private work path. Do not move old geometry, overwrite masters or store a production asset in this repository.
2. Build West's measured district once, then the revised camera and additional 3D modules. Each build starts in a fresh process to reset placement seeds. The film's Python paths must be absent when running a separate system Blender with a different bundled Python. Blender 4.3.2 and Python 3.12 were used for this test.
3. In `Boulevard.blend`, the camera and measured wall context are guides for placement. The other six collections are the added geometry. The file contains tower soffit fittings, lanterns and awnings, an open pergola with strings, tables and chairs, an angular bank of glazing near the intersection market bays and detailed bridge landings. These drawings approximate what is visible at flight distance. For faster changes, inspect the local mesh in Solid view with Material colours. Reopen the camera at frame 1774. Fine tune materials with their `journey_kind` and `journey_rgb` custom properties. Geometry edits are read from the dependency graph with world transforms and modifiers applied. The offline lighting and simulated water require the film renderer. Update the spline in `camera.py` if the camera itself needs changing, since the Blender camera is a reference copy.
4. Trace every enabled mesh with `journey_surface` set. The exporter writes standalone triangle and optical lamp streams, keeping the measured mesh independent of the editable set. The working shader adapter fails at build time if an upstream code section changes. Keep the original material numbers 0 through 29 reserved. Mapped settings begin with stone at 30, followed by practicals, mirrors, cloth, changing border lights and filament bulbs at 35. Reflected rays share the same built set.

```sh
python -m heart.journey.strip.base
python -m heart.journey.strip.camera
W=$ONE_PETAL_WORK/strip
MODEL=film/heart/journey/strip/model.py
env -u PYTHONPATH blender -b -t 1 -noaudio --factory-startup --python-exit-code 1 --python "$MODEL" -- "$W"
python -m heart.journey.strip.build
```

For a hand-edited blend, use the export-only path instead of rebuilding the original mesh. Save an independent version of any hand edits first.

```sh
env -u PYTHONPATH blender -b "$W/Boulevard.blend" -t 1 -noaudio --python-exit-code 1 --python "$MODEL" -- "$W" --export-only
```

## Lighting and water

Traffic positions are computed for every frame. A half-metre grid around the moving lanes collects forward warm or blue-white beams and much shorter red pools behind cars. Only road surfaces receive them. The amber tower sweep rises along the steelwork from 70.5 seconds, mixing with the existing darker faces. Compare the air gaps around the ironwork at frames 1740 and 1818. The wheel uses a slow blue-white change around its rim. The sky uses three scales of haze in world azimuth, fading toward the existing dawn. The haze is an artistic approximation.

The main circular array is offset from the curving row. The same surveyed hardware is used throughout. Each stream gets its own stable pressure and width. The outer ring builds in successive groups. A jet retains its launch pressure, so water already in flight comes down on the same trajectory even after the supply eases. Breaking droplets get more sideways spread, softer edges and dimmer return light than rising water. The moving reflection, near-surface glow and whitewater are separate. The large water surface reflects the actual buildings with a wind-perturbed ray. No filmed fountain or background plate enters this version of the lake.

The first bright tower trial hid the lattice, and the initial evenly bright nozzle line looked like tubing. A lower, cooler start, individually shaded beams, changes of pressure around the rack and a softer luminous bed replaced them. Keep the existing survey rise and twilight grade at the end. Use the original petal once, after combining the city layers.

## Picture run

Use a clean 1920 × 1080 output directory. Frame ranges are half-open. Earlier render code skips any existing file, even if the settings or lens changed. Use 48 shutter samples through 1859 and 64 from frame 1860. The preceding edition used 32 and 40. Start with one thread when sharing the host with the closing performance. When production uses a streamed directory, run equivalent checks across the whole run before removing the intermediates.

```sh
python -m heart.journey.strip --frames 1712,1740,1818,1845,1890,1912,1946,1983,1997,1998,2003 --threads 1 --samples 6 --size 896x504 --out "$W/review"
for spec in '1660 1860 48' '1860 2004 64'
do
    set -- $spec
    python -m heart.journey.strip --size 1920x1080 --threads 1 --out "$ONE_PETAL_WORK/boulevard" --samples "$3" --start "$1" --end "$2"
done
python -m heart.journey.strip --verify
```

## Testing and actual results

Reopen the saved set in Blender before relying on its exported files. Compare the two generated streams byte for byte across the save and reload. Rebuild each short test in a fresh directory or add `--force` only to a disposable test run. No path below targets a master.

```sh
W=$ONE_PETAL_WORK/strip
SRC=film/heart/journey/strip
mkdir -p "$W/reexport/mesh"
env -u PYTHONPATH blender -b "$W/Boulevard.blend" -t 1 -noaudio --python-exit-code 1 \
    --python "$SRC/model.py" --python "$SRC/check_blend.py" -- "$W/reexport" --export-only
cmp "$W/mesh/detail3d.bin" "$W/reexport/mesh/detail3d.bin"
cmp "$W/mesh/practicals.bin" "$W/reexport/mesh/practicals.bin"
python -m heart.journey.strip --start 1806 --end 1836 --threads 1 --samples 4 --size 480x270 --out "$W/motion"
python -m heart.journey.strip --start 1998 --end 2004 --threads 1 --samples 1 --size 1920x1080 --out "$W/retained"
python -m heart.journey.strip.checks --images
```

The test set added 48,456 evaluated triangles and 1,131 light samples. The ray tracer registered 3,431,515 triangles before the cars. The Blender export and re-export after reopening the file matched for both the mesh and the lights. The reference camera transform array agreed with the renderer at all 344 shutter centres. In the reopened Blender file the largest position error in any coordinate was less than 0.015 mm.

| What was checked | Earlier West | Revised set |
| --- | ---: | ---: |
| Tower tip travel at 1920 pixels wide, frames 1712 to 1846 | 43.4 px | 245.7 px |
| Maximum pan speed in frames 1846 through 1929 | 32.07°/s | 22.96°/s |
| Maximum pan acceleration over that interval | 32.47°/s² | 16.58°/s² |

The short, low-resolution test of frames 1806 through 1835 had no adjacent duplicates. The median motion-compensated luma residual was 0.847 on an 8-bit scale. The peak was 0.885 at frame 1810 and the largest change in mean luma between adjacent frames was 0.171. Frames 1998 through 2003 matched the retained 1920-wide aerials pixel for pixel. Also inspected eleven distributed frames at 896 by 504. These checks cover the camera, set and the isolated layer. The final film requires a full-resolution run, the glass transition, a single foreground petal and a viewing with sound.

## Room lights and curtains

`panes.py` and `panes.hpp` adjust the existing Strip plate during finishing. Run `python -m heart.journey.strip.panes` after rebuilding the original mesh, camera and shader. Keep `$ONE_PETAL_WORK/strip` and the staged Embree installation available. The small helper compiles in `strip/panes`. Use a fresh Python process after changing materials or the camera.

1. Apply `panes.apply(plate, i)` once to the 8-bit BGR Strip background at 24 fps. In the reflection this is the far plate going into glass. Weather, fountain spray, petal and grade follow. Keep the unmodified source plates. Use a fresh foreground exposure cache if the lighting changes.
2. Leave `rooms=1.` and `stone=1.` for the tested treatment. Use zero on either for comparisons. The lakefront uses 1,376 individual bays with their own glazing, side drapes, sills and lamp housings. The other two groups use the original wall coordinates. Each room has stable lamp placement, curtain opening and light colour. Light fades away from the masonry fixtures. The effect fades during the rise and is absent through frame 1660 and from frame 1961.
3. Run `python -m heart.journey.strip.panes --check` while the original plate at 1818 is available. This checks that repeated renders agree, the pass bypasses the joins, and the sky, tower, road and jet test regions are untouched. Compare frames 1740, 1818, 1890, 1912 and 1952 at full size. At 1818 check the replica tower, lit windows and railing between the camera and east wall. At 1912 check that the light stays behind the lakefront crossbars. Verify both handoffs. The pass casts ten visibility rays per affected pixel over the shutter. A six-crop comparison against 160 rays measured 0.40 to 0.93 levels RMS difference on an 8-bit scale. The 30-frame 480 by 270 approach test measured a median motion-compensated luma residual of 0.843 with the pass and 0.847 without.

Only the selected surfaces receive the adjustment. Rooms and optical falloff are artistic estimates. Secondary reflections retain the underlying render. The short motion comparison used the existing proxy plates. Check the finished sequence in motion at delivery size.

## Bring out the nearer roof line

Start at 1818. Look at the buildings between the street, the blue pool and the replica tower. In the flat trial, three adjacent roofs merged into a black band. In the first lighting study, a blue reflection pulled attention away from the balloon. The second study uses a weaker sky contribution and lets warm light from the ironwork pick out the raised metal edges.

1. Use the same survey as the curtain pass. Extend its reach down to 1 m on the east block, including nearby trees for occlusion. Identify the caps, slopes, eaves, hall, dormers, arcade and deck by their world position, pigment, surface and orientation. If a model changes, revisit `arcadePart` in [the shader](panes.hpp) before adjusting brightness.
2. Follow the cap fan out from its centre. Orient the lapped seams across each slope. Hold the surface variation in world space. Each ray projects its footprint along the panel. Fade the seams to their local average as detail approaches the sampling limit. This keeps fine metal lines from flashing as the lens moves.
3. Use `stone` for the zinc, edge lights and pool apron. Use `rooms` for the low windows, trims and shaded openings. Both default to 1. This is a single material pass sharing ten shutter samples. Preserve the first hit and the existing background, including the distant view through the office glass. Apply the distance pass below, then regenerate the light on the flower.
4. Compare 1740, 1818, 1845 and 1859. The low buildings leave the composition by 1890. In the 1818 check two corners of the old rectangular controls showed facade through lattice and foliage. The updated controls avoid those walls and test for changes at the roof and arcade separately. They still protect the sky, tower, road and bright water. Compare in motion at full size before changing the sampling.

## Distant light

At frame 1818 the pink front of the distant building and the petal almost share a value. Review this at normal speed with the voice. Keep the street lights crisp at the front. Let the background separate by distance, even when the petal moves away.

1. Preserve the original plates. Run [distance.py](distance.py) through [the compositor](../optics.py) immediately after the room lights and before the office glazing. It builds a compact Embree scene from the district and terrace meshes and their trees. Use the same camera transforms and four of the ten shutter times at 640 by 360. Each camera ray sees its closest surveyed surface. The moving traffic and fountain effects are absent from this secondary depth query. Most of the water and the nearer vehicles fall within the protected distance.
2. Weight each sample individually. At 300 m and closer make no correction. Ease to full strength by 630 m. Start rolling back the effect at 1,180 m to preserve the existing valley haze. The sky stays unweighted. At distance, reduce saturated pink light, roll the highlights down and lift the dark side a little toward the night sky. Feather the difference field at 0.52 pixels before enlarging it. Preserve the original resolution of the plate.
3. Retain strength one. Ease the effect on from 1660 to 1695 and off from 1928 to 1961. Set strength to zero to compare. Each changed background also needs a fresh fold exposure. The light reaches the flower from the camera view. A moving matte around the subject would create a visible halo.
4. Inspect 1704, 1776, 1818, 1845, 1890 and 1912 at matching timecodes. Watch the pink building behind the petal and the two different depths of the towers behind the lake. Keep the jet whites and sky stable. Test the near guard, shutter integration, color response and exact handoffs with `JOURNEY_CHECK_STAGED=1 python -m unittest heart.journey.test_distance` from the prepared stage.

## Limitations and future work

The survey anchors the district, building placement and lens. The small terrace fixtures, windows, lighting cues, fountain pressures and vehicle distribution are artistic reconstructions. The lamplit terrace and some distant frontage are subpixel in the wide view. A future close pass would need a fresh study of those details. The animation uses the film's own Embree renderer and light model. Opening the Blender extension alone gives the camera, geometry, material codes and placement context. It requires the original district assets and the shader build to reproduce the finished picture. Keep the saved set, source scripts and inherited West backup together for the next edit. The compiler output and preview frames can be rebuilt.
