# Scene guide

Start at the [studio index](README.md). This guide maps the East to West picture on the Heart clock at a glance and points to the production handoffs for detail.

## Current cut

The parent edit is Morning, with its revised Invitation and new closing scene. West replaces the city interval at frames 1464 through 2003 and holds the closing iris at frames 3528 through 3887. The new city reels and the fixed-focus closing reel are in the verified film. The film is 162 seconds at 24 fps and 1920 by 1080. The machine-readable scene log in [scenes.json](scenes.json) records half-open boundaries, source clocks, visual direction and handoff links.

| Heart frames | Shot | Production source and next read |
| --- | --- | --- |
| 0 to 665 | Opening macro, temple and departure | Daylight at the same frame numbers. Start with the [Heart handoff](../../film/heart/HANDOFF.md) and [status](../STATUS.md). |
| 666 to 767 | Wall path into sand | Wall and Giza plates under the continuous petal. See [reprojection notes](../../film/heart/reproject.md) and [shot notes](../SHOT-NOTES.md). |
| 768 to 947 | Giza plateau | Giza route, rising over the plateau. The documented desert cue is at 34.588 seconds. See [travel](../../film/heart/HANDOFF.md#travel) and the [sound handoff](../../film/heart/sound/HANDOFF.md#crossing). |
| 948 to 983 | Pyramid to Paris reveal | Depth overlap reveals the city behind the pyramid edge. See [reprojection notes](../../film/heart/reproject.md). |
| 984 to 1103 | Paris and tower | Paris survey plates and continuous route. The city cue is at 42.678 seconds. See [travel](../../film/heart/HANDOFF.md#travel) and [sound](../../film/heart/sound/HANDOFF.md#crossing). |
| 1104 to 1199 | Seine to open water | River reflections open toward the horizon. The open-water cue is at 51.888 seconds. See the [harbor guide](../../film/heart/harbor/README.md). |
| 1200 to 1295 | Harbor approach and sunset start | The sunset envelope starts at frame 1225.2, not at this encoder group's first frame. See [sunset shot notes](../SHOT-NOTES.md#a-sun-that-belongs-to-the-water). |
| 1296 to 1367 | Liberty Island under sunset | The sunset envelope crosses this encoder boundary and ends at frame 1418.88, or 59.12 seconds. See the [Invitation handoff](../../film/heart/HANDOFF.md#invitation). |
| 1368 to 1535 | Close Statue pass into Manhattan | The sampled view moves from the Statue toward Manhattan after the sunset envelope clears. The revised West harbor source starts at frame 1464. See the [harbor guide](../../film/heart/harbor/README.md) and [West recipe](../../film/heart/west/README.md#manhattan-harbor-build). |
| 1536 to 1691 | Manhattan glass into Strip reflection | West harbor plates carry through frame 1723. The Strip first enters the office window at frame 1660. See the [West recipe](../../film/heart/west/README.md#manhattan-harbor-build). |
| 1692 to 1907 | Strip view, balloon and fountains | Let the [foreground rails](../../film/heart/west/README.md#focus-through-the-window) fall out of focus. Head north along the lake with the tower, balloon, wheel and Sphere. The boulevard turns to the larger fountain jets, then climbs. See the [West boulevard guide](../../film/heart/west/README.md#las-vegas-boulevard). |
| 1908 to 2003 | Strip view through the aerial cut | The Strip and fountains remain in view through frame 2003. The aerial route begins at frame 2004. See the [Heart handoff](../../film/heart/HANDOFF.md#city-pass). |
| 2004 to 2147 | Invitation approach | Revised evening gradient and wide entrance. See [Invitation](../../film/heart/HANDOFF.md#invitation) and [shot notes](../SHOT-NOTES.md). |
| 2148 to 2351 | Plain side window and TV | Daylight frames 1428 to 1631, with the silent screen treatment. See [background television](../../film/heart/welcome/HANDOFF.md#background-television). |
| 2352 to 2519 | Window clearance and ascent | Daylight frames 1632 to 1799, then the camera rises. See the [Invitation handoff](../../film/heart/HANDOFF.md#invitation). |
| 2520 to 2735 | Invitation sky to space | Daylight frames 1800 to 2015 carry into the separate galaxy shot. See the [space guide](../../film/heart/space/README.md). |
| 2736 to 3407 | Galaxy spiral and heart of light | A 672-frame procedural shot with a slowed first spiral and a carried point of light. The documented title cue is 134.22 to 137.90 seconds. See [space](../../film/heart/space/README.md) and [spiral notes](../SHOT-NOTES.md#give-the-spiral-time). |
| 3408 to 3527 | Flower opening | Daylight frames 2496 to 2615 with the return-home bloom. See the [falling blossom guide](../../film/heart/fall/README.md). |
| 3528 to 3887 | Morning church, arrivals and landing | West holds a constant 8.55 px nominal iris on the Morning set for all 360 closing frames. See [Morning arrivals](../../film/heart/sunrise/HANDOFF.md), [cars](../../film/heart/cars/HANDOFF.md) and [walking](../../film/heart/people/HANDOFF.md). |

## Clock and source notes

All ranges in the table are inclusive for quick viewing. In code and the JSON log, each encoder range is half-open. The production cut list is `CUTS` in [edit.py](../../film/heart/edit.py). The cuts meet edge to edge from 0 through 3888 exclusive. The separate `visual_ranges` array in [scenes.json](scenes.json) follows the overlapping shot schedule in the Heart handoff. Its transitions can cross encoder boundaries.

The broad Harbor visual range is Heart frames 1160 to 1723. Its sunset envelope runs from frame 1225.2 to 1418.88, or 51.05 through 59.12 seconds. That covers the setting sun and water reflection during the island approach. The later Statue pass and Manhattan skyline continue after the envelope clears. The current West pass replaces the Manhattan Harbor source from frame 1464 through 1723. It starts blending into the Strip at frame 1660. Frames 1908 to 2003 still show the Strip and fountains. The aerial church route starts at 2004. The closing iris change applies across frames 3528 to 3887.

The West harbor build adds a moving ferry, layered water and local Manhattan detail around the plaza opening. Its 1920 by 1080 production pass is frames 1464 through 1723 at 32 samples. The inherited petal layer uses 64 samples. Source pictures before frame 1464 and from 2004 through 3527 remain untouched. The Harbor result supplies alpha from frame 1660 so the new Strip can blend through the office glass. The first alpha plane is clear. The near layer is gone by 1722. See the [West production recipe](../../film/heart/west/README.md#manhattan-harbor-build). Public visual references for the plaza include the [9/11 Memorial backgrounder](https://911memorial.org/sites/default/files/inline-files/2023%20Backgrounder.pdf#page=3) and the [Oculus transportation hub](https://www.panynj.gov/wtc/en/local/learn-about-wtc/oculus-transportation-hub.html). The scene uses these for architectural and plaza context without adding memorial lettering.

Heart and Daylight share 24 fps but not a single frame numbering scheme. During the Invitation, subtract 720 from the Heart frame to get the Daylight source frame. During the flower lead-in, subtract 912. The galaxy file starts at local frame zero at Heart frame 2736. The Morning fitting-room frame 1 corresponds to Heart frame 3528. Its production exposures are already on the Heart clock. The [JSON clock map](scenes.json) lists the exact half-open intervals.

The Invitation's TV inset is visible from Heart frame 2232 through 2471, sourced from Daylight frames 1512 through 1751. Its local movie contributes pictures only. The Invitation master is already the revised version, so a new shot change starts from it. Do not repeat the sunset or side-window grade.

## Reuse and style

Use repository code and non-sensitive documentation as the reusable project layer. Record downloaded assets in one source ledger at [film/assets/SOURCES.csv](../../film/assets/SOURCES.csv), including source, license and credit. Keep large fetched data in the configured working area, and check its recorded digest before use. Keep generated pictures, caches, recordings, captions, review exports and machine-specific locations outside Git.

Scene handoffs describe the reusable source groups and their rebuild rules. Keep source data keys separate from camera and motion keys. A camera change may require new camera and petal layers, while matching source data can remain. Search for consumers before changing shared code or data.

Keep the project's visual standard in [STANDARD.md](../STANDARD.md). Build grounded geometry and varied real-scale material. Keep light, contact shadow, haze and focus coherent with the camera. Preserve recognizable landmarks and continuous motion. Avoid commercial graphics, invented signs and the prohibited motifs. Anonymous visitors belong only in the approved morning scene.

## Change and check a shot

1. Pick the smallest affected range and read its linked handoff before changing anything.
2. Keep the approved motion, adjoining source groups and earlier masters. Follow the scene's input and fresh-output instructions.
3. Render a small sample with the scene's documented settings, then run its checks.
4. Review both joins at speed and inspect consecutive frames. Check shared consumers when a source group or shared code changes.
5. Rebuild only the affected reels. Join against the current master and follow [finish and check](../../film/heart/HANDOFF.md#finish-and-check) for packet, audio and full-decode verification.

The [film handoff](../../film/heart/HANDOFF.md) has the complete build procedures. This page is a map into those instructions and does not replace them.
