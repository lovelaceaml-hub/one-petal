# One Petal picture finishing

## Clear

Clear is the current private print. Use the [Journey master](../journey/REOPEN.md) and the [two restoration windows](../clear.json). Preserve the opening and departure cleanup. Leave the blossom, Great Wall, ocean, both cities and galaxy free of the six environmental titles. The original sound, optional captions, location, scale marks, heart, verse and invitation stay in place.

Use [the delivery environment](delivery/README.md) and unpack the private Clear recovery ZIP into a fresh folder called DATA. For a join with the saved groups, the smaller assembly kit also works. It contains the five verified groups, plan, receipt and comparison results. Keep the full recovery ZIP for changing plates and illustrations. The key `light-02` identifies the original five clean picture groups. Keep it to verify their receipts. The selected ranges alone define this edit. Frames 6 through 85 and 482 through 562 use the clean pass. Of the 3,888 frames, 236 are in those groups and the other 3,652 retain their original Journey picture packets.

For an exact delivery, use the five master volumes or the six screening volumes in Recovery. Keep each set in its own directory, follow its restoration note, then compare the extracted file and size with the private register. Play the single compact film at the project root for review. A fresh screening encode may differ in bytes.

To rebuild the master, start in the repository root. Set absolute paths for the variables below and use a fresh private workspace.

| Variable | Contents |
| --- | --- |
| DATA | Extracted Clear recovery folder with `clear.json` and `groups/` |
| SOURCE | Journey master with HEVC Main 10 picture and lossless ALAC |
| MIX and SRT | Unchanged Journey WAV and English SRT |
| WORK and PRINTS | Empty folders for checks and finished copies, outside the checkout |
| CHAPTERS | Folder of the seven existing Clear clips, for the optional chapter check |

```sh
set -eu
umask 077
REPO=$(git rev-parse --show-toplevel)
export PYTHONPATH="$REPO/film/heart/lettering:$REPO/film:$REPO${PYTHONPATH:+:$PYTHONPATH}"
export ONE_PETAL_WORK="$WORK" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$WORK" "$PRINTS"
PLAN="$REPO/film/heart/clear.json"
MASTER="$PRINTS/One Petal - Clear Master.mp4"
cmp "$PLAN" "$DATA/clear.json"
python -m delivery scan "$SOURCE" "$PLAN" > "$WORK/scan.json"
python -m delivery join "$SOURCE" "$PLAN" "$DATA/groups" "$MIX" "$MASTER" --receipt "$WORK/clear-master.json"
python -m delivery verify "$SOURCE" "$MIX" "$MASTER" --receipt "$WORK/clear-master.json" --plan "$PLAN"
```

Check the master against the register before making another print. The scan selects groups starting at frames 0, 48, 442, 490 and 538. Compare the requested 161 frames with the 236 frames covered by those groups. Save the receipt with the working records.

For a new viewing copy and a check of the existing chapters, run

```sh
python -m delivery chapters "$MASTER" "$MIX" "$CHAPTERS" --verify --records "$WORK/chapters"
python -m delivery movie "$MASTER" "$MIX" "$SRT" "$PRINTS/One Petal.mp4" --compact --threads 3 --receipt "$WORK/compact.json"
```

For new clean plates, use a fresh cache with `ONE_PETAL_CLEAN="$DATA/clean.zip"` and `--renderer clean:restore --mode u8 --crf 9`. The [clean pass](clean/README.md) contains no environmental text. Keep the original Journey mix and all 19 optional English cues. The high-rate copy reused Journey's AVC outside frames 0 to 108 and 440 to 582 inclusive. The private recovery package holds the exact assembly instructions and screening checks. Rebuild chapter 01 and verify all seven chapters against Clear. Chapters 02 through 07 can use the intact Journey files.

Review frames 298, 663, 1253, 1636, 1717 and 3019 along with their moving surroundings. The old lettering is available only for historical comparisons. Keep it out of the active storyboard and production notes.

## Light

This section documents the retired print. For the archived checks, use the [matching source snapshot](../../../docs/studio/SETUP.md#restore-light). Current tools have changed since that package was signed off. Follow the current [private delivery workflow](../../../docs/studio/WORKFLOW.md#private-delivery) when an older package mentions a previous storage location.

Five moments belong to the petal. In the first, a flower opens a space between two branches. In the last, the light of the galaxy completes a word. Let the eye find those details while the film keeps moving.

Light 02 is a finished private print from the [Journey master](../journey/REOPEN.md). The clock is unchanged, from frame 0 to 3887 at 24 fps. [View the cue map and layer diagrams](../../../docs/studio/TYPE.md#light-cue-sheet) and the [illustrated guide setup](board/README.md). The actual frames, moving examples, receipts and fonts stay in private storage.

## First things to check

| Picture | What the viewer should see | What to adjust |
| --- | --- | --- |
| 298 | The bud hides part of ONE PETAL. The letters carry the veins and colour of the near blossom. | [Branch track](comps/choreography.py), [extra flowers](petal/bud/README.md) and [flying petal](petal/README.md) |
| 663 | The trees interrupt individual letters. MOUNTAINS stays with the slope as the camera overtakes it. | [Projected corners](east/RIDGE.md), forest patch and local mist in [the exposure](comps/expose.py) |
| 1253 | Open water moves inside SEAS and scatters the reflected light under it. | [Horizon](east/EAST.md) and [water response](surface/README.md) |
| 1636, 1717 | The spire and the petal cross EAST. Glass passes between the two words. The wheel, tower and sphere partially hide WEST. | [City anchors](west/skyline.py), [mattes](west/README.md) and the two local white points |
| 3019 | The spiral lights the O in YOU. Its arms keep moving as the word disappears. | [Star and cloud layers](space/cosmo/README.md) and [core position](comps/choreography.py) |

Use the [actual cue sheet](editorial/shots.json) for design and the [eight half-open ranges](editorial/render.json) for rendering. In addition to six titles, two passes restore the old printed captions on the opening and departure. The second [clean plate](clean/README.md) estimates the hidden texture from neighbouring frames. The temple location, scale labels, heart, invitation, closing focus and soundtrack remain on the Journey clock. Keep the earlier 14-cue treatment under History.

## Restore the session

1. Restore an unmodified **Journey** master with lossless ALAC, its WAV and its English caption file. Keep all source media outside the checkout. Read the delivery register before unpacking. The Light screening is a viewing file.
2. Recover the three separate editable packages together. Use the third package's restoration instructions. Volumes 01 and 02 supply the shared fonts with their licence notices, the [Blender alphabet](glyphs/README.md), clean patches, petal mattes and city masks. The earlier plan in those volumes belongs to the first study. Volume 03 supplies the current plan, materials, bud pass, code hashes and checks. Keep its archive folder off the import path.
3. Compare the outer SHA-256 checksums with the independent register. Extract the outer packages into one fresh private directory. Verify each manifest. For repeatable work use the same code revision as the one in the restored record. The [supplement builder](supplement.py) also verifies the earlier files, required arrays and source film.
4. Use the [Journey picture environment](../journey/REOPEN.md). The projection additionally needs desktop OpenGL through EGL. The tested Python 3.12 environment used PyAV 19.1.0, NumPy 2.3.5, SciPy 1.17.0, headless OpenCV 5.1.0.95, ModernGL 5.13.0 and glcontext 3.3.0. The saved mesh packs work independently of Blender. Edit the original glyphs in Blender 5.3.1 only when changing the geometry.
5. Supply absolute paths for REPO, DATA, WORK, SOURCE, MIX, SRT, PRODUCTION and PRINTS. Use a new WORK and PRINTS per revision. DATA contains the extracted material. PRODUCTION contains the three intact archives.

```sh
set -eu
umask 077
cd "$REPO"
export CODE="$REPO/film/heart/lettering"
export PYTHONPATH="$CODE:$REPO/film:$REPO${PYTHONPATH:+:$PYTHONPATH}"
export ONE_PETAL_WORK="$WORK" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=1
export ONE_PETAL_GLYPHS="$DATA/glyphs/assets"
export ONE_PETAL_CLEAN="$DATA/clean/clean.zip"
export ONE_PETAL_MATTES="$DATA/petal"
export ONE_PETAL_WEST_MASKS="$DATA/west/city-masks.zip"
export ONE_PETAL_WEST_WING="$DATA/west/city-wing.zip"
export ONE_PETAL_TEXTURES="$DATA/source"
export ONE_PETAL_HORIZON="$DATA/source/horizon.npz"
export ONE_PETAL_BUD="$DATA/bud/bud.npz"
export PLAN="$CODE/editorial/render.json" RENDERER="comps:composite"
mkdir -p "$WORK" "$PRINTS"
(cd "$DATA" && sha256sum -c MANIFEST-0[123].sha256)
(cd "$CODE" && sha256sum -c "$DATA/CODE-03.sha256")
python -I -S "$CODE/supplement.py" --verify-only --root "$DATA" --code "$CODE" --source "$SOURCE" --output "$PRODUCTION" --extra "$DATA/checks"
python -I -S "$CODE/recovery.py" --verify-only --root "$DATA" --code "$DATA/archive" --source "$SOURCE" --output "$PRODUCTION"
python -m heart.lettering.delivery scan "$SOURCE" "$PLAN" > "$WORK/scan.json"
cmp "$WORK/scan.json" "$DATA/plan.json"
python "$CODE/restore_check.py" "$SOURCE" "$DATA/checks/records/Join2.json" --all
```

The last command recomputes 633 requested pictures without encoding and compares them with their original raw-plane fingerprints. Omit `--all` for the 18 design samples and six clean-plate samples. The third package also holds the checked JPEG artwork and tab sources. Keep these with the private guide.

Follow [render, join and verification](delivery/README.md) with this environment. Keep the same path order when entering Python. Use the projected mesh silhouette with local surface colour. The final renderer is **comps:composite**, mode **u8**, HEVC CRF **9**. It applies the difference to the source 10-bit planes. The 22 independent picture groups have 1,004 frames. Of the 633 requested frames, 623 changed at the compositor. The other 2,884 packets outside those groups are identical to the source. Both full screenings keep the optional English captions off by default.

## Revise one cue

Change the [placement](comps/choreography.py), [material](comps/expose.py) or [silhouette projection](comps/engine.py) separately. A change to the source, geometry, placement, timing or shader requires a fresh revision and group cache. To rebake the two fixed close-ups into a **new** file, run `python "$CODE/comps/textures.py" "$SOURCE" "$WORK/tissue.npz"`. The petal comes from frame 260 and the forest from frame 661. The water and window samples come from the active exposure. The star layers come from the film's own Blender scenes.

Check an entrance, an unforced read and a release in motion. In the private field guide put these frames beside the camera move and sound cue. Look at the boundary in both directions. Preserve three unlettered frames between EAST and WEST. Play once with sound and once with the caption track. Keep proof sheets and earlier prints in History. The unused italic, door, Paris, spark and flower tests remain available as individual studies.

## Repeat the checks

```sh
(cd "$CODE" && python -m unittest delivery.test_delivery surface.test_surface west.test_west flecks.test_scatter)
python docs/studio/audit.py
python docs/studio/test_audit.py
```

The tests cover grouping, colour, geometry, masks, water and timing. For a real delivery also inspect every decoded picture, compare lossless audio against the source WAV, verify each viewing file and restore its private archive. The public repository contains code and non-sensitive instructions. The register contains private destinations and checksums. Editorial sign-off is separate from those checks.
