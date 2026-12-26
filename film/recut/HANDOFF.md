# Daylight edit
State: in review

Work from the existing 1920x1080 sections. The picture clock in timing.py defines the new edit at 24 fps. The old clock remains the source coordinate for optics, petal position and lighting. Neither the original film nor its render keys change. The new camera uses the current world set without rebuilding its scans.

## Tower and ocean

The new camera samples 1008 through 1127 correspond to 42 through 47 seconds, end exclusive. The sources on either side are 715 and 761. The sea is plainly visible during the spoken cue. Roll reduces progressively over the water and recovers as the next bank of clouds closes. Shutter time follows the new clock, preserving approximately a 170 degree exposure.

Run `python tools/test_crossing.py` for the camera and storage tests. The manual `crossing` option of the render workflow accepts only 1008-1127, step 1, 1920x1080, final, keep same, all other options off. The selected camera produces 120 silent background images in 40 groups. The planned total including setup is 5.159 machine hours. The time check runs before restoring the data. The trace step has no token. The normal film jobs, join and release publication are disabled for this option.

The output names start with `crossing` in the existing world draft and carry a key from the scene, camera and timing code. This keeps them separate from the previous camera. Use the current `tools/crossing.py` for the plan, checked data restore, trace and store commands. A local trace with the restored world data uses `python tools/crossing.py trace --slot 0 --out FOLDER`. Only the changed five seconds use this pass. Outside it, use the existing background and petal layers. Never send sound or assembled pictures to this workflow.

## Motion, foreground and sound

Set `ONE_PETAL_WORK` to an empty private work directory outside this repository. From the repository root set `PYTHONPATH="$PWD/film"`, and limit OpenBLAS and OpenCV to one thread when sharing a host. The picture processing uses Python 3.13, NumPy, SciPy, Pillow, OpenCV, PyAV, OpenEXR and FFmpeg. The original set needs its Blender Python environment, Shapely and the data for the near shot. Keep camera files, audio and all pictures outside version control.

Restore the checked 1920x1080 backgrounds under `$ONE_PETAL_WORK/source/layers`. Each layer has a folder named below with five digit zero-padded PNGs. The original archive keys for this cut are as follows.

| Layer | Key | Source frames needed |
| --- | --- | --- |
| bloom | 2be733b2 | 309 through 544 |
| world | 73259d6d | 536 through 814 |
| crossing | 6ebb8331 | 1008 through 1127 on the new clock |
| vegas | 530a7cbb | 806 through 1076 |
| petal | 387d9e70 | 309 through 1076 |
| ending | 5f8c1911 | 1710 through 1771 |

Restore the matching measured light table as `$ONE_PETAL_WORK/source/light-387d9e70.npy`. The file hash from the draft asset list must match every restored archive. Files use the original camera coordinates unless labeled otherwise.

```sh
python film/recut/timing.py
python film/recut/motion.py 309 1527
```

The interval is half open. It can be rendered in any order. The background and the foreground are retimed separately. The foreground follows Flight 1 in the original camera domain. Its projected location, apparent size, air, surrounding light and spill at the silhouette are evaluated at the new shutter centre. This prevents a dissolve through the background whenever the petal changes its angle. The new tower and water frames come straight from the 3D camera. The rest of the travel uses the original finished backgrounds, motion estimated in both directions, and a visibility-weighted blend. Lighting was checked against the assembly implementation on five sample frames. The largest channel difference was one 8-bit level.

Follow [the sound instructions](../music/SOUND_EDIT.md) using the original private stereo master. Do not put the source, reconstructed parts or final sound here. The slowed route now separates mountains, deserts, cities and seas. A measurement of the final recording puts the sea cue from 44.428 to 45.179 seconds. The word falls over open water.

## Daylight

Run the normal data restore for the near Las Vegas set first. The script builds the existing church and the original terrain at the same coordinates. The light comes from the morning sky and a directional sun. Both side entrances are open. The final lens is between the poles, with the front of the building in the centre. The near field has 84 parked vehicles, including the rows behind the lens. Keep the marked access aisles clear.

```sh
dst="$ONE_PETAL_WORK/daylight"
mkdir -p "$dst"
g++ -O3 -march=native -std=c++17 -fPIC -shared film/recut/visitors.cpp -o "$dst/visitors.so"
python film/recut/daylight.py --size 2816 --samples 22 --threads 3 --out "$dst/b"
python film/recut/test_walking.py --all --parking "$dst/parked.json"
python film/recut/doors.py b 0 3 6 9.75
```

The background has overscan for the optical push. The master at the closest focal length still has 1920 samples across its image. Cycles produces multilayer depth, colour and denoising passes. Keep the EXR, the linear image and car placements together. The foreground uses 14 original articulated figures. Their outfits and bags deform on the same skeletons as their bodies. No scans or personal photographs are needed. Foot contacts follow the survey and the height of the curb. A separate light-space visibility pass includes the actual vehicle meshes and the entrance canopy. Compare camera-axis depth against the Cycles pass before resolving coverage. The tests cover all 241 integer instants, including the far endpoint, and check whether at least five figures cross a doorway.
