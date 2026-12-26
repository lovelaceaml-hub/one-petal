# One Petal camera pullback

This shot covers picture numbers 2016 through 2495, inclusive, on the 24 fps edit. It lasts 20 seconds. Use the accompanying 1920 by 1080 film master and its two original Blender scenes. The result is silent. The soundtrack belongs with the whole film.

## Movement and pictures

The frame width is a cubic spline in log distance with continuous velocity and acceleration. The incoming camera joins the old frame 1488 at the speed specified by the new picture clock. The outgoing camera reaches the old 1710 point with nearly zero velocity. The stars fill the picture during the spoken star line. The original 100,000 light year scale is recomputed each frame. The verse appears on the web and continues over the fully revealed sphere.

Blender Cycles supplies linear radiance for the curved disc, its nested local regions, four nearby systems and twelve distant models. The pass rejects image and environment textures. The moving lens projects 1,396,298 individual Blender stars, the catalogue and the simulated group positions in three dimensions. It uses the same gas surface relief as the Blender generator, perspective ray intersections, projected motion during each exposure, glare and a highlight shoulder.

The outer web comes from the existing numerical simulation. For each pair of recorded observations the lens predicts the radial scale, measures residual motion along each ray and computes depth from the change of viewing distance. It integrates that trajectory over the virtual shutter. It uses the approved Blender master through source frame 1629. From 1630 it reads the original uncaptioned web layers. The closing point returns to the master. No telescope photographs are used.

## Rebuild

Use a Linux x86-64-v3 environment with g++, zstd, tar, FFmpeg and Python 3.13. The render used Blender Python 5.3.1, OpenEXR 3.5.5, OpenCV 5.1, NumPy, SciPy, Pillow and PyAV 19.1. Set F to the project root, SRC to this directory, MODELS to the directory containing the two editable Blender scenes, M to the original 10-bit 1080p master and ARCHIVES to a local folder with the checked project archives. Keep all filenames and paths private. Use an empty local working directory outside the repository.

The two required catalogue entries are stars.npy and gals.f32 from the packs listed in tools/cosmos.pack.json. The three numbered web archives and their SHA-256 values are listed in stage.py. It opens only the selected entries. If those files are already staged at structures and numeric in the working directory, the archive step can be skipped.

```sh
export PYTHONPATH="$F/film${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python "$SRC/stage.py" "$ARCHIVES"
python "$SRC/anchors.py" "$M"
python "$SRC/inner_web.py" "$M"
python "$SRC/blender_pass.py" "$MODELS"
python "$SRC/build.py"
python "$SRC/test_motion.py"
python "$SRC/make_pass.py" local.mkv --start 2016 --end 2049
python "$SRC/make_pass.py" stars.mkv --start 2050 --end 2089
python "$SRC/make_pass.py" core.mkv --start 2090 --end 2119
python "$SRC/make_pass.py" spirals.mkv --start 2120 --end 2286
python "$SRC/make_pass.py" near-verse.mkv --start 2287 --end 2495
python "$SRC/join.py"
python "$SRC/compare_ends.py" "$M" pullback.mkv
python "$SRC/inspect_camera.py" pullback.mkv
```

Run the tests from the staging directory. The join checks each of the 480 independent FFV1 frames, timestamps, 10-bit 4:4:4 limited range and BT.709 metadata. The comparison checks the opening and closing luma samples. The review script uses visual contrast checks around the two lines and measures movement from successive encoded pictures. It writes camera-review.jpg for human review. Only the camera source belongs in the repository. Keep the model files, archives, videos, intermediate results and picture sheets private.
