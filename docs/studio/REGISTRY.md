# Resources and asset identity

[Studio](README.md) · [Workflow](WORKFLOW.md) · [Archive](archive/README.md)

Use the [root Directory](WORKFLOW.md#keep-the-front-page-short) for current links. The studio register in Production holds the detailed file and recovery records. Keep both current when an asset moves or a new cut takes its place.

## Clear assets

Use the original Journey master, mix and captions. Keep the [two repair ranges](../../film/heart/clear.json), [clean plate method](../../film/heart/lettering/clean/README.md) and [rebuild instructions](../../film/heart/lettering/README.md#clear) with this edition. Check the [master results](../STATUS.md#clear) before generating stills and chapters. Preserve the earlier lettering and its examples under Light in History.

## Light assets

The [restoration record](../../film/heart/lettering/README.md#light) maps the private volumes, their manifests, the source code and the Journey parent. The Files tab of the studio register lists the screening, chapters, stills, digital master and editable assets. Match its SHA-256 values before restoring. The 539-entry source ledger below describes the inherited production assets. The Light packages have independent file manifests. Keep the type licences with the editable sources.

## Journey assets

- Use [the scene index](journey/RECOVERY.md) and [the actual restoration order](../../film/heart/journey/REOPEN.md). There are three independent editable packages, an outer checksum list and six separate motion packs with their own checklist. Keep the camera export and the evaluated buffers with their matching Blender scenes.
- Keep the silent church program in the original editing archive. Check its [projection at 24 fps](../../film/heart/journey/panel.py). The private source record separates city references, model attribution, survey rights and third-party footage from the backdrop built for the film.
- The design records contain 22 examples. The eight additions are OP15 to OP22. Each points to its working method, lesson numbers and selected film frames. The private production log identifies the actual film, cut ranges, review records and deliveries by digest. The source and input ledgers below remain historical catalogs. They count descriptors across versions.

## West assets

The [West profile](style.json) inherits the archived [Morning profile](archive/style-morning.json). West adds geometry, procedural materials, a camera, a depth setting and an approved private cue. The reference photographs are for observation only. Follow the [West reference register](../../film/heart/west/README.md#visual-reference-register) for attribution and the [harbor manifests](../../film/heart/harbor/README.md) for source verification. Do not count a study image as part of the render. The private final chapter and the unfiltered motion study have separate uses.

## Find the right layer

| Kind | Authoritative home | Use |
| --- | --- | --- |
| Design | [Style](style.json), [type](type.json), [scene ranges](scenes.json) | What the film looks like, what changes together, where to find each control |
| External source descriptors | [Source ledger](../../film/assets/SOURCES.csv) | File or pattern, page, license, credit, download, SHA-256. One row may describe many resources |
| Install and data inputs | [Package ledger](../../tools/sources.csv), [data utility](../../tools/data.py), [tool setup](../../tools/README.md) | Versions of external packages, private restore order, file checks |
| Procedural assets | [Microscope](../../film/micro/METHOD.md), [blossom](../../film/bloom/HANDOFF.md), [temple](../../film/bloom/temple/HANDOFF.md), [route](../../film/heart/HANDOFF.md), [sky](../../film/heart/space/README.md) | Generator, seed, scale, pass order, tested settings and limitations |
| Scene components | [Petal](../../film/heart/air/README.md), [harbor](../../film/heart/harbor/README.md), [island](../../film/heart/liberty/README.md), [Strip](../../film/heart/boulevard/README.md), [church](../../film/heart/welcome/HANDOFF.md) | Restore individual layers and masks, then use the current camera and clock |
| Final set | [Sunrise](../../film/heart/sunrise/HANDOFF.md), [foreground](../../film/heart/fall/README.md), [setup](SETUP.md) | Survey, vehicles, wardrobe, motion, anatomy, foreground, lenses and editable fitting room |
| Audio and lettering | [Sound](SOUND.md), [fonts](../../film/assets/fonts), [type guide](TYPE.md) | Clock, files, licenses, separate overlays, world lettering and timed captions |
| Media and personal details | Private One Petal folder | Originals, actual copy, names, credits, sources, script, marks, master, clips, checksums, gesture study and review evidence |
| Reference lessons | Video Editing Field Guide, Effects library and One Petal tabs | Search by T-number for the original lesson, OP-number for this film's adaptation. Keep the lesson and the example distinct |

## Rules for identity and use

* **Source ID.** The audit produces a compact AS code from the exact normalized public descriptor and source page. Reordering rows leaves the code intact. A page or descriptor correction changes it. Record the old and new code together when that happens. A content change at an unchanged address keeps the ID and gets a new revision and digest. The full SHA-256 belongs to the recorded content. The short ID only facilitates lookup.
* **Production ID.** Keep the film, style, shot, department, variant and revision together. An example is `OP.morning.arrival.lens.v01`. Record effective frames as a half-open interval, its timebase, source revision, inputs, outputs, color space, unit conversion, tools, rights and current state. A reference pointer is better than a duplicate of the file.
* **Use state.** An entry in the ledger means “cataloged”. Confirm actual use from the active renderer, the visible frame or a validated production manifest. Distinguish an input to the current shot, a historical source, a source family and an unknown. The old photographic galaxy sprites are retained only for history. The current procedural galaxy rejects photographic textures.
* **Digests.** Empty means the ledger does not supply a file digest. This occurs for older source families, patterns and generated inputs. Never invent one. Check the source pack and production manifest before reusing a specific file. A recorded digest alone does not mean a file has been re-downloaded or licensed for a new film.
* **Rights.** The code base, dataset and rendered result can have different licenses. Retain original credit, license link and change notice in the private source notes. The 100STYLE Neutral_FW gait is adapted under CC BY 4.0. The source record is [the dataset DOI](https://doi.org/10.5281/zenodo.8127870). MakeHuman anatomical and shape inputs are CC0. Retain OFL documents when distributing covered font files. Check proposed publication separately.
* **Private restoration.** The eleven numbered ZIPs in Morning set are independent. Parts 01 to 08 restore the set and people. Parts 09 to 11 restore the flower geometry, material bake and ledge. Each includes a digest list. The HEVC master is a separate multipart archive. Keep every part and use its own readme. The fitting room contains editable rigs and poses, separate from the rendering solve. The audio and subtitle files can be reused from the approved preceding version. The plan and register locate the owner-held files.
* **Reusable decisions.** Give each technique a setting, example, reason, steps, limiting case, test, date and version. A later use can point to the recipe and record just its differences. Archive older tests in the previous edition without allowing them to override a new decision.

## Rebuild the register

The audit emits a stable source key, category, use note, original row location, license and digest state. The source ledger owns the attribution text. The public audit intentionally leaves names and private media out of its report. Resolve the original by following the exact ledger line. Pair this with the current shot map, private disposition of delivered files and the illustrated scene recipes in the same guide. Keep public links pinned to the matching revision. Retain the previous register in version history and test the new links on readback.

### The private register

| Open | To answer | How to refresh |
| --- | --- | --- |
| Current | What changed, which cut plays and how many records are present | Confirm the review links. Totals come from the other tabs |
| Files | Where to find a source, study, master or delivery | Keep the owner-held location, purpose and department together |
| Designs | Which method applies and where to see it | Match OP codes with the illustrated examples and T codes in the lesson library |
| Shots and Visible | Which group owns a frame and what overlaps it | Index the edit and visible ranges separately. Count the first frame and stop before the end value |
| Type and Sound | What appears or is heard at a given time | Check [lettering](TYPE.md), the [mix](SOUND.md), the first and last cue against the finished picture |
| Cast | Which rig to change and how it moves | Join the coded visitor ID to the Blender file and the private JSON. Cue is local time |
| Bodies and Cars | How a particular vehicle was built, painted and parked | Use the [cast and vehicle export](../../film/heart/sunrise/HANDOFF.md#export-the-cast-and-parked-vehicles). The fleet totals count instances |
| Sources and Inputs | Which catalog row owns the attribution and digest | Follow the row link on the pinned revision. Keep the separate build ledger out of the asset count |
| History | Which earlier cut or decision to revisit | Keep the reason to return to it. Retire a superseded setting here before changing the current entry |

The [build instructions](builders/README.md) cover the actual register, links, private input map, guides and verification. Keep this a reference index. Make a change in the owning file and refresh the index to avoid two conflicting versions.

### What was checked for Morning

Read **Digest** as the state of the ledger and **Check** as the evidence available at this handoff. The [offline matcher](builders/evidence.py) joins the two by stable ID. It reads the source tree, restored assets, the private harbor archive including its nested maps and the private walking source archive. It never fetches anything. Original sources, generated outputs and packed downloads can differ even when the file column looks similar.

| Source rows | Evidence | Meaning for the next editor |
| ---: | --- | --- |
| 253 | Digest matched | A local file or an uncompressed member had the recorded SHA-256. All 164 harbor and island entries and 14 morning cast inputs matched |
| 200 | Digest on record | The record has a digest. The bytes were not independently matched in these locations |
| 14 | Local copy hashed | 19 identifiable project files were hashed. Retain the file-level record separately from the origin's absent digest |
| 21 | Linked members | See the individual files or package references attached to the row. A package may contain more than the record describes |
| 51 | Needs source review | Check the previous source pack or obtain the authorized original before new use |

These five states account for the 539 source rows. The separate download register has 16 local content matches and 59 other recorded digests. When refreshing this result, record the scope and date. Never claim a new audit of the source publisher based solely on matching local bytes.
