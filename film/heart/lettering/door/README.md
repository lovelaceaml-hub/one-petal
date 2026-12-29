# Hide the last strokes behind the entrance

On the 24 fps Journey clock the camera leaves the city lights and approaches the church from frame 2133 through 2243. Give the word time against the open sky. As the lens descends, let the small gaps in the trees break up the lower strokes. The rising roof then removes the last arcs of the letters. The television and the invitation need the entire picture.

## Composite

Keep the private `door.zip` intact. Set `ONE_PETAL_DOOR` to its **full filename** before importing the module. If the variable is absent the reader looks beside `door.py`. The runtime needs Python and NumPy. Start a fresh process when switching archives.

```python
from door import anchors, foreground, church

marks = anchors(i)
scene = foreground(i, bgr)
visible = (1.0 - scene) * (1.0 - flying_petal)
opacity = lettering_alpha * visible
color = lettering_premultiplied * visible[..., None]
result = color + original * (1.0 - opacity[..., None])
```

- Use absolute zero-based frames and a 1920 × 1080 carrier. The combined environment coverage is a float32 array with shape (1080, 1920). A value of 1 preserves the picture. The picture argument checks the dimensions and can be `None`.
- The flying petal comes from the separate foreground pass. The environment has no petal layer. Apply the same foreground depth to the lettering, bevels and any halo that should vanish behind the building. Avoid multiplying by a mask twice.
- For lettering that sits in front of the trees, `church(i)` isolates the modeled building envelope and eleven rooftop units. That envelope is already included in `foreground`. Both functions return zero outside the shot.
- `anchors(i)` gives full-resolution (x, y) pairs. `roof` marks the front coping above the entrance. `roof_left` and `roof_right` track its ends. `ridge` follows the rear coping. `door` is the central entrance axis at display height. `west_door` and `east_door` are approximate porch centers. The point `trees` gives the median first foreground crossing under a 60 px strip around the picture center. It moves onto the parapet when the foliage slips away. Off-screen coordinates are intentional. Outside the shot the dictionary is empty.

## Placement study

The trial uses a shape-preserving cubic interpolator between the following positions. These coordinates describe the center of the ink and the cap height, all in pixels. Adjust the curve after changing letter spacing, line breaks or the shot clock.

| Frame | Center x | Center y | Height |
| --- | ---: | ---: | ---: |
| 2133 | 950 | 280 | 92 |
| 2170 | 965 | 302 | 119 |
| 2193 | 976 | 336 | 145 |
| 2204 | 980 | 369 | 158 |
| 2212 | 978 | 407 | 170 |
| 2220 | 968 | 456 | 184 |
| 2228 | 961 | 537 | 198 |
| 2238 | 959 | 600 | 207 |
| 2243 | 959 | 607 | 210 |

The private four-letter test used Plus Jakarta Sans at weight 730. The environment hid 4.6% of the ink at 2212, 14.4% at 2220, 45.0% at 2228, 89.8% at 2233 and all of it by 2235. The hidden percentage never decreased in that trial. No opacity fade was needed. The trial tests the depth and timing only. Verify the final letter spacing and accents separately in motion.

## Rebuild a private archive

Use the original unaltered Journey master, the project picture interpreter and the repository's `film` directory. Set `DOOR_CODE` to this source folder, `MASTER` to the movie, `FONT` to the Plus Jakarta Sans variable font and `PRIVATE` to a new working folder. Use absolute paths. The bake needs NumPy, SciPy, OpenCV and PyAV. The optional letter trial also needs Pillow.

```sh
export PYTHONPATH="$FILM:$PYTHONPATH"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
unset PETAL_FLIGHT
mkdir -p "$PRIVATE"
export ONE_PETAL_DOOR="$PRIVATE/door.zip"
python "$DOOR_CODE/bake.py" "$MASTER" "$ONE_PETAL_DOOR"
python "$DOOR_CODE/check.py" "$MASTER"
python "$DOOR_CODE/trial.py" "$MASTER" "$FONT" "$PRIVATE/test.jpg" > "$PRIVATE/coverage.json"
```

1. The baker reads `film/vegas/data/lidar_half_metre.npz` and `map_to_plan.npz`. Supply `--data` if the original survey is already staged elsewhere. Use the unmodified production camera and unset any alternative flight override. The writer requires a new archive path.
2. Recover the old source time with `recut.timing.source(i-720)`. Use `vegas.path.cam` and `vegas.path.basis` to project the local set with camera roll, pitch, shift and lens response. The front wall dimensions follow `film/vegas/hd/geo.py` and `front.py`. The equipment layout follows `site_.py`. The graded top edge needs a smooth vertical adjustment of up to 2.85 px during the late retime.
3. While the lens is high, use the nearby height survey for the main profile, with a soft depth boundary beyond the sampled set. Closer to the building, replace the coarse foliage with thin leaves and small gaps from the original decoded frame. Separate the cool roofs and dark leaves from distant warm hills. Preserve thin vertical lights using local contrast against their surroundings. Accumulate solid coverage below dense crowns. Let the projected wall take over as the trees leave the shot.
4. Check the archive and run the trial. The default label is synthetic. Pass the privately held hero word through `--label` to repeat the production placement test. The JSON stores fractions hidden by the whole environment and by the building alone. Inspect 2208, 2216, 2220, 2224, 2228 and 2235. Check the gaps inside the letters, thin lights, top edge and uninterrupted television picture.
5. Keep only the code and this guide in version control. The private archive is 3,400,175 bytes. It contains `anchors.json` and two coverage strips per frame. A strip starts with two little-endian unsigned 16-bit values for top row and row count. The remaining rows are uncompressed 1920-wide uint8 coverage before ZIP compression. Missing rows above are transparent. Missing rows below the neighborhood are solid, while rows below the building-only layer are transparent.

## What was checked

The archive covers all 111 frames. A second full build produced an identical archive. Bounds, full sky at the top, protected ground, containment of the building, valid controls and the projected entrance were checked. The edge test looks at isolated red-channel transitions in the central 865 columns, comparing the half-tone and half-opacity positions. It rejects multiple crossings, high endpoint variation and low contrast. The more distant aerial boundary is a soft depth approximation and was reviewed visually. Individual leaf gaps, thin posts and roofs can retain small errors.

| Inclusive frames | Usable frames | Clear transitions | Median absolute error in px | 90th percentile in px |
| --- | ---: | ---: | ---: | ---: |
| 2210 to 2225 | 16 | 5,425 | 0.532 | 3.566 |
| 2226 to 2243 | 18 | 11,341 | 0.329 | 0.687 |
