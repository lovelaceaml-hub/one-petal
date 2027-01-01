# OP26 · Behind the forest

Updated 29 December 2026. The scenic study places one stationary line behind the tree canopy below the snow. The original camera does the movement. Use the production shot record for the final text, timing, color and texture.

## Integrate

1. Supply the original 1920 by 1080 BGR uint8 image before compositing. The two functions in `ridge.py` require the existing `east` package and film source tree. Keep the full film frame number, 24 fps, starting at zero.
2. For the silhouette study, set MOUNTAINS in Plus Jakarta Sans 750 with kerning and 0.035 cap heights of tracking per gap. The ink width is 82% of its original width. Leave the face flat. On frame 661 the projected word measures 968 by 141 pixels from the top of the capitals to the baseline. The baseline center is (560, 331), rising to the right by 6.6 degrees.
3. Use `quad(i)` for the four destination corners in clockwise order, starting at top left. In the source artwork use the left and right ink extents and the cap and baseline heights. Allow rounded letters to overshoot. Map with `cv2.getPerspectiveTransform`, then sample the word through `cv2.warpPerspective`. Use a common transform for the strokes and their interior image.
4. `ridge(i, pic)` returns a full frame of float32 coverage. One keeps the original forest. Multiply all premultiplied word channels by one minus coverage. Combine the moving petal separately. Do the same for any mist, highlights or interior texture that should stay behind the canopy.
5. Check the long read between frames 643 and 670. The camera starts to push the M off left at 673 and crops the final upper strokes near 688. Let the word leave before the camera looks down again. In the simple silhouette study the word appears with the clearing haze over frames 622 to 642 and clears between 682 and 697.

## Geometry and checks

`east.foreground` follows the closer diagonal slope. It hides several letters here. The broader `east.ridge` follows the correct forest, but bright haze needs a more precise leaf edge. This revision uses the same original Wall cameras and sparse terrain controls in `east.hill`. It samples the local sky and leaf brightness in narrow bands above and below that projection, allowing exposure to change as fog clears. The photographed pixels locate the small leaves. There is no rescaling of the plate or per-frame tracking correction on the text. `quad` uses a fixed virtual depth of 2,620 stage metres calibrated to this composition. The right-hand sky away from the word is outside the tested leaf key.

Run `python matte_check.py "$MOVIE" "$FONT" --review "$REVIEW"` with the original Journey master, the main variable font and a new private MP4 path. Omit the review option for a numeric check only. The optional review is a silent 1280 by 720 study. The mask and checks use full-resolution frames.

On all 99 frames from 622 through 720, the matte had valid dimensions, type and range. At 21,384 forest samples between columns 120 and 765, 98.32% of the half-coverage points fell within one pixel of the local green-channel midpoint. The broader ridge test gave 91.48%. This is an image-derived comparison. It does not establish a ground-truth alpha channel. Between frames 643 and 670 the canopy covered 8.00 to 9.71% of the complete silhouette. Its largest frame-to-frame change was 0.114 percentage points. On frame 661 every letter reached the foliage, with individual coverage between 3.53 and 12.05%.
