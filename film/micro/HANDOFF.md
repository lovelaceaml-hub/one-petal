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
