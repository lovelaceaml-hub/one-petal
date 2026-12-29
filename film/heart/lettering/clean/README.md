# Removing the old lettering

Use this stage once on Journey with the camera timing unchanged. It prepares the shot for lettering in the environment. It does not place the replacement type.

## What changes

The frame numbers start at zero at 24 fps. Both ends in the table are inclusive.

| Frames | Inherited wording | What happens behind it |
| --- | --- | --- |
| 6 to 85 | Love made this. | The pigment camera repeats the particle movement, then the original grade is applied with the lettering removed. |
| 482 to 562 | Love travels far. | The camera movement reveals the facade and tree canopy in neighbouring exposures. Their details fill the strokes. |

All other frames pass through unchanged. The scale bar and the temple location label remain in place. The two title fades are included even where the replacement type is off screen. The two main print footprints occupy x 713 to 1210 and y 838 to 899, then x 699 to 1219 and y 831 to 895. Their soft shadows and light scatter extend farther.

## Applying the private cache

Keep the source code separate from the private film materials. The clean.zip file belongs with the private film assets. Set `ONE_PETAL_CLEAN` to its absolute path before importing the compositor, or keep the cache next to clean.py outside the checkout.

```python
from clean import restore
plate = restore(i, bgr)
```

Feed the unmodified Journey frame at 1920 by 1080 in BT.709 BGR with uint8 channels. Apply the new type, reflections and grain to the result. For a native-resolution replacement mask use `clean.patch(i)` on active frames. The returned color and Boolean mask share the storage box `(544, 736, 832, 232)` in left, top, width, height order. Color is meaningful only where the mask is true. Every masked pixel is stored losslessly in the PNG tile. Every other pixel comes from the supplied frame. A missing active tile raises an error.

## Rebuilding

Use the original 1080p master and the Journey master. They must share the same picture timebase at the opening. Make a private scratch folder outside the checkout. Point `CODE` at this folder of source scripts, `FILM` at the repository's film directory, `EARLY` at the first 1080p master, `JOURNEY` at the Journey master and `WORK` at the scratch folder. The build uses the original micro renderer, Inter Display Light, recut timing, optical flow and color grade from the same source revision as the film.

The runtime requires Python, NumPy and OpenCV. The rebuild also uses PyAV, Pillow, SciPy, a C++17 compiler with OpenMP, x86-64-v3, Open Image Denoise 2 and FFmpeg for verification. The tested Python libraries were NumPy 2.3.5, OpenCV 5.1.0, PyAV 19.1.0, Pillow 13.0.0 and SciPy 1.17.0. When bpy is outside the interpreter, set `OIDN_LIB` to its `libOpenImageDenoise.so.2`.

```sh
set -eu
umask 077
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$FILM:$(dirname "$FILM"):$(dirname "$CODE"):${PYTHONPATH:-}"
mkdir -p "$WORK"
cp -R "$FILM/micro" "$WORK/micro"
python "$CODE/pigment.py" "$WORK/micro" "$WORK/native"
python "$CODE/bake.py" "$EARLY" "$JOURNEY" "$WORK/native" "$WORK/clean.zip"
python "$CODE/verify.py" "$JOURNEY" "$WORK/clean.zip" "$WORK/checks"
```

Keep clean.zip and its checksum with the matching master. The native linear crops are a temporary acceleration cache. After verification the copied renderer, its compiled libraries and the native crop folder can be released. Never mix cache tiles from a different source revision, grade or edit. If interrupted, pigment.py skips completed crops. A partial review cache can be built using `--preview-end` followed by the first opening frame to leave out. To continue from a matching cache, pass `--resume` and its path to bake.py.

## Why two methods

1. **Recreate the print.** The opening used 76 px Inter Display Light at 2× sampling and a quintic fade. Its shadow has 26 and 5 px radii. The departure used 81 px at 4× sampling, a cubic fade and a separate shadow. Reuse the actual film font files and baselines. Guessing stroke width or painting a large rectangle loses the motion at the edge.
2. **Recover the pigment.** The original camera lands on x 680 and y 812 for a 560 by 112 crop. Preserve its full 1920 by 1080 projection, frame seed, eight surface samples, five volume samples and 0.1 shutter. Store RGB in linear half precision before tone mapping. Fit exposure from visible midtones outside the lettering. Match subsampled chroma and estimate the smooth color difference from the visible ring. The image is a new rendering of the original motion with fitted exposure.
3. **Reapply light.** Remove shade in the first master and replay the same color engine both ways. Carry the difference in bloom, falloff and local contrast into Journey. The lower guard stops changes at row 944 to preserve the scale bar and shadow. Keep the original encoding texture outside the contaminated strokes.
4. **Follow the camera.** On departure remove the post-grade shade analytically. Construct a smooth provisional surface across each stroke by minimizing curvature with separate constraints for luma and chroma. The wider chroma exclusion removes color ringing from the 4:2:0 source.
5. **Find the revealed pixels.** Register two earlier and two later frames with affine camera motion and dense optical flow. Reject pixels still under lettering or outside the image. Fit the local brightness shift only where both images are clear. Favor nearby exposures with low disagreement. Fall back to the smooth solution where a foreground edge hides the background in all four views. Never propagate reconstructed frames into later reconstructions.
6. **Check the fade tails.** Weak print can leave an outline visible after sharpening. Keep the low-frequency detail from partly visible strokes, reconstruct their high frequencies and use motion confidence even on the last frame. Inspect the unlettered plates with and without a high-pass view before covering the area again.

## Review

The verifier reads every affected exposure and three clean frames at each end. It checks archive integrity, exact frame coverage, immutable input, unchanged pixels outside each matte, preserved scale rows, nonempty changes and frame motion. It produces two 24 fps, silent, native-scale crop loops, two 12-frame contact sheets, two before/after boards, a motion diagram and per-frame JSON. The loops are for checking restoration before the new titles are added. Inspect the horizontal rails at 490 through 504, the passing roof around 507, the tower edge around 527 and the fade at 558 through 562. Check that specks continue to move through the old baseline at 17, 47 and 64. Review the final composite separately in motion.

For the motion diagram, read the top half as pigment and the bottom half as the departure. Each half stacks scan lines at full-frame rows 843, 867 and 891 with time moving downward. A fixed letter would form a stationary vertical trace. The fourth strip magnifies the fine detail of the time average by eight to reveal any persistent contours.

Covered details are reconstructed estimates. Video encoding, crop context, exposure matching and the motion of occluded surfaces prevent a claim of bit-exact recovery inside the matte.
