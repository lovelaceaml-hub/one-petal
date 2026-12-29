# The falling blossom

The last fifteen seconds use the original Somei-Yoshino blossom and the full church background. The foreground starts on frame 3528 and ends after 3887, on a 24 fps clock. The existing Daylight film supplies the opening lamp shot. Our foreground has a separate transparent plate. All rendered pictures, model caches and sound stay outside version control.

## Motion

The camera begins at the measured pose from the original Blender scene. Its optical centre follows the flower while the lens pulls back. The lens tilts down to match the morning church camera. The descending cup rocks with the lateral drift and its petals flex independently. The thin hairs on the sepals do not support the weight of the blossom.

A plane through the calyx, sepal and rolled edge of a petal gives a stable resting pose. We model the centre of gravity one millimetre above the base of the cup. Its projection onto the plane lies inside the triangle of contacts. At 155.44 seconds the lowest point meets the stone. Two small rebounds, damped rotations and a stop under friction settle it. A pair of light gusts moves the exposed petals while the lens approaches the pollen.

## Light and materials

The mesh, veins, cell relief, hairs and pollen come from the original Blender scene. The export includes both UV sets, the custom normals and tissue attributes. We register the old Cycles exposure of the lamps onto the mesh for the short overlap. The first frame uses the existing picture unchanged. The Blender lamp light gradually gives way to morning sun from high camera right.

Embree traces the moving three-dimensional mesh, the field of view and rays through the aperture. Each frame samples a half-frame shutter. The geometry flex is evaluated near shutter centre. Translucent shadows, an area sun, the reflected colour below the petals and a local contact pass place the blossom on the ledge. Two previously credited Poly Haven scans, rock_boulder_dry and gravelly_sand, supply the stone colour and relief. No new downloads are needed.

## Rebuild

Start at the repository root with the same Python environment and source layers as the Heart edit. Put the film directory on PYTHONPATH and set ONE_PETAL_WORK to a fresh private working directory. Keep the thread count of numerical libraries at one on a shared host.

Restore the checked bloom and world data. The build needs the existing Blender Python package, the project Embree library and the original ending image numbered 01761 under source/layers/ending in the working directory. The overlap also uses the original source frames on both sides. Compile the existing picture finish library as described in the Daylight rebuild notes.

```sh
set -eu
here=film/heart/fall
dst="$ONE_PETAL_WORK/fall"
mkdir -p "$dst"
python "$here/model.py" "$dst"
python "$here/rock.py" "$dst"
bash "$here/build.sh"
python "$here/bake.py" --count 48 --threads 1
python "$here/register.py"
python "$here/check.py" --geometry
python "$here/render.py" --threads 1 --size 1920 --samples 24
python "$here/check.py" --seam --plates --digest "$dst/checked.sha256"
```

For a small test use `--size 960 --samples 8 --frames 3528 3541 3612 3660 3708 3731 3887 --folder "$dst/proof"`. The renderer saves completed frames atomically and can resume a partial run. Start with an empty directory whenever the camera, materials or sampling change.

## Composite

The PNGs are 16-bit, premultiplied in display RGB. Use the project image order, BGR, after decoding with OpenCV. For every frame between 3528 and 3887 inclusive, supply the graded, defocused church with the moving members. Add titles afterward.

```python
from heart.fall.composite import compose, LAST_OVERLAP
from recut.return_home import bloom

original = bloom(i-912) if i <= LAST_OVERLAP else None
picture = compose(i, background, original)
```

Check the images at 147.00, 147.50, 150.50, 152.50, 154.50, 155.44 and 161.96 seconds in motion. Pay particular attention to the overlap, the changing focus and shadows, the lettering in the lower left and the entrances that should remain visible behind the flower.
