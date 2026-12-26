# Daylight edit
State: in review

Work from the existing 1920x1080 sections. The picture clock in timing.py defines the new edit at 24 fps. The old clock remains the source coordinate for optics, petal position and lighting. Neither the original film nor its render keys change. The new camera uses the current world set without rebuilding its scans.

## Tower and ocean

The new camera samples 1008 through 1127 correspond to 42 through 47 seconds, end exclusive. The sources on either side are 715 and 761. The sea is plainly visible during the spoken cue. Roll reduces progressively over the water and recovers as the next bank of clouds closes. Shutter time follows the new clock, preserving approximately a 170 degree exposure.

Run `python tools/test_crossing.py` for the camera and storage tests. The manual `crossing` option of the render workflow accepts only 1008-1127, step 1, 1920x1080, final, keep same, all other options off. The selected camera produces 120 silent background images in 40 groups. The planned total including setup is 5.159 machine hours. The time check runs before restoring the data. The trace step has no token. The normal film jobs, join and release publication are disabled for this option.

The output names start with `crossing` in the existing world draft and carry a key from the scene, camera and timing code. This keeps them separate from the previous camera. Use the current `tools/crossing.py` for the plan, checked data restore, trace and store commands. A local trace with the restored world data uses `python tools/crossing.py trace --slot 0 --out FOLDER`. Only the changed five seconds use this pass. Outside it, use the existing background and petal layers. Never send sound or assembled pictures to this workflow.
