# Setting up a machine

For the current 1080p film, start with [Restore Clear](studio/SETUP.md#restore-clear). The saved Journey master, mix, captions and five picture groups are sufficient to recover it. The setup below is for building earlier scenes from source.

Made for Linux x86-64 with Python 3.13, 4 cores and 16 GB memory. No graphics card is needed.

For Heart, keep the private Daylight master. Follow the [rebuild and checks](../film/heart/HANDOFF.md) after setting up Daylight. The new build also uses the Embree tools, OpenEXR and Shapely with the versions in the scene notes.

For the wide entrance keep the [two masters and local movie](../film/heart/welcome/HANDOFF.md). Use the background option for a TV change. The three close-up layers are only needed for the earlier camera. To recreate the color pass from the earlier edit, also restore the flight alpha images described in the [Invitation build](../film/heart/HANDOFF.md#invitation).

For the Daylight edit, first follow the original setup and then use [the extra dependencies and rebuild order](../film/recut/HANDOFF.md). Keep the work directory and all inputs and outputs outside the checkout. The C++ passes need a C++17 compiler. Check the original 1080p master and its WAV before starting.

For the Morning ending, [prepare the checked motion and shape data](../film/heart/sunrise/HANDOFF.md#rebuild-the-set) in private storage before the Blender pass. The [finishing instructions](../film/heart/sunrise/HANDOFF.md#performance) cover the last reel.

## Once
```
git clone https://github.com/lovelaceaml-hub/one-petal && cd one-petal
git switch BRANCH
python3.13 -m venv ../venv && . ../venv/bin/activate
bash tools/setup_cloud.sh PART          # PART: plan micro bloom petal world vegas cosmos ending join
python tools/data.py get SECTION        # SECTION: micro bloom world vegas cosmos ending
```
- `setup_cloud.sh` installs fixed versions with checksums: Blender 5.3.1 as a Python module, numpy, scipy, numba and more. `--list` shows them and installs nothing.
- `data.py get` takes the prepared data from a draft release at GitHub. Only signed in people with write access can read it. Where that is refused, set `ONE_PETAL_STORE` to an empty folder: then the data is made on the machine itself. For the scans of the church and the Strip, `python film/vegas/fetch.py` is enough.
- Building the complete Earth, planet and simulation data set for `cosmos` needs more disk space than the hosted jobs provide. Fetch the existing `scene-data` pack with `python tools/data.py get cosmos`. The unpacker checks the archive and skips the historical galaxy images.
- For the [new space shot](../film/cosmos/HANDOFF.md), `bash tools/setup_cloud.sh cosmos` installs the pinned Blender Python module, OpenEXR, C++ compiler and libraries for rendering without a display. The renderer builds the star fields, discs and clusters in a temporary folder and removes the intermediate layers after use.

## Rendering a few frames
```
python film/SECTION/render.py --start 690 --end 691 --step 1 --size 1920x1080 --out ../out --quality final --threads 4
```
Sections and their times are in `film/spec.py` (`SECTIONS`). A frame number is the time in seconds times 24. Several scenes know `--crop` for a close look at a part; see their `HANDOFF.md`.

Join the parts, with petal, words and scale bars. The frames lie in `FRAMES/SECTION/00690.png`:
```
python film/assemble/assemble.py --frames FRAMES --size 1920x1080 --start 672 --end 802 --out CLIP
```

## Rendering on GitHub
Plan first, it costs nothing:
```
ONE_PETAL_STORE=$(mktemp -d) SECTION=all RANGE=672-801 STEP=1 SIZE=1920x1080 QUALITY=final python tools/plan.py
```
Start it (the branch must be pushed):
```
gh workflow run render.yml --ref BRANCH -f section=all -f range=672-801 -f step=1 -f size=1920x1080 -f quality=final
```
In a range for GitHub both ends are included. Frames go to draft releases named `frames-SIZE-QUALITY-SECTION`, joined clips to `clips-SIZE-QUALITY`. Finished frames are kept and not made again.

A run planned above 6 machine hours stops by itself until GitHub Support has agreed. Do not go around that by cutting a large run into small ones. Only the coordinator starts runs at GitHub, so that they do not wait for each other.

## Checks before a push
```
python tools/public_check.py                            # must say 0 problems
python tools/data.py check bloom vegas world            # addresses, checksums, files that have to be in Git
RUNNER_TEMP=$(mktemp -d) python tools/test_kit.py NAME   # after a change in tools/. Without a name: all tests
```
Private words are passed only through the variable `PRIVATE_WORDS`, never written into a file here.

## Keeping a shared machine usable
- Keep one render below 5 GB while others work beside you, and test with crops.
- Write long renders to files in the background, and save often.
- Delete unpacked archives. References and working pictures stay outside the project folder.
