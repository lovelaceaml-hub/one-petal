# City lettering and reflections

The lettering crosses the same measured buildings that appear in [Journey](../../journey/README.md). A projected silhouette lets the spire cut across a stroke, keeps the office rails in front of the reflected word, and lets a hotel wall sweep over the last letters. The images, camera table, typography and editorial copy stay in the private production kit.

## Pick up the effect

Use the approved 1920 × 1080 picture at 24 frames per second. Count from zero in the full film. The right frame in each range below is the first frame after it.

| Pictures | Depth and movement | Inspection frames |
| --- | --- | --- |
| 1392 to 1507 | Liberty Island. The raised torch and crown can interrupt a moving word. The statue exits during the shot. | 1417, 1462, 1490 |
| 1568 to 1689 | Manhattan. Let the spire divide the word, catch its lower strokes on the roofline and release it behind the approaching office. | 1596, 1631, 1658 |
| 1661 to 1791 | Reflected Strip. Start the next face inside the panes. As focus changes, let the letters emerge behind the visible roofline and tower. | 1684, 1713, 1752 |
| 1792 to 1909 | Lake. Move the city name into the gap between far buildings and the foreground tower. Let the near left wing cover it as the camera banks. | 1806, 1849, 1886 |

1. Fetch the private `city-masks.zip` and, for the lake pass, `city-wing.zip`. Verify both against the private delivery receipts. Keep them zipped. The separate `city-geometry.zip` is for recovery or changes to the geometry.
2. In the picture process set `PYTHONPATH` to include the repository's `film` directory. Set `ONE_PETAL_WEST_MASKS` to the full path of the first ZIP and `ONE_PETAL_WEST_WING` to the second. A sibling file named `city-wing.zip` is found automatically on first use. The ZIP reader loads small cropped grayscale planes on demand.
3. Import the module and configure it once per render process. Add the petal separately. A foreground value of one hides the letter. A water or glass value of one reveals the corresponding reflection. The examples show the visibility factors to multiply into the animated lettering.

```python
import numpy as np
from heart.lettering import west

west.configure(mask_path, wing=wing_path)

# Use only the expression for each active pass.
east = 1. - west.foreground(i, bgr, 'east')
reflected = west.through(i) * (1. - west.foreground(i, bgr, 'west'))
near = np.maximum.reduce([west.landmark(i, name)
                          for name in ('wing', 'tower', 'balloon', 'wheel')])
name_visible = 1. - near
wet_lake = west.water(i, 'west')
wet_river = west.water(i, 'east')
points = west.anchors(i)

# Close after the last frame in this worker.
west.close()
```

### Layers and limits

- `foreground(i, bgr)` returns one blended holdout during the overlap. Choose the explicit city for separately animated faces. Apply `through` only once to the western face inside the glass. The original moving light and coating already exist in the plate. Use `ridge=True` to send a face behind the distant mountain silhouette too.
- `landmark` isolates `liberty`, `spire`, `window`, `tower`, `wheel`, `balloon`, `dome`, `wing`, `city`, `metro` or `ridge`. The two aggregate roof masks fill down to protect the street. Isolated landmarks preserve holes. Only the wing needs the optional ZIP. At the end of the lake pass, the balloon edge is present through 1858, the dome through 1867, wheel through 1875 and tower foot through 1881. Keep the wing matte active as the other landmarks leave.
- `anchors` returns projected points in native pixels measured from the upper left. The dictionary includes `spire_roof`, `shore`, `tower_mid` and `tower_foot`. A point can leave the frame or vanish from the dictionary as the camera passes. Interpolate scale and rotation independently of the point to keep the move intentional. Check the tip, middle and foot separately during the bank.
- `water` is a permission mask. Its default three-pixel inset and 1.4-pixel edge softness protect the shoreline. The Hudson excludes the moving ferry and fades as water leaves view. Lake masks cover every western exposure. Preserve bright fountains and the petal in the finishing pass. During the overlap, multiply a lake reflection by `through` once.
- All masks are fresh float32 arrays from zero to one. Pass the native BGR frame or `None` when no dimension check is needed. Masks follow the camera record independently of image brightness. Apply them before crops, zooms and retimes. Set `blur=0` for a direct edge comparison. The default 0.58-pixel optical softening sits over the sampled shutter edge.
- Valid full-film exposures run from 1392 through 1921 inclusive. The eastern holdout closes fully after 1686. The western one is closed before 1660. A retimed plate, replacement lens, changed skyline, new glass rendering or a different resolution requires renewed alignment checks.

## Rebuild in private scratch

The lettering renderer needs only Python, NumPy and OpenCV for these masks. The private build used Python 3.12.14, NumPy 2.3.5, OpenCV 5.1.0 and GCC 14.2.0 on Linux. The rasterizer uses one CPU thread. Start from the repository root. Set `PRIVATE` to the directory containing the three verified archives. Set `WORK` to a fresh, empty private directory outside the checkout.

```sh
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/film${PYTHONPATH:+:$PYTHONPATH}"
R="$PWD/film/heart/lettering/west/rebuild"
D="$WORK/measured"
python -m unittest heart.lettering.west.test_west
python "$R/audit.py" "$PRIVATE/city-masks.zip" "$PRIVATE/city-geometry.zip" \
    --wing "$PRIVATE/city-wing.zip"
python "$R/archive.py" extract "$PRIVATE/city-geometry.zip" "$D"
g++ -shared -std=c++17 -fPIC -O3 -Wall -Wextra -ffp-contract=off \
    "$R/silhouette.cpp" -o "$WORK/silhouette.so"
python "$R/pack.py" "$D/sources" "$D/City cameras.csv" "$WORK/silhouette.so" \
    "$D/panes" "$WORK/city-masks.zip" --samples 8
python "$R/wing.py" "$D/sources" "$D/City cameras.csv" "$WORK/silhouette.so" \
    "$WORK/city-wing.zip"
python "$R/audit.py" "$WORK/city-masks.zip" "$PRIVATE/city-geometry.zip" \
    --wing "$WORK/city-wing.zip"
```

Use `--preview` on both the packer and audit for thirty selected exposures. Use a different output path for a trial. The packer opens new files exclusively. Four samples are sufficient to judge blocking. Eight give the fine edges used in the production cache. The optional ridge is sampled twice per frame.

The private recovery package contains fifteen compact mesh sets, a reference array for the Strip lens, the entire two-camera CSV, 64 office transmission planes before focus, license records, rebuild notes and a checksum inventory. Keep the notices with any adapted geometry. Keep the original editable scenes for lighting changes.

### When the scene itself changes

1. Follow [Journey recovery](../../journey/REOPEN.md) and [the optical layer rebuild](../../journey/EFFECTS.md#2-stage-the-optical-layers). Recreate the original `ny`, `nyc`, `liberty` and `strip` folders in the same private work directory. Preserve `strip/mesh/mesh.bin`, `strip/camera.npy` and the original alpha-bearing `port/prints` frames 01660 through 01723. See the [Harbor](../../journey/harbor/HANDOFF.md) and [Strip](../../journey/strip/HANDOFF.md) scene notes for survey and source choices.
2. Set `STAGE` to the corresponding restored source tree with its terrain assets, `CITY_INPUTS` to the West city source archive and `ISLAND` to the Journey island and waterfront source archive. Set `CAMERA` to the matching `City cameras.csv` production record and `CREDITS` to its Journey source ledger. Regenerate the camera table with the render if the lens changes. The extraction regions in `sample_mesh.py`, `extra.py` and `wing.py` are measured in the original local scene units. Review them against any revised layout.
3. Recreate a fresh recovery package, then use its path in the rebuild above.

```sh
DATA="$STAGE/film/vegas/strip/data"
OUT="$WORK/selected"
python "$R/sample_mesh.py" "$WORK" "$OUT"
python "$R/extra.py" "$CITY_INPUTS" "$ISLAND" "$DATA/lakes.npz" "$OUT"
python "$R/terrain.py" "$DATA/land.npz" "$OUT"
python "$R/archive.py" glass "$WORK/port/prints" "$WORK/glass"
python "$R/archive.py" capture "$OUT" "$WORK/glass" "$CAMERA" "$CREDITS" \
    "$WORK/city-geometry.zip"
```

### Checks that matter

The current projector reads 772 views. It reverses the western roll convention and applies its local coordinate offset. Each shutter sample uses four nearby camera records, a distinct subpixel phase and a perspective depth test. The glass follows [Journey optics](../../journey/optics.py) and [the original window composite](../../route.py). The valley uses the surveyed terrain grid so the distant ridge remains continuous. The near hotel wing is independent of the far roofline.

- Run the synthetic tests and private audit. Check for mismatched clock ranges, missing planes, unsafe crops or an unexpected camera. The original verification decoded 2,718 PNGs across 530 exposures, plus 147 occupied wing exposures in 262 frames. All 64 pane alpha channels matched their source pixels. Thirty rebuilt views reproduced 183 PNGs and their tracks exactly. The complete wing archive matched after rebuilding from extracted recovery files.
- The audit also measures projected tip positions against their corresponding rasterized silhouette. The largest measured differences for the statue, Manhattan spire and Strip tower were 1.83, 0.67 and 1.17 pixels. Those measurements test internal geometry alignment. Compare the actual moving composite with the original shot for edge spill and readability.
- Inspect letter edges at the table's listed frames, then play the crossings at 24 fps. Look for a flickering antenna, a second window fade, reflections on dry land, and a letter sliding over the foreground wing. Keep the movement and intentional partial cover. Retain the chosen files and receipts in private storage before clearing disposable build products.
