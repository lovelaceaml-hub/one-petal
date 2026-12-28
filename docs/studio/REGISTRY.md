# Resources and asset identity

[Studio](README.md) · [Workflow](WORKFLOW.md) · [Archive](archive/README.md)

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
| Reference lessons | Private Editing Field Guide and One Petal supplement | Search by T-number for the original lesson, OP-number for this film's adaptation. Keep the lesson and the example distinct |

## Rules for identity and use

* **Source ID.** The audit produces a compact AS code from the exact normalized public descriptor and source page. Reordering rows leaves the code intact. A page or descriptor correction changes it. Record the old and new code together when that happens. A content change at an unchanged address keeps the ID and gets a new revision and digest. The full SHA-256 belongs to the recorded content. The short ID only facilitates lookup.
* **Production ID.** Keep the film, style, shot, department, variant and revision together. An example is `OP.morning.arrival.lens.v01`. Record effective frames as a half-open interval, its timebase, source revision, inputs, outputs, color space, unit conversion, tools, rights and current state. A reference pointer is better than a duplicate of the file.
* **Use state.** An entry in the ledger means “cataloged”. Confirm actual use from the active renderer, the visible frame or a validated production manifest. Distinguish an input to the current shot, a historical source, a source family and an unknown. The old photographic galaxy sprites are retained only for history. The current procedural galaxy rejects photographic textures.
* **Digests.** Empty means the ledger does not supply a file digest. This occurs for older source families, patterns and generated inputs. Never invent one. Check the source pack and production manifest before reusing a specific file. A recorded digest alone does not mean a file has been re-downloaded or licensed for a new film.
* **Rights.** The code base, dataset and rendered result can have different licenses. Retain original credit, license link and change notice in the private source notes. The 100STYLE Neutral_FW gait is adapted under CC BY 4.0. The source record is [the dataset DOI](https://doi.org/10.5281/zenodo.8127870). MakeHuman anatomical and shape inputs are CC0. Retain OFL documents when distributing covered font files. Check proposed publication separately.
* **Private restoration.** The eleven numbered ZIPs in Morning set are independent. Parts 01 to 08 restore the set and people. Parts 09 to 11 restore the flower geometry, material bake and ledge. Each includes a digest list. The HEVC master is a separate multipart archive. Keep every part and use its own readme. The fitting room contains editable rigs and poses, separate from the rendering solve. The audio and subtitle files can be reused from the approved preceding version. The plan and register locate the owner-held files.
* **Reusable decisions.** Give each technique a setting, example, reason, steps, limiting case, test, date and version. A later use can point to the recipe and record just its differences. Archive older tests in the previous edition without allowing them to override a new decision.

## Rebuild the register

The audit emits a stable source key, category, use note, original row location, license and digest state. The source ledger owns the attribution text. The public audit intentionally leaves names and private media out of its report. Resolve the original by following the exact ledger line. Pair this with the current shot map, private disposition of delivered files and the private design supplement. Keep public links pinned to the matching revision. Retain the previous register in version history and test the new links on readback.
