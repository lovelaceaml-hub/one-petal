# Letters for One Petal

**Light 02 uses the upright alphabet only.** The italic and the paired arrangement below are optional studies. Follow the [current cue sheet](../../../../docs/studio/TYPE.md#light-cue-sheet) for film use.

Open `assets/Letters.blend` in Blender 5.3.1. The file opens on a material study at frame 27. Switch to **02 The alphabet** to choose a character. Every visible character has real geometry. There are 86 distinct letter and punctuation meshes and two space advances.

The four-second study uses its own 1 to 96 frame clock. The movie uses a separate shot list and starts at frame 0. The study demonstrates one possible motion and material treatment. Use the film record for final camera paths, composition, masks and cues.

## Find the right asset

| Private package item | Use |
| --- | --- |
| `assets/Letters.blend` | Edit glyphs in the alphabet scene and position linked copies in the study |
| `assets/main.npz` | Project the capital letters and punctuation into a shot |
| `assets/italic.npz` | Set a closer spoken phrase with capitals, lowercase and punctuation |
| `checks/pairings.jpg` | Compare four pairs at matched nominal cap heights |
| `checks/light-study.jpg` | Compare three rendered poses and the rendered alphabet |
| `checks/mesh-test.json` and `checks/poses.json` | Geometry measurements and projected study bounds |
| `checks/source.sha256` | Match the two fonts, their notices, the mesh packs and the delivered Blender file |
| `sources/` | Preserve the original variable TrueType files and both Open Font License notices |

## Why the two faces differ

Use Plus Jakarta Sans at weight 750 for the distant word. Its broad counters and geometric M hold up against a moving ridge or windows. Use Libre Baskerville Italic at weight 400 for a personal phrase on a nearer plane. The thin return in the italic remains visible longer at small sizes than the fine hairline in the high-contrast comparison. In the comparison sheet the selection is left row 3 and right row 2. Both weights were sampled directly from the variable outlines.

For a first layout, set the italic cap height to roughly a quarter of the display cap height. Then check its lowercase x-height at the intended delivery size. Allow the foreground to interrupt a stroke and allow a passing letter to leave the frame. Pick one moment of clear recognition for the phrase and one moment where a foreground object makes the depth unambiguous. Scrub the moving edge for jitter. Evaluate at full speed with the sound and with optional captions enabled.

The study uses a warm porcelain front, champagne edge, bronze wall and muted blue backdrop. A 56 mm lens, an animated rectangular reflection source and a real foreground filament give the surfaces different depths. The lens follows a path with a fixed upright axis. The first draft rolled as the camera crossed the axis. A world-up projection fixed the roll. The 96-pose test measures zero degrees at all keys and between keys. The letters have integrated motion blur at a 0.36-frame shutter.

| Study frames | Inspect |
| --- | --- |
| 1 to 27 | The small italic phrase arrives on a closer plane. EAST rotates into view. |
| 27 to 40 | Read the full first phrase and follow the reflection across the face. |
| 41 to 51 | Both display words have projected extents inside the frame. The outgoing letters may be cropped. |
| 52 to 74 | Settle onto WEST and its smaller companion. The filament crosses the word. |
| 75 to 96 | Hold the direction while allowing the camera and light to keep moving. |

## Reuse or change a character

1. Keep a copy of `Letters.blend`. In **01 East to west** select a line's parent empty and retime or rotate that line as a unit. Animate a child object to offset an individual letter. **02 The alphabet** contains the source mesh data.
2. To use another character, duplicate a linked glyph and select another mesh from the alphabet in Object Data. Use the nominal cap height as one unit. The origin sits on the pen and baseline. Positive Y is up. Positive Z faces the camera. Match the local pen offset before applying scale to the parent.
3. A linked mesh edit changes its occurrences in the demonstration. Make the mesh single-user first for a one-off change in the study. To make a version of the reusable triangle pack, edit mesh positions in the alphabet scene in Edit Mode. Keep its origin, indices and depth. Save into a new file. Parent animation, materials, object transforms, shape keys and modifiers do not export through this path.
4. Run `edits.py` in Blender's Python against the unchanged original mesh packs, the edited Blender copy and a new output directory. It checks connectivity, surface labels, depth, normal direction and the mesh inventory. Inspect the result in motion. The original silhouette check is a test against the two fixed fonts and is expected to flag an intentional outline change.
5. For a different source face or a new alphabet, take a copy of the generation scripts. Set the character list, cap height, weight axes, source hashes and notices in `outlines.py`. Update the library grid for additional characters. Rebuild and verify. The two packaged original fonts remain unmodified.

## Renderer coordinates

| Array | Meaning |
| --- | --- |
| `chars` | Unicode index. The final five entries are space, period, comma, ASCII apostrophe and right single quotation mark. |
| `advance` and `kern` | Pen movement and pair adjustment in nominal cap heights. Add spacing once per gap. |
| `first_v` and `first_f` | Start offsets for each character plus one exclusive stop. A space has two empty ranges. |
| `v` and `f` | Float32 XYZ points and int32 triangle indices. The indices refer to the full packed array. Subtract the character's vertex start when slicing. |
| `n` | One XYZ normal per face corner. Shape is triangles by 3 by 3. Use inverse-transpose transformation for nonuniform scaling. |
| `kind` | Unsigned byte per triangle. Values 0 to 4 are front, front roll, wall, back roll and back. These correspond to `surface_region` in Blender. |
| `bounds` and `topology` | Local xmin, ymin, xmax, ymax plus counts of components and counters. Italic glyphs can overhang the pen. |
| `radius`, `depth`, `em`, `bevel_sections` | Per-character roll radius and common depth, em in cap heights and roll segments. |

At cap height 1, the face is at z 0 and the back at z -0.047. The rim rolls inward by 0.006 in four sections. A radius of 0.00425 prevents overlap in the tight lower return of the italic g. Split normals hold corners at changes of direction of 25 degrees or more. The display cap is 745/1000 em and the italic cap is 770/1000 em. Rounded letters overshoot their intended baseline and cap as drawn.

For a first CPU placement, use the small adapter below. Its positions are centered around the advance width. For optical centering, find the extrema of all transformed ink points in the camera plane. Apply depth testing before compositing any foreground holdout.

```python
from layout import Letters

display = Letters("assets/main.npz")
pens, width = display.pens("EAST", track=0.014)
for ch, v, f, n, region in display.word("EAST", track=0.014):
    assert len(f) == len(n) == len(region)
    # Pass the translated points, local triangles and split normals to the shot camera.
```

## Rebuild and check

Run in a private directory with `sources`, `assets` and these scripts side by side. Choose fresh output folders. The working package used Python 3.12.14, NumPy 2.3.5, fontTools 4.61.1, Pillow 13.0.0 with libraqm 0.11.0, Shapely 2.1.2 and GEOS 3.13.1. The Blender process used Python 3.13.5 with bpy 5.3.1 and its own NumPy. Set `BP` to that Python executable. A Blender command line can run the same scripts with `blender -b --factory-startup --python studio.py --` followed by the script arguments.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
sha256sum --check checks/source.sha256
python construct.py sources fresh
python validate.py sources fresh
env -u PYTHONPATH "$BP" studio.py sources fresh
env -u PYTHONPATH "$BP" studio.py sources fresh --check-only --proof proof --percent 40 --samples 7 --frames 0 27 49 74
env -u PYTHONPATH "$BP" motion_check.py fresh/Letters.blend proof/poses.json
env -u PYTHONPATH "$BP" edits.py fresh fresh/Letters.blend roundtrip
cmp fresh/main.npz roundtrip/main.npz
cmp fresh/italic.npz roundtrip/italic.npz
```

The proof's frame number 0 selects the separate alphabet scene. Frames 27, 49 and 74 use the study clock. The scripts generate and validate the two polygon packs first, then create the editable Blender file. The letters are mesh objects with the delivered positions and corner normals. Both OFL notices are stored in the file's text blocks. No runtime image, external font or script execution is required to open the scene.

To return an edited copy, preserve the original pack and choose a fresh destination.

```sh
env -u PYTHONPATH "$BP" edits.py assets changed.blend edited
```

The mesh builder samples quadratic curves at a chord-error limit of 0.00019 caps, resolves overlaps by nonzero winding and triangulates the two inset faces with their counters. The full-depth meshes have 127,960 vertices and 255,672 triangles. Each of the 88 connected pieces is closed. The tests check oriented edge pairs, connected components, Euler characteristics and all 26 counters. Projected silhouette error against the flattened source is below 0.00047 percent of area. Blender reopened every glyph with unchanged points and triangle connectivity. The smallest corner-normal dot product was 0.99999976. A new build matched the two production mesh archives byte for byte. Blender files may include session metadata, so compare a fresh scene by geometry.

## Source trail

The private kit contains the unmodified [Plus Jakarta Sans source](https://github.com/google/fonts/tree/main/ofl/plusjakartasans) and [Libre Baskerville source](https://github.com/google/fonts/tree/main/ofl/librebaskerville). Keep the respective [first license](https://raw.githubusercontent.com/google/fonts/main/ofl/plusjakartasans/OFL.txt) and [second license](https://raw.githubusercontent.com/google/fonts/main/ofl/librebaskerville/OFL.txt) with those files. Both are SIL Open Font License 1.1. The Libre Baskerville notice reserves its name. The letter meshes in this kit describe the sampled outlines and do not install a font.
