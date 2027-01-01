# The walk to the doors
Earlier version. Clear uses the [independent arrivals of Journey](../journey/arrivals/HANDOFF.md). The movement checks here passed with both the initial and refined vehicle bounds.

The last fifteen seconds use thirteen adults in the existing church frame. Their positions, clothes and motions are procedural. No photographs, names or scanned people are in the model. The old Daylight cut remains intact. Its church survey, dimensions, garment patterns and mesh primitives are reused by these modules.

## Reproducing the movement

With the film directory on the Python path, import `walking` from `heart.people`. Pass local seconds from 0 through 15 to `walking.geometry`. For a film clock in frames at 24 fps this is `frame / 24 - 147`. It also accepts fractional times for shutter samples. The returned arrays contain 84,560 XYZ vertices in metres relative to `walking.ORG`, 163,652 triangle indices and one linear diffuse RGB value for each triangle. Reuse the index and colour arrays without modifying them. The new shot can use the same lighting interface as Daylight.

Run the full check from the checkout with the film directory on the Python path. Set the two file variables to a matching parking manifest and vehicle bounds file from the morning scene.

```sh
python -m heart.people.test_walking --all --parking "$PARKING" --models "$VEHICLES"
```

The check needs NumPy, SciPy, the church ground survey and those two files. Without parking arguments it checks the figures and building alone. Omit `--all` for a small set of pictures.

## What to watch

* Between local seconds 1.6 and 6.6, two women approach from different angles, return a wave, pause, shift their weight, and turn into the west aisle. Both shoes of each stay planted during her wait.
* Let the late arrivals come from beyond the edge of the shot. The last two visible crossings approach each other from opposite sides.
* The earlier arrivals turn into the two real openings. Keep the depth pass and lighting tied to the camera used for the vehicles and facade.

Each arrival has its own stride length, support time and changes in pace. The legs solve from planted footprints, with an advance estimate of the support height so the knees can extend without snapping. The hem moves around both knee and ankle paths. Individual poses also drive the hand gestures, loose hair, handbags, portfolios and jacket vents. These are background figures for the church view. The facial detail and hand shapes are intended for that scale.

## Verification

For the first Heart layout, all 361 time samples including the end boundary passed. Seven people crossed a threshold. Their crossing times in seconds were 1.67, 4.75, 7.71, 9.67, 11.17, 11.58 and 14.71. Conservative vehicle clearance was at least 0.246 m across 84 parked cars. The closest measured gap between figures was 0.254 m, and clearance from the door jambs was at least 0.045 m. The simplified curb profile came within about 1 mm of a shoe sole. Nominal step rates ranged from 1.55 to 2.08 per second.

A second pass on the refined car meshes measured at least 0.255 m of vehicle clearance over the same 361 samples. The check used 17.95 CPU seconds after import. Peak resident memory was 130,588 KiB. These measurements cover the walking and collision test only.

The test checks the ankle during the flat portion of each planted step and throughout both waits. It also checks the surveyed ground, approximate curb lip, entrance columns, wheel stops, door openings and vehicle bounds. Recheck clearance if the parking manifest or vehicle shapes change. The geometric test cannot verify occlusion or the final appearance of the lens blur.
