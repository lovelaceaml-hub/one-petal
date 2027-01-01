# Light, movement and finishing

[Outline](README.md) · [Screenings and restore](REOPEN.md) · [Runtime](../../../docs/studio/journey/RECOVERY.md) · [Decisions](../../../docs/studio/journey/decisions.json) · [Lettering](../../../docs/studio/TYPE.md) · [Sound](../../../docs/studio/SOUND.md)

The viewer follows one bending petal across two very different scales. A handful of grains leave its edge at the start. The sunset catches the flame on the first returning string phrase. Windows and fountain spray change the light on the same petal. After that the picture gets progressively quieter. The last light cue belongs to the words inside the heart. No extra characters or lettering appear over the church return.

## 1. Preserve the cut

Work on a separate copy of the project with the verified West HEVC and ALAC master, its exact PCM mix and its matching SRT. The movie has 3,888 frames. Film frame zero starts at sample zero. At 24 Hz, each picture lasts exactly 2,000 stereo samples. The compression clock is 24,000 ticks per second. Intervals below exclude the right number. They are safe picture groups, not the exact length of the visible change.

| Frames | Source | Decision |
| --- | --- | --- |
| 298 to 346 | West blossom | Six faint releases during separation. Protect the extra margin at the stem. |
| 666 to 762 | West wall | A leftward drift follows the bend. Clear the image for the masonry transition. |
| 816 to 912 | West desert | Let more sunlight through the brighter grains. End before passing the stone edge. |
| 984 to 1080 | West Paris | The light heads to the right of the petal, then falls away. |
| 1152 to 1200 and 1200 to 1296 | West Seine and ocean | Use the same particle field through the original codec boundary. Leave the brightest horizon quiet. |
| 1296 to 1368 and 1368 to 1536 | [Liberty](liberty/HANDOFF.md) and [Harbor](harbor/HANDOFF.md) | Match the old waves, reveal the distant shore, then follow the torch. |
| 1536 to 1692 | Harbor | Control reflection by surface. The east cue needs a legible skyline. No floating text. |
| 1692 to 1908 and 1908 to 2004 | Harbor and [Strip](strip/HANDOFF.md) | Trace through glass, let the new streets pass under the petal, then follow the light over the lake. |
| 3203 to 3347 | [Heart volume](../space/heart_lens.py) | Expose 3221 to 3313 from clean matter. Form the same still line of text with warm light. |
| 3528 to 3888 | [Arrival](arrivals/HANDOFF.md) | Independent walking, an offered hand, a return and the landing. The 8.55 px blur stays on the background through the entire last scene. |

Together these cover 1,692 picture positions in 13 groups. Preserve all 2,196 other picture packets. Keep the real church video, the empty side window, the original galaxy, narration and soundtrack at the same positions. Do not send captions, sound, private filenames or personal imagery to the repository.

## 2. Stage the optical layers

Complete [stage setup](REOPEN.md#1-establish-the-stage) and [source recovery](REOPEN.md#2-recover-a-scene-or-make-a-replacement-backup) first. Keep the variables in that Bash session. In particular, `WORK/flight/hero.npz` and the saved 1450 through 2004 foreground must be in place **before** running the tracer. The [West city pack](../west/inputs.py) supplies both. Use the picture interpreter for finishing. Keep Blender's interpreter separate. Start with a clean work area. A renderer may skip an existing frame even if the lens or lighting changed.

```sh
set -eu
cd "$STAGE"
export ONE_PETAL_WORK="$WORK" ONE_PETAL_ROOT="$STAGE"
export PYTHONPATH="$DEPS:$STAGE/film:$STAGE"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$WORK/output" "$WORK/heart" "$WORK/flight"
g++ -O3 -march=native -std=c++17 -fPIC -shared film/recut/finish.cpp -o "$WORK/finish.so"
bash film/heart/air/build.sh
"$PYTHON" -m heart.journey.fold --stage "$STAGE"
"$PYTHON" -m heart.air.trace 682:741 818:917 1002:1060 1170:1265 1296:1450 --samples 32
```

The tracer adds to the restored `flight/tissue` directory. The 1,020 masks include 311 early holdouts, 154 new harbor controls and 555 original handles from 1450 through 2004. Alpha hides light behind the petal. The 1296 to 1450 foreground also serves as a control for the new light. Retain the originals in their own folder. The new city engine uses a second library and a separate fold folder.

Run the two city plate passes at 1920 by 1080, with 48 samples per pixel for Harbor, 48 on the Strip before 1860 and 64 thereafter. Check 1660, 1689, 1692, 1704, 1722 and 1723 in both sets. Keep all four channels of the near view. Retire a stale background, its fold and the related picture group together if the underlying geometry, shader or lighting changes. Keep sample and lens records with the rebuild. The Strip's mist pass needs the generated C++ source, mesh and visibility structures until compositing finishes.

For saved sets keep `strip/camera.npy`, `detail3d.bin` and `practicals.bin` from the verified archive. Rebuild the 19 inherited street buffers and compare them to that edition's manifest. Use the [set construction steps](strip/HANDOFF.md#set-construction-and-source-maintenance) separately for design changes. The two Harbor ranges below use the checked final shader. Keep each range's exposure log for [the frame inventories](REOPEN.md#8-record-the-accepted-exposures).

```sh
harbor_pass() {
    "$PYTHON" -u -m heart.journey.harbor.render --garden liberty/garden --width 1920 \
        --threads 1 --samples 48 --out "$WORK/port/prints" "$@"
}
harbor_pass --build 1296:1536 >>"$PORT" 2>&1
harbor_pass 1536:1724 >>"$RIVER" 2>&1
"$PYTHON" -m heart.journey.strip.base
"$PYTHON" - "$SCENES" "$WORK" <<'PY'
import json, sys
from pathlib import Path
from zipfile import ZipFile
from heart.journey import sources
from heart.west import inputs
scenes, work = map(Path, sys.argv[1:])
with ZipFile(scenes / sources.PACKS['strip'][0]) as archive:
    manifest = json.loads(archive.read(sources.MANIFEST))
if inputs.hashes(work / 'strip/mesh', inputs.RENDER) != manifest['street_buffers']:
    raise ValueError('Street buffers differ from the archived set')
PY
"$PYTHON" -m heart.journey.strip.checks
"$PYTHON" -m heart.journey.strip.build
"$PYTHON" -m heart.journey.strip.panes
"$PYTHON" -m heart.journey.strip.spray
lake_pass() {
    "$PYTHON" -u -m heart.journey.strip --size 1920x1080 --threads 1 \
        --out "$WORK/boulevard" --samples "$1" --start "$2" --end "$3"
}
lake_pass 48 1660 1860 >>"$LAKE" 2>&1
lake_pass 64 1860 2004 >>"$LAKE" 2>&1
"$PYTHON" -m heart.journey.strip --verify
"$PYTHON" -m heart.journey.strip.panes --check
cd "$WORK/heart"
"$PYTHON" -m heart.space.stage_matter "$COSMOS_PACKS"
"$PYTHON" -m heart.space.build matter
JOURNEY_CHECK_STAGED=1 "$PYTHON" -m unittest heart.journey.test_light heart.journey.arrivals.test_journey
```

Only the verified cosmos part with the webB numerical field is needed here. The pack folder holds the original compressed part. Stage checks both the archive and the extracted member. No image or telescope layer is needed. Build matter in the folder containing structures, then run all title commands from that folder.

## 3. Rebuild the light in order

1. In [optics.py](optics.py), use the West approach until the new sea takes over. Blend simultaneous complete pictures from 1296 to 1334. The route carries the camera, visit order and underlying grades. The small weather grid only controls low-frequency haze, color and light scatter. Review the dark water separately from the skyline.
2. Project the actual gold face centroid calculated from the new Liberty mesh. The horizontal glow has a moving source, a local brightness test and a short peak at 1462. Move the flash with the music only if that clock changes. Check for a double highlight at the edges.
3. Prepare the far side of the window first. Light the [individual rooms](strip/panes.py) on the original street plate. Apply [distance separation](strip/distance.py) in the same lens. Use the near layer's fourth channel as the amount looking through the window. Blur its premultiplied light and weight together. From 1686 to 1712 add up to 79 px to the inherited defocus. From 1694 to 1718 reduce the near weight by up to 58 percent. These values let the horizontal bars disappear early enough to keep the lake visible. At 1722 and 1723 every sample has passed through.
4. Use [spray.py](strip/spray.py) after weather and before relighting the flower. Sample one in eleven launch indices from the same moving nozzles. Delay the smaller drift, then project with the production shutter. Use the actual water, lamps, terrace and tree visibility to limit warm scatter. The small optical grid is 640 by 360. Apply only a feathered local change to the original full-size plate. The effect enters over 1724 to 1755 and leaves over 1931 to 1961. Use amount zero to compare the clean lake.
5. In [fold.py](fold.py), preserve the 13 mm reference width and wind rotation. Adjust focal length and distance together so a lens change has no screen-size jump. Follow the Harbor lens after 1490, cross between the cameras from 1660 to 1722, then match the incoming aerial by 1997. Derive incoming RGB in four wide lobes from the moving plate in linear light. Use the evaluated petal at shutter open and close. Trace 64 low-discrepancy samples per pixel through the original bending mesh. Scale original fill by 0.775 times the local shell response. Keep the ribs darker. Compare the face against the lit windows and the edge against the sky.
6. Apply [the original foreground transfer and grade](../route.py). Preserve the previous dusk match at 1937 to 1974 and the original foreground from 1997. Compare 1997 through 2004 with West, and the retained aerial plate at 1998 through 2003 before the foreground.
7. In [pollen.py](pollen.py), project the skinned margin at each release. Select a real vertex near the outward silhouette. Estimate its velocity over 0.48 frames, then solve drag plus a small downward deflection relative to the moving camera. Integrate seven weighted times spanning 0.40 frame. Depth changes the width of a grain. Use alpha to protect the tissue. Apply light on a soft shoulder. The seed 60821 produces 109 emissions across the flight. The maximum simultaneous count is nine. The 24 Hz path is independent of render order. Review at playback size before increasing strength.
8. Use [heartlight.py](heartlight.py) for the final phrase. It re-exposes the original particle field under the type. Subdue only the region directly behind the letters. Keep the type at its original coordinates. The reveal propagates over 4.25 frames from left to right, then settles to ivory. The face and line do not move. See [the type specification](../../../docs/studio/TYPE.md). Keep the verse and closing contact clear of added effects.

## 4. Print, join and verify

Begin each set of lighting, geometry, material or camera changes with a fresh `flight/fold` directory. Keep earlier exposures with their version until comparison is done. Each new exposure has a `.light` digest of the frame, sample count, incident light array and exact RGBA file. A changed or unpaired file stops a restart. Use an empty directory to remake the affected group. The digest checks the incoming light and the saved print. It cannot detect a changed shader, camera or model.

Use the approved West lossless-sound master and matching 24-bit WAV. Run the [arrival finisher](arrivals/HANDOFF.md) in its own process with the restored walk tree. Write the reel and its receipt directly into the coordinator's output folder. To reuse an already checked pair, copy both `ending.mp4` and `ending.checks.json` to that folder and omit the `arrivals.finish` command. Keep the build and geometry check for the acting comparison and stills. Run the receipt check in both cases.

```sh
(
    cd "$STAGE"
    export ONE_PETAL_WORK="$WORK/walk"
    g++ -O3 -march=native -std=c++17 -fPIC -shared film/recut/finish.cpp -o "$ONE_PETAL_WORK/finish.so"
    bash film/heart/fall/build.sh
    "$PYTHON" -m heart.fall.check --geometry
    "$PYTHON" -u -m heart.journey.arrivals.finish "$WORK/output/ending.mp4" --threads 3
)
"$PYTHON" - "$WORK/output" <<'PY'
from pathlib import Path
import sys
from heart.journey import release
for first, stop, path in release.sources(Path(sys.argv[1]), (release.ARRIVAL,)):
    print(path.name, first, stop, release.sha(path))
PY
```

Check for frames 3528 through 3887, 360 distinct uncompressed image digests, foreground digests, 48 foreground samples and the fixed 8.55 px aperture. The reader compares the reel SHA-256 with the receipt. The [production archive](REOPEN.md#9-keep-a-review-record-with-the-cut) also compares it with `reels["3528"]` in the assembly log. Inspect both greetings and the landing with the foreground in place. For the silent acting comparison in [step 3](REOPEN.md#3-inspect-movement-and-sound), keep the two walk libraries even if reusing the completed reel.

Check the 19 inner cut points on the specific master. Each section runs independently. Omit completed starts on resumption. The trial assembles the first revision into the full timeline, checks it and discards the temporary file. Allow one temporary master of space. Use an unused DEST.

```sh
cd "$WORK/heart"
journey_print() { "$PYTHON" -m heart.journey.release "$WORK/output" "$WEST" "$@"; }
journey_print preflight
journey_print reel 298 --threads 1
journey_print assemble "$MIX" "$DEST" --test
journey_print reel 666 816 984 1152 1200 3203 --threads 1
journey_print reel 1296 1368 1536 1692 1908 --threads 2
mkdir -p "$WORK/log"
journey_print assemble "$MIX" "$DEST" >"$WORK/log/assemble" 2>"$WORK/log/assembly.log"
```

The [assembler](release.py) checks half-open coverage, parameter sets, packet order and each raw receipt. It rejects moved cut points, mismatched groups or an incorrect finishing lens. It decodes the entire result and compares the decoded lossless mix with the approved WAV. Inspect the actual picture across joins and play with sound. Retain the validation receipts with the private recovery package. The existing WAV and optional subtitle file have no editorial changes. Retain the camera and 38 office plates through [both window tests](REOPEN.md#check-the-rail-and-the-window-lights) after making the screenings.

## 5. Evidence during production

- A trial substituted frames 298 through 345 into a complete 3,888-frame print. The new 48 and the retained 3,840 passed packet checks. The full video decoded and the PCM digest matched.
- The original width and angular pose survived every half-frame of the revised city move. The source layer and the 64-sample version at 1462 had matching silhouettes. A test of sampled releases found the expected direction, occlusion and short lives.
- The first relight competed with the sky. A reduced side highlight and the revised shell response kept the veins visible. The first pass over the glass left the rails too long. Review the new focus curve against the spoken directional cue.
- Separate the production studies from delivery. A full-strength reflected sky flattened the tower interior. The final material settings and photo comparisons are in [the Harbor handoff](harbor/HANDOFF.md). The source registers distinguish the test version from the final view.

## 6. Compare one movement across editions

1. Use the matching West master and Journey master in private storage. Install PyAV 19 and NumPy on the edit interpreter. The [continuity checker](continuity.py) opens a local file with a single progressive 1920 by 1080 video track. It rejects corrupted frames, an unexpected frame count or a gap in the 24 fps timestamps. Set REVIEW to a fresh directory. Run from the film directory or set the import path to it.
2. Inspect the report in film order. The entries in review are moments to examine, spaced by at least seven frames. Check the original and the change before deciding on a correction. The report uses area averages at 320 by 180 and 8-bit luma estimates. It subtracts the overall exposure shift when measuring spatial change. A small hand, fine spray or a subpixel camera tremor may be invisible in that measure. Reopen the full raster. Use the frame after the transition as the join number.
3. Duplicate pairs require the decoded native samples to match. Quiet spans include the frame preceding the first low change. Check the head and tail of each span with sound. A quiet hold on the blossom serves a different purpose from a mid-flight stall. The available four frames on either side of a join are in seams. Additional points below cover open water, the window, the television and the flower touching down.
4. For an excerpt give the absolute first frame with `--first`. Use 630 for the wall study. Never compare the audio fades of excerpts against the uncut dialogue. Compare the lossless master directly. Keep the JSON in the private record. No audio or screen images are embedded.

```sh
for version in West Journey
do
    case "$version" in
        West) movie="$WEST" ;;
        Journey) movie="$DEST" ;;
    esac
    "$PYTHON" -m heart.journey.continuity "$movie" "$REVIEW/$version.json" \
        --seam 1231 --seam 1660 --seam 1724 --seam 2232 --seam 2472 --seam 3731 --top 24
done
```

Use the [film book](../../../docs/studio/builders/README.md#film-guide-and-matched-frames) to recreate matched stills with exact presentation clocks after joining.
