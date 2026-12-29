# A horizon inside the letters

Use one deliberate appearance of the star material. The upright geometric face carries a deep blue sky along the top, a faint diagonal arm and a pale silver dawn rising faster on the right. The moving sky continues through the letterforms. No outline, cast shadow, specular glint or italic is required.

## Rebuild the material

Use the clean 24 Hz, 162 second Journey master. Keep generated images, caches and film tests in a private work area. The code uses NumPy, PyAV and OpenCV. The optional proofs also use Pillow, the production variable sans font and the film camera module.

1. Sample the local stars on frame 2745. Isolate the emitted points and their warm colour from the dark background. Separate a narrow optical halo at sigma 1.46.
2. Take the outer spiral on frame 2910. Use rows 0 through 957 and columns 240 through 1109. This avoids the central glare and any scale lettering.
3. Load both layers into the face. Let the distant detail recede across the word as the nearer points resolve. The pinpoints and cloud texture are derived from the film's rendered stellar scenes. No telescope photography or external imagery is required.
4. Place the brightest horizon around 73 percent of the width. Spread the faint ribbon diagonally across the midtones. Feed the brightest local trails in the moving picture back into the face. A momentary occlusion is welcome.
5. Reveal the opening from a point near the middle of the word. Give the strongest stars a small lead. Ease the outer letters away first. This is a continuous field, without a discrete reveal for each letter.

Run from a private copy of the source modules. Use absolute paths supplied by the private build. Keep the film module root on the Python path.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python prepare.py "$MASTER" horizon.npz
export ONE_PETAL_HORIZON="$PWD/horizon.npz"
python cinema.py "$MASTER" "$FONT" stars.mp4
python cinema.py "$MASTER" "$FONT" you.mp4 --variant you
```

The optional 1080p motion tests are silent. The rush pilot was decoded at all 90 frames and the spiral pilot at all 106 frames. Each decoded picture had its expected presentation time at 24 Hz. Use fresh output names. The two cuts are alternatives that illustrate how this same material sits against a dark or luminous background. The final film compositor retains its own sound and high precision.

## Compositor

Use zero-based picture numbers. The unlettered image is a three-channel BGR image with values from 0 to 255. Supply the fractional bounds of the whole word as `box=(left,top,right,bottom)` in pixels, including all letters throughout emergence. Pass a smooth `phase` from zero to one over the complete action. Call `placement(i)` to get the demonstrated bounds and phase on either clock, or pass your own. Resolve `ONE_PETAL_HORIZON` to the private cache or keep it beside the private runtime module.

```python
texture = field(i, pic, box, phase)
out = expose(i, pic, alpha, box, phase, strength=.87)
```

`field` gives an unpremultiplied float32 texture for a custom compositor. Sample the word rectangle and a 16 pixel margin. `expose` does the composite directly using full-frame, unpremultiplied 0 to 1 glyph coverage. Its glancing light has a 4.2 pixel soft response. Supply a fully opaque face mask and let this function handle the reveal. Avoid a second layer of glow or motion that defeats the first.

| Study | Camera and action | What to inspect |
| --- | --- | --- |
| Star rush | Frames 2740 through 2829. Upright weight 743. Tracking 0.071 of cap height. Caps grow from 93 to 116 pixels. Centre rises from y541 to y533. | The adjacent rays should cross the letter tops and keep moving. Read the entire line at reduced size. Check that no particles freeze against the type. |
| Spiral | Frames 2960 through 3065. Upright weight 775. Tracking 0.066 of cap height. Caps recede from 187 to 146 pixels. | Let the core shine through the O. Preserve the deep blue of the Y against the pale cloud. Keep the lower-left scale unobscured. |

If a word is clipped on the way in, keep the same local coordinates on the full word. Recomputing the face bounds after clipping creates a visible jump in the stars. The original vanishing point and the direct plate sample are essential to the illusion.
