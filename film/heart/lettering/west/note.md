# Sky and glass study

**Earlier layout.** Use [the final track](skyline.py) and [the full cue sheet](../../../../docs/studio/TYPE.md#light-cue-sheet) for Light 02. The film uses frames 1583 to 1667 and 1671 to 1748 inclusive. The final vertical offsets are 235 and minus 11 times the respective scale, with caps of 222 and 191. The following tests document the earlier placement.

Proofs in this folder use the color plates from Journey. All frame numbers are zero-based film frames at 24 fps. The suggested matte comp uses Plus Jakarta Sans 750 with a gap of .03 cap heights after each glyph except the last. Use the projected word center and letter baseline in 1920 × 1080 screen coordinates. The treatment follows the real camera throughout.

| Face | Camera-relative placement | Exposure |
| --- | --- | --- |
| EAST | Let r be the vertical distance from spire to spire_roof divided by 151. Center at spire_roof.x minus 12r. Baseline at spire_roof.y plus 241r. Cap 222r. Horizontal scale .87. | Ease in 1569 to 1587. Ease out 1644 to 1668. |
| WEST | Let q be the vertical distance from tower to tower_mid divided by 312. Center at wheel.x minus 58q. Baseline at wheel.y minus 14q. Cap 201q. Horizontal scale .84. | Ease in 1670 to 1684 through the glass. Ease out 1719 to 1749. |

1. Obtain the named points with west.anchors. The face follows the camera without a separate zoom, spin or sweep.
2. Protect both skylines using their own west.foreground passes. Multiply the western visibility by west.through once. Let the petal pass in front of each title.
3. Preserve the texture and clouds from the surrounding sky. For the building and city detail inside the letters, extract luma minus its five-pixel Gaussian blur. Sample the detail 0.68 cap below the target pixel. Use fractional vertical interpolation for a production pass. Clip the difference to 65 levels in each direction. Multiply by .04 + .50 times the square of normalized vertical distance from cap to baseline. Use the source without the petal for this extra texture when available.
4. Fade the lettering softly in the moving glass, keeping the rails over the word. Preserve the short clear read over the rooftops. The T sits behind the sphere and the S meets the tower and wheel. Let location and fountains carry the subsequent shot.

The private contact sheet skyline.jpg shows the proposed timing. skyline-detail.jpg contains four native-pixel crops in order from 1615, 1631, 1684 and 1713. skyline-study.mp4 is a silent, reduced-scale blocking check from frame 1560 through 1756. The study is for placement review and uses a fractional source offset for the internal texture.

## Verification

The study used an earlier version of the placement helper. Call `city(i, west.anchors(i))` with a frame from this shot. An inactive exposure returns `None`. Across the fully raised gates, mean glyph area hidden by the skyline alone was 17.3% for the eastern title and 13.8% for the western title. These figures average four glyphs with equal weights, rounded to whole percentages per glyph before averaging. An individual letter changed by at most two percentage points between successive sampled frames in each fully raised gate. The moving petal and glass add their own occlusion.

The placement study used original decoded Journey frames at full resolution and was downsampled to 896 × 504 for silent review. The clip decoded as 197 consecutive pictures at 24 fps. `motion.jpg` samples the reveal and clearing transitions from that clip.
