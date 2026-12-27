# One Petal | Heart camera

This silent shot runs for 28 seconds at 24 fps. Its 672 pictures occupy frames 2736 to 3407 inclusive. The film enters on the original frame 1488 and leaves on 1710, before the blossom. The shot has the calibrated scale mark. The film assembler applies the common grade and the words "God is love." once. At 135.0 to 137.1 seconds the intended visual center of the line is (960, 518) in the 1920 by 1080 frame.

## Motion and light

A fifth-degree spline in log field width matches the earlier cubic through its second derivative at both ends of the first reveal. The rest of the camera retains the original curve. The camera stays above the Sun until the last local stellar cell has disappeared. It then eases toward the nucleus with zero initial lateral velocity and acceleration. The nucleus travels from the right edge to within 48 pixels of center in 4.67 seconds. Its peak on-screen speed is 14.25 pixels per frame. These values describe the projected 3D center and are measured by test_motion.py.

The two original Blender scenes supply the Cycles radiance and the stellar positions used by the Daylight camera. The scene reader rejects photographic and environment textures. The new optics add associations around the blue stars, nested molecular gas at different depths on either side of the curved galactic disc, a wider time-integrated shutter and a soft glow. The camera passes through the original models of the neighboring and distant galaxies. The inner web uses the registered numerical views from the previous edit.

The heart is made from the original outer gravity run in webB.bin. Its mass distribution, outer rotation, origin and scale match the largest field in the numerical scene. A persistent sample of the displaced lattice defines the luminous volume. The principal axes of local cell deformation follow each filament. Gas gathers near a gently irregular heart-shaped surface, and sparse knots of light continue beyond it. The lens projects these emitters with perspective and integrates them by density and depth. A soft area of lower exposure protects the words. As the source becomes too small to resolve, the lens converges on the original warm point. No telescope imagery or outside graphics are used.

## Rebuild

For the current revised master, stop after the motion test and use [the partial rebuild](../../../docs/SHOT-NOTES.md#rebuild-only-these-changes). The remaining commands below produce the entire independent shot.

Use the Daylight Python and C++ environment documented in ../../recut/space/README.md. The additional input is the simulation pack containing film/cosmos/data/webB.bin listed in tools/cosmos.pack.json. stage_matter.py validates its archive and extracted member. The remaining packs, original 10-bit master and two editable Blender scenes are the same as before. Keep those, all paths to them and all generated files outside the repository.

Set F to the project root, M to the original 1080p master, ARCHIVES to the checked local archive directory and MODELS to the Blender scene directory. Run the commands in an empty private scratch directory. If the Daylight staging outputs are already present, retain them and begin at the stage_matter.py command.

```sh
export PYTHONPATH="$F/film${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
OLD="$F/film/recut/space"
SRC="$F/film/heart/space"
python "$OLD/stage.py" "$ARCHIVES"
python "$OLD/anchors.py" "$M"
python "$OLD/inner_web.py" "$M"
python "$OLD/blender_pass.py" "$MODELS" --threads 1
python "$SRC/stage_matter.py" "$ARCHIVES"
python "$SRC/build.py"
python "$SRC/test_motion.py"
python "$SRC/lens.py" --width 640 2796 2860 2924 2968 3000 3216 3240 3264 3290 3348
python "$SRC/shot.py" first.mkv --start 2736 --end 3208 --review
python "$SRC/shot.py" second.mkv --start 3209 --end 3407 --review
python "$SRC/shot.py" pullback.mkv --join first.mkv second.mkv
python "$SRC/verify.py" "$M" pullback.mkv
```

To inspect just the first spiral, add `--first 2896 --last 3024` to the verification command. Both bounds are inclusive. The verifier now stops on the requested frame even when the file continues. On the earlier 672-frame shot, the spiral check covered 129 frames and the largest change in average luminance was 1.15 on a scale of 0 to 255. At the sampled points, the center of the core stayed within 3.25 pixels of its projected location. A two-frame check with `--first 3207 --last 3208` also stopped at the requested picture. Each run writes a new review sheet in the current directory.

The split is for scheduling. There is no cut in the camera motion. The lossless join checks the 10-bit 4:4:4 FFV1 stream, independent pictures, limited range, BT.709 tags and frame timestamps. It also compares every compressed frame byte for byte with the two source segments. verify.py checks the two original bookends, the decoded motion through the spiral, stellar contrast, the shape of the heart and the brightness under the lettering. The local camera-review.jpg sheet is for inspection. Retain the joined shot through final film verification. Treat the probes, stages, object files and separate movie parts as disposable.
