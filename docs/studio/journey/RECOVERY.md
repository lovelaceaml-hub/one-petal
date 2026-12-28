# Journey setup and recovery

This page covers reusable environment and source recovery for Journey. It does not replace the scene handoffs or describe full film assembly. Keep the existing West source and approved picture intact while preparing a separate staged tree and work area.

See [the tested source and screening commands](../../../film/heart/journey/REOPEN.md) for the four selected data packs, verified stage contents, recovery order and per-frame camera and performance tables.

## On this page

- [Readiness and version checks](#readiness-and-version-checks)
- [Active and staged trees](#active-and-staged-trees)
- [Source inventory](#source-inventory)
- [Blender and offline tracing](#blender-and-offline-tracing)
- [Rebuild and recovery order](#rebuild-and-recovery-order)
- [References](#references)

## Readiness and version checks

All four Journey components are now in full-resolution production at 1920 by 1080. Initial prints and component checks are recorded in the [Journey overview](../../../film/heart/journey/README.md) and the four scene handoffs. The full Journey film has not been assembled. Use those records for current production status and completed frame ranges.

Liberty and Harbor use the staged Embree 4.4.0 runtime. The host has a separate Embree 4.3.3 package. The local Blender authoring Python uses `bpy` 5.3.1 and Python 3.13.5. Python 3.12 and Blender command line 4.3.2 are separate tools for compatible workflows. Do not exchange their libraries or resave a Blender 5.3.1 source in Blender 4.3.2. Check the exact component handoff for the active interpreter, package versions, compiler and native libraries before building.

The repository’s Python lock files describe cloud job environments, not every source or system dependency in these scene handoffs. Use the package and runtime set documented for the component being rebuilt. Do not substitute a host package for a staged runtime dependency.

## Active and staged trees

Keep three roles separate.

1. The active tree is the checked project source. Treat it as the code reference and keep it free of restored private media and generated binaries.
2. The staged tree is a disposable runtime overlay. It holds only the checked code copy and data files at the relative locations expected by the renderer. Keep staged libraries and data outside the active source tree.
3. The work tree holds extracted source packs, Blender working files, evaluated exports, temporary libraries, previews and check reports. Keep the approved picture and original material in their own preserved locations.

Use portable shell variables such as `ACTIVE_ROOT`, `STAGE`, `WORK`, `ONE_PETAL_WORK`, `BLENDER_PYTHON`, `PYTHON` and package-directory variables. Point `ONE_PETAL_WORK` to the work tree. Point the Harbor renderer’s stage argument to the staged project tree. When a second checkout is involved, put `STAGE/film` before `ACTIVE_ROOT/film` on `PYTHONPATH`, and place the Journey module under `STAGE/film/heart/journey`. This makes the staged code and assets take precedence while retaining the active checkout as a fallback. Do not set the stage to the active checkout.

Before an import or build, confirm that the staged Journey code matches the intended source revision and that every restored file matches its manifest. If the code or data set changes, make a fresh stage for that revision. Do not mix code from one revision with cached libraries or geometry from another. The local cloud recovery helpers inspected for this task verify source manifests and digests and extract selected files from already available packs. They are outside the public project and are not required project commands. Do not rely on an unchecked helper or include its private location in public notes.

## Source inventory

Restore only the source layers needed for the selected component. The [prior West instructions](../../../film/heart/west/README.md) define the checked base packages and archive verification. The Journey handoffs define the additions and relative layout.

| Component | Required source classes | Expected staged or work products |
| --- | --- | --- |
| Shared Harbor | West sky and city inputs, the measured waterfront source, and the matching Embree and TBB development files | World cache under the staged film tree, checked source geometry under the work tree, and one compiled renderer in a revision-specific work directory |
| Liberty | The checked base island and garden inputs, the Journey editable scene, and the matching source attribution record | Blender project and evaluated mesh exports under the work tree, plus renderer inputs in the locations expected by Harbor |
| Strip | The measured district and camera inputs, original diffuse maps, and retained aerial plates | Survey and light inputs, editable Blender set, exported triangle and lamp streams, and checked camera data |
| Existing flight | The matching petal textures and approved aerial exposures | Source plates and the reusable foreground pass kept separate from city geometry |

Check whole archive digests before extraction, then check the member list and each internal digest from the archive’s manifest. Restore into a fresh location. Keep the source packs and earlier accepted outputs intact. If an input is absent or a checksum fails, stop at that component and recover its matching pack. Do not fetch new data or substitute an approximate source during a recovery pass.

## Blender and offline tracing

Blender is the editable geometry and rigging stage. It owns object layout, modifiers, materials used for authoring, reference camera context, and evaluated mesh exports. The editable file is not the finished picture. Reopen and evaluate a saved file before using its exports. Match the exported mesh or light streams against the expected check for that component.

The production Harbor image is made by the offline C++ renderer. It traces the evaluated scene with the matched Embree and TBB libraries and combines the Journey waterfront, island, garden, city, sky, water and moving foreground using the film’s shared camera and exposure model. Blender preview water or an approximate environment in a scene file is for editing context and does not replace the offline pass. Compile into the private work tree with the matched headers and libraries. Do not write `.so` files into the source checkout or reuse a binary compiled against another Embree build.

Keep component boundaries. Survey and source geometry are inputs. Blender set files are editable sources. Evaluated geometry and optical light streams are renderer inputs. Traced images and previews are generated outputs. The checked flight plates remain a separate foreground input. This makes it possible to change one scene component without rebuilding unrelated source data.

## Rebuild and recovery order

Use the component handoffs for their exact operations. The reusable order is:

1. Preserve the accepted West baseline and identify the exact Journey source revision and source packs.
2. Select the matching Blender and Python environments. Confirm dependency and native-library versions before restoring or building.
3. Verify existing packs and restore only missing inputs into a fresh work area. Stage the checked overlays and matching Journey code separately from the active tree.
4. Run the survey and camera checks before changing scene geometry. Review their results in the target coordinates and plate clock.
5. Build or reopen the relevant Blender scene. Export evaluated geometry and any required lamp data from a clean process. Reopen the saved scene and repeat the export comparison before tracing.
6. Build the offline C++ renderer against the staged Embree 4.4.0 and TBB. Run component checks with a fresh output directory. The four full-resolution scene runs are in progress; their first prints do not represent an assembled or verified full film.
7. Record which source digests, versions and checks actually passed. Keep generated binaries and images private. Retain the original source packages and accepted outputs for rollback.

On a failed restore, keep the archive unchanged and recover into a new directory. On an export mismatch, reopen the matching Blender version and regenerate only that component’s export. On a native-library mismatch, rebuild into a fresh work directory with the matching staged libraries. On a camera or source revision change, invalidate the dependent exports and traced pictures rather than mixing revisions. No full render, delivery command, access change, network fetch or paid service is part of this recovery recipe.

## References

- [Journey overview](../../../film/heart/journey/README.md)
- [Journey working status](PLAYBOOK.md)
- [Harbor handoff](../../../film/heart/journey/harbor/HANDOFF.md)
- [Liberty handoff](../../../film/heart/journey/liberty/HANDOFF.md)
- [Strip handoff](../../../film/heart/journey/strip/HANDOFF.md)
- [Arrivals handoff](../../../film/heart/journey/arrivals/HANDOFF.md)
- [West baseline and source checks](../../../film/heart/west/README.md)
- [Studio setup and package guidance](../SETUP.md)
