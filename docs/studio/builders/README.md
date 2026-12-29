# Rebuild the private studio

[Start here](../README.md) · [Catalog and IDs](../REGISTRY.md) · [Set and film](../SETUP.md) · [Update procedure](../WORKFLOW.md)

Use the [current tab workflow](../WORKFLOW.md#visual-production-standard) for the single field guide. Take the [Clear frames](../TYPE.md#clear) from the [current master](../../../film/heart/lettering/README.md#clear). Keep the register as structured data. Never replace the current guide with an earlier builder output.

## Earlier editions

Use the [Light picture builders](../../../film/heart/lettering/board/README.md) only for the archived lettering study. Its third private editing package holds the additional production and study generators.

Use the older guides and register for a historical lookup. Run these builders to **reissue** them after a change. The concrete example below targets Morning. The checks intentionally stop if the input edition, frame count, number of sheets or record counts have changed. Review the difference and update the affected tests once the new design has been checked.

## Journey

[Scene recipes](journey.py) · [Map geometry](journeymaps.py) · [Camera atlas](journeyatlas.py) · [Editing and verification](../../../film/heart/journey/REOPEN.md)

Journey retains the earlier design IDs. OP06, OP07, OP10, OP11 and OP14 have revised shot instructions. OP15 through OP22 cover windborne grains, the flame, waterfront light, shared petal exposure, the bank, mist, lettering and the individual performances. The nine retained setups include clarifications about the earlier clocks and source controls. Treat the 22 records as one style in the library. Use different settings for another film.

1. Run the [timing exporter](../../../film/heart/journey/records.py) after freezing the lens. Keep its six tables in TIMING. Place the current private film data in WORK, original East to West design record in BASE and the source commit in REV. Choose a new private directory for ART. Use Python with NumPy, OpenCV, Pillow, ReportLab and the DejaVu, Liberation and Noto families. Rerun the local survey drawing before releasing the private mesh stage.
2. Generate the design records and four plans. The first two coordinates in the camera table are local east and north. Compute a separate path for each city even during the overlap. Load the harbor meshes and transform the hero object by the same 33.05° rotation and 49.96 m rise as the actual renderer. The Strip triangle stream uses its own offset and material numbers. Draw heights in bins and the measured horizontal field of view in plan. The radius of each sector is for legibility. Plans are shot diagrams, unsuitable for navigation.
3. Use a separate private link file with the keys listed below. For an early study create eight full 16 by 9 JPEG pictures from the source composites, each named by its five-digit frame. Use the proof flag while the full film is unjoined. Only the final illustrated recipes should claim evidence from the joined film. Check every link and page after rendering.

```sh
python docs/studio/builders/journey.py "$BASE" "$ART/Designs.json" "$REV" --proof
python docs/studio/builders/journeymaps.py "$WORK" "$TIMING" "$ART/Plans"
python docs/studio/builders/journeyatlas.py "$ART/Plans" "$CAPTURES" "$LINKS" "$ART/Camera atlas.pdf" --proof
pdftoppm -scale-to 1350 -png "$ART/Camera atlas.pdf" "$ART/Atlas"
```

The atlas uses 1416, 1462, 1492, 1558, 1643, 1692, 1818 and 1912. In LINKS provide a JSON object with https values for the published island satellite view (`island`), harbor map (`cove`), aerial (`harbor`), lake map (`strip`), Manhattan shoreline (`coast`), twilight study (`lights`), source files (`nyc`, `assets`, `cameras`, `reopen`), and the private `plan` and `register`. The diagrams draw the actual scene geometry. The aerials and public maps remain references linked for comparison. Keep the survey and model credits with the files.

### References and credits

Make the [private source record](journeycredits.py) once the three editable scene archives have passed their restore check. Use a private folder for the output and supply the same LINKS as the camera atlas. Keep this file with the films. Credit the work as created using Blender and explain which images use Cycles and which use the film renderer.

```sh
PYTHONPATH="film:." python docs/studio/builders/journeycredits.py \
  "$WEST_FOLDER" "$SCENES" "$LINKS" "$ART/Journey sources.txt"
```

1. WEST_FOLDER contains the earlier 10-bit master, original mix and Finishing folder. SCENES contains the three Journey ZIPs and the separate checksum list. The builder verifies both sets, preserves the earlier source record under Archive and includes the current notices from the private ZIPs.
2. The first seven addresses come from the research links. Other views come from the three city handoffs, once per URL. Inspect satellite and reference views separately from modelling inputs. Keep the two Commons titles with parentheses intact. If new research changes the picture, update the handoff and the design record before reissuing.
3. A successful build checks the recorded addresses and files. Availability of remote services, later revisions and rights for further distribution require a separate review. Upload the record to the private studio, compare its digest and put its file link in the credit slot of the new guides.

### Film guide and matched frames

Use [the frame collector](journeyframes.py) with the [36-page book](journeyguide.py) and [PDF readback](journeyqa.py). Separate a temporary layout from the issued book. A layout can use the same earlier master twice. It needs the proof flag on all three builders. The issued book uses two different editions. Keep the assembly JSON from the [release step](../../../film/heart/journey/release.py). It must identify the master, the previous cut and all 3,888 pictures. Keep console diagnostics in a separate file.

1. Make a fresh private directory. Select the West JSON as BASE, the previous movie as WEST, the new full master as DEST and the checked code commit as REV. Use Python 3.12 with PyAV, OpenCV, Pillow, ReportLab and PyMuPDF. The atlas builder defines the three font families and paths. Use the approved image and sound, with original clocks.
2. Capture only from the 10-bit, 24 fps masters. Read in presentation order. Seek to a prior keyframe and compare the actual timestamp before reading each new segment. Use Rec.709 for JPEG review copies. Reject failures and hash all extracted frames. Keep the folder and its images.json receipt together.
3. Keep the chapter links, source folders and guide anchors in GUIDE_LINKS, a private JSON file from the studio inputs. Use the published reference set above, plus bronze, atlas, studio, field, film, chapters, studies, sources, archive, sound, evidence, west, earlier, materials and credits. The optional ch01 through ch07 links open the seven individual excerpts. Each entry in lessons uses its existing technique code, title, url, tutorial and timing. Verify each with the library. Supplementary tutorial addresses belong to that library. Keep private addresses out of version control.
4. Review the 22 study pages, including the source link, two tutorial links with time windows and the matching designs. The last two clock digits count pictures in a second. The numbers at the right of each illustration give absolute frame numbers. Inspect comparisons at identical times on pages 27 to 29 and check the reading order of the type and gestures on 30 to 31.
5. Verify all 36 rendered pages, bookmark order, font embedding, internal destinations, external link schemes and capture hashes. Check the three contact sheets and inspect any suspect page at full size. For the atlas use the same readback with `--pages 5`. Verify actual file access, content and upload identity separately. The PDF check does not visit links.

```sh
b=docs/studio/builders
python "$b/journey.py" "$BASE" "$ART/Designs.json" "$REV"
python "$b/journeyframes.py" "$DEST" "$WEST" "$ART/Designs.json" "$ART/Captures" --receipts "$ASSEMBLY"
python "$b/journeyguide.py" "$ART/Designs.json" "$ART/Captures" "$GUIDE_LINKS" "$ART/Studies.pdf"
python "$b/journeyqa.py" "$ART/Studies.pdf" "$ART/Review"
```

The original atlas is an early camera study. A later book may show different lighting, grade and movement at those same locations. Use the joined print and the approved WAV for final review.

### Start page and repeatable handoff

Build [the one-page index](journeystart.py) last. It reads the same checked captures as the long book. The time column uses frames in its last two positions. The four small frames show departure, torch, lake and heart. Use the script already checked against the West recording. Keep the earlier copy available if the words change.

1. Verify each chapter against the actual movie and check its private file hash. Fill ch01 through ch07 in GUIDE_LINKS with direct private file addresses. Use the complete screening for film. Preserve the anchors and time windows of the teaching notes. Write the long guide first. Verify the new guide in Drive before linking it from the index.
2. INDEX_LINKS contains only the strings used by the start page. Copy the matching keys from the guide, then add the final guide, gallery, folder, script and master archive links. Use film, script, credits, ch01 through ch07, guide, atlas, studies, gallery, plan, field, register, west, sources, people, sound, archive, masterparts and folder. Use private Drive and Docs addresses. Check each link and verify private project access.
3. Use a separate private ATLAS directory with maplinks.json, planB containing paths.json and the four PNGs, and captures containing the numbered JPEGs. These early exposures remain useful for comparing compositing changes. The ATLAS directory can contain other material. The builder selects only the named files. The full book uses a different set of exposures from the joined film.
4. Keep the log and the JSON from the [assembly step](../../../film/heart/journey/EFFECTS.md#4-print-join-and-verify) separate. ASSEMBLY points to the JSON. Put the original five-page PDF in CAMERA. Pick new paths outside this checkout for the index, its readback and the archive.

```sh
python "$b/journeystart.py" "$ART/Captures" "$INDEX_LINKS" "$INDEX"
python "$b/journeyqa.py" "$INDEX" "$ART/IndexReview" --pages 1
python "$b/journeypack.py" pack "$ART/Captures" "$ART/Designs.json" "$GUIDE_LINKS" \
  "$ATLAS" "$TIMING" "$INDEX" "$CAMERA" "$ART/Studies.pdf" "$PACKAGE" \
  --assembly "$ASSEMBLY" --index "$INDEX_LINKS"
python "$b/journeypack.py" open "$PACKAGE" "$FRESH"
```

The [recovery check](journeypack.py) requires a consistent set of images, design records and clock tables. It verifies the input list and per-file hashes, rebuilds all three publications in a temporary private folder and compares every page, link and bookmark. Only a successful test leaves a new ZIP. The open command repeats the build in a new directory and compares whole PDF bytes under the same runtime and fonts. If a different runtime changes PDF bytes, use the output in that directory for a page comparison against the issued PDF. Keep the original publications with the previous archive.

Use matching layout inputs, the index's `--proof` switch and the pack command's `--layout` only for a disposable test. Layouts deliberately accept the same film on both sides and fallback destinations on the start page. The open command rejects these test packages.

## East to West

[New production clock and recovery](../../../film/heart/west/README.md) · [Shot settings](../style.json)

Leave the Morning inputs, recorded poses and guide intact. Begin in a separate working directory for the West book. Set `W` to the guide staging directory, `K` to the private West delivery and `ONE_PETAL_WORK` to the restored set. Set `M` to the completed West master for frame recovery. The guide script reads the profile from the private shot record. The archived profile keeps the earlier graph. The West graph compares the measured fixed lens with that earlier curve.

1. Verify the private study images, credit and link map. Restore only the six unfiltered coat and lot examples, motion credit and working links from Morning. Refresh the production notes and landing destinations. Keep the previous unfiltered study linked only as an optical reference. Never mix alternate drafts into production samples.
2. Create the private design JSON once using the source revision that includes the checked site, optics and audio. The records for OP06, OP07, OP12 and OP14 change. Frame numbers are absolute at 24 fps. Update the illustrated pages, register rows and matching shot-plan sections in the same revision.
3. Read the master through frame 3527 by exact presentation timestamp, or use its matching parent for untouched pictures and the West composite for affected ones. Use a fresh sample directory. For the ending, set `ONE_PETAL_LENS=west` before generating the detailed 16-bit composites and type examples. To reproduce Morning, unset it and restore the previous input package.
4. Verify the 18-page document, all its internal destinations, its 14 OP entries and every external destination. Inspect the verse and reference crops, chart and before-blur labels. Retain the new and archived editions separately.

```sh
b="$F/docs/studio/builders"
export ONE_PETAL_LENS=west
python "$b/west.py" "$MORNING/Finishing/One Petal - Design records.json" "$K/Finishing/One Petal - Design records.json" "$REVISION"
python "$b/fetch_frames.py" $(python "$b/example_frames.py")
python "$b/hero_frames.py"
python "$b/compare-type.py"
python "$b/book.py"
```

The remaining examples below refer to the Morning archive. Its checks compare different edits and cannot certify West.

## Private inputs

Use a fresh private working root with no symlinks into the checkout. Make the two Python environments in [Setup](../SETUP.md) available. The guides use PyMuPDF 1.26.6, ReportLab 4.4.9 and the picture environment. Install the system Noto Sans regular and bold, Liberation Serif regular and italic, and DejaVu Sans Mono fonts in the Linux TrueType font tree. The guide typography is separate from the film's [Inter specification](../TYPE.md). Set `STUDIO_NODE` to the bundled primary Node executable with the artifact tool library. Do not run code from downloaded media.

```sh
export F="$ROOT" W="$WORK" ONE_PETAL_WORK="$WORK"
export R="$PREVIOUS_FOLDER" K="$NEW_FOLDER"
export M="$R/One Petal - Revised Master.mp4"
export V="$R/One Petal - Revised.mp4"
export G="$R/One Petal - Revised Compact.mp4"
export STUDIO_EXPORT="$WORK/exports"
b="$F/docs/studio/builders"
mkdir -p "$W/qa" "$W/tmp" "$W/studio/samples" "$K/Finishing" "$K/Stills"
```

* `R` is an intact previous release with Checksums and Verification in Finishing. `K` is the separate Morning folder. For a documentation-only rebuild use a disposable working copy of the latter. Never run an output step on the only copy of a document.
* Restore **Studio inputs.zip** under `W`. Verify its internal SHA256.txt before consuming the data. It holds a small private input map and study crops, with no executable, account secret, source movie or token. File IDs are private. Keep the archive off Git. The archive's own location can be supplied as the optional `verified:studioinputs` entry after extraction.
* The input map at `studio/material.json` holds the pinned source revision, plan and reference URLs, plus current and prior records as department, title, use and URL. The review map at `tmp/review-links.json` uses a verified prefix, a short code and a URL field. Each refers to a previously checked destination. Recheck parent, ownership and access at each handoff. The private credit file supplies the verified creator and source for the motion license. Keep required credit with every copy.
* Keep the coded Cast and fleet JSON, Design records JSON and Spoken cues CSV in `K/Finishing`. The design JSON owns the 14 OP records. It is editable without rewriting PDF code. Each example records three frames and labels, a shot ID, relevant lesson IDs, the method, exact settings, a check, a reuse case, related examples and a source path. Never copy a private lesson video into the project tree. Add a changed design under its own revision and update its illustrated example.

## Refresh the pictures

The eleven Morning set packages and a retraced flower support the lens pass. See [short restore](../SETUP.md#short-restore-with-the-baked-flower). These commands assume that restore is complete. When only reissuing the manuals, the private study crops in the input map can stand in for the corresponding photography steps. The first 147 seconds come from the approved master at exact presentation time. Use a fresh sample directory for a different edition.

```sh
cd "$F"
picture_python "$b/fetch_frames.py" $(picture_python "$b/example_frames.py")
picture_python "$b/hero_frames.py"
picture_python "$b/compare-type.py"
picture_python "$b/coatstudy.py"
picture_python "$b/uncut.py" 3603 3712 stills
picture_python "$b/stills-out.py"
```

The comparison repaints both baselines on the same unlettered frame 3670 and verifies the current version pixel by pixel. The fitting-room crops show frames 3612, 3639 and 3678 before artistic defocus. The parking studies use the actual guest exposure with a 0.74 pixel filter. For the separate silent motion study, run `uncut.py 3573 3735 movie` instead of the stills invocation. The result excludes the blossom, text and final blur. The film keeps those layers.

## Issue the guides and the register

Run the following in a clean work area. The catalog command intentionally refuses to replace an earlier export. Keep a copy of any edited document first. The six-page earlier guide is an input to the seven-page shot guide. Its contents and destinations are checked before updating the chapter, final still and review links.

```sh
cd "$F"
picture_python docs/studio/audit.py --export "$W/studio/updated.json"
picture_python "$b/evidence.py" "$W/studio/updated.json" "$STAGE" "$HARBOR_PACK" \
  "$K/Finishing/Walking motion and model sources.zip" "$K/Finishing/One Petal - Source checks.json"
picture_python "$b/book.py"
picture_python "$b/manual.py"
picture_python "$b/prepare.py"
cp "$b/register.mjs" "$W/studio/"
cd "$W/studio"
"$STUDIO_NODE" register.mjs
```

The evidence command needs a separate stage with restored film/assets and the original harbor source ZIP. Set `STAGE` and `HARBOR_PACK` to those locations. For a pure documentation rebuild, keep the saved source-check report and skip this command. Recompute in a fresh output only when the ledger or available assets have changed. See [evidence states](../REGISTRY.md#what-was-checked-for-morning).

Resolve the bundled artifact tool from the work directory. Use the provider's runtime dependency directory if it is not already on the module path. Keep the generated workbook, images and logs private. The PDF checks include page counts, internal destinations, outbound link types and text fit. Review output pages at size, especially 12, 15, 16 and 17. Test the current Walk, Review and Source links. Never deliver a builder's test output. A study run can use an earlier frame in the last panel.

1. Update the private link maps after verifying each new upload. Re-run the data and workbook steps after those URLs are known. The visible text, colors and formulas belong to the workbook. The clickable destinations and grid settings are in `studio/labels.json`.
2. For a new edition import the workbook as a native sheet into the verified private Studio folder. For a small refresh update the existing register in place. Preserve hand edits. Re-read the actual sheet names, IDs, occupied ranges and headers before writing.
3. Use the A1 addresses in the per-sheet `hyper` map. Set the cell's text-format link URI and underline only. Preserve literal labels and formula cells. Freeze the four heading rows, freeze the specified key columns, hide gridlines and apply a basic filter from row 4 to the last record on each detail sheet. Column widths are pixels. Do not filter the two sections of Current together.
4. Read back each sheet. Compare linked destinations, the final row, header and key formulas. On Morning the first seven counters on Current should be 3888, 13, 84, 539, 453, 86 and 75. The Shot durations sum to 162 seconds. The 84 vehicle instances reconcile to the eight body designs. The 86 indicate missing digest fields in the old ledger. They do not represent 86 failed downloads.
5. Export the native result privately as `studio/readback.xlsx`. Run `"$STUDIO_NODE" register.mjs --native` there to recheck counts and render every sheet. Check the top section, narrow headers, swatches and links again. Retain only the native version and source inputs after validation.

## Measure a change before commissioning it

Open **Render notes** on Current to choose a route. **Frame times** is the original measurement file. Changing the lens or type can reuse all 353 moving exposures. A new gesture needs the affected people, shutter overlap, shadows and reflections. A different camera needs a new set and matching empty passes.

| Samples per pixel | Inclusive frames | Exposures | Median seconds | Sum in seconds |
| ---: | --- | ---: | ---: | ---: |
| 6 | 3535 to 3551 and 3784 to 3887 | 121 | 17.41 | 2201.14 |
| 8 | 3552 to 3572 and 3735 to 3783 | 70 | 22.47 | 1669.26 |
| 16 | 3573 to 3734 | 162 | 39.83 | 6741.20 |

Each timer brackets one call to `Exposure.frame` on a four-thread CPU job. The sum of the rounded durations is 10,611.60 seconds. This excludes set creation, rejected tests, other passes, assembly, checks and transfers. Use medians to estimate a similar change after measuring three representative frames on the new machine. Do not convert this figure into a bill or elapsed time for the production.

### Capture and reissue

* For a new pass retain each completed `Frame` line with its following `Seconds` line in `W/tmp/members6.log`, `members8.log` and `members16.log`, split by the sample count in the line. Omit failed attempts. Save `W/qa/all_motion.json` with the motion check below. [times.py](times.py) refuses missing, repeated and misclassified frames and compares pixel counts and changed RGB fractions to the independent inspection. Give the command the revision of the actual set, not the reporting tools.
* To reissue the existing guide, **skip the timing extraction**. Copy the approved CSV to a fresh `TIME_RECORDS` folder. The private studio inputs supply the stills at 3552, 3644 and 3883. For 3604, restore the [prepared layers](../SETUP.md#short-restore-with-the-baked-flower) and run `hero_frames.py`. That 16-bit PNG has SHA-256 `b4a507adf6c16225b1b3cd8b863c4a228b7682725e91fbd1f5a9fc408da2a16f`. Use `ONE_PETAL_WORK` for the restored layers and `W` for the guide inputs if the folders differ.
* In the private review map add the verified URL fields for `verified:measurements` (CSV), `verified:studioDoc` (studio directory at the picture handoff) and `verified:assetbook` (native sheet). Rebuild the PDF with [timeguide.py](timeguide.py). It checks the exact edition, timecodes, 353 entries, both page destinations and all 13 external links. Preserve the same fonts as the 18-page book. Compare both pages and all links before adding `verified:renderreport` to the map.

```sh
export TIME_RECORDS="$W/measurements"
# Only to regenerate the CSV from matching original logs
picture_python "$b/times.py" 259bb410affb6fe216bc00963fe3251fd4e012b3
# With the verified CSV and all four study frames in place
picture_python "$b/timeguide.py"
```

Refresh `prepare.py` and `register.mjs` after adding the two measurement locations. They add just two links to Current, at B3 and D3. Retain the existing file rows and other cells. The original 751 destinations become 753. A rebuild without these optional records still works. Read the cells back and compare to the link map. If metadata omits filters, verify each filter range against the native spreadsheet export. The Sheets request uses `setBasicFilter.filter.range`.

## Recheck a delivery

Use [common.py](common.py) only when staging a fresh Morning folder on the same filesystem. It checks previous hashes and hard-links approved files. Treat those links as read-only. Keep both approved releases. Reopen a rig, recheck all shoes and save the actual validator outputs before running the picture audit. A recovered audit is evidence for the recorded version only.

```sh
cd "$F"
scene_python -m heart.sunrise.check --cars --people --all > "$W/tmp/castfinal.log"
scene_python -m heart.sunrise.armatures "$RIG" --read --every > "$W/tmp/walkers.log"
picture_python -m heart.sunrise.soles --report "$W/qa/plants.json"
picture_python -m heart.sunrise.inspect_motion --report "$W/qa/all_motion.json"
picture_python "$b/recover-test.py" 3539 3612 3644 3670 3726 3761 3887
picture_python "$b/checkshow.py"
```

The shoe report uses the term plant for stationary shoe contact. The recovery test extracts the set and motion to a separate directory and compares both titled and clean composites. It needs the prepared flower in the main work root. The delivery audit expects the master, full and compact screenings, clips, WAV and SRT and writes a new Verification.json. Run it before the final file checksum list. It compares the protected packets, audio samples, timed captions, channel alignment, frame times and all decoded viewing frames against the 10-bit source. It cannot determine artistic approval or publication rights.

## Save a reproducible edition

After confirming the private destinations in the plan, put the checked file addresses into the two private maps. The [packager](package.py) lists the exact keys for this edition. Its input is a private working directory with the current stills, source audit, two completed guides and approved earlier master. Use a fresh output and a fresh restore directory. This step reads local files only.

```sh
cd "$F"
picture_python "$b/package.py"
```

The packager selects study frames, shot settings, source matches, credit text and only the URLs needed to issue the guides. It checks the data inventory, expands a separate copy, extracts 30 retained frames from the prior master, and compares both rebuilt guides page by page. The checks cover bookmark order, text, displayed pixels, internal jumps and external targets. The 16-bit reference for frame 3883 also supplies the final clean still. Reuse it only if the frame and text state match. Verify the new archive against the handoff checksum before copying it elsewhere.

Add the verified archive location as `verified:studioinputs` to the working link map, then run the preparation and spreadsheet steps again. The package cannot contain its own future URL. Morning has 53 file rows at the restore test and 54 after this last entry. Keep the native sheet and its revision history. A new film should supply its own example ranges, frame checks, delivery names and expected totals.

On this four-core cloud instance x265 logged that it could not set thread affinity for its NUMA mask. The encoder continued. Check its exit status, picture count, the join and the decoded frames before accepting such a run. A progress counter alone cannot establish a successful encode.

## East to West illustrated guide and plate logs

Use the [West picture and sound procedure](../../../film/heart/west/README.md) and the private link map from the West studio inputs. Keep its URLs out of the checkout. Set the variables as in the East to West section. Keep the original Morning master in a different directory. The guide reads presentations from the two film masters and checks the three before and after pairs. It uses the same colors, faces, margins and object links as the recipe book. Page 4 compares Manhattan at 1627, page 5 compares the lake at 1726, and page 8 compares the church at 3612. The home screen links to all nine subject pages.

Use the layout switch only with a private draft. For publication omit that switch. Require the 10 outlines, working page destinations, verified source links, an image on every page and a visual review of the proof sheets. Check the last moment of the turn and the invitation separately at playback speed.

```sh
b="$F/docs/studio/builders"
python "$b/westguide.py" --morning "$MORNING_MASTER" --west "$WEST_MASTER"
python "$b/west_times.py" "$HUDSON_LOG" "$STRIP_LOG" "$K/Finishing" > "$W/plate-times.json"
```

Capture the two render commands in separate private logs. Append both passes of the boulevard in order to the same Strip log. Read the preset from the production command. The boulevard timing log alone does not prove the sample setting. Record 260 Manhattan and 344 boulevard observations. The final six are retained plates. The two angles overlap for 64 frames. Their clocks include resource contention and overlap in real time. Do not add them up to estimate elapsed production time, CPU time, an invoice or remaining account usage. Memory records represent a high-water mark for the process. Empty fields mean the measure does not apply or was not reported.

Run the guide builder in a fresh stage when the master changes. Keep the private film, cast and television images in the owner's private folder. Archive the prior guides and inputs there. The two guides have different uses. The illustrated guide explains editing decisions and comparisons, while the 18-page visual recipes include the shot codes, settings and restoration links.

### Reissue both West guides from the recovery ZIP

Use the checked West master and its Morning parent. Restore the data-only guide archive to a separate private working directory. Verify the whole ZIP, then its member list and its checksums before using the inputs. The review folder inside holds the matching design record. The six cast and lot crops illustrate the unfiltered layers. The closing images and city samples in this package are the exact 8-bit conversion used by the recipe book. Use the original 16-bit pictures and 10-bit master for finishing.

```sh
export K="$W/review" M="$WEST_MASTER" ONE_PETAL_LENS=west
b="$F/docs/studio/builders"
(cd "$W" && sha256sum --quiet --check SHA256.txt)
python "$b/fetch_frames.py" $(python "$b/example_frames.py")
python "$b/book.py"
python "$b/westguide.py" --morning "$MORNING_MASTER" --west "$WEST_MASTER"
```

To **make a new bundle** start with both issued guides, the private study and link directory, the measured frame times, the active design record and the full 16-bit city and ending examples. The lake sample needs the digest of the production exposure under `studio/west/1937.digest`. The bundle builder restores into a temporary directory. It reads only the remaining examples from the master, then checks the text, pixels, destinations and outlines of both rebuilt guides before keeping a ZIP. Pass the complete source revision containing the guide builders.

```sh
python "$b/west_bundle.py" "$GUIDE_STAGE" "$DELIVERY" "$MORNING_MASTER" "$WEST_MASTER" "$BUILDER_REVISION"
```

For the living studio register, preserve the existing document ID, formulas and references. Update Current after the film and supporting files are verified. Keep the former links in History. Use Files for the approved packages and the workbook’s version history for recovery. Refresh the timings in Sound, transitions in Shots, optical overlap in Visible and the matching OP rows in Designs. Check the chapter ranges, cue formulas, links and private audience again after writing.
