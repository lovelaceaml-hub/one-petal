# Rebuild the private studio

[Start here](../README.md) · [Catalog and IDs](../REGISTRY.md) · [Set and film](../SETUP.md) · [Update procedure](../WORKFLOW.md)

Use the existing guides and register for a lookup. Run these builders to **reissue** them after a change. The concrete example below targets Morning. The checks intentionally stop if the input edition, frame count, number of sheets or record counts have changed. Review the difference and update the affected tests once the new design has been checked.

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
