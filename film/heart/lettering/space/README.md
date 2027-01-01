# Let the picture cross the letters

This layer follows the 1920 by 1080 Journey clock at 24 frames per second. It does not move any picture, sound or captions. Frame numbers start at zero. Stop frames are exclusive.

## What the compositor receives

Import `anchors` and `foreground` from this package. The project film modules and the parent of this package must be importable. Use the same NumPy, OpenCV, SciPy and PyAV environment as the picture pipeline. The optional blossom archive is separate from the code.

```python
points = anchors(i)
hold = foreground(i, clean_bgr)
visible_type_alpha = type_alpha * (1.0 - hold)
```

The unlettered source is a BGR image in display codes from 0 to 255, either uint8 or float32. The returned single channel image is float32. Zero leaves all of the lettering visible. One means that the plate covers the lettering. Apply the same holdout to extrusion, reflection, blur, shadow and glow. Keep the source plate at its original precision. Converting a copy for the matte does not require converting the finished picture to 8 bit.

`points['center']` is a pixel pair. `earth`, `core` and `flower` return x, y and radius in pixels. Zero radius means no tracked subject. Use the Earth radius for true silhouette intersections. The other two radii are guides for positioning and scale.

| Frames | What creates the overlap | Test placement |
| --- | --- | --- |
| 2520 to 2673 | The original sphere, including the black hemisphere, with an illuminated atmosphere | Start the word behind the sphere. Reveal it above the shrinking top edge. Until 2589 nearly the whole picture is ground. |
| 2673 to 2895 | Local contrast and measured light from each original streak | Use the clearest star rush around 2768 to 2810. Let brighter stars pass in front of the letters. |
| 2895 to 3096 | The same stars and a moving nucleus with softer luminous arms | Let the centre brush an inner letter around 2990 to 3030. Avoid chasing the nucleus with the entire word. |
| 3440 to 3610 | Optional ray-traced flower, sampled through the moving aperture | Keep the type hidden until there is space around the blossom. If used, move down and right while the flower lifts left. Clear before the church landing. |

An opaque white face can turn a faint stellar streak into a hairline scratch. Screen the resolved streak over the face inside the glyph, or add a restrained cool glint there. Keep the genuine night side of the Earth fully opaque.

## How the layers were built

1. Use the retiming curve with the original camera offset to recover altitude. Project the tangent of a sphere with a 6,371 km radius. The atmospheric fringe responds only to light near this geometric edge. This protects the shadow even when its brightness equals space.
2. Subtract a 2.2 pixel Gaussian neighbourhood from each star field frame. Combine local contrast and absolute luminance, then soften the result slightly. The original streak direction, spacing and duration survive. This estimates which stars are bright enough to cross the face. It is not geometric depth.
3. Read the optical centre and distance from the existing spiral camera. Fit a contracting elliptical envelope to the bright central bar. Use the measured luminance inside that envelope and a weaker, wider contribution from the arms. The first spiral enters from offscreen, so x may exceed the picture width.
4. For the optional flower, read the archived pose and mesh directly in memory. Rebuild the original bending weights. Trace a silhouette through the project camera at half size, then sample the full size edge band through the moving lens and shutter. The retimed close-up uses 16 samples and a small blur to match the older exposure. The optical match expands the older rim by roughly one pixel and eases that correction away between 3525 and 3540. The fall uses the original 48 sample pattern. The earlier close-up is an optical match, so inspect the fine petal gaps when a letter crosses one. This layer ends before the ledge enters.

## Private bake and checks

Use an empty private build directory with copies of `space.py`, `flower.cpp`, `bake_flower.py`, `verify.py` and `verify_edges.py`. Supply your project film root, original blossom model ZIP and unlettered master as environment variables. Keep compiled code, logs, media, caches, checks and third-party headers outside the repository. Use a C++17 compiler and a local Embree 4 development installation. No other renderer is needed for this pass.

```sh
export PYTHONPATH="$FILM:$PYTHONPATH"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
g++ -std=c++17 -O3 -ffast-math -march=x86-64-v3 -shared -fPIC \
    -I"$FILM" -I"$EMBREE_INCLUDE" flower.cpp -l:libembree4.so.4 -o flower.so
python bake_flower.py "$BLOSSOM_MODEL" --output flower.zip
export ONE_PETAL_FLOWER="$PWD/flower.zip"
python verify.py "$MASTER" checks.csv --blossom
python verify_edges.py "$MASTER" rim.csv
```

The default archive contains 170 single-channel PNGs and a little-endian float32 path with one x, y, radius triple per frame. Use the environment variable to point to the finished archive or place it next to the private runtime module. Only request the return window when this archive is available. For space alone, skip the C++ and bake steps, then run the verifier without `--blossom`. The verifier checks every neighbouring frame in the active Earth, fast star and spiral windows and all 170 return frames when requested. It checks dimensions, finite range, timeline, projected centres, monotonic Earth coverage and archive integrity. Review the results against actual moving text before accepting any editorial placement.


## Registration check

The separate rim check compares the luminance and colour ramp across each high-contrast outer contour with the integrated alpha profile. It uses 24 pixel normals and retains frames with more than ten valid cross sections. Frames where a single petal fills the screen provide little edge evidence.

The checked build passed all 409 frame tests. Of the 170 optional flower frames, 151 supplied enough contrast for 24,662 measurements. The median of the per-frame median absolute offsets was 0.33 pixels. The 70 frames beginning at 3540 all supplied enough samples. Their median was 0.25 pixels. Repeat the measurements after changing retiming, sharpening or lens settings.
