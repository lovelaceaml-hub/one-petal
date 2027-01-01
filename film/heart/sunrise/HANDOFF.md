# Morning arrivals
The [verified private review](../../../docs/studio/archive/STATUS-HISTORY.md#morning-checks) preserves the earlier journey and sound.

This is a new final reel for the revised Invitation master. Keep the earlier
masters available. The edit points are 3528 inclusive to 3888 exclusive at
24 frames per second. All earlier shots and the 48 kHz soundtrack stay on
their original clock. The previous edition still builds with heart.last.

## Look and motion

Look through the windscreen in the nearest row and at the reflected roofs
on the opposite side. The clear coats see the church, adjacent cars and
the original survey surroundings. Keep the entry clear of added scenery.
The unmarked contemporary bodies share wheel positions
with the original lot but use different roof curvature, glazing, lamp
clusters and cabin trim. Park within the marked spaces. Leave the striped
access aisles clear. The plan has 84 occupied spaces on the property.
Only part of the lot belongs in the shot.

Stand about two and a half metres below the old viewpoint and to the right
of the approach. This reveals the flanks of the cars and the depth of the porches.
Keeping the original pavement mesh here exposed the diagonal edge of its
high resolution material. The new mesh covers the camera's field with the
survey, stone aggregate, patched binder, wear and painted stripes.

Watch for a greeting on the left and a couple heading in from the right.
Keep the two doorways open. Each of the thirteen anonymous walking rigs
retains planted foot poses, a support curve and a separate walking rhythm.
Altered cut, folds, moving hair, collars, swinging bags and changes of gaze
give the silhouettes some variety. The movement is meant for a soft,
medium wide shot. The guests have no real identities.
The models are for this wide view. Fine facial animation is outside this shot.

## Rebuild the set

Use the same private scratch root and Python paths as in the [Heart build](../HANDOFF.md).
Restore the checked bloom, Vegas and world data for that build. Reuse
source pictures 1760 through 1764 from the approved ending. Follow the
[foreground build](../fall/README.md) using 64 samples for the bake and 48
for the aperture. Keep the foreground and set separate. The former contains
the entire stone ledge, the petal, its contact shadow and the last reflected
pink light.

The shared change in `film/assets/SOURCES.csv` records the checksums of
the anatomical base, its twelve shape targets and the walking performance.
Get the individual `Neutral_FW.bvh` from the
[100STYLE dataset](https://doi.org/10.5281/zenodo.8127870).
Put it under `$ONE_PETAL_WORK/daylight/patterns`. The reference command
gets the remaining thirteen files from pinned MakeHuman sources. It
validates every digest also on a repeat run. There are no credentials.
The head and hand regions are adapted from the CC0 base. Include the
100STYLE creator shown in the DOI record, the link, the CC BY 4.0
license and the retiming and pose changes in the delivery credits.

With the Blender Python environment, including triangle, Shapely, NumPy,
SciPy, OpenCV and OpenEXR, run these commands from the project root.

```sh
python -m heart.sunrise.reference
python -m heart.sunrise.set --name originalGrounds --size 3200 --samples 64 --threads 3
python -m heart.sunrise.check --cars --people --all
```

For a framing test, use a different name with the arguments
`--size 1472 --samples 6 --people 4.0 6.5`. These numbers are local seconds.
The clean set exposure is a source for oversampling, not a change in the
1920 by 1080 delivery size. All intermediate images and the placement
manifest go under the private working directory. The prior release uses
different camera and vehicle data. Never reuse its intermediate files.

### Export the cast and parked vehicles

After the set exists, use the same Blender interpreter and work root. Keep
the output outside the checkout. The exporter requires an unused filename.

```sh
python -m heart.sunrise.manifest "$ONE_PETAL_WORK/cast-fleet.json"
```

The [exporter](manifest.py) instantiates the actual fitted cast. It checks
the total mesh face count and every parking placement against the saved
layout before exporting. Visitor 01 has index 0. Cues, steps and holds
use seconds relative to the start of the morning scene. A negative cue
means that the person has already started. The per-person record retains
the size corrections, pose settings, wardrobe and groom seed. Paint is
recorded both as linear RGB and as display sRGB. Body dimensions precede
placement scale. Tire values are radii. Yaw is in radians. The saved JSON
can populate the studio register without another Blender session.
For this edition two independent exports compared byte for byte.

In the checked layout the narrowest separation of the conservative vehicle
bounds is 0.178 m. Seven people cross a doorway during the shot. At all 361
test instants including the following boundary the minimum clearance between
a visitor and a car is 0.113 m. The test also checks planted shoes during
both pauses and individual steps and checks separation at the pillars.


## Performance

Keep the walk on a footfall clock. Read the source recording at 60 Hz.
Locate each change of lead by comparing the longitudinal positions of the
ankles. Extract ten steps and overlap two more for a continuous join.
For each person use an independently selected interval. Retarget chest
rotation, lean, neck, shoulders and elbows onto that person's stride. Feet
still meet the physical court and curb. Relax the arms under load and
leave time for a glance before the answering gesture. Keep the jacket
seams over the shoulder and the hair roots on the skull while allowing
the hems, bags and longer locks to travel.

Render guests in the actual set. A half-frame shutter exposes a pair of
poses on either side of each sample. The difference from a matched
unoccupied exposure carries the changing reflections in the glass, foot
contact, shade on the intervening surfaces and reflected light. The
opaque centres of visitor silhouettes replace the high resolution plate.
Apply a circular iris in linear light. Defocus the cars, people and building
to different degrees before introducing the sharp flower. Let the camera
follow the drifting blossom after the greeting and lower only the verse.

Run the moving pass in the Blender environment. Use a fresh work area
for each revision. On a restart with the same code and files, an existing
complete exposure is reused. One process per sampling rate avoids a
persistent session inheriting the wrong sample count.

```sh
python -m heart.sunrise.moving --threads 4
```

Use the Heart finishing environment with the same encoder, PyAV,
OpenCV, OpenEXR and compiled finishing routine as the earlier master.
Point `PREVIOUS` at the revised Invitation HEVC file with 24-bit ALAC.
Point `RESULT` at a fresh private output. Sample the first gesture, two
crossing paths, the uncovered lettering and the landing before the join.

```sh
python -m heart.sunrise.test_exposure
python -m heart.sunrise.lens "$ONE_PETAL_WORK/look" --frames 3612 3644 3670 3726 3863
python -m heart.sunrise.assemble "$PREVIOUS" "$RESULT" --threads 3
```

The join checks every video packet, compares decoded 24-bit samples and
decodes the film all the way across the edit. The original cut, viewing
copies and archived inputs stay separate.

## Lessons

* Stage a turn twice. A rear view may hide both the listening face and an
  open hand. Check from the delivery camera as well as in the fitting room.
* Test the access aisles against the paint and the wheel stops. A clear
  painted strip must remain open when the adjacent stalls are occupied.
* At 2048 wide the first six checked 16-sample exposures on four CPU
  threads took 39 to 44 seconds each after building the set. Process
  resident memory read about 5.5 GiB during the pass. Lower sample counts
  are reserved for the strongly defocused sections. An early pilot retained
  a prior sampling limit. Reject a frame if more than 26 percent of the
  colour samples differ by over 0.01 from its empty reference. The first
  six accepted frames changed under 9 percent.

## Study the walkers in Blender

Use a Blender Python with NumPy, SciPy and the original Heart environment.
Set the local variable `CREATOR` from the creator field of the linked
100STYLE record. The credit travels inside the private Blender file.
Choose a new output path in `RIG`.

```sh
python -m heart.sunrise.armatures "$RIG" --credit "$CREATOR"
python -m heart.sunrise.armatures "$RIG" --read --every
```

The scene contains thirteen separate armatures in a fitting room. Use
camera view at frame 112 to see the glance back. The edited timeline
starts at 1 and the film uses absolute frames starting at 3528 for this
reel. Add 3527 to convert a fitting room frame into a film frame.

Check the hands, knees and cuffs at normal speed before adding lens blur.
The rig uses keyed bones and corrective shapes for fabric, hair and bags.
The second command reopens the file with scripts disabled, evaluates the
transformed vertices and compares them against the production solve.
The largest difference over all 360 poses and 13 wardrobes was 1.142 mm.
The final camera uses the original subframe solve in the church set.
Changes in the fitting room do not rewrite that solve.

## Restore and inspect the moving pass

The private set archive is a sequence of independent ZIP files. Restore
them to the same empty working directory. Verify the SHA256.txt within
each ZIP separately. The first contains the set, camera depth and vehicle
checks. The second holds three matched exposures and the source of the
opening overlap. The remaining six carry the animated lighting, shadows
and silhouettes in ranges from 3535 to 3887 inclusive. The saved depth
is used if the multi-pass EXR is absent. It has the same 32-bit samples.
Do not mix an older EXR with these files.

Bring back the foreground first as described above. For a camera or type
revision, keep both the set and the motion in place and start at the lens.
A walk or lighting revision needs fresh matching exposures. Use the
separate source archive for the motion and anatomy inputs.

```sh
python -m unittest heart.sunrise.test_exposure heart.sunrise.test_motion heart.sunrise.test_screening
python -m heart.sunrise.inspect_motion --report "$ONE_PETAL_WORK/walk.json"
```

The second command inspects the delivered 2048-wide exposures. It reports
the footprint of each silhouette and checks that no heads or feet disappear
at the render border within the moving camera. Compare adjacent masks and
the change in reflected light before judging the softened result. Review
the peak differences at speed. A repeated exposure or a mismatch in the
empty scene can look like a skipped step.

## Make the viewing copies

Set `PLAY`, `COMPACT` and `ENDING` to the corresponding AVC files from
the preceding revised Invitation, and set `OUT` to a fresh private folder.
Use the new master made by the assemble step as `RESULT`.

```sh
python -m heart.sunrise.screening "$RESULT" "$ENDING" "$OUT/ending.mp4" --chapter
python -m heart.sunrise.screening "$RESULT" "$COMPACT" "$OUT/compact.mp4" --small
python -m heart.sunrise.screening "$RESULT" "$PLAY" "$OUT/screen.mp4"
```

The last independent group in the AVC files begins at 3497, 31 pictures
before the master edit. Keep those 31 presentation times when replacing
the group. Both files copy the AAC sound and optional English caption
packets. The chapter starts at 3402 and has its own approved sound.
Check the MP4 timescales, the last partial audio packet and the caption
flag. A remux can otherwise turn on the captions or lose a fraction of
the final audio packet.

## Inspect the shoe contacts

With the same verified garment and motion sources and the finishing Python, run

```sh
python -m heart.sunrise.soles --report "$ONE_PETAL_WORK/soles.json"
```

The report includes single-frame remnants at the boundaries. Only multi-frame holds count as sliding tests. The production solve has 348 such planted steps and four paused feet. Across all 354 intervals the peak drift at the sole was below 0.00001 mm. The lowest sole point ranged from 5.91 mm below the terrain to 1.40 mm above it. These are different tests. A stationary foot can still sit too high or sink into a curb. Inspect the silhouettes and shadows in the unsoftened view, especially at the change of grade. The check is for planted contact, independent of the moving toe during swing.

## Assemble a recovery set

Use the [studio setup](../../../docs/studio/SETUP.md) for the two interpreter environments. The private foreground checklist is a reference. Never overwrite it when checking a new bake. Restore and verify each numbered ZIP in turn. Set 02 contains source frames 1760 through 1769, including the five required at the join. Each included SHA256.txt applies only to the contents of that ZIP. This differs from the split master archive, whose volumes must be combined. A complete test should compare the original and recovered plate and depth arrays, three empty exposures and selected composite arrays both with and without the final type.

For the Morning recovery set keep eleven ZIPs together. The first eight are the set, opening and guest motion. Three additional archives avoid a fresh Blender export and material bake. Part 09 preserves the model and its projected pose. Part 10 holds the vertex material and registered lamp light. Part 11 is the prepared stone. No executable is in the archives. Use the sources of this edition to build the local lens.

From the production tree with `ONE_PETAL_WORK` set, use the finishing Python. Choose an empty folder outside the checkout for `PACKS`, and another empty folder for `RESTORED`. To make only certain missing parts append `--part 9 10 11`, for example. The verifier compares to the production files when passed their root.

```sh
python -m heart.sunrise.packs create "$PACKS" --root "$ONE_PETAL_WORK"
python -m heart.sunrise.packs check "$PACKS" --root "$ONE_PETAL_WORK"
python -m heart.sunrise.packs restore "$PACKS" --root "$RESTORED"
```

Check the outer archive hashes against the private Read me before trusting the inner member lists. Follow [short restore](../../../docs/studio/SETUP.md#short-restore-with-the-baked-flower) for the full retrace. When testing the baked inputs separately, extract only 09 to 11, compile the lens with the new work root and run the tracer with `--frames 3528 3552 3644 3730 3731 3732 3883 3887` at 48 samples and 1920 wide. These eight PNGs matched the stored production SHA-256 values byte for byte on the same host. The test includes the transition, free flight, landing and final hold.
