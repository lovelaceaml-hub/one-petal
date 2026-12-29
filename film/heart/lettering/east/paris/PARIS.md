# Let CITIES pass behind the tower

Use the projected deck as a motion cue. Keep the letters large enough to read to the left of the tower, then let the camera carry the middle of the word through the lattice. The first deck crosses the letters as the camera rises toward the arch.

## Plate and movement

Supply the untouched Journey image at film frames 964 through 1097. Keep frame zero at the start of the 24 fps film. The strongest interval for this treatment begins around 977 as the last pyramid has cleared. Try a steel face with a restrained sunlit edge. In the side-by-side tests an ivory face blended into the glow around the sun. Dark blue gives the petal more contrast.

1. Read the 1920 by 1080 movie as full-range BGR. The checker uses the same ITU 709 and bicubic conversion as the finishing pass and rounds to eight bits for the key.
2. Read `anchors(i)` from `iron.py`. The six subpixel points come from the animated Paris camera in `heart/measures.py` and the heights in `world/pc/eiffel.py`. Include the 18 m elevation added when the tower was built. Coordinates start at the upper left, x right, y down. Keep negative values when a feature leaves the screen.
3. Project the moving letters and their highlights. Let the face cross the tower axis while the letters scale up. Do the blur of the moving lettering on its own transparent layer.
4. Call `foreground(i, bgr)` on the clean frame. The returned 1080 by 1920 array has float32 values from zero to one. One keeps the photographed plate. Zero allows the type through. Take the pixelwise maximum with the petal matte, then multiply the type opacity by one minus that combined holdout. Apply the same coverage to premultiplied color. This keeps the tower and petal above the effect while retaining the small patches of type visible through the lattice.
5. Inspect the top deck at 1007, the legs around 1055 and the arch at 1077 and 1087. Let the largest letters pass briefly out of view, then clear them before the next movement needs the open sky.

## Projected landmarks

Each pair is in pixels, rounded for layout only. The tower axis point is 100 m above the base. The front and rear arch points sit on the inner crowns. Use the projection function for intermediate frames.

| Film frame | Tower axis | Front of first deck | Front arch | Rear arch |
| --- | --- | --- | --- | --- |
| 984 | 1162, 625 | 1165, 714 | 1167, 752 | 1165, 744 |
| 1024 | 1198, 603 | 1202, 738 | 1204, 802 | 1204, 801 |
| 1048 | 1189, 514 | 1195, 696 | 1199, 792 | 1200, 808 |
| 1066 | 1101, 344 | 1108, 573 | 1112, 717 | 1114, 767 |
| 1076 | 1045, 182 | 1051, 435 | 1055, 628 | 1056, 730 |
| 1084 | 1022, −36 | 1030, 210 | 1035, 471 | 1033, 673 |
| 1092 | 1014, −428 | 1034, −326 | 1048, 65 | 1025, 571 |

## Reading the matte

Estimate the surrounding sky from its green channel with a 19 by 17 pixel maximum followed by a 7 by 7 average. A lower bound follows the camera tilt over dense sections. Measure the warm iron separately using red minus green and reduce that correction over high-luminance sky. The skyline gets a stronger foreground key only near the moving horizon. Its last small opening marks the start of the opaque building hold. This approach retains partial coverage on the blurred bars and protects lighter roofs.

The estimate depends on the actual exposure and grade. Check bright roof edges and overlapping fine bars again on a new plate. These metrics check coverage and projection on the original Journey print. They do not verify the new lettering or compare to a ground-truth alpha channel.

With the film source root on `PYTHONPATH`, run `python check_iron.py "$MOVIE"` alongside `iron.py`. On the 131 original Journey exposures, the highest mean matte value on the two upper sky patches through frame 1074 was 0.000857. No sampled sky pixel exceeded 0.25. Average coverage of the moving deck sample had a median of 0.99260 and a minimum of 0.91077. The median share of partial coverage in the axis sample was 0.12364. The greatest change in whole-image coverage was 0.03798 at frame 1087, when the near deck is overhead.
