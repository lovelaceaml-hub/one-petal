# Flight 1 on the Heart clock

The geometry is the original cherry petal. The export calls the existing Blender builder at 192 subdivisions. It retains both ends of the bend, 46,844 vertices in use, 91,426 triangles and eleven surface channels. Bake the bloom material cache first. The export calls the same material sampling code as the last shot, including the UV projection, raised tissue and margin.

Run from the repository root with the Daylight data and environment restored. Use the same private working directory as the rest of Heart. Build the lens and the Blender export in separate processes.

```sh
bash film/heart/air/build.sh
python -m heart.air.model
python -m heart.air.wind
python -m heart.air.trace 666:2148 --samples 32
```

The lens reads two fully bent poses per frame. The Embree pass uses the measured petal in millimetres, with changing skylight, transmission and colored side lights. The images are tightly cropped RGBA squares at the size used by the master. Keep them in the private flight/tissue directory. Clear that working cache or start in a fresh directory after changing the lens, geometry, lights or paths. Completed images are reused.

The foreground clock remains monotone while the petal moves through the camera view. The forward position, angle and rate match the Daylight motion at the two joins. The unaltered original image carries the first and last few exposures. The petal moves onto the left side of the illuminated tower during the destination line. The lens angle follows the glass transition between the two views.

`route.tissue` composites in linear light. It allows a little of the local horizon to show through the tissue and scatters light at its thin edge. The warm tint against the brightest daytime backgrounds lets the petal read against the pale sky without a graphic outline. The wall, river and city windows all move behind the same petal.
