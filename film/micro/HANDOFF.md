# The opening, 0 to 9.5 s: atom to petal skin
**In the finished 1080p film.** Keep the fine folds, the grain on steep sides and the existing join to the blossom. The first contact with the surface now uses a smaller cache.

### First contact at frame 135

Two hosted jobs lost contact while rendering intervals that included 135. At this point the camera reaches the skin. Its footprint is still very small and the shadow rays still need a wide margin. At 1920x1080 the resulting grid has about 1.7 billion samples. The previous height, material and shadow arrays would need about 22.7 GB together, before the scene and image buffers.

`skin.h` keeps a floating point height for every sample. Above 400 million samples it computes the first shadow maximum from its four corners on demand. `light.h` reads the exact material at the rounded hit coordinate. The other shadow levels, ray count, lens and surface functions remain the same. The grid arrays now need about 9.1 GB for this exposure. Both figures are allocation estimates. The planner in `tools/plan.py` saves each individual picture for a job containing 135 and allows more time for the transition.

[The recovery run](https://github.com/lovelaceaml-hub/one-petal/actions/runs/51949066916) completed on 26 December. All six 1920x1080 PNGs from 135 to 140 were read back and verified. The receipt for each uses scene key `e8729c73`. The rest of this cut uses the 222 checked opening pictures under `62943a28`. Those keys describe specific inputs. Matching a frame number alone is insufficient.

Run this check from the repository root. It compares all heights, material bytes, shadow levels and 16,384 ray tests with both memory layouts. Odd and even edge dimensions are covered.

```bash
g++ -std=c++17 -O3 -march=x86-64-v3 -ffast-math -fopenmp tools/test_micro_field.cpp -o /tmp/check-field
/tmp/check-field
```

How it was made and how to do it again: [METHOD.md](METHOD.md).

    python film/micro/render.py --start F0 --end F1 --step K --size WxH --out DIR --quality draft|final --threads N

Extra: `--list 10,60`, `--spp N`, `--hspp N` (lens samples of the molecule's cloud), `--crop x,y,w,h` (a part of the frame, for a close look), `--shutter 0`, `-v`.
Needs g++, numpy, scipy, pillow and the package `bpy`. Blender is not started: only the noise filter that lies inside that package is used. No download, no cache. The program compiles itself on first use (about 20 s).

| File | What it holds |
| --- | --- |
| `render.py` | the command, the camera, focus, light, colors over time |
| `scene.py` | where every molecule, lipid, protein and strand lies |
| `micro.cpp` | distance grids of molecules, the tree, tracing rays |
| `cloud.h` | the pigment molecule as a marched cloud of electron density, and its grain |
| `skin.h` | cells, folds, wax, dust, pollen |
| `light.h` | light, shadow, bounce, lens, shutter |
| `clean.py` | takes the last sampling noise out, guided by the color and slope of every surface |
| `look.py` | the checks: stills with crops, strips, motion, join |
| `folds.png` | the grown folds of twelve cells, written once by `prep_folds.py` (about 5 minutes) |
| `matter.json` | atoms from the Protein Data Bank (CC0), written once by `prep_matter.py` |
| `molecule_posed.json` | the pigment, cyanidin 3-rutinoside, written once by `pose_molecule.py` |

## What is measured and what is an artistic choice
| Part | True | Chosen for the picture |
| --- | --- | --- |
| Atom | valence density with real fall off, the charge in the bonds, flattened along the ring. Grain: every point is a place drawn at random from that density | the core electrons are drawn wider and weaker than they are, because they would be one hard dot. The neighbors rise until about 2 s. A few points are larger, so that depth shows. All color |
| Molecule | cyanidin 3-rutinoside, bond lengths from the data, surfaces of equal density. The trembling is a few picometers | the turn of the molecule, the two shells that are shown. It takes on the red that the pigment gives the petal between 2.1 and 3.5 s |
| Sap | sizes, shapes, stacks at 0.36 nm. The sugars stand on a grid of 1.42 nm, about 0.5 mol per liter, the pigments on one of 4.3 nm, about 30 mmol per liter | thinned towards the lens. Water has its real density of 33 per cubic nanometer only in the depth. The hydrogens of the water are drawn a little large, so that one sees them. The sugar shares are an assumption, not a measurement of cherry petals |
| Membrane | POPC at about 0.62 nm2 each in two leaflets, bent tails, real proteins: aquaporin 2B5F, proton pump 5KSD, cellulose synthase 6WLB, each turned and set at its greasy belt | vacuole skin and cell skin are shown as one membrane, and the living cell between them is left out. The opening in the middle while the lens rises through it. Tails sway with their lipid and do not bend while one watches |
| Cell wall | strands of 18 glucose chains in the I beta lattice, repeat 1.038 nm, bundles, loose outer chains, thin chains of hemicellulose and pectin between | three layers stand for about a hundred. The layers are thinner and the gaps wider than in life. The side sugars of hemicellulose are simplified. Thin chains that would cross steeply near the surface are left out, so that nothing reads as a cross |
| Cuticle | folds about 1.06 micrometers apart and 0.6 high, wax from 10 to 200 nm | the folds are grown by an equation for a stiff skin that buckles (Swift and Hohenberg), not copied: they run side by side, kink, fork and turn into a maze mid cell as in electron microscope pictures of cherry petals. The amounts and places of the wax, the fine lines of growth |
| Cells | the same cells as in film/bloom | domes 6 micrometers high, dust. Pollen is 37 x 26 micrometers with furrows and fine ribs as in Prunus, its ribs and folding are modelled freely |
| Light | one key, a soft sky, one bounce, true shadows, light that wanders inside the skin, depth of field and shutter. Steep places shine as they do under an electron beam (5.6 to 9 s) | all colors. In life nothing here has color except through the pigment |

## Changes to what was approved
Zoom, camera and the colors at the join are unchanged. The mean color of the frame follows one steady curve, so passing layers no longer make it jump. Between 4.2 and 8 s that curve is about 5 percent deeper than before: the paler one left no room for form.
The shutter is open for 0.10 of a frame, shorter than before, to keep detail while the zoom is fast.
From about 8.4 s the pigment, the light from behind and the contrast go to what the blossom scene shows, and are there at 9.0 s.
One grain of pollen comes into view at about 8.2 s. A breath of air takes it out of the frame from 8.6 to 9.0 s, because film/bloom has none. `GRAIN = False` in `render.py` leaves it out.

## The join with film/bloom (9.0 to 9.35 s)
Both scenes compute the same cells from the same numbers. In a comparison with the blossom scene in its new state (25 December, evening; frames 214 and 222 at 960x540, final quality) the cells lie on the same places in the middle of the picture. Towards the edges they drift apart by up to 8 points of 960, because the petal of the blossom scene bends away from the lens and this one is flat. The mean color differs by at most 1.7 of 255, the contrast at frame 222 is 6.9, 9.3, 8.7 here and 6.6, 7.6, 7.3 there (red, green, blue).
One difference is left and can only be repaired there: the blossom scene has no folds on its cells, so at full size the folds fade away during the join. `skin.h` and `folds.png` hold everything that is needed to give it the same folds (`cell`, `cuticle`, `crest`).

## Measured
TIMES

## Not real enough yet
1. Atom and molecule: nobody has a photograph of these. They follow measured data, but the look is a choice.
2. Cuticle at 5.7 to 6.6 s: grain and beads of wax are modelled after pictures of other petals and leaves. No free picture of cherry petal wax at this size was found. At 100 percent it is still softer than a good electron microscope picture.
3. Cells: next to an electron microscope picture of a cherry petal the folds match in width, spacing, kinks and ends. The real ones show more fine threads between the folds and at the seams.
4. The strands of the cell wall are cleaner and stiffer than in life, where more gel fills the gaps.
5. The tails of the membrane sway but do not bend.
6. No fresh reviewer has looked at this version. The maker compared it with the pictures listed below.

## Changed outside this folder
- `film/assets/SOURCES.csv`: eight lines for the atoms from the Protein Data Bank, one for `folds.png`.
- `tools/setup_cloud.sh`: micro now installs the set `blender` in place of `pictures`, because the noise filter lies inside the package bpy.
- `tools/timings.csv`: the rows of micro, measured as below.

## References that were looked at (none is in the repository)
Cell wall by atomic force microscope: PMC5478883, PMC8438486, PMC7193091. Petal surfaces by electron microscope: PMC8602031, PMC9697994, PMC3148064, PMC3304315, and a cherry petal with cross sections. Cherry pollen: paldat.org, Prunus avium.

## Credits
Structures: RCSB Protein Data Bank (CC0). Noise filter: Open Image Denoise, Apache 2.0, from the package bpy.

## Lessons
| What happened | Why | What helps |
| --- | --- | --- |
| Ragged edges, pinholes and dark nicks on the strands. Three guesses at the cause were wrong | Outside a strand's box the distance was counted twice, so a ray stepped too far and stopped inside | Follow one bad ray step by step in a small test program before changing anything |
| Folds made of many sine waves looked like corduroy | Real folds are one system: a fold knows its neighbors | Grow the pattern with a physical equation once and store it as a small picture |
| Wax beads looked like glass discs | The film's own grain was added on top of the bead, and the cap had a hard rim | Let the bead hide the film under it. Give small shapes a soft foot |
| The wall gave way to the cuticle with dark gaps | The valleys between the folds lie deeper than the top of the thin wall, so the wall hid them | Let each ray belong to one of the two while they change |
| Pastel frames looked flat and chalky | The mean color was so light that no room was left for shade | Make the mean a little deeper where no neighbor scene is near, and give the light one clear side |
| A second light from the far side and light from behind took the form away | Three soft lights add up to none | Look at each light alone before tuning them together |
| Haze and shadow settings from the molecules flattened the skin | Lengths in nanometers were kept while the scene grew a thousandfold | Tie every length (haze, shadow, blur) to the distance of the lens |
| A wider filter hid the noise and the detail | It works on every pixel alike | A trained noise filter with the color and slope of each surface as guides keeps edges one pixel wide |
| Fine cross lines on some strands | A small wave was added to a very large number, and single precision then moves in steps | Keep numbers that go into sin and cos small |
| Wax grains cut in half | Whether a grain exists was decided at each point, not at the grain | Decide at the grain, or let its size shrink to nothing |
| A thin upright line of errors ran through the middle of one still | Rays that go almost straight down needed thousands of tiny steps to cross a border of the relief, and gave up | Count a ray at a border as already in the next field, and start its way at the highest point, where numbers are small |
| Steep sides of the folds stayed smooth like clay | A relief of heights has no room for grain on a wall, and soft light hides it | Put the grain on as a change of slope and of light in the narrow places, and let the noise filter see it in the color |
| Brightness jumped when a layer passed the lens | Each layer has its own brightness | Bring the mean of each frame to one steady curve |
| A new look appeared in one frame | Only one of two pictures was faded | Let the new one come fully in before the old one goes |
| A data file was missing in a fresh checkout | `.gitignore` leaves out *.npz and *.bin | Store small tables as PNG and test from a fresh clone |
| Reviewers found what the maker no longer saw | Hours of looking at the same picture | A fresh reviewer who gets the pictures and the rules, but not the history |
