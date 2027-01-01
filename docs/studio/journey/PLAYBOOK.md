# Journey playbook

This is a short working index for the Journey edition. It points to current component handoffs and records the status without replacing their setup instructions. Use `docs/studio/SETUP.md` for environment rules and `film/heart/west/README.md` for the preserved West baseline.

## Production status

The 1920 by 1080 Journey film is assembled and checked. See [the results](../archive/STATUS-HISTORY.md#journey) for the full 3,888 pictures, sound, captions and delivery. The early trial replaced 48 frames. The final assembly replaces 1,692, with 2,196 packets retained from the original master.

| Component | Actual production evidence | Source record |
| --- | --- | --- |
| Liberty | The first full-width production print is frame 1462. The source round trip, mesh and projection checks passed. | `film/heart/journey/liberty/HANDOFF.md` |
| Harbor | Initial full-width production prints include frames 1462, 1558, 1643 and 1689. | `film/heart/journey/harbor/HANDOFF.md` |
| Strip | Production spans 1660 to 2003, with 48 shutter samples before 1860, 64 through 1997 and six retained aerial matches. Production prints include 1740, 1818, 1845, 1890, 1912, 1925, 1952, 1987 and 2003. The Blender mesh and light exports matched after reopen. Frames 1998 through 2003 match the retained aerial pictures. | `film/heart/journey/strip/HANDOFF.md` |
| Arrivals | Thirteen adults, 84 vehicle placements, matching vehicle proxies and 360 study frames passed the geometry checks. The 353 Cycles masks and 352 adjacent pairs passed the moving-layer checks. The landing study reports first flower contact at frame 3731. | `film/heart/journey/arrivals/HANDOFF.md` |

Liberty and Harbor use the staged Embree 4.4.0 runtime. Their local Blender Python is `bpy` 5.3.1 on Python 3.13.5. Keep the separate Python 3.12 and Blender command line 4.3.2 for workflows that require those tools. The host Embree 4.3.3 package is not the Liberty or Harbor production runtime.

The [light and finishing record](../../../film/heart/journey/EFFECTS.md) covers the flying petal, particles, lettering and 13 picture groups. Follow it for the full exposure settings, exact edit list, preflight and test splice.

## Direction

Use the [production profile](PROFILE.md) and [editable settings](profile.json) for a new visual study. The [print checks](../../../film/heart/journey/REOPEN.md#5-make-a-print-for-a-still-image) match stills to the encoder input. Screen the moving silhouette before committing a lighting variant.

| Priority | Rationale | Tune separately |
| --- | --- | --- |
| Cinematic realism | Landmarks should read through believable material, light and lens behavior. | Survey and render treatment in `film/heart/journey/harbor`; surface response in `film/heart/journey/liberty/liberty.hpp`. |
| Geographic continuity | The route should preserve shore, skyline, Strip and landing orientation as the camera turns. | Survey in `film/heart/journey/harbor/survey.py`; camera motion in `film/heart/journey/strip/camera.py`; Strip forms in `film/heart/journey/strip/base.py`. |
| Natural arrivals | People should arrive at different paces and respond to each other without acting in unison. | Pose and exposure separately in `film/heart/journey/arrivals/performance.py` and `film/heart/journey/arrivals/expose.py`. |
| Subtle effects | Pollen and light should remain attached to the flower and fit the scene exposure. | Tune `heartlight.py`, `pollen.py` and `fold.py` separately from camera and character timing. |

## Questions for a new screening

- Does the change from Liberty through the east and west harbor views preserve a clear sense of place and direction?
- Does the shoreline and skyline motion keep Manhattan geography legible through the Strip turn?
- Does the revised Strip turn have a visible motivation, continuous lead-in and recovery?
- Do arrival speeds, pauses, greetings and walking paths feel independent at normal speed?
- Are the pollen and light effects subtle enough to read as part of the existing illumination and flower motion?
- Does the movement from frame 3728 to first contact at frame 3731 show weight and settling without a pose pop?

## Preservation and checks

The canonical Heart clock remains in `film/heart/edit.py`. Its half-open cut boundaries are `0, 666, 768, 948, 984, 1104, 1200, 1296, 1368, 1536, 1692, 1908, 2004, 2148, 2352, 2520, 2736, 3408, 3528, 3888`. These remain the original encoder groups. Journey camera and subject transitions may overlap inside them, but should not silently move those edit cuts.

Keep West available as the comparison build in `film/heart/west/README.md`. Source match checks from that build pair frames 1463 with 1464, 1535 with 1536, 1691 with 1692, 1907 with 1908, 2003 with 2004, and 3527 with 3528. Recheck these pairs after a Journey change that touches either side. Also compare the original route endpoints, horizon and landmark screen positions before changing camera curves.

Tune one component at a time and use the checks in its handoff. Review the Harbor and Liberty prints in motion with the matched petal. For arrivals, check support feet, clearances, timing variation and gestures before and after the final lens treatment. For the Strip, review the entry, revised turn and exit together. After assembly, verify every preserved picture range against the West source, all original edit boundaries, packet order, audio identity and full decode using the existing delivery checks. Record observed outcomes separately from intended direction in `decisions.json`. Use `film/heart/journey/README.md` and the four handoffs for changing production details.
