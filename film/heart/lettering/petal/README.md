# Let the petal pass in front of the words

Use these masks when the type belongs in the air, landscape, sky or architecture behind the main flower. The full foreground moves independently of the type. Let the petal cover a stroke and reveal it again. For the first blossom, see the [opening staging and rebuild notes](opening/README.md).

## Composite on the original film clock

Use the private 1920 × 1080 Journey master at 24 fps. Frame numbers are zero-based. Point `ONE_PETAL_MATTES` at a private directory containing `opening.npz`, `release.zip` and `travel.zip` before importing the module. Keep the ZIPs intact. The three files total 9,349,491 bytes and carry no color image or audio. Keep all of them outside version control.

Put the directory containing this package on the importing path. The native-resolution runtime needs Python and NumPy. OpenCV is needed only for the optional half-resolution opening bake. No Blender process, footage analysis or network connection is needed to read the finished masks.

```python
from petal import foreground, crop

hold = foreground(i, bgr)
visible = 1.0 - hold
opacity = text_alpha * visible
color = text_premultiplied * visible[..., None]
result = color + scene * (1.0 - opacity[..., None])
```

- Use float32, a 2D alpha and three-channel colors in the same blending space. For straight text, use `color = text_rgb * opacity[..., None]`. Include the shadow, reflections and glow in the correct depth layer before applying the mask. Avoid applying the same mask to a layer twice.
- `foreground(i, bgr)` accepts a native picture or `None`. It returns a 1080 × 1920 float32 array from 0 to 1, with 1 preserving the existing foreground. Decoding or grading the picture cannot change the position. If you crop or transform the entire shot, do the same to the mask.
- `crop(i)` returns only the airborne petal as `(x, y, a)`, or `None` outside its interval. The top-left coordinate is in native pixels. Divide the clipped uint8 array by 255 once. This smaller sample can drive crossings or place accents. It is already included in `foreground`.
- Separate architecture, people, neighboring blossoms and branches need their own depth treatment. No mask here covers the last flower or the galaxy.

| Inclusive frames | Layer |
| --- | --- |
| 225 to 250 | The opening petal fills the image. A fully hidden word cannot be read yet. |
| 251 to 269 | The right rim opens. All five petals still belong to one mask. |
| 270 to 345 | The released petal crosses the stationary bloom. Combine their coverage as `a + (1-a)*b`. |
| 346 to 668 | Follow the released petal through the original camera move. |
| 669 to 679 | Fade toward the journey path with smoothstep from 668 to 680. |
| 680 to 2134 | Use the long flight, including the city lens through the turn west. |
| 2135 to 2145 | Fade toward the return path with smoothstep from 2134 to 2146. |
| 2146 to 2250 | Follow the returning flight at its original retimed position. |
| Before 225 or after 2250 | The combined mask is zero. |

## Check the results

Use the compositor interpreter with NumPy, OpenCV, PyAV and Pillow. Set `PETAL_CODE` to this folder, `MASTER` to the unmodified Journey file, `SCRATCH` to a fresh private test folder and `FONTS` to the directory containing the Plus Jakarta Sans variable font. Use absolute paths.

```sh
python "$PETAL_CODE/check.py"
python "$PETAL_CODE/opening/check.py" "$MASTER"
python "$PETAL_CODE/sample.py" "$MASTER" "$SCRATCH/opening-and-flight.jpg" \
    --frames 251 270 275 280 297 682 1028 1228 1460 1620 1680 1818 2024 2190 2240
python "$PETAL_CODE/sample.py" "$MASTER" "$SCRATCH/flight.jpg" --crop
python "$PETAL_CODE/measure.py" "$MASTER" --report "$SCRATCH/edges.json"
python "$PETAL_CODE/typography_test.py" "$FONTS" "$MASTER" "$SCRATCH/type.jpg"
```

1. Confirm both archive checksums, the picture bounds, and nonempty holdouts at all 2,026 requested frames, including 1,981 airborne positions. The first pass and the repeat check agreed. Inspect the two spatial dissolves in motion after changing the source clock.
2. Review the green contour in the frame and crop sheets. The opening response is calibrated separately to the bright graded rim. Its median absolute difference was 1.63 px on the qualifying rows from 252 through 269.
3. The moving-edge test decodes the master in Rec.709. It looks 12 px in each direction along the foreground gradient, in half-pixel steps. It compares the color and alpha midpoints only for clear transitions with smooth, contrasting endpoints and a single crossing. At least 20 such measurements are required per frame. The test accepted 784,294 measurements in 1,865 frames. The other 116 frames lacked sufficient usable edges. They still have masks.
4. Inspect the worst positions individually, especially 466 and 1337. The largest per-frame median difference was 4.17 px at 1337. Edge distances measure visible contrast and can include background detail, line blur and the original retime. The reconstructed edges are estimates.
5. The type trial uses oversized test lettering at weight 750 and 276 px. All 12 trials hid part of a letter, retained a visible part and preserved every fully opaque foreground intersection before encoding. Its words, coordinates and colors are diagnostic only. Watch the actual type moving at full scale before release.

| Airborne frames | Usable frames | Clear measurements | Median absolute error in px | 90th percentile in px |
| --- | ---: | ---: | ---: | ---: |
| 270 to 308 | 39 | 36,715 | 0.281 | 1.129 |
| 309 to 668 | 307 | 108,246 | 0.264 | 1.190 |
| 669 to 1295 | 627 | 295,875 | 0.331 | 0.954 |
| 1296 to 1996 | 642 | 236,429 | 0.489 | 1.154 |
| 1997 to 2145 | 149 | 57,458 | 0.423 | 1.375 |
| 2146 to 2250 | 101 | 49,571 | 0.270 | 0.833 |

## Rebuild only when the rig or picture timing changes

1. Restore the approved scene environment and the stage using `film/heart/journey/REOPEN.md`. Use the original Blender rig, the original 16-bit relief cache and the verified Embree SDK. Keep the picture Python environment separate from Blender Python. Keep all outputs in private scratch space. The ZIP writers refuse to overwrite existing files.
2. Follow the [opening recipe](opening/README.md#rebuild-from-the-original-rig) to set the variables, compile the small temporary lens and produce `opening.npz`. Keep that lens through the release bake. Bake the release using the same Blender interpreter.

```sh
PYTHONPATH="$FILM/bloom:$FILM:$STAGE" "$BLENDER_PYTHON" "$PETAL_CODE/release.py" \
    "$RELIEF" "$ONE_PETAL_MATTES/release.zip" --samples 64
```

3. For the long section, use the recovered Journey `flight` directory. If it needs rebuilding, follow the optical and fold passes in `film/heart/journey/EFFECTS.md` and the lens setup in `film/heart/air/README.md`. Check `flight/hero.npz`, the air library and the 701 city images with their matching light receipts from 1296 through 1996. Restore the original tissue cutouts where available. The baker automatically retraces missing tissue on the original surface with 32 samples. It requires the city folds. Run this in the picture environment.

```sh
cd "$STAGE"
export ONE_PETAL_WORK="$WORK" ONE_PETAL_ROOT="$STAGE"
export PYTHONPATH="$DEPS:$STAGE/film:$STAGE" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"$PYTHON" "$PETAL_CODE/travel.py" "$ONE_PETAL_MATTES/travel.zip"
```

4. Repeat all checks in a fresh test folder. Keep code and documentation in the repository. Keep the three validated archives privately with the project, and retain required original inputs in their existing locations. Retire temporary libraries, local caches and test sheets after verification.

### Reconstruction details

- `release.py` evaluates the original 192-subdivision petal, camera, focus, lens shift, rotating bend and half-frame shutter at three mesh positions. The lens uses a fixed Sobol seed of 1832, 64 samples at the refined edges and a final 0.67 px Gaussian filter. It uses the integer frame through 308, then the earlier source clock for 309 to 679 and the source clock shifted back 720 frames for 2135 to 2250. This approximates the retimed shot without re-encoding it. The archive has 526 entries.
- `travel.py` uses the production `heart.air.trace.box` coordinates. The first build reused 701 city exposures and 319 tissue exposures, then retraced 457 tissue exposures. The resulting 1,477 entries include both ends of the two brief overlaps. Rebuilding with more of the original verified material may reduce the retrace count.
- Each ZIP member is a four-digit frame number with extension `.a8`. Its first eight bytes are four unsigned little-endian 16-bit integers for left, top, width and height. The remainder is one row-major 8-bit opacity plane, with no RGB. The reader validates bounds and length before exposing a view. The opening uses a separate NumPy archive with all 121 frame positions.
