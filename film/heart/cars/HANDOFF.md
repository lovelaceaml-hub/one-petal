# Morning vehicles
Finished for the wide daylight camera. Reviewed in Blender with a proxy facade and a ground surface drawn from the existing height data.

## Build

Use the church environment with the film folder on `PYTHONPATH`. Point `ONE_PETAL_WORK` outside the repository. The production entry point is [daylight_set.py](../daylight_set.py). It calls the previous church builder with the new parking function. The saved `daylight/parked.json` lists the 84 vehicles. The matching `daylight/cars.npz` contains the low resolution shadow meshes for this edit. The previous film has a different car library. Always use the pair saved for this shot.

```sh
dst="$ONE_PETAL_WORK/daylight"
python -m heart.cars.test_fleet "$dst"
python -m heart.people.test_walking --all --parking "$dst/parked.json"
```

To check the layout before rendering the church, or inspect a single design, use the small garage set. The filenames below are stems. Each preview writes a multilayer EXR, a denoised linear array, two exposure checks and, for the full lot, parking and shadow files.

```sh
dst="$ONE_PETAL_WORK/garage"
python -m heart.cars.garage "$dst/lot" --width 1280 --samples 7
python -m heart.cars.garage "$dst/side" --width 768 --samples 8 --kind utility --reverse
python -m heart.cars.garage "$dst/front" --width 768 --samples 8 --kind coupe
```

## What changed

The 84 original parking positions hold eight new body designs with compact, saloon, crossover, van and electric profiles. The mesh for each design is shared. Each vehicle has its own paint and pose. The four tyre positions on the survey set the roll and pitch. The marked passages stay free.

The body surfaces follow wheel openings and raised shoulders. Glazing follows curved pillars with separate rubber and metal borders. Roof racks, split spokes, mirrors, light assemblies, air inlets and a simple interior give the reflections and silhouettes their shape. Plates are blank. All vehicle meshes and finishes in this set are original. No vehicle models or pictures were downloaded.

## Checks and limits

The geometry check found 333,165 vertices and 284,932 quads across the eight original designs. The eight shadow proxies have 26,884 triangles. On the camera test the smallest clearance between conservative vehicle rectangles was 0.162 metres. The minimum to a lamp base was 0.052 metres and to the building outline was 2.420 metres. The 1280 by 720 proxy check took 97.77 seconds on the shared host with one render thread, including denoising. Peak resident memory for that run was 1,539,464 KiB. These figures apply to the vehicle preview alone.

The shadow renderer treats glazing as opaque. Small trim, aerials and seat details are absent from those proxies. The vehicles are intended for the wide lens facing the entrance. Strongly lit close views would benefit from more interior detail and shaped door shut lines.

## Lessons

The original rectangular exclusion mask missed the westernmost parking stalls. Test the previous set against the new footprints as well. Assigning window materials to cells of a rectangular panel made the corners look stepped in the first close views. The revised rails bend around the pillars themselves. The finished wide view also uses champagne, charcoal and sage to break up repeated pale and blue finishes.
