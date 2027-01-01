# Scene guide

The [studio index](README.md) leads to the 19 Heart edit groups. The table below describes what Journey shows inside them. A dissolving scene or a new exposure can cross a group boundary.

## Current cut

Clear uses the Journey clock below. Only the [opening and departure repairs](../../film/heart/clear.json) change the Journey image. The blossom, ridge, sea, Manhattan, Strip and spiral retain the unlettered Journey pictures. Use the [frame checks](TYPE.md#clear) for these shots. The [lettered storyboard](../../film/heart/lettering/board/README.md) belongs to Light.

Journey takes its clock and sound from East to West. Its [13 replacement ranges](journey/decisions.json) affect 1,692 encoded frames. Use [the lighting guide](../../film/heart/journey/EFFECTS.md) for the pollen cues in the early journey. All other picture packets come from the parent.

| Heart frames | Shot | Production source and next read |
| --- | --- | --- |
| 0 to 665 | Opening macro, temple and departure | Daylight at the same frame numbers. Start with the [Heart handoff](../../film/heart/HANDOFF.md) and [status](../STATUS.md). |
| 666 to 767 | Wall path into sand | Wall and Giza plates under the continuous petal. See [reprojection notes](../../film/heart/reproject.md) and [shot notes](../SHOT-NOTES.md). |
| 768 to 947 | Giza plateau | Giza route, rising over the plateau. The documented desert cue is at 34.588 seconds. See [travel](../../film/heart/HANDOFF.md#travel) and the [sound handoff](../../film/heart/sound/HANDOFF.md#crossing). |
| 948 to 983 | Pyramid to Paris reveal | Depth overlap reveals the city behind the pyramid edge. See [reprojection notes](../../film/heart/reproject.md). |
| 984 to 1103 | Paris and tower | Paris survey plates and continuous route. The city cue is at 42.678 seconds. See [travel](../../film/heart/HANDOFF.md#travel) and [sound](../../film/heart/sound/HANDOFF.md#crossing). |
| 1104 to 1199 | Seine to open water | River reflections open toward the horizon. The open-water cue is at 51.888 seconds. See the [harbor guide](../../film/heart/harbor/README.md). |
| 1200 to 1295 | Harbor approach and sunset start | The sunset envelope starts at frame 1225.2, not at this encoder group's first frame. See [sunset shot notes](../SHOT-NOTES.md#a-sun-that-belongs-to-the-water). |
| 1296 to 1367 | Liberty Island in the distance | The surveyed [harbor view](../../film/heart/journey/harbor/HANDOFF.md) meets the inherited sunset. Keep the torch clear of the far shore. |
| 1368 to 1535 | Around the Statue | Match the bank to the [sculpture](../../film/heart/journey/liberty/HANDOFF.md). The small change on the flame peaks at 1462. Watch the coast pass behind it. |
| 1536 to 1691 | Across the Hudson to the glass | At the east cue the skyline rises beyond the ferry. The [windows and petal](../../film/heart/journey/optics.py) change light as the Strip enters at 1660. |
| 1692 to 1907 | Window into Las Vegas | At the west cue let the rails soften. The tower and balloon carry the place name. The [camera](../../film/heart/journey/strip/camera.py) swings over the lake as the spray falls. |
| 1908 to 2003 | Around the fountains | Compare 1931 and 1961 for the [mist fade](../../film/heart/journey/strip/spray.py). Hold the inherited aerial match from frame 1998, six pictures before the next edit. |
| 2004 to 2147 | Invitation approach | Revised evening gradient and wide entrance. See [Invitation](../../film/heart/HANDOFF.md#invitation) and [shot notes](../SHOT-NOTES.md). |
| 2148 to 2351 | Plain side window and TV | Daylight frames 1428 to 1631, with the silent screen treatment. See [background television](../../film/heart/welcome/HANDOFF.md#background-television). |
| 2352 to 2519 | Window clearance and ascent | Daylight frames 1632 to 1799, then the camera rises. See the [Invitation handoff](../../film/heart/HANDOFF.md#invitation). |
| 2520 to 2735 | Invitation sky to space | Daylight frames 1800 to 2015 carry into the separate galaxy shot. See the [space guide](../../film/heart/space/README.md). |
| 2736 to 3407 | Galaxy spiral and heart | Check the [first spiral](../../film/heart/journey/spiral.py) on the final decode. The [new light and type](../../film/heart/journey/heartlight.py) affect frames 3221 to 3312 inclusive. The final point carries across the cut. |
| 3408 to 3527 | Flower opening | Daylight frames 2496 to 2615 with the return-home bloom. See the [falling blossom guide](../../film/heart/fall/README.md). |
| 3528 to 3887 | Arrive in daylight | The [independent performances](../../film/heart/journey/arrivals/HANDOFF.md) sit behind an 8.55 px nominal iris for all 360 frames. Watch the shadow gather at 3731. |

## Clock and source notes

All ranges in the table are inclusive for quick viewing. In code and the JSON log, each encoder range is half-open. The production cut list is `CUTS` in [edit.py](../../film/heart/edit.py). The cuts meet edge to edge from 0 through 3888 exclusive. The separate `visual_ranges` array in [scenes.json](scenes.json) follows the overlapping shot schedule in the Heart handoff. Its transitions can cross encoder boundaries.

The inherited sunset envelope runs from 51.05 through 59.12 seconds. The new harbor pass covers 1296 through 1723, inclusive. It shares 64 frames with the Strip from 1660. The camera begins the new turn at 1712.5, returns to the retained pose at 1998 and continues to the church from 2004.

The Journey harbor uses 48 samples per pixel. The Strip uses 48 through frame 1859 and 64 thereafter, with retained end plates at 1998 to 2003. The moving petal uses 64 samples in the city passage. Both the coverage and the local light soften on the way through the window. The last two overlap frames carry the full Strip view. See [the background and lens recipe](../../film/heart/journey/REOPEN.md). Public visual references for the plaza include the [9/11 Memorial backgrounder](https://911memorial.org/sites/default/files/inline-files/2023%20Backgrounder.pdf#page=3) and the [Oculus transportation hub](https://www.panynj.gov/wtc/en/local/learn-about-wtc/oculus-transportation-hub.html). The scene uses these for architectural and plaza context without adding memorial lettering.

Heart and Daylight share 24 fps but not a single frame numbering scheme. During the Invitation, subtract 720 from the Heart frame to get the Daylight source frame. During the flower lead-in, subtract 912. The galaxy file starts at local frame zero at Heart frame 2736. The Morning fitting-room frame 1 corresponds to Heart frame 3528. Its production exposures are already on the Heart clock. The [JSON clock map](scenes.json) lists the exact half-open intervals.

The prepared church program runs from Heart frames 2232 through 2471, corresponding to Daylight frames 1512 through 1751. Its pictures are silent. Use the [four-print registration check](../../film/heart/journey/panel.py) after any future encode. The invitation and clear side window already belong to the source master.

## Reuse and style

Use repository code and non-sensitive documentation as the reusable project layer. Record downloaded assets in one source ledger at [film/assets/SOURCES.csv](../../film/assets/SOURCES.csv), including source, license and credit. Keep large fetched data in the configured working area, and check its recorded digest before use. Keep generated pictures, caches, recordings, captions, review exports and machine-specific locations outside Git.

Scene handoffs describe the reusable source groups and their rebuild rules. Keep source data keys separate from camera and motion keys. A camera change may require new camera and petal layers, while matching source data can remain. Search for consumers before changing shared code or data.

Keep the project's visual standard in [STANDARD.md](../STANDARD.md). Build grounded geometry and varied real-scale material. Keep light, contact shadow, haze and focus coherent with the camera. Preserve recognizable landmarks and continuous motion. Avoid commercial graphics, invented signs and the prohibited motifs. Anonymous visitors belong only in the approved morning scene.

## Change and check a shot

1. Pick the smallest affected range and read its linked handoff before changing anything.
2. Keep the approved motion, adjoining source groups and earlier masters. Follow the scene's input and fresh-output instructions.
3. Render a small sample with the scene's documented settings, then run its checks.
4. Review both joins at speed and inspect consecutive frames. Check shared consumers when a source group or shared code changes.
5. Rebuild the affected reels against the master required by that edition. For Journey use [the East to West input and verification steps](../../film/heart/journey/REOPEN.md).

Follow the [Clear recipe](../../film/heart/lettering/README.md#clear) for the current film or the [Journey recovery sequence](../../film/heart/journey/REOPEN.md) to restore the parent. The [Heart handoff](../../film/heart/HANDOFF.md) covers inherited layers and the original film clock.
