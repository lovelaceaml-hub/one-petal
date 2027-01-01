# Studio setup and build

## Restore Clear

1. Start from the intact Journey master. Follow [the Clear procedure](../../film/heart/lettering/README.md#clear) with [the two repair ranges](../../film/heart/clear.json). The eight-range Light plan would restore the six retired titles.
2. Check the [decoded master](../STATUS.md#clear) with the [comparison frames](TYPE.md#clear). Keep the original soundtrack and caption timing. Use Clear when making new chapter prints and illustrated examples.
3. Keep the older lettering recipes, storyboards and five-moment clip in History. The steps below reproduce those earlier editions.

## Restore Light

For the saved Light 02 edition, check the original source manifest against its own snapshot. The current verifier has additional plan checks. Old archive notes describe the former storage location. Use [the current project](WORKFLOW.md#private-delivery) for any restored work.

From the repository root, point WORK at a new private folder, SOURCE at the Journey master and PRODUCTION at the three archived Light ZIPs. The following read-only comparison checks the code, source film and packages without extracting the production assets.

```sh
set -eu
umask 077
SNAPSHOT=731782bca5463118f30abddc0df86950dbceb75c
mkdir "$WORK/historical"
git archive "$SNAPSHOT" film/heart/lettering | tar -x -C "$WORK/historical"
CODE="$WORK/historical/film/heart/lettering"
python -I -S "$CODE/supplement.py" --verify-only --code "$CODE" --source "$SOURCE" --output "$PRODUCTION"
```

To edit Light, use a separate checkout of the same snapshot for the steps below. Verify the extracted inputs and evidence separately.

1. Use [the Light recipe](../../film/heart/lettering/README.md#light) for software, package checks, source revision, environment and controls. Use the lossless-sound Journey master. A different source invalidates the masks.
2. The editable packages contain the alphabet and masks, the city layers, then the Light 02 materials, plan, build evidence and earlier study. Follow the third package first. The master and high-rate screening have separate sets of recovery parts. Use the restoration note in the corresponding folder.
3. Restore outside the checkout. Use the [delivery steps](../../film/heart/lettering/delivery/README.md). Compare the frame count, original packets, colour, sample clock and [measured results](archive/STATUS-HISTORY.md#light). Inspect a foreground edge and three motion samples per cue. Use the [Light illustrations](../../film/heart/lettering/board/README.md) for historical recovery only. Preserve the active Clear storyboard and its chapter links.

### Rebuild the optional review clip

Use the restored Light master, the same Journey WAV and the matching join receipt. Keep the main guide and its tabs intact. Keep this clip with the Light study in History. Use the full film for the uninterrupted travel and the separate chapters for longer comparisons.

```sh
python -m heart.review_light "$MASTER" "$MIX" "$PRINTS/Five moments.mp4" "$DATA/checks/records/Join2.json"
python -m heart.review_light "$MASTER" "$MIX" "$PRINTS/Five moments.mp4" "$DATA/checks/records/Join2.json" --verify
```

The [review edit](../../film/heart/review_light.py) starts at frame zero. Its five windows begin at 0, 5.5, 10, 15 and 24.5 seconds. The reference ranges in the code are half-open film frames. Three frames of handle on either side make the sound transition. The final shot includes the complete spoken sentence. The story master and the seven chapter prints stay independent of this file.

## Restore Journey

1. Start with the original East to West master, the unchanged WAV and the approved captions. Check the file hashes before restoring anything else. For viewing, use the existing film or the private master archive.
2. Use the [recovery map](journey/RECOVERY.md) to select the relevant scene or source pack and the [reopen procedure](../../film/heart/journey/REOPEN.md) for executable steps. The arrival set uses its own work root. Keep the six motion archives together.
3. Check an endpoint and a middle frame at 1920 by 1080. Restore only the changed picture group and the necessary handles. The [edit decisions](journey/decisions.json) give all 13 ranges. Retain the camera file and the 38 near-window plates through the master and compact checks.
4. Read the review archive and [finished results](archive/STATUS-HISTORY.md#journey). For a new export, compare every picture, all 19 caption events, the full audio clock and the moving TV in all four prints. Take fresh guide images from the joined master. [Rebuild the books](builders/README.md#journey) before clearing your work folder.

## Restore the West parent

The [East to West recipe](../../film/heart/west/README.md) starts with the intact Morning master. Only restore the closing layers if the lens, lettering or performance changes. For a new city view restore the sky packages, world and city source data, tissue and existing flight. Keep the original 24 Hz clock.

## West restoration notes

1. Check the [setting differences](style.json) before building. Use separate source and destination folders. Keep the retained master and new audio outside the checkout. Allow for the two transparent transition inputs, independent HEVC sections, a temporary full splice and a new destination. Check available space before encoding and before assembling the split archive.
2. Restore only the missing packages, following the [studio recovery steps](#short-restore-with-the-baked-flower) for Morning and [West build](../../film/heart/west/README.md) for the cities. Use a private staging tree when the runtime expects a directory beneath the renderer. Verify the source manifest and each restored file. Copy changed code to staging before compiling either shared library. Set `ONE_PETAL_WORK` and put the staging tree first on `PYTHONPATH`.
3. Keep the city geometry checker output beside the local build manifest. The West run used Shapely 2.1.2 with GEOS 3.13.1. Its checked city file has SHA-256 `18a29f2c3c1e4d120404c89323628aba87c8042355c3d87cbe0ff55aee8e69af`, 1,498,939 vertices, 1,660,696 triangles and 8,119 IDs. The older file hash belongs to the preceding build. Check orientation, extents, coverage and corridor using [check.py](../../film/heart/harbor/check.py). Retain the private source manifests to preserve the exact build.
4. Render the selected ranges and keep development images outside production folders. Check the near and far images, including the glass alpha plane, before applying the foreground and finish once. Inspect the first and last images at the new fixed aperture. Compare the decoded sound and captions with the [sound recovery](SOUND.md). Use the [join and playback steps](../../film/heart/west/README.md#join-just-the-selected-pictures) after the selected pieces pass.
5. Test one complete decoding of each finished file. Verify the private copies by digest and folder. Reassemble the split archive and match its movie digest. Leave the delivered files, restoration records and the earlier edition in their own homes. Retire the temporary build only after verification.

## Morning base edition

This guide adds the Morning ending to the revised Invitation. The output keeps the existing master through frame 3527 and replaces frames 3528 through 3887, inclusive. That is 360 frames at 24 fps. Start from the exact approved revised Invitation master and preserve it until the new master passes the checks below.

## On this page

- [Scope and source of truth](#scope-and-source-of-truth)
- [Runtime and dependencies](#runtime-and-dependencies)
- [Workspace and inputs](#workspace-and-inputs)
- [Build the Morning ending](#build-the-morning-ending)
- [Validate and review](#validate-and-review)
- [Recovery, storage and rollback](#recovery-storage-and-rollback)

## Scope and source of truth

The [studio index](README.md) is the entry point for this folder. The [shot notes](../SHOT-NOTES.md) describe the revised Invitation changes and the review criteria. The [Morning handoff](../../film/heart/sunrise/HANDOFF.md) owns the set, motion, finishing and screening procedures. The [Heart build record](../../film/heart/HANDOFF.md) describes the shared scratch layout and original set dependencies. The [status record](../STATUS.md) distinguishes completed checks from work still needing review.

Build the previous revised Invitation only when its accepted master is unavailable or the previous picture itself must change. In that case, use the rebuild sequence in [shot notes](../SHOT-NOTES.md) and the [revision handoff](../../film/recut/HANDOFF.md). Do not repeat those stages just to add Morning.

The historical 4K and bulk-render instructions elsewhere in the repository are not launch instructions for this change. Use the current cloud host. Check the timing, resources and restored packages before a new exposure. Ask before new cost or a change of access.

## Runtime and dependencies

Use two isolated Python contexts. Keep the scene tools on the Blender Python that imports `bpy`. Run frame assembly and media checks with the picture and finishing Python. Do not mix their package directories. Set paths through variables so the checkout and all work products can live in different locations.

```sh
export ROOT="$PWD"
export WORK="/path/to/private/work"
export PYTHON="python3.12"
export BLENDER_PYTHON="/path/to/blender/python"
export DEPS="/path/to/picture/packages"
export BLENDER_DEPS="/path/to/blender/packages"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1

picture_python() { PYTHONPATH="$DEPS:$ROOT/film:$ROOT" "$PYTHON" "$@"; }
scene_python() { PYTHONPATH="$BLENDER_DEPS:$ROOT/film:$ROOT" "$BLENDER_PYTHON" "$@"; }
```

Use private, locally controlled paths for `WORK`, `DEPS` and `BLENDER_DEPS`. These paths and all media stay outside the checkout. The commands below use those variables and do not prescribe a provider or a credential.

The inspected cloud picture runtime was Python 3.12.14 with NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0, OpenCV headless 5.1.0.95, PyAV 19.1.0, OpenEXR 3.5.5, Numba 0.63.1, SoundFile 0.14.0 and trimesh 5.2.6. The inspected Blender runtime was Python 3.13.5 with `bpy` 5.3.1, NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0.0, OpenCV headless 5.1.0.95, OpenEXR 3.5.5, Numba 0.68.1, Shapely 2.1.2 and triangle 20250106. Blender reported Cycles support built with Embree. These are metadata observations from the available environment, not a clean machine install or proof that a full render completed.

The inspected finishing tools were FFmpeg 7.1.5 and g++ 14.2.0. FFmpeg includes `libx264`, `libx265` and ALAC encoders. The foreground uses the staged Embree **4.4.0** library and its TBB under `film/world/ext/embree` per [the data ledger](../../tools/sources.csv) and [the compiler script](../../film/heart/fall/build.sh). The host package 4.3.3 has a different build. The Morning procedure needs a C++17 compiler to build its finishing routine. Run `g++ --version`, `ffmpeg -version` and `ffmpeg -buildconf` in the target environment before using it.

Repository lock files pin a separate Python 3.13 cloud job environment with hashes. `tools/lock/vegas.txt` includes the `triangle`, Shapely, OpenCV and OpenEXR pins used by the set workflow. `tools/lock/blender.txt` pins `bpy` 5.3.1. The inspected Python 3.12 picture environment is not represented by a repository lock. For a fresh standard job environment, first inspect `bash tools/setup_cloud.sh vegas --list`. Use the setup script only in a disposable, isolated Python 3.13 environment after confirming the host and required disk space. Do not infer that the 3.12 package snapshot is exactly reproduced by those CI pins.

Check the active interpreters and only the packages this workflow uses:

```sh
picture_python -c 'import sys; print(sys.version.split()[0])'
picture_python -c 'import importlib.metadata as m; print(*(f"{n}=={m.version(n)}" for n in ("numpy", "scipy", "Pillow", "opencv-python-headless", "av", "OpenEXR", "numba", "soundfile")), sep="\n")'
scene_python -c 'import bpy, importlib.metadata as m; print(bpy.app.version_string); print("Cycles available", bpy.app.build_options.cycles); print("triangle", m.version("triangle")); print("Shapely", m.version("shapely"))'
ffmpeg -version | head -n 1
g++ --version | head -n 1
```

## Workspace and inputs

Make a new empty work directory for each revision. Keep the approved master, the earlier source masters, the original audio, private picture archives, Blender source files, staged inputs and every output in private storage. Do not copy them into Git, even temporarily. The [public source ledger](../../film/assets/SOURCES.csv) is for public-source records, not a place for private paths or private media.

The Morning rebuild depends on the matching revised Invitation master, the checked set and vehicle data, the foreground from the existing build, the original camera and shape data, and the matching moving-pass archives. The [Morning handoff](../../film/heart/sunrise/HANDOFF.md) lists the expected content and build order. It also names the individual performance source and pinned model inputs. Obtain these only from the authorized source pack or their documented public source. Never substitute an archive from another cut.

Start with one empty private directory. A full restoration combines eight set archives and three baked flower archives, all under the same directory. Check the archive’s listed SHA-256 before extracting and verify its included `SHA256.txt` against the restored files. Keep the six motion archives together with the set archive and the three matched empty exposures. The motion set covers frames 3535 through 3887. Do not merge files from an older motion pass, even if the filenames match. If the required checksums or inputs are missing, stop and recover the matching pack before building.

Use `$ONE_PETAL_WORK` as the one scratch root expected by the Heart modules. Inside it, keep distinct directories for source archives, prepared set and foreground, motion, temporary finishing output, review reports and final output. Keep original files immutable. The [Morning handoff](../../film/heart/sunrise/HANDOFF.md) and [fall build notes](../../film/heart/fall/README.md) define the authoritative subdirectory and file conventions.

## Build the Morning ending

Use a disposable **staged project tree** with the checked bloom, Vegas and world inputs at the locations the modules expect. Set ROOT to this tree before using the functions above. Start in that tree. The final frame of this edit is 3887.

### Choose the smallest necessary rebuild

| Intended change | What to use | What to regenerate |
| --- | --- | --- |
| Copy or screen the film | Delivered master or existing viewing copy | Nothing |
| Change type, finishing curve, optical focus or crop within the current view | Matched set, guest and blossom packages | The lens pass and exports |
| Change gestures, clothing or routes | Current clean set and unmodified blossom | All affected motion and matching empty exposures, lens and exports |
| Change the physical camera, building, vehicles or lighting | Approved survey and source models | Set, all matching exposures and lens. Check flower perspective and sunlight again |
| Change the flower or stone | Set and matching movements if the physical view is unchanged | The affected foreground passes, lens and exports |

### Common preparation

```sh
set -eu
cd "$ROOT"
export ONE_PETAL_WORK="$WORK"
mkdir -p "$WORK/input" "$WORK/output" "$WORK/review"
g++ -O3 -march=native -std=c++17 -fPIC -shared film/recut/finish.cpp -o "$WORK/finish.so"
```

Set `PREVIOUS` to the exact revised Invitation master. It has a ten-bit HEVC picture and 24-bit ALAC sound. Keep the corresponding earlier viewing copies for the screening step. Verify the source handoff before writing any output. The two routes below are alternatives.

### Route A. Reuse the existing set and moving guests

Use the [short restore](#short-restore-with-the-baked-flower) if you have all eleven ZIPs. Use the following alternative for only the eight set archives. Its first two archives also supply the overlap sources and a reference list for the flower. Keep that reference list separate from regenerated hashes. With `PACKS` set to the folder of numbered ZIP files, after checking the archive hashes in the private Read me, run

```sh
(
  cd "$WORK"
  for file in "$PACKS"/0[1-8]*.zip
  do
      unzip -n "$file" -x SHA256.txt
      unzip -p "$file" SHA256.txt | sha256sum --check --quiet -
  done
)
```

The command above restores parts 01 to 08 only. When parts 09 to 11 are available use the combined restore below instead of that loop. If verified foreground plates are already present, jump to validation. If absent, rebuild just the flower and ledge as below. A clean restore does not need the set or guest render commands.

### Short restore with the baked flower

Point `PACKS` at the eleven verified ZIPs. Use this **in place of** the common preparation and the extraction loop above, with `WORK` empty. The first command verifies and restores the set and all three baked flower inputs. The compiled code remains local to the machine. Use the checked 4.4.0 Embree and TBB libraries described above.

```sh
cd "$ROOT"
export ONE_PETAL_WORK="$WORK"
picture_python -m heart.sunrise.packs restore "$PACKS" --root "$WORK"
mkdir -p "$WORK/input" "$WORK/output" "$WORK/review"
g++ -O3 -march=native -std=c++17 -fPIC -shared film/recut/finish.cpp -o "$WORK/finish.so"
bash film/heart/fall/build.sh
picture_python -m heart.fall.render --threads 3 --size 1920 --samples 48
picture_python -m heart.fall.check --seam --plates --digest "$WORK/review/rebuilt.sha256"
cmp "$WORK/fall/checked.sha256" "$WORK/review/rebuilt.sha256"
```

When the versions match, the foreground can be retraced without scene export or baking. A different CPU or dependency can affect floating point rounding. Investigate a mismatch before substituting a picture. The full creation and checking commands are in the [pack guide](../../film/heart/sunrise/HANDOFF.md#assemble-a-recovery-set).

### Route B. Rebuild the set and movement

Work from a **different empty work area**. Use the walking and model sources pack and approved source frames 1760 to 1764. The data preparation in the [Morning handoff](../../film/heart/sunrise/HANDOFF.md) precedes these commands. Mark the run with the code revision and all input digests. This is the expensive route.

```sh
scene_python -m heart.sunrise.reference
scene_python -m heart.sunrise.set --name originalGrounds --size 3200 --samples 64 --threads 3
scene_python -m heart.sunrise.check --cars --people --all
scene_python -m heart.sunrise.manifest "$WORK/review/cast-fleet.json"
picture_python -m heart.sunrise.soles --report "$WORK/review/soles.json"
scene_python -m heart.sunrise.moving --threads 4
```

Use a separate process per exposure density. The default launcher already splits these groups. If restarting, reuse only fully written exposures from exactly the same build. Moving samples per pixel are 16 on [3573,3735), 8 on [3552,3573) and [3735,3784), and 6 on the remaining visible intervals [3535,3552) and [3784,3888).

### Foreground if absent or changed

This is the production recipe for Morning. The earlier [flower rebuild](../../film/heart/fall/README.md) shows lower sample counts. Supply the original lamp frames and restored project data before using it.

```sh
here=film/heart/fall
dst="$WORK/fall"
mkdir -p "$dst"
scene_python "$here/model.py" "$dst"
picture_python "$here/rock.py" "$dst"
bash "$here/build.sh"
picture_python "$here/bake.py" --count 64 --threads 1
picture_python "$here/register.py"
picture_python "$here/check.py" --geometry
picture_python "$here/render.py" --threads 3 --size 1920 --samples 48
picture_python "$here/check.py" --seam --plates --digest "$WORK/review/rebuilt.sha256"
```

## Validate and review

Run the focused checks with the same interpreter and data used by the build. These commands are available in the repository procedure. They are not evidence of a passing result until run against this revision.

```sh
picture_python -m heart.sunrise.test_exposure
picture_python -m unittest heart.sunrise.test_exposure heart.sunrise.test_motion heart.sunrise.test_screening heart.sunrise.test_packs
picture_python -m heart.sunrise.inspect_motion --report "$WORK/review/walk.json"
picture_python -m heart.sunrise.lens "$WORK/review/look" --frames 3612 3644 3670 3726 3863
```

The set check covers vehicle and visitor clearances and the tested interval through the ending boundary. The unit tests cover exposure, movement and screening behavior. The motion report inspects restored exposures. Review its silhouette footprints, adjacent masks and reflected-light changes. The lens command generates stills for the listed gestures and landing. Inspect those stills, then watch the complete ending at speed with sound, silently, and frame by frame across the join. Check planted shoes, open doors and access lanes, the glance and answering gesture, flower contact, final hold and the absence of a presentation fade. Confirm the cut still has 3,888 frames at 24 fps and that its 48 kHz stereo audio remains aligned.

Do not call an unrun check passed. Save its output under the private review directory. The [status record](../STATUS.md) and work handoff should say which package versions, source pack checksums, commands and review observations were actually verified.

### Join after the look check

Point `ENDING`, `COMPACT` and `PLAY` at the matching prior AVC chapter, compact and full viewing copies respectively. The chapter has its own approved audio. Use a fresh destination.

```sh
export RESULT="$WORK/output/morning-master.mp4"
picture_python -m heart.sunrise.assemble "$PREVIOUS" "$RESULT" --threads 3
picture_python -m heart.sunrise.screening "$RESULT" "$ENDING" "$WORK/output/ending.mp4" --chapter --threads 3
picture_python -m heart.sunrise.screening "$RESULT" "$COMPACT" "$WORK/output/compact.mp4" --small --threads 3
picture_python -m heart.sunrise.screening "$RESULT" "$PLAY" "$WORK/output/play.mp4" --threads 3
```

Use the independent checks in the [screening record](../../film/heart/sunrise/HANDOFF.md#make-the-viewing-copies). The master edit is at 3528. The preceding independent group of the viewing copies starts at 3497. Optional captions stay off by default.

## Recovery, storage and rollback

Use a new work folder when switching camera, set, motion or package versions. A repeated pass can reuse a complete exposure only when its inputs match. A failed checksum, incomplete archive, missing exposure, media decode error or unexpected frame count is a stop condition. Restore a clean matching pack and rerun the smallest affected stage. Do not work around a failed check by reusing partial files or an old render directory.

Keep intermediate storage to the changed ending and the assets needed to reproduce it. This is a CPU workflow and needs no graphics card. Monitor free space before restoring archives or starting a pass. Remove disposable intermediates only after the new master, review reports and a separate backup have all been checked. Preserve the previous master and source packs. No bulk 4K output is needed for this edit.

If validation fails, keep `PREVIOUS` untouched, discard the unverified destination from consideration, and correct the specific input or stage in a fresh output folder. If review rejects the change, return to the previous master and retain the failed result only as private diagnostic material until the issue is understood. Do not publish or launch another expensive render without fresh evidence and explicit authorization.
