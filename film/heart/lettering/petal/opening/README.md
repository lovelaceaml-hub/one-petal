# Let the blossom hide the lettering

The mask puts the foreground flower between the audience and the words. Follow the right rim as the camera pulls away. A few letters can emerge first, disappear again as the loose petal lifts, then settle once the flower recedes. Keep a readable hold after the reveal.

## Where the mask applies

All frames are zero-based on the 1920 × 1080 Journey master at 24 fps.

| Frames | Image | Compositing cue |
| --- | --- | --- |
| 225 to 250 | Tissue fills the view | A fully submerged title is invisible. Put lettering on the tissue in a separate layer if needed. |
| 251 to 269 | The first notch opens at the upper right. Five petals still share one mask. | Bring letters out from behind the rim. |
| 270 to 345 | The camera pulls back past the remaining flower and stem. | Combine with the separate flight mask and let the departing petal cross the text. |
| 346 onward | The opening mask returns zero. | Follow the flying petal with the main compositor. |

This pass isolates one hero flower. Neighboring blooms, branches, distant bokeh and existing screen graphics are outside its scope. For a placement test, right-align “One Petal” in Inter Medium at 166 px with the right midpoint at (1765, 432). A static test at this position revealed 27% of the lettering by frame 259, 67% by 270, 57% at 273 and 90% at 285. The brief reversal came from the petal itself. Adjust that trial placement to suit the final title.

## Use the mask

Keep `opening.npz` in the private `ONE_PETAL_MATTES` directory with `release.zip` and `travel.zip`. Set that variable before importing the compositor. Use `petal.foreground(i, bgr)` once for the combined foreground. To inspect only the stationary layer, use `from petal.opening import alpha` and call `alpha(i, bgr)`. The result is a 1080 × 1920 float32 array with 1 over the foreground. The carrier image is used only for a size check.

1. Transform the type, its light and its shadow into the shot.
2. Multiply its opacity by `1 - foreground`. For premultiplied layers multiply the color by the same factor once.
3. Composite over the unchanged picture. Check both edges of the release at full size. Avoid a bright glow leaking through the flower.

The default `display=True` uses a time-varying response calibrated to the soft, graded edge. Use `display=False` for the sampled coverage prior to this response. The lookup table is in `opening.py`. A new grade may require a different response.

## Rebuild from the original rig

The runtime needs NumPy. The rebuild uses the film's Blender Python with `bpy`, NumPy, SciPy, Numba and Pillow. It also needs a C++17 compiler, the Embree 4 SDK with TBB and the original 16-bit `relief_00.png` from the `film/bloom/ptex.py` cache. The diagnostics need a separate Python with NumPy, OpenCV and PyAV. No network or rerender of the color picture is needed.

1. Point `PETAL_CODE` to the directory containing this folder, `FILM` to the project's film directory, `SDK` to the extracted Embree directory with include and lib, `RELIEF` to the directory containing the relief image, and `BLENDER_PYTHON` to the interpreter with bpy. Choose a fresh private `SCRATCH` directory. Point `MASTER` at the approved Journey movie.
2. Build a temporary lens library and a testable archive. Use an empty output location. The baker refuses to replace an existing archive.

```sh
cd "$PETAL_CODE/opening"
mkdir -p "$SCRATCH/mattes"
export ONE_PETAL_MATTES="$SCRATCH/mattes"
export ONE_PETAL_LENS="$SCRATCH/lens.so"
export NUMBA_CACHE_DIR="$SCRATCH/numba" XDG_CACHE_HOME="$SCRATCH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
g++ -fPIC -std=c++17 -Wall -Wextra -O3 -march=x86-64-v3 \
    -ffast-math -fno-finite-math-only -shared -I"$SDK/include" lens.cpp \
    -L"$SDK/lib" -lembree4 -ltbb -lpthread -Wl,-rpath,"$SDK/lib" \
    -o "$ONE_PETAL_LENS"
PYTHONPATH="$FILM/bloom:$FILM" "$BLENDER_PYTHON" bake.py "$RELIEF" \
    "$ONE_PETAL_MATTES/opening.npz"
```

3. Run the checks using the compositor environment.

```sh
python check.py "$MASTER"
python check.py "$MASTER" --geometric
python inspect_cut.py "$MASTER" "$ONE_PETAL_MATTES/opening.npz" "$SCRATCH/contour.jpg"
```

4. Review the contact sheet. The green contour marks the soft edge. From frame 270 the airborne petal is deliberately absent from this diagnostic. Review the combined result separately with the flight tool before promoting the private archive. Keep the library until the flight bake also finishes. Only source files and instructions belong in version control.

## How it works

- The shot's `near.hero_pose`, `flora.flower` and `flora.stalk` rebuild the stationary petals, cup, stamens and stalk. The moving surface uses `flight.body` and `flight.world` before release. Fine vein displacement on the four surrounding petals is approximated with a neutral value. Their modeled folds and outlines remain.
- `bloom.pose` and `recut.timing.source` recover the camera, focus, aperture and retiming. The shutter spans half a source frame. Before frame 246 the view is treated as solid tissue.
- `lens.cpp` finds changing silhouette tiles and samples them at native resolution with 64 aperture, shutter and pixel samples per refined pixel. Four fixed Sobol patterns use seed 731. The 15 floats per ray store origin, horizontal step, vertical step, aim, shutter time and two subpixel offsets. The flight baker reuses this interface.
- `bake.py` applies a 1.4 to 0.72 px Gaussian feather as the flower shrinks, trims each mask and writes 8-bit monochrome coverage plus placement. `--frames 246,254,265,270,285,309,345` selects a short rebuild test. Incomplete archives cannot be used as a full pass.

## Registration evidence

The 1,988,747-byte archive checked successfully over all 121 frames. A separate seven-frame bake matched every selected array exactly. Coverage decreases as the camera retreats and remains nonzero through frame 345.

On frames 252 to 269 the check compares single, high-contrast transitions on the right rim against the local brightness midpoint. The display response gave a median absolute difference of 1.63 px across 15,127 qualifying rows, with a 90th percentile of 4.43 px. Geometric coverage gave 4.08 px across 15,263 qualifying rows. These are measurements of the sampled rim only. The release and distant flower still need a visual check with the finished typography.
