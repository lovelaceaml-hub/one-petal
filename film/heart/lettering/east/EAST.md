# Moving type east of New York

Updated 29 December 2026. These are foreground masks and camera guides for the 24 fps Journey master. They do not change the movie or its audio. Individual word placements below are studies. Check the shot record for the placement used in the print.

## How to composite

1. Keep the full 1920 by 1080 frame, starting at zero. Supply the film source root and the parent directory of this package on `PYTHONPATH`. Runtime dependencies are NumPy, SciPy and OpenCV. Use PyAV for the original plate checks.
2. Read the original Rec.709 picture and make an 8-bit, full-range BGR copy for the key. Compute the key before adding light, type, blur or grain. Leave the higher precision original available for the final composite.
3. Ask `anchors(i)` for the projected points. Each tuple is x rightward, y downward, from the upper left. A point may travel out of frame. Preserve the fractional pixels when placing letters. Clip at the canvas only after projecting and blurring the moving type.
4. Put all type and its own specular light on a transparent layer. Use the appropriate holdout below. Keep the petal closer than the architecture. Apply the combined holdout to all premultiplied channels so a covered face leaves no bright rim on the stone. For multiple depths, do this separately for each layer.
5. Add reflected light only where the surface is visible. Inspect a run of consecutive frames at each edge crossing. The audience can lose a letter for part of the move. The timing needs one clear read and an uninterrupted sense of travel.

```python
import numpy as np
import east
import petal

# type_bgra is a premultiplied BGRA float32 array in this example.
scene = east.foreground(i, bgr)
front = np.maximum(scene, petal.foreground(i, bgr))
ink = type_bgra * (1. - front[..., None])
result = ink[..., :3] + plate * (1. - ink[..., 3:])
```

`foreground`, `ridge`, `masonry` and `monuments` each accept `(i, bgr)`. Their output is a 1080 by 1920 float32 array. One preserves the scene. Zero exposes the entire new layer. `foreground` selects by frame and returns an empty matte outside the listed windows. The other three functions are specialized for their own scenes. Stop frames are exclusive.

| Shot | Supported frames | Position guides | Working depth |
| --- | --- | --- | --- |
| OP26 · Great Wall | 600 to 744 | `ridge`, `slope`, `tower_peak`, `tower_door`, `wall_left`, `wall_right` | `ridge` holds all trees against clouds. `foreground` holds the near slope with the wall. `masonry` holds the stonework alone. |
| OP27 · Giza | 770 to 926 | `left_pyramid`, `pyramid`, `right_pyramid`, `contact` | `foreground` includes sand up to the skyline. `monuments` holds just the pyramid solids. |
| OP28 · Paris | 964 to 1098 | `tower_summit`, `tower_axis`, `tower_deck`, `tower_arch`, `tower_far_arch`, `tower_base` | `foreground` follows the lattice apertures and the skyline. See [the Paris notes](paris/PARIS.md). |
| OP29 · Atlantic | 1190 to 1312 | `sun`, `horizon`, `bank` | `foreground` holds the full water surface. `waterline(i, x)` returns the visible waterline for a scalar x or an array of columns. |

## Shot decisions and reference cues

**OP26.** The T17 opening separates a subject from its setting and places moving letters at a third depth. The T08 opening lets smaller words arrive on their own planes. Raise MOUNTAINS over the green hillside and keep Across nearer. A cream face disappears against the cloud band. In the test at frames 648 to 666 a baseline around y 510 to 560 gave more green behind the face. Let the rightmost letters disappear at the near slope. For the later pass, use the masonry key on letters already above the ridge as they travel past the watchtower. At frame 691 the tower peak is near (1219, 190), the door near (1198, 364). The parapet sample sits 25 m along the approach before the tower. Test the leading and trailing strokes at frames 666, 691, 710 and 719.

**OP27.** T17 supplies the crossing silhouette. In T18's opening, light travels across an object before the whole group reads. Start with a glint or a few grains on the upper edges. The frame contains only ground before 797. Keep the first grains on the sand if the full face is still concealed. At frame 838 the central cap is near (1160, 296) and contact near (1160, 584). The copper face study centered at x 950 and baseline y 414, about 1160 pixels wide, let the pyramid catch a stroke while the word remained legible. As the camera approaches, let the stone break up more of the word. The contact x follows the cap center and y follows the foremost base corner. Tracking the corner's x directly jumped hundreds of pixels as the camera rounded the pyramid. The left pyramid leaves early and its guide stays offscreen at its frame 889 position after the camera passes it.

**OP28.** Use the large moving layer from T17 and the forward passage through the type from T08. The tail of the Giza transition remains at frame 964. Hold the early letters behind that edge. Dark steel read more clearly than ivory in the sunset test. Track the deck at (1205, 732) on frame 1029. Let a stroke slide across the tower. Check that sky and the letter continue to show between its struts. On the approach, use the arch points to guide the move under the near deck.

**OP29.** T19's opening shows partial strokes before resolving the face. T18 uses one light event to carry an arrival. Try one warm edge on the sun side of SEAS, then one broken reflection. Frame 1237 has the waterline at y 243 in the center and y 228 at the right edge. At 1259 those values are 365 and 337. Match the slope with `waterline(i, x)`. When placing a face closer than the horizon, shift its clipping line down to the chosen contact while keeping the same bank. Pass the center y of that contact to the surface reflection routine. The water mask itself still starts at the observed horizon. Reapply the petal hold over any reflected light.

## Rebuilding or changing the geometry

- The camera projecting the Great Wall changes at frame 666. `rebuild_hill.py` samples the original `world/path.py` through `recut/timing.py` for the earlier movement. The later movement, Giza and Paris use `heart/measures.py`. The projection uses the camera position, rotation and horizontal field of view at the film frame.
- `world/wg/data_wall_line.json` and the distances in `world/wg/wall_build.py` place the coping, roof and watchtowers. Path elevations were fitted to visible coping edges at multiple camera positions. Tree controls come from frame 666 at half scale. The local distances were estimated from corresponding visible terrain points as the camera moves. Inner slopes and low-contrast stone feet are approximations. A local contrast adjustment follows leaves at the ridge. A direct color replacement on the stone edge made foliage noise flicker, so the stone uses a projected silhouette with gentle feathering.
- Edit `NEAR`, `CREST`, `WALK` or `TAIL` in `rebuild_hill.py` to retune a control. Rebuild with `python rebuild_hill.py > hill.proposed.py` and compare to `hill.py`. Replace the table only after checking the new projection against the plate. The script prints coordinates and uses no image cache.
- `world/wg/giza_build.py` supplies the pyramid footprints and cap heights. The solids back an image key that keeps the rough limestone edges. The key uses blue-channel separation and sand warmth. It fills downward from the first skyline edge and softens the last pixel. Recheck it after a grade change.
- `heart/harbor/nautical.py` supplies the ocean camera. The sun direction follows `heart/harbor/sunset.py`. The visible far-water row sits an estimated 6.2 pixels below the computed horizon on this print. If the sea render or crop changes, remeasure that offset and update the surface reflection code at the same time.

## Verification

From this directory run `python check_east.py "$MOVIE"`. Use `--shot wall`, `--shot desert`, `--shot paris` or `--shot sea` for a single pass. The 556 supported exposures of the original Journey print passed shape, finite range and camera checks. The following are sample measurements. They do not prove edge accuracy at every pixel or certify the final moving titles.

| Test | Measurement |
| --- | --- |
| Great Wall · 144 frames | Minimum doorway sample 1.000. Greatest whole-frame matte area change 0.01433 at frame 693. |
| Giza · 156 frames | Minimum sample inside the central cap 1.000. Largest mean projected stone coverage missing from the full hold 0.00010. |
| Paris · 134 frames | Minimum sampled deck coverage 0.91077. Median 0.99260. The largest change came at frame 1087 as the deck filled the view. |
| Atlantic · 122 frames | Where the line was visible, samples four pixels above and below it on 16 columns held at 0.000 and 1.000. |

Separate flat-color trials used the main face, the petal key and moving masks. These tested occlusion and contrast. Review the shaded type once its final movement, exposure, focus and reflections have been applied.
