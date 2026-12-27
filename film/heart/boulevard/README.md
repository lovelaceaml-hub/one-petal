# One Petal | The Strip

One continuous 13-second shot for Heart, from frame 1692 through 2003 at 24 fps. The first screen fills the frame with the same artwork as the Manhattan exit. The lens drifts off the screen, follows the traffic, passes the physical Las Vegas sign, looks across the fountains, then climbs onto the existing aerial route to the church.

## Joins

- The opening frame at 70.5 seconds is the RGB result of `heart.boulevard.marquee.center(1920)`. It shows the middle 75% of the artwork in both dimensions. At the join the centre moves right at 0.4 panel widths per second while the visible width decreases by 0.06 panel widths per second.
- The physical sign is in the left part of the image during the destination line from 75.875 to 76.920 seconds. Keep the foreground petal clear of it. No separate location title is needed.
- `join.py` uses metre depth and the original and new cameras to align the distant city during the climb. It needs the original ungraded 1080p images in `$ONE_PETAL_WORK/source/layers/vegas/00865.png` through `00884.png`. The last six frames are on that camera, interpolated with the same motion model as Daylight. Continue from source frame 884 at Heart frame 2004 with a derivative of 10 source frames per second.
- Output is 1920 by 1080 RGB in display space, without foreground petal or sound. Apply the common finishing pass in the master edit.

## Restore and run

Use Linux x86-64 with AVX2, g++, Python and the Daylight Python dependencies. Set `ONE_PETAL_WORK` to the private work directory outside the checkout. Restore the [original Strip data](../../vegas/strip/HOWTO.md), the three 4K diffuse maps in the Vegas asset list, the repository fonts and the project's Embree 4.4.0 installation in `film/world/ext/embree`. The Embree archive and checksum are in [the project download list](../../../tools/sources.csv). The final climb also needs the original images described above. Rendering earlier frames works independently of those images.

Run these commands from the project root.

```sh
export PYTHONPATH="$PWD/film:$PWD${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
bash film/heart/boulevard/build.sh
python -m heart.boulevard.district
python -m heart.boulevard.verify --camera-only
python -m heart.boulevard.render --start 1692 --end 2004 --step 1 \
  --size 1920x1080 --out "$ONE_PETAL_WORK/boulevard" --quality final --threads 2
python -m heart.boulevard.verify
```

The build stage creates local geometry and textures in `$ONE_PETAL_WORK/boulevard/build`. The renderer saves `%05d.png` at the frame numbers of the master edit. It skips finished images on restart. Use `--force` to replace selected frames and `--frames 1710,1776,1812,1845,1914,1974,1992` for a short set of tests. Render draft checks to a separate output folder.

## Shot design and review

`lens.py` describes the camera in the original survey grid. Position, direction, roll, focal length and their velocities match the old aerial flight at 83.25 seconds. The camera rises monotonically while turning back towards the church.

Inspect frames 1992 through 1997 at full size during the climb. The original camera cannot yet see a narrow band at the left and bottom of the new frame. `join.py` keeps the newly rendered lights there until both lenses can see the same streets. The distant lights should remain individual points all the way to the edge.

`district.py` reads the building outlines, road network, tree data, ground colours, water edges and elevations of the existing city. `dressing.py` adds the modelled resort wings, terraces, extra palms and other roadside details. The theatre bill, marquee and illuminated patterns are original graphics made in `plates.py` and `marquee.py`. The show, signage, traffic arrangement, façade details and lighting are designed for this shot. They are an interpretation of the location.

`terrace.cpp` renders primary rays, water and street reflections, traffic, glazing, façade shading, sky, distant haze and visible lamps with an exposure sampled through time. `water.hpp` gives each stream a varying nozzle angle and launch speed, follows the spray under gravity, then adds mist and reflections with depth testing. `render.py` handles the final lens diffusion and print curve.

`verify.py` checks the dimensions, frame continuity, opening artwork, ascent, match to the aerial flight and visibility of the sign during the line. It reports frames with the largest motion-compensated deviations for visual review. The `--partial` option stops the check at the first missing image.

Credits remain with the [original survey, fonts and material sources](../../assets/SOURCES.csv). No new downloaded media are required.
