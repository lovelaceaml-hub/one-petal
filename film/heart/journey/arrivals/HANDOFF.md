# Arriving together
**Production handoff.** The keyed study and sample exposures are verified. Use the [studio status](../../../../docs/STATUS.md) for the current master and the independent release checks. Producing the study does not finish the film.

## Direction

Watch the [Morning](../../sunrise/HANDOFF.md) unblurred study and [West](../../west/README.md) landing together. The earlier walk has distinct step charts. In the finished picture the nearest pair and the central person in teal advance almost in parallel. A greeting close to the left edge is easy to miss. The new staging carries a small story through the same soft focus. One friend sees another, and someone else slows to let a companion catch up. The flower keeps the foreground.

The timing below is in local seconds. Add 147 for the film clock, or 3527 to a one-based Blender frame. The film range is 3528 through 3887 at 24 fps. Each cue names a fictional visitor by the same one-based number as in the Blender collections.

| Time | Direction | Check from the filmed camera |
| --- | --- | --- |
| 1.65 to 3.81 | Visitor 04 opens one palm, the wrist moves a second time, then settles. | Look for the coral sleeve inside the left edge. |
| 2.72 to 4.64 | Visitor 05 answers in motion. Visitor 04 plants both feet at 3.09 and resumes at 4.71. | The hands and bags stay on separate sides. The answer trails the first gesture. |
| 2.63 to 6.17 | Visitor 11 turns, waits from 4.37 to 5.55 and gives a small open-handed invitation. | The head leads the weight transfer. The forward walker should read as waiting, with the figure in teal still in transit. |
| 4.60 to 6.49 | Visitor 12 gains ground, answers, then walks alongside. | Brief overlap is intentional. Inspect the approach and recovery on both sides of the overlap. |
| 8.44 onward | The blossom lands, the camera settles and late arrivals continue. | At 3728 the flower is still moving. Contact rounds to frame 3731. Check the contact shadow, petal edge and separation from the lettering. |

## Reusable design and references

- Preserve the staging in [the Morning set](../../sunrise/set.py). The [church model](../../../vegas/hd/geo.py) combines measured photographs, survey geometry and terrain. Retain its sun, camera, path into both recesses, cars and painted access lanes. No new planting, signs or props. The east window decoration remains hidden.
- The [source ledger](../../../assets/SOURCES.csv) records the 100STYLE neutral forward walk and the 13 MakeHuman anatomy inputs. The original 60 Hz upper-body retarget, [tailoring](../../people/tailoring.py), [groom](../../sunrise/groom.py) and [material assignments](../../sunrise/arrivals.py) carry forward. Keep the [100STYLE source](https://doi.org/10.5281/zenodo.8127870), original creator credit, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and explanation of retiming in private delivery credits. The MakeHuman bases and shape targets use CC0. The private study embeds the checked credit.
- [Performance](performance.py) uses the original 13 separate routes. `BLOCK` changes the plan marks, stoop, cadence, leading side and swing. `TEMPO` offsets the progression through those marks in seconds, easing back onto the planned clock before each hold. Change duration and stride separately. Edit gaze before the hand so listeners have time to respond. `CLEARANCE` adjusts only the free part of each step. Solve the planted support height from the lowest point on the fitted sole against the local survey. The foot remains stationary while the upper body moves.
- [West focus](../../west/ending.py) remains 8.55 output pixels for all 360 pictures. The two depth-dependent pupils and original oversampled 3200 by 1800 scenery stay in the [Morning lens](../../sunrise/lens.py). Foreground, stone and contact light use the [Blender export and macro lens](../../fall/README.md) at 48 samples. No bloom or sparkles are added at the landing.
- Preserve the [verse](../../sunrise/lens.py) at 151.40 to 155.34 seconds. Keep the Inter Display Light 59 px line at (112, 926) and Inter Regular 35 px reference at (114, 989). The [invitation](../../last.py) uses the approved 65 px light, 45 px medium and 39 px regular lines on the existing scrim. Preserve the 155.85, 156.07 and 157.85 entrances and 160.57 exit. The final hold is clear. Keep private card copy out of production logs and public documentation.

## Build in a private staging directory

Follow the [studio setup](../../../../docs/studio/SETUP.md) for the separate picture and Blender Python environments and the `picture_python` and `scene_python` shell functions. Use a fresh `ONE_PETAL_WORK` outside the checkout. Start in the private writable staging tree with the current code and point `ROOT` and `ONE_PETAL_ROOT` there. Restore the Vegas data and prepared HD texture cache, original asset ledger files, Inter fonts, and the matching Embree 4.4.0 with TBB. Maintain separate cache and log folders outside the empty work area. Set OpenBLAS and OpenMP to one thread when sharing a host. Set `MORNING` to the private Morning finishing directory, including its checksum list, studio pack, walking sources and numbered set packages.

```sh
export ROOT="$PWD" ONE_PETAL_ROOT="$PWD" ONE_PETAL_WORK="$WORK"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
```

### 1. Choose one recovery route

For new acting, verify the sources first. The next command restores only Morning set 01, 02 and 09 to 11 and the checked cast sources. It intentionally skips the earlier movement.

```sh
picture_python -m heart.journey.arrivals.restore "$MORNING" --check-only
picture_python -m heart.journey.arrivals.restore "$MORNING"
```

For an existing Journey performance, use the following **instead** in an empty work area. Point `MOTION` at the six revised archives with their accompanying manifest. This restores the revised motion to `daylight/company` and enables a direct jump to step 5. Do not mix older 03 to 08 archives into this release.

```sh
picture_python -m heart.journey.arrivals.restore "$MORNING" --motion "$MOTION"
```

### 2. Check the footwork and rehearse

```sh
out="$ONE_PETAL_WORK/output"
mkdir -p "$out"
picture_python -m unittest heart.journey.arrivals.test_journey heart.sunrise.test_motion heart.sunrise.test_exposure heart.sunrise.test_packs
picture_python -m heart.journey.arrivals.audit --report "$out/soles.json"
g++ -O3 -march=native -std=c++17 -fPIC -shared film/recut/visitors.cpp -o "$ONE_PETAL_WORK/daylight/visitors.so"
scene_python -m heart.journey.arrivals.rehearse "$ONE_PETAL_WORK/study"
```

The rehearsal uses the live 3D poses and the set depth for a quick look at frames 3564 through 3709. It is a silent, cropped movement study. It lacks the final Cycles light transport, motion blur, flower and type. Review the left and right pairs separately, then in the same shot. Inspect the planted soles during both holds. The audit checks 361 instants including the frame after the shot and measures each actual shoe during support.

### 3. Bake an editable performance

```sh
rig="$out/One Petal - Arriving together.blend"
scene_python -m heart.journey.arrivals.study "$rig" --studio-pack "$MORNING/Studio inputs.zip" --register "$out/One Petal - Cast and fleet.json"
scene_python -m heart.journey.arrivals.study "$rig" --read
```

The `--read` pass opens the saved file with scripts disabled. It compares every clothed vertex to the solved reference on all 360 picture frames. In the study use camera view with overlays off, then enable overlays to choose an individual armature. The working floor and markers are for direction. Retime the skeleton and corrective shape actions together. The procedural solver is the source of the filmed meshes. Changes made only to study keys do not flow back into the renderer. For a revised render, transfer the new marks and gesture intent into [performance.py](performance.py), and repeat steps 2 and 3 before committing a new exposure.

### 4. Render the performance

```sh
scene_python -u -m heart.journey.arrivals.render --threads 3 --prepare-only
scene_python -u -m heart.journey.arrivals.render --threads 3
```

The driver fingerprints the performance, exposure code, placement records and three matched empty exposures. It checks previous frames before resuming in the same work area. It launches one independent Cycles session for each sample count. A persistent session can silently retain the prior limit across a sample change. The first frames cover both gestures, response, descent and touchdown. The rest complete the pass. The shutter runs from minus to plus one quarter frame. The 2048 by 1152 camera exposes a 1908 by 612 moving region starting at (92, 506). Full 3D shadows, car reflections and occlusion stay in the matched light difference. Retain the 16-sample center, 8-sample shoulders and 6-sample tails. Each frame is written under a temporary name then replaced atomically.

The final `daylight/company/motion.json` is written after 353 masks and 352 adjacent pairs pass the [temporal checks](../../sunrise/inspect_motion.py). Inspect any flagged frame and its two neighbors before continuing. A restart is safe with the same inputs. For changed performance or lighting use a separate work area.

For an early motion check, use a contiguous group of completed exposures. The following checks both sides of frame 3587. The second bound is exclusive. The Journey audit checks the revised `company` folder. Running the original Morning inspection command directly would read `members` instead.

```sh
picture_python -m heart.journey.arrivals.audit --motion 3586 3589 --report "$out/greeting-motion.json"
```

### 5. Stream, verify and assemble

```sh
out="$ONE_PETAL_WORK/output"
mkdir -p "$out"
g++ -O3 -march=native -std=c++17 -fPIC -shared film/recut/finish.cpp -o "$ONE_PETAL_WORK/finish.so"
bash film/heart/fall/build.sh
picture_python -m heart.fall.check --geometry
picture_python -m heart.journey.arrivals.finish "$out/checks" --threads 1 --frames 3587 3609 3633 3654 3687 3728 3731 3887
picture_python -u -m heart.journey.arrivals.finish "$out/ending.mp4" --threads 3
```

The [finisher](finish.py) retains a single temporary foreground plate and checks its encoded PNG against the original reference digest before composing. Existing matching plates can be reused. A mismatch stops the pass. Retain the sibling checks JSON with its foreground and uncompressed frame digests. For short tests, pass `--range START STOP` with an exclusive stop and use a separate destination. The target MP4 contains 360 silent HEVC Main 10 frames at 1920 by 1080, 24 fps, BT.709 and limited range. The reel replaces frames 3528 through 3887. Keep the current lossless audio in the coordinator's assembly. Check the overlap on both sides of 3528, the two greetings, descent, contact and final hold at normal speed, then frame by frame. Inspect the invitation privately. Compare assembled video packet counts and decoded soundtrack samples to the approved inputs.

Use the module command above in a fresh picture process. Importing another lens module first can change the search path for `bloom` and make the picture interpreter try to load Blender.

### 6. Keep one recovery set

```sh
picture_python -m heart.journey.arrivals.archive "$out/Journey motion"
picture_python -m heart.journey.arrivals.restore "$MORNING" --motion "$out/Journey motion" --check-only
```

The [archive writer](archive.py) verifies the moving pass again. It uses short-lived hard links on the work volume to preserve the original ZIP schema. The six packs hold the new motion only. Every archive is read back against its source. Retain its checksum list, the coded cast and fleet, keyed study, timing and motion reports, and references to the unchanged original five packs. Keep the studio pack and cast sources with their original private credits. Never put media, private file locations, executable libraries, active credentials or generated reports in Git. Retain working data until the master and backup have both been checked. Remove disposable caches only through the approved cleanup procedure.

## Evidence at handoff

| Check | Observed result |
| --- | --- |
| Source recovery | Outer digests and internal records verified for 01, 02, 09, 10, 11, cast sources and the studio credit source. The studio ZIP is checked by its outer digest. |
| Rehearsal | The 146-frame study was generated and inspected for the greeting and catch-up. The first pass found a 6.07 mm sole intersection on sloped ground. The final support solve corrected this before production. |
| Grounding | 350 supported steps over multiple frames, four paused feet. Maximum measured drift below 0.001 mm. Lowest sole points 0.14998 to 0.15003 mm above the sampled survey. This is the surveyed surface, before pavement shader relief. |
| Geometry | 294,707 vertices and 574,564 triangles across 13 adults. Seven entered during the shot. Minimum measured mesh separation 0.231 m, vehicle clearance 0.113 m, door clearance 0.066 m. All 84 vehicle placements and proxy meshes matched. The separate conservative curb test reached about 1 mm inside its proxy over all walking poses, within the 9 mm check in [test_walking.py](../../people/test_walking.py). |
| Timing | Nominal rates 1.51 to 2.03 steps per second. Average phase agreement 0.268. Maximum vertical change at a crown 0.0193 m per frame. |
| Moving sample | The 16-sample Cycles mattes at 3586 through 3588 passed occupancy and gate checks. The changed silhouette areas measured 0.2334 and 0.2184 relative to the current area. Both light differences were below 0.00375 in scene units. |
| Blender | All 13 rigs and 360 local frames reopened and compared. Maximum vertex error 0.85265 mm and mean 0.00129 mm. |
| Aperture comparison | Frame 3633 with six samples at both 1280 and 2048 moving widths, on the same set before sole refinement. Occupied region plus a 23 px margin differed by mean 0.52 and maximum 8.67 in 255. Retain 2048 for edge stability. The 2048 empty matched the archived SHA-256 exactly. |
| Resource planning | The six-sample 2048 exposure used 83.01 CPU seconds after setup. The 1280 version used 38.43. The first four 16-sample production frames used approximately 189 to 209 CPU seconds each, including the first render setup on the first frame. Peak RSS stayed below 5.6 GiB for these frames. Recheck disk and CPU load before another run. |
| Foreground and finish | Landing geometry reported three supports and first contact at 3731. At 3728, 3731, 3743 and 3887, the original foreground digests matched. No color exceeded the corresponding coverage in these four plates. The production composites at 3587, 3609, 3633, 3654, 3687, 3728 and 3731 were inspected. The left and right responses remain clear of the foreground and verse. The shadow moves under the flower between 3728 and 3731. The 3887 flower edge was clear against the static set. Review again on the final moving pass. The two-frame streamed opening test encoded at the expected cadence, depth and size. |
| Recovery rehearsal | 14 automated checks passed, including a synthetic recovery of the 353 frames into a clean company folder, rejection of both a changed source and a damaged archive, timing and aperture checks. The real moving pass and full film require their own release verification. |
