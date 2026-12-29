# Record each change while making it

[Studio](README.md) · [Copy a change record](templates/change.md) · [Create a new style](templates/style.json)

## Visual production standard

Use one native, tabbed Video Editing Field Guide for all films. Edit it in place. Put new reader material in the existing guide, including lessons and visual breakdowns. Do not create separate supplements or project guides.

1. Give each film one project tab. Lead with the current cut, what changed, known limits and the next decision. Group the illustrated plan, scenes, references, assets, typography, sound, setup, checks and recovery in subtabs under that project.
2. Keep one shared effects library. Record each reusable method once with its settings, visual example and check. Link directly to that entry from each plan. In the project, show the shot and explain only the changes for that film.
3. Embed the actual image or diagram beside the step it explains. Add a caption and frame or time reference. A link to a source file alone leaves the example incomplete.
4. Keep the studio register in Production for asset keys, checksums and revision history. Link to it from the project tab.
5. Use one Directory spreadsheet at each project root. Link the guide and directory to each other. Follow the [handoff checks](#keep-the-front-page-short) when adding or changing a version.

Every layout, outline, breakdown and storyboard includes visuals, starting with the first draft. Pair each section with the actual frame, sketch or annotated composition being discussed. A motion example shows entry, the main beat and release. Provide the time, the intended response, the layers and the camera move. Include a playable excerpt when one exists. Label the difference between a draft, a direct observation and the result used in the film. Replace provisional panels with final frames and keep the prior drawing in history.

For a new reference, study its introduction as well as the demonstration. Record source, time, what was observed, the technique in steps and a new visual example in context. Mark any unavailable motion and never infer a playback time from a thumbnail. Keep every final design in the same catalog with reusable settings, a check, an asset key, a film example and a revision. Reuse a technique across styles by adapting lens, light, pace and type to the new film.

For One Petal, use the [Clear decision](TYPE.md#clear) for the current film and its examples. Keep the earlier lettering placements in History. When studying the effect for another project, pick a surface in the shot, track the camera, sample that surface inside the type and keep closer objects in front. Let the movement of the scene set the pace.

Treat designed words as elements of the environment. Parts may move out of frame or behind a person, petal, building or landscape. Judge how the phrase reads over time. Keep ordinary captions, invitations and practical information independently readable. Put artwork and reference media only in the appropriate private storage.

## Read the minimum

Start with the studio index, current change summary and only the page for the work in front of you. Look up one asset ID or one shot in the private register. Open its source or older version only if needed. A source-code revision, a frame range, a reference key and one test result are a better handoff than chat history.

## Who maintains what

The coordinator owns the plan, money, privacy, release decision and final review. The earlier studio setup used four short assignments. Journey separated the place studies, camera, cast, guide, typography and release checks. The coordinator compared the results with the rendered frames and the retained film. Use compact, separate assignments when delegated work is requested and available. A single editor can also follow the same checklists without starting another process. No background agents, automatic uploads or paid calls are part of this reference system.

| Assignment | Read | Write and check |
| --- | --- | --- |
| Scene recorder | Edit boundaries, camera handoffs and selected clean frames | [Scene map](SCENES.md), [ranges](scenes.json). Distinguish what is visible from where an encoder starts a new group |
| Type recorder | Active paint function, source fonts, overlay order and output clock | [Type guide](TYPE.md), [tokens](type.json). Verify glyphs, face, size, track, color, shadow, coordinates and timings |
| Setup recorder | Actual run, package information, input manifests and saved outputs | [Setup](SETUP.md). Label observed versions, required pins, route for reuse and route for rebuilding |
| Sound recorder | Timed edit code and approved delivery check | [Sound map](SOUND.md). Check channel count, sample bounds, loudness, cues, captions and unchanged ranges |
| Coordinator | The four findings, film, list of sources and private verification | [Visual direction](STYLE.md), [change log](CHANGES.md), private links, rights checks, rollback and the final signed-off state |

Give each recorder an allowed file list, a read-only source list, one evidence requirement and a stop condition. Work from the project in Media Production. Ask for a compact reply with the paths, exact change, proof and uncertainty. The coordinator checks the result against source and picture, resolves any overlap, then commits related material together. No recorder may approve or publish an edit.

## Checkpoints

1. **Plan.** Copy the change template. Identify what stays fixed, the actual visible problem, the reference frame and the smallest exposure or edit that could resolve it. Choose a style ID. List the expected time, peak resources, existing assets to reuse and cleanup. Log estimates separately from measurements.
2. **Intake.** Assign the resource key before using a file. Verify the authorized source, license and allowed uses. Record creator, attribution, transformations, version and content digest privately. Add only public-safe descriptors to the shared ledger. Preserve source files. If the source is a tutorial, record the lesson ID, observed technique, relevant shot, adaptation and acceptance test. Do not treat a lesson as permission to reuse its footage.
3. **Set up.** Record interpreter, packages, CPU or GPU, thread caps, color and unit conventions, entry point, data packs, seed, commands and dependencies. Test a representative frame and a join. Preserve the command or implement it in the module. A history of shell invocations alone is insufficient.
4. **Work.** For each decision, write the result and evidence while its context is local. Log what failed and the smallest change that fixed it. Capture a clean before and after, plus a short motion span at normal speed. Keep failed tests separate. Change the implementation and its numeric profile in the same work session.
5. **Check.** Compare source against current records using the audit below. Review the frame at size, next to its neighbors and at playback speed with sound. Test the end points, plates, audio clock, framing, type, privacy and accessibility. Compare unchanged ranges with the approved version. For anything untested, write “not checked” and say why.
6. **Handoff.** Save the media privately and reopen the result. Record checksum, size, parent, access and revision. Update the guide's project subtabs, shared effects and matching visuals. Refresh the technical register and verify the project Directory against the live folder. Update the plan, current log and handover together. Push only public-safe records and code. Keep the earlier master and previous register revisions available.
7. **Close.** Test recovery with a separate directory. Compare at least one frame from each changed pass and its blend boundaries. Archive retired guidance behind one link. Clean only disposable working files once the durable copies and restore path are verified. Record an open governance issue for any unresolved operational risk.

## Private delivery

Use the existing One Petal project in Media Production for the film, clips, sound, voice takes, music bed, picture sources, working records and editing backups. File the material itself in the project. Keep the folder private to the media team. Check the destination against the project root before transferring files. Keep the actual links in the private Directory and guide. Adding recipients and publishing are separate decisions.

Verify each upload by byte count and SHA-256, then check its parent and team access. If the connection fails, check the intended folder for the same file and digest before retrying. Preserve the existing file ID when correcting a delivery. Check the previous digest first. Keep old editions accessible from History. Where a transfer limit applies, supply a playable screening and a recovery copy of the original master. Restore the latter and compare its digest before cleanup.

## Keep the front page short

The One Petal root holds the current viewing film, Directory, Production and Archive. Keep the master, editing backup, chapters, stills and technical register under Production. Use the same guide for current work and past decisions. Its History tab links to previous cuts and archived material. Keep retired design examples under Lettering archive. Keep [public history](archive/README.md) free of private links.

| When | What to do |
| --- | --- |
| Starting work | Open the existing Directory. Confirm the current film, production folder, guide tab and archive by file ID. Create a directory only for a project that has none. |
| Changing a file, version or location | Update the affected row and any guide links in the same handoff. Keep Status, Item, Link, Notes, Checked and the preview column. Distinguish the viewing copy from the master and the archive. |
| Replacing an edition | Keep the original file and its history. Move superseded reviews and alternate exports to Archive or Historical. Record the date, reason and successor in History. Preserve source paths needed by active edits. |
| Finishing | Reopen the saved links. Match each target to its ID, parent, audience and intended version or tab. Date verified rows. Confirm the root contains one Directory and only current material. |

In Previews, keep a private Drive file chip for each of the seven chapters and ten stills. Hover to preview or open the original. Check those 17 targets after a move. Never publish a picture to make the preview work.

Keep a searchable Files tab in this same Directory. List each stored file once. Include the area, name, type, direct file link, actual parent link and relative folder path. Group current material first. Keep archive volumes together in restore order. After a change, compare file IDs to a fresh folder listing and verify that each folder link points to the file's actual parent. Links to a shared reference guide belong on the front page.

Record original locations before moving files. Keep live edit paths working, preserve file IDs and version history, then verify the new parent and project access. If a move breaks a reference, repair the link or restore the original location. Start a new style from the blank template and review it before use.

## Check the records

From the project root, with Python 3.11 or later, run

```sh
python docs/studio/audit.py
python docs/studio/test_audit.py
python docs/studio/audit.py --export "$ONE_PETAL_WORK/catalog.json"
```

The export form emits data for private indexing, outside the checkout. Reconcile row counts, code links, license fields, unknowns, digest coverage, shot durations and the record for each deliverable. Run the public project checks in [the tool guide](../../tools/README.md) before pushing. The audit checks the records against selected source facts. File integrity, artistic review and rights clearance each require separate evidence.
