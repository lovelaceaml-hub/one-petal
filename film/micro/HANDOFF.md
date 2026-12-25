# The opening, 0 to 9.5 s: atom to petal skin
**State: not finished.** The new renderer runs for every frame. Stills and motion are still being checked.

    python film/micro/render.py --start F0 --end F1 --step K --size WxH --out DIR --quality draft|final --threads N

Extra: `--list 10,60`, `--spp N`, `--crop x,y,w,h` (parts of the frame, for a close look), `--shutter 0`, `-v`.

| File | What it holds |
| --- | --- |
| `render.py` | the command, the camera, focus, light, colors over time |
| `scene.py` | where every molecule, lipid, protein and strand lies |
| `micro.cpp` | distance grids of molecules, the tree, tracing rays |
| `cloud.h` | the pigment molecule as a marched cloud of electron density, and its grain |
| `skin.h` | cells, folds, wax, dust, pollen |
| `light.h` | light, shadow, bounce, lens, shutter, noise clean up |
| `matter.json` | atoms from the Protein Data Bank (CC0), written once by `prep_matter.py` |
| `molecule_posed.json` | the pigment, cyanidin 3-rutinoside, written once by `pose_molecule.py` |

## What is measured and what is an artistic choice
| Part | True | Chosen for the picture |
| --- | --- | --- |
| Atom | valence density with real fall off, the charge in the bonds, flattened along the ring. Grain: places drawn at random from the density | the density of the core electrons is left out, because it would be one hard dot. The neighbors start at a tenth of their strength and rise until about 2 s. All color |
| Molecule | cyanidin 3-rutinoside, bond lengths from the data, surfaces of equal density. The trembling is a few picometers | the turn of the molecule, the two shells that are shown |
| Sap | sizes, shapes, stacks at 0.36 nm. The sugars stand on a grid of 1.42 nm, about 0.5 mol per liter, the pigments on one of 4.3 nm, about 30 mmol per liter | thinned to a sixth in front of the pigment. Water has its real density of 33 per cubic nanometer only in the depth and is thinned towards the lens. The sugar shares are an assumption, not a measurement of cherry petals |
| Membrane | POPC at about 0.62 nm2 each in two leaflets, bent tails, real proteins: aquaporin 2B5F, proton pump 5KSD, cellulose synthase 6WLB, each turned and set at its greasy belt | vacuole skin and cell skin are shown as one membrane, and the living cell between them is left out. The opening in the middle while the lens rises through it. Tails sway with their lipid and do not bend while one watches |
| Cell wall | strands of 18 glucose chains in the I beta lattice, repeat 1.038 nm, bundles, thin chains of hemicellulose and pectin between | three layers stand for about a hundred. The layers are thinner and the gaps wider than in life. The side sugars of hemicellulose are simplified. The angles stay well away from a right angle |
| Cuticle | folds about 1.1 micrometers apart that fork and end, wax from 7 to 500 nm | amounts and places of the wax. Folds were taken from pictures of other petals, not of cherry |
| Cells | the same cells as in film/bloom | domes 6 micrometers high, dust. Pollen is 37 x 26 micrometers with furrows and fine ribs as in Prunus, its ribs and folding are modelled freely |
| Light | one key, soft sky, one bounce, true shadows, depth of field and shutter | all colors. In life nothing here has color except through the pigment |

## Changes to what was approved
Zoom, camera and join colors are unchanged. The mean color of the frame follows one steady curve through the approved means, so passing layers no longer make it jump. The shutter is open for 0.09 of a frame, shorter than before (0.21 to each side), to keep detail while the zoom is fast.
Pollen fades out from 8.9 to 9.2 s, because film/bloom has none.

## References that were looked at (none is in the repository)
Cell wall by atomic force microscope: PMC5478883, PMC8438486, PMC7193091. Petal surfaces by electron microscope: PMC8602031, PMC9697994. Cherry pollen: paldat.org, Prunus avium.
