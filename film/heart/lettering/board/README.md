# One Petal illustrated guide

**Archived Light illustrations.** Use these builders only to recover that study. The current [Clear storyboard](../README.md#clear) uses clean frames from the active film and its seven chapter links. Keep all 29 current story pages intact. The same guide retains the earlier cue chart and six examples in Lettering archive.

The historical Light layout covers 15 transitions, eight quiet scenes and six views with environmental text. The two city views share one pause.

| Pause | Record | Picture |
| --- | --- | --- |
| 01 | OP24 | ONE PETAL, behind the blossom |
| 02 | OP26 | MOUNTAINS, beyond the Great Wall |
| 03 | OP29 | SEAS, on open water |
| 04a | OP30 | EAST, behind the Manhattan skyline |
| 04b | OP31 | WEST, through the glass into Las Vegas |
| 05 | OP36 | YOU, centred on the spiral |

Use Plus Jakarta Sans 750 throughout the five pauses. Keep the lettering steady enough to read while a petal, skyline, ridge or layer of light moves across it. Fill each title with moving detail from its own scene. Let the spoken words carry the opening, departure, Giza, Paris, the Strip, the approach to the church, the Earth and the star field. Preserve the location, scale, invitation, heart and verse already in the picture.

## How the light and lettering line up

Use the 24 fps clock below. The visible windows include their first frame and exclude the stop. Each comma-separated group gives the three storyboard samples in order. Transforms operate at 1920 by 1080. The renderer places one line of upright letters in a shared plane. Nearer edges can cover part of the line. The pictorial drawings show those relationships. Use the production frames for precise placement.

| Visible window | Samples | Surface and movement | Foreground check |
| --- | --- | --- | --- |
| 269 to 332 | 281, 298, 316 | Sample petal tissue from frame 260. Follow the receding branch with spacing of 0.065 cap heights and a width ratio of 0.93. Full exposure runs from 286 through 314. | Blossom, bud and loose petal pass in front. |
| 630 to 696 | 647, 663, 681 | Sample the left slope at frame 661. Project the forest and letters through the same four corners. At frame 661 the baseline centre is x 614, y 329. The 918 by 135 pixel plane banks by -6.6 degrees. | Allow the leaves and green crest to hide the baseline. The camera can crop the first letter. |
| 1228 to 1303 | 1239, 1253, 1289 | Mirror live water up into the letters. Use the horizon for camera bank and the baseline. Let the letters settle farther into the sea after 1271. | The sun stays clear. The sea interrupts the lower strokes. Waves break the return of light. |
| 1583 to 1668 | 1608, 1636, 1655 | Scale EAST by the height from roof to spire tip, with a 151 pixel reference height. Shift the light of the building fronts up by 0.89 cap heights. | Keep the spire between A and S. Expose the bottom of E before the petal crosses. |
| 1671 to 1749 | 1691, 1717, 1740 | Follow the wheel. The tower supplies the size reference, 312 pixels from its top to the middle at unit scale. Use the warmer windows of this city. Apply the pane transmission once. | Let the tower cross S and the Sphere meet T. Leave the fountain sequence free of type. |
| 2960 to 3065 | 2996, 3019, 3041 | Sample pinpoints at 2745 and the outer spiral at 2910. Bring the cap height down from 190 toward 149 pixels around the bright centre. | Keep the nucleus inside O, resolve the stars, then let the outer letters fade first. Preserve the onscreen scale. |

The source of truth for the shot windows is the current shot register. Recheck this table if it changes. The production modules in `comps/choreography.py`, `comps/expose.py`, `west/skyline.py` and `space/cosmo/horizon.py` set projection, focus, texture, occlusion and transparency. The terrain uses the projection in `east/ridge.py`. The two surface preparations use zero-based pixel slices with an exclusive end. `comps/textures.py` takes petal rows 32 to 555 and columns 515 to 1320, then tree rows 395 to 725 and columns 8 to 711. `space/cosmo/prepare.py` uses the full pinpoint frame and the spiral's rows 0 to 958 and columns 240 to 1110.

## What the files do

| File | Role |
| --- | --- |
| `board.py` | Validate the six active records. Map subtitle starts and the separate cue for “west” to the film. |
| `narrative.py` | Keep chapter boundaries, shot order, editorial joins, quiet scene samples, technique cues and visual attention notes. |
| `beats.py` | Maintain the camera and sound directions and the six practical lettering studies. |
| `pictures.py` | Sample exact frames. For plans, apply the verified restoration to the two inherited printed overlays. |
| `study.py` | Optionally validate the production render receipts for the selected windows and sample them into a separate planning cache. |
| `arrange.py`, `layout.py` and `fonts.py` | Draw the placement diagrams and frame labels with a single font family. |
| `strips.py` | Prepare the seven chapter rows, 29 story strips, timing chart and private manifest. |
| `plane.py` | Annotate the clear Paris view with a skyline, petal, tower, open sky and caption guide. |
| `native.py` | Build arrays of editable paragraphs, local image references, links and page breaks for the two native tabs. |
| `check.py` | Compare every movie sample against its source frame, verify the six titles, and inspect image and link placement in both arrays. |

Keep code and directions together. Movies, links, strips, manifests, licenses, textures, editing records and source media belong in the private production library. The build reads local inputs and makes no network requests.

## Prepare the inputs

1. Use the matching 1920 × 1080 master and its original SRT. The film has 3,888 frames at 24 fps. Use a fresh working directory per edition and keep its mode explicit.
2. Supply a shot register with six entries. Each includes `code`, `start`, `stop` and three ordered `frames` for entry, clearest reading and release. The displayed word can come from `hero` or `word`. The galaxy entry may contain a single alternate word. The current design has no extra line. The optional `techniques` list points to the shared catalog.
3. Use a private playback JSON with `ch1` through `ch7`. Include verified chapter links for the selected edition. The private guide links use `home`, `board`, `type`, `study`, `design` and `notes`. The private tutorial map supplies verified source URLs for `T08`, `T17`, `T18` and `T19`.
4. Use the variable Plus Jakarta Sans TTF and keep its license with the assets. Use the current catalog page map. For final examples select the matching catalog tab manifest and preserve its neighbouring images.
5. The checked environment used Python 3.12, PyAV 19.1.0, Pillow 13.0.0, PyMuPDF 1.26.6, fontTools 4.61.1, OpenCV and ReportLab 4.4.9. Use one decoder thread. Allow about 60 MB per working set beyond the movie and the restoration cache.

## Build a planning pass

Set the variables below to private input paths. Run in this directory. Make the parent folder of the project's `clean` module importable. The verified restoration handles frames 6 through 85 and 482 through 562 inclusive. The original scale and temple location remain visible. An optional `--reuse` path can point to an unmodified sample cache from the identical Journey master at the same width. Only unaffected samples are reused.

```bash
set -eu
umask 077
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH="$CLEAN_PARENT${PYTHONPATH:+:$PYTHONPATH}"
MODE=plan
python pictures.py "$MOVIE" "$OUT/frames" "$SHOTS" --clean-plates "$CLEAN_ZIP"
```

During a production review, existing render groups can replace the planned exposures without rendering the film again. The study checks the source digest, revision, selected windows, all group hashes, frame counts, local clocks, and the absence of new titles at the 24 quiet samples. It reuses unchanged thumbnails. It does not certify a final movie. Point the strip and layout jobs at the study cache for this optional preview.

```bash
python study.py --frames "$OUT/frames" --shots "$SHOTS" --plan "$RENDER_PLAN" \
  --groups "$RENDER_GROUPS" --out "$OUT/study"
```

For the finished record, use `MODE=final`, a new output directory and the verified new movie. Run `python pictures.py "$MOVIE" "$OUT/frames" "$SHOTS" --width 1152` with no restoration option. Sample with the source BT.709 matrix. Use one decoder thread and do the colour conversion before JPEG encoding. The finished edition already includes those repairs. The film used for the catalog and the board must match.

## Assemble the two native tabs

```bash
python strips.py --shots "$SHOTS" --frames "$OUT/frames" --srt "$SRT" \
  --pages "$PAGE_MAP" --links "$PLAYBACK" --tutorials "$TUTORIALS" \
  --fonts "$FONTS" --out "$OUT/strips" --mode "$MODE"
python plane.py --frames "$OUT/frames" --fonts "$FONTS" --mode "$MODE" \
  --out "$OUT/layout"
python native.py --strips "$OUT/strips/strips.json" --links "$DOC_TABS" \
  --catalog "$CATALOG" --fonts "$FONTS" --out "$OUT/tabs"
python check.py --movie "$MOVIE" --shots "$SHOTS" --frames "$OUT/frames" \
  --strips "$OUT/strips" --tabs "$OUT/tabs" --report "$OUT/checks.json"
```

The planning array can be built without `--catalog` when verified tutorial links are supplied. Plan pages use original type specimens and the proposed clocks. Final mode reads the six catalog filmstrips and checks their image digests, clock selection and source movie before using them.

1. Use `strips/strips.json` to place the chapter pictures in the outline. Read `chapters`, resolve each `image` relative to the manifest and preserve its aspect ratio. Use `description`, `alt`, the visible range and playback `url`. The Paris layout image is a separate optional illustration for the production notes. Its inset is a review aid.
2. Use `tabs/storyboard.json` and `tabs/lettering.json` as paragraph arrays. Each row contains text, a style and a map from visible phrases to URLs. The optional fourth value starts a page. Image rows use the absolute path, the image style, and a map of width, height and description. Rebuild when image files move.
3. Check the restored Light layout in a separate working directory. Keep the 29 historical story pages, five pauses and seven chapter illustrations out of the live Clear storyboard. If a historical example needs repair, edit only that example in Lettering archive. Preserve its navigation. Play each chapter link, inspect captions and check page breaks and image scale. Local link checks verify their target syntax and labels. A live readback verifies actual access.
4. Preserve the earlier comparison only as a single image in History. Keep its former codes out of active listings. Retain the protected masters, restoration source, selected shot register and checked examples. Obtain approval before deleting disposable caches, after the verified library copy is safe.

## Reuse on another production

Start with an illustrated outline and three real views of each moving shot. Mark where the viewer looks and what the sound contributes. Let a quiet shot use its middle view at twice the width. Give a titled shot a depth drawing with the nearest form in teal, the petal in pink and the letters in ivory. Add an entry, a point of recognition and an exit. Keep the picture and the reusable method together.

The zero-based movie clock displays minutes, seconds and frames. A printed clock of `00:42.21` is 42 seconds and 21 frames. Each register window includes its start and excludes its stop. The chart marks subtitle starts in milliseconds, plus the shared city line's second cue at 70.893 seconds. Recheck those cues against the voice after any edit. The three dots show the exact storyboard samples. A tick is one second.

Update movie dimensions, sample count, shot codes, chapter order, cue mapping and diagrams together for another production. Leave the original edition accessible from History. Save the chosen type, camera, masks, light, timing, rights and review evidence beside the approved example.
