# Thread the opening title through the blossom

Use this supplementary matte on the Journey edit at 24 fps, with frame zero at the start. The large bloom and the released petal already have separate coverage. The new layer catches the four neighboring flowers, the pointed bud, the twig rising to the left and the nearby groups clustered on it. Leave distant flowers behind the words. In particular, the branch that enters from the right remains in the background.

## Place and composite

Let the big flower hide most of the phrase on the way in. During the pullback, let the bud cross a gap between words and the small flowers briefly cover a letter. Lift the type toward the opening between branches. Allow time to read it before the branches on the right catch up. Keep the title still enough to make the drift of the flowers perceptible.

For the placement study in `proof.py`, coordinates are in native pixels. The test path is separate from the production timing.

| Frame | Center x, y | Cap height | Bank in degrees |
| --- | --- | --- | --- |
| 282 | near 970, 550 | 141 | -4.6 |
| 292 | 1001, 490 | 129 | -3.2 |
| 302 | 1045, 431 | 119 | -1.6 |
| 312 | 1063, 373 | 105 | 0.7 |
| 322 | 1042, 324 | 94 | 2.4 |
| 331 | 1003, 293 | 87 | 3.8 |

1. Point `ONE_PETAL_BUD` at the private file `bud.npz`, or keep it next to `bud.py`. The existing petal package also needs its regular masks. The new layer needs NumPy and OpenCV.
2. Pass the full native 1920 × 1080 BGR picture. Its dimensions are checked. Its color does not affect the result. The matte is float32 with 1 hiding the type. It eases in from frame 274 to 281, holds through 324 and eases out to zero at 332. Outside 275 through 331 it is empty.
3. Where the mixer already applies the primary petal, supply only `flora(i, pic)` as the environmental foreground. In a standalone compositor apply the following once to the entire lighting and lettering contribution.

```python
from bud import flora
from petal import foreground

visibility = (1.0 - foreground(i, pic)) * (1.0 - flora(i, pic))
output = pic + visibility[..., None] * (complete_effect - pic)
```

Use float pictures for the subtraction. Keep the edges of the glow and the shadow behind the same flowers. If the edit is cropped or retimed, transform the mask with the picture. A fresh process is needed after replacing the archive in place.

## Rebuild

Use a new private scratch directory. Keep all generated files private. Use the compiler and runtime setup in the opening blossom instructions, including `ONE_PETAL_LENS` for that Embree 4 library, a single thread and the production Blender interpreter. The supplement uses neutral microrelief and needs no texture images. Set `PETAL_CODE` to the existing petal package directory and `FILM` to the film source directory. Run from this directory.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export NUMBA_CACHE_DIR="$SCRATCH/numba" XDG_CACHE_HOME="$SCRATCH"
RIG="$FILM/bloom:$FILM:$PETAL_CODE"
PYTHONPATH="$RIG" "$BLENDER_PYTHON" bake_bud.py "$SCRATCH/full.npz"
PYTHONPATH="$RIG" "$BLENDER_PYTHON" bake_bud.py "$SCRATCH/wood.npz" --wood --samples 32
export ONE_PETAL_BUD="$SCRATCH/bud.npz"
python response.py "$SCRATCH/full.npz" "$SCRATCH/wood.npz" "$ONE_PETAL_BUD"
```

- `near.build` provides the companion flowers, bud and upper twig with the original transforms. The main flower surfaces and detached petal are skipped. The short connection to the primary stalk is shared by the two rigs. Connecting stems may overlap.
- The near scatter follows the same random draws as the grove, seed 77. It uses the local groups indexed 12 through 25 with 24 subdivisions and 56 on the companion petals. The geometry stays consistent through the camera move. Tiny surface hairs, individual pollen grains and fine vein relief are omitted.
- The opening lens samples the original retiming, focus, aperture and half-frame shutter. Four fixed Sobol patterns reduce temporal noise. The full pass uses 128 samples per refined pixel, the woody structures 32. Use half resolution for soft focus through frame 309, then native resolution. The feather decreases with distance.
- `response.py` uses the second geometric pass to separate the tonal response of the bright petals from the darker stems. It adjusts soft edges using a curve measured against the graded picture. Revisit the curve for a new grade. No per-frame color key or estimated motion is involved.
- The resulting archive contains one cropped 8-bit coverage plane and one placement triple per frame. The two intermediate archives can stay in scratch. Distribute only the corrected archive as the runtime asset.

## Check on the original cut

Use the compositor environment with the petal, restoration and typography packages on its Python path. Set `MASTER` to the private Journey movie. The proof uses the compositor's original cloud face and a test phrase passed at the command line. It reports frame, total hidden opacity fraction and extra fraction hidden by the new layer.

```sh
python check.py "$MASTER" --probe "$SCRATCH/full.npz"
python check.py "$MASTER" --proof "$SCRATCH/contour.jpg"
python proof.py "$MASTER" "$SCRATCH/study.jpg" --label "$TITLE"
```

The green line is the supplemental half-opacity contour. Where it crosses the main flower, the actual combined holdout protects both layers. Inspect the pointed bud, thin diagonals and small blooms entering from the upper left. Check the change in sample spacing from 309 to 310 at full size.

### Verification for this cut

The archive contains 57 frames and 4,367,394 bytes. Its SHA-256 is `e19d68065428278d989b75b6c4cac9c6e2a22355225decc16202c9abf658730a`. A second geometric bake of frames 282, 295, 299, 303, 309, 310, 318 and 324 matched all sampled coverage and placement arrays exactly. Switching the test picture between two solid tones left the masks identical. Adjacent native crops at the 309 to 310 sampling change retained the fine stem.

Across frames 281 through 324 the normal probes compare isolated visible edge midpoints against the matte's 50% crossing. The median absolute separation was 1.33 px with a 90th percentile of 4.42 px over 34,924 qualifying crossings. Raw geometric coverage gave 3.37 px and 7.98 px over 30,409 crossings. The sets vary with the contour. The measurements describe isolated high-contrast crossings only.

In the title study the new coverage hid 23.6% of the letter opacity at frame 299, then 0.84% at 316 and zero at 319. Those values depend on the words, tracking, face and path. Review the actual rendered cue after any change.
