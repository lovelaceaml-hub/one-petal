# Wall, Giza and Paris camera reconstruction

The survey camera runs at 24 frames per second. The renderer supplies 1920 by 1080 color plates on a variable schedule. A separate ray pass supplies the visible surface at the center of every pixel for every camera position. The compositor can request an absolute frame before adding the petal, transitions, titles and grade.

| Set | Available frame numbers | Scheduled color plates | Reconstructed views |
| --- | --- | ---: | ---: |
| Wall | 666 to 778 | 47 | 66 |
| Giza | 756 to 975 | 107 | 113 |
| Paris | 940 to 1178 | 144 | 95 |

These ranges overlap. The editor uses Giza through frame 973 and reserves two more frames for depth reconstruction. Its clock slows briefly on approach to the near corner so that the lit face, shaded face and first view of Paris come into sight in sequence.

## Use

Use the Heart environment with `film` on the Python import path. The first request compiles the single-threaded C++17 kernel with g++ on Linux x86-64-v3. The compiled file and build lock stay under `ONE_PETAL_WORK/reproj`. Concurrent processes can use the same cache.

```python
from heart.reproject import view, required, probe, clear

files = required("wall", 667, outer=True)
picture = view("wall", 667)
test_picture, report = probe("paris", 967)
clear()
```

* `view` returns a writable, contiguous array of unsigned eight-bit samples in BGR order. Edits leave the input cache untouched.
* `required` lists the necessary files. Use `outer=True` when scheduling a reproducible final pass. Otherwise, the two additional views used at occlusions depend on what has already finished rendering.
* `probe` reports the source frames, elapsed and CPU seconds, and how many pixels used each fallback. With `maps=True`, it also returns the selection mask and any added shutter travel in pixels. `clear` releases the cached inputs.

The private build uses five-digit PNG names in `road/plates/wall`, `road/plates/giza` and `source/layers/seine`. Matching `.z` files in `road/<set>` come from `heart.ranges`. Depth is optical distance in metres. Each little-endian 16-bit code is the rounded value of `12290 + 3200 log2(Z)`. Code zero denotes sky at infinity.

## Sampling

Each output ray is projected through the neighboring cameras using their positions, axes and horizontal fields of view. A nearer surface in a source image can mask a point. Confidence falls with the projected depth error. At the sky boundary, the nearest contour within two pixels carries partial coverage of spires and ironwork. A bounded cubic filter keeps the center of each sample fixed and reduces the alternating loss of fine contrast.

When neither neighboring color is reliable, the kernel consults the next view on each side. It then checks color agreement and extends nearby surfaces of similar depth. A residual `edge` count identifies pixels with no such support. These retain the best available edge color.

Wall and Giza use 12 degree plates. The camera follows the actual opening, center and closing poses, allowing for the existing exposure variance. The resulting exposure targets 128 degrees. Its added travel approaches a smooth ceiling of 21 pixels to retain detail at the fastest passes. The sampler tests moving foreground coverage separately and averages squared channel values before returning to display space. Paris already has a 156 degree exposure. Its native frames pass through byte for byte.

## Checks

The first command tests every schedule position and a translating point light at eleven speeds without reading color or depth files. The other commands need the matching private inputs.

```sh
python -m heart.reproject_check
python -m heart.reproject_check --holdout wall 669 3 --holdout wall 675 3 --holdout paris 968 2 --holdout paris 978 2
python -m heart.reproject_check --sequence wall 666 672 --sequence paris 966 974
python -m heart.reproject_check --holdout wall 749 2 --sequence wall 741 760
```

Each comparison withholds the center color plate and disables outer views and added motion blur. The gap is twice the normal spacing at these positions. PSNR is measured over all three color channels. Mean absolute error is measured in luma levels out of 255.

| Held-out frame | Supplied views | Mean error | Unaligned blend error | PSNR |
| --- | --- | ---: | ---: | ---: |
| Wall 669 | 666 and 672 | 3.73 | 15.76 | 33.05 dB |
| Wall 675 | 672 and 678 | 3.95 | 18.80 | 32.72 dB |
| Wall 749 | 747 and 751 | 4.25 | 21.28 | 25.10 dB |
| Paris 968 | 966 and 970 | 1.25 | 6.30 | 39.53 dB |
| Paris 978 | 976 and 980 | 1.21 | 6.27 | 39.79 dB |

With normal exposure, the sequence test tracked visible samples across six changes at the Wall and eight in Paris. Mean luma differences were 1.26 and 0.88 respectively. Independent world-space projection agreed within 0.00008 pixel on those samples. Results at occlusions depend on the available outer views. These measurements cover the listed samples only.

The closest paving is the difficult part of the descent. Deliberately removing frame 749 leaves a larger error where new brick faces come into view. The final film keeps the native color at 749. With the normal schedule and shutter, tracked visible points across the 19 changes from 741 to 760 had a mean luma difference of 1.32 levels. Check the petal against the shadow on the left of the paving and the sunlit bricks on the right as the sand comes through.
