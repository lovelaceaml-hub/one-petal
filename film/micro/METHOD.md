# How the opening was made, so that it can be done again

[HANDOFF.md](HANDOFF.md) says what the scene is today. This page says how to get there: for this scene, or for another one that shows things too small to film. The rules for everyone stand in [docs](../../docs/README.md) and are not repeated here.

## 1. The task as it was given
| Point | Instruction |
| --- | --- |
| Goal | "I only want the highest possible level of detail." The level of the best scientific films and colored electron microscope pictures. Nothing with simple shapes |
| Fixed | time, zoom, camera, join colors, the command, `film/spec.py`, `film/bloom` |
| Free | everything inside `film/micro` |
| Result | seven stills at 3840x2160 (10, 60, 96, 118, 150, 185, 210), steady motion, a join without a visible change, a handover |
| Limits | about 10 minutes and 10 GB for a 4K frame on 4 cores, never less detail to get there. Each frame renders alone. AVX2, the same picture everywhere |
| Rules | house rules and sources of [STANDARD.md](../../docs/STANDARD.md). Everything pushed is public. No spending |
| Honesty | say what was measured, looked at, or not checked. Write down what is an artistic choice |
| Later | film/bloom shows no pollen, so none may be there at the join. Work with the coordinator, who alone decides the merge. Write everything down so that it can be repeated |

## 2. Set up a fresh machine
```
git clone https://github.com/lovelaceaml-hub/one-petal && cd one-petal && git switch BRANCH
bash tools/setup_cloud.sh micro                                    # 10 seconds here
python film/micro/render.py --list 96 --size 640x360 --quality draft --out ../out -v
```
The first call compiles the program by itself. To compare the join, the blossom scene is needed too. Its data can be made on the machine when the release at GitHub does not answer:
```
bash tools/setup_cloud.sh bloom
ONE_PETAL_STORE=$(mktemp -d) python tools/data.py get bloom
python film/bloom/render.py --list 214,218,222,228 --size 1920x1080 --quality draft --out ../blossom
```
Nothing else has to be loaded: the atoms are in `matter.json`. To write that file again, load the eight files named in its rows of `film/assets/SOURCES.csv` into one folder (the small ones under short names: SUC.sdf, BGC.sdf, FRU.sdf, LMR.sdf, POV.sdf) and run `prep_matter.py FOLDER`.

## 3. The way of working
1. **See what is there.** Render the old scene as a strip. Write down what is weak and at which second.
2. **Collect real pictures and look at them.** Papers with open access are the best source for this scale (list in the handover). Keep them outside the repository. Note sizes: how thick, how far apart, how regular.
3. **Get real data instead of drawing.** Atoms from the Protein Data Bank. Then the shapes are right without skill, and a scientist finds no fault in them.
4. **Build one world with one unit,** nanometers, and one renderer for all of it. Then no two parts can disagree about light, focus or size.
5. **First the whole way in small drafts,** 640x360, about 15 frames from start to end. Only then details.
6. **Then crops at full size:** `--size 3840x2160 --crop x,y,w,h`. A crop shows in 5 to 60 seconds what a full frame shows in 10 minutes. The light of a crop is that of the whole frame.
7. **One change, one look.** Never change three things and judge once.
8. **Motion:** 10 consecutive frames at 960x540 in final quality at every place where something new comes in. Numbers first, then the strip by eye.
9. **Full stills, one fresh reviewer, repair, a second fresh reviewer, repair.** See 6.
10. **Render all stills once more from one state of the code** and look at every one, whole and at 100 percent.
11. **Push after each finished step** and keep the handover true in the same push.

## 4. How the picture is made
| Step | File | Idea |
| --- | --- | --- |
| Shapes of molecules | `micro.cpp`, `micro_grid` | The density of an atom falls off as exp(-distance / k). So -k log(sum over all atoms) is the distance to the surface of equal density. One grid for each kind of molecule, placed many thousand times |
| Strands | `micro.cpp`, `hitSeg` | One turn of real cellulose, 1.038 nm, repeated along a smooth curve. Neighboring pieces are cut by one shared plane, square to their shared direction |
| The first molecule | `cloud.h` | Its density is marched like smoke. Points are drawn at random from the density itself: the quantum grain |
| Skin | `skin.h` | A true relief, computed anew for each frame at the size of one picture point, from cells down to grains of 7 nm. The folds are grown once by an equation for a stiff skin that buckles (`prep_folds.py`) and read from `folds.png`, so they run side by side, kink, fork and end as real ones do |
| Light | `light.h` | One soft key, a wide sky, one bounce, real shadows. Lens and shutter are sampled. In the skin the light wanders a little before it comes out. The last noise is taken out by Open Image Denoise, which is given the color and the slope of every surface (`clean.py`) |
| Places | `scene.py` | Every place comes from a fixed random number, so each frame can be made alone and nothing pops |
| Passing the lens | `scene.py`, `render.py` | Layers dissolve over about five frames, by chance for each ray. Focus moves over several frames |
| Steady brightness | `render.py`, `MEAN` | The mean color of every frame follows one smooth curve through the approved colors |
| Join | `render.py`, `calm` and `finish` | Same cells, same light, same mean. Contrast, pigment and the light from behind go to what the next scene shows, and are there before the fade begins |

Which number to turn: colors in `MATS`, brightness in `MEAN`, layers of the wall in `LAYERS`, sharpness in `p.ap`, samples in `rays`, wax and folds in `skin()`.

## 5. The checks
```
python film/micro/look.py still  ../out/00118.png ../look.png 1500,800 2700,150
python film/micro/look.py strip  ../motion ../strip.png
python film/micro/look.py motion ../motion [--height 900]
python film/micro/look.py join   ../motion ../blossom
```
| Check | Passed when |
| --- | --- |
| Mean from frame to frame | under about 3 percent, without a jump |
| Rest after the zoom | small and even where the scene is flat. In deep scenes look at the strip |
| Join | under 1 of 255 in the middle of the fade, cells and veins on the same places |
| Same picture | `cmp` of a frame made with 1 and with 3 threads |
| Kit | `RUNNER_TEMP=$(mktemp -d) python tools/test_kit.py plan frame guard full`, after a change of `tools/timings.csv` too |
| Public | `python tools/public_check.py` says 0 problems, and a person has read its lists |

## 6. The review by a fresh agent
Take one that has not seen the work, and a new one for the second round. Give it the stills, a few real pictures, a tool for crops, and this:
- what each still shows and how wide it is in nanometers or micrometers,
- the test, word for word, and the house rules,
- what the owner has fixed, so that it does not report it as a fault,
- "Only look, change nothing, publish nothing",
- the form of the answer: worst fault first, the place in points of the picture, why someone would doubt it, how bad, a way to repair it, then pass or fail for each still.

Do not tell it what was changed or what you are unsure of. It repeats what it is told. Afterwards decide each point yourself: the brief is above the reviewer. Both reviewers here found the same ragged edges, and behind them was a real error in the program.

## 7. Working with the coordinator
Tried on 25 December 2026:

| Way | Works |
| --- | --- |
| Coordinator to builder, direct message | yes |
| Builder to coordinator, direct message | no, the platform refuses it. Do not try to get around it |
| Builder to coordinator, comment in the own pull request, beginning with `QUESTION:`, `BLOCKED:`, `DONE:` or `NOTE:` | yes |
| Builder pushes to the own branch and opens the pull request | yes |
| Merge | the coordinator alone |

So: push, comment, go on with other work. When `main` has changed, merge it into the branch, run the checks, push. If a check at GitHub fails, read its log first, say in the pull request what it is, and leave a shared file to its owner. The full rules: [WORKING-TOGETHER.md](../../docs/WORKING-TOGETHER.md).

## 8. What cost the most time
The short list is under "Lessons" in the handover. The habits behind it:
- **Look for the cause, not for a number that hides it.** Three times the overlap of the strands was changed, and the fault was in the length of a step. A test program of 20 lines found it.
- **Do not start the long run too early.** Three full sets of stills were made, and two of them replaced. Crops at every place of a still would have shown most of it.
- **Do not measure while something else runs.** Times were up to a tenth longer.
- **Check the house rules on the finished picture.** Two chains that crossed were found only there. Now a rule in the code prevents it.
- **Ask what the neighbor shows** before adding something near a join. The pollen had to be blown out of the frame before 9 s.

The work took a little over five hours on one machine with 4 cores, from the first look to the last still. Most of it was waiting for pictures.
