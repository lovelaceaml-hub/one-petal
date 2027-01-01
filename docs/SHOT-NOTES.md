# One Petal | How to revise a shot

For Clear, start with the [current scene map](studio/SCENES.md), [sound cues](studio/SOUND.md) and [rebuild steps](../film/heart/lettering/README.md#clear). The city and lens settings originate in [East to West](../film/heart/west/README.md). The following record describes the underlying Invitation edit.

The revised Invitation keeps the 162-second clock and final stereo mix. Its three changes are the sunset on approach to Liberty Island, the plain wall in the side window and the first appearance of the spiral. Use the current private review folder for the illustrated shot notes, source timecodes, prepared inputs and full film. The reference library stays outside this repository.

## Start with what the eye follows

Mark the visible subject, the cue in the soundtrack, and the first and last untouched pictures. Write down one test for each change. At 24 fps, check at speed with sound, silently, then frame by frame through the join. Change only the affected picture groups. Hand off the settings and an example of a failure to look for.

### A path becomes sand

Keep the petal on a continuous trajectory. Look down at the wall until the sky disappears. Match the direction of the stone joints and the texture sweeping below the lens. By frame 765 the path is warm. By 772 the sand fills the frame. Stay low until the new texture reads. At the next join let the edge of the pyramid reveal the skyline, with the tower clear by 962.

Follow the reflection under the bridge into open water. Let the audience see the horizon before the sea cue at 51.888 seconds. Check the horizon height, direction of travel and speed of the reflections on either side of the join. For the night change, the next street first appears inside the glass of a tower. Leave enough time to identify the fountains, tower and balloon.

### A sun that belongs to the water

In [sunset.py](../film/heart/harbor/sunset.py), project a distant light and a second point at zero elevation using the same rotating lens. The latter locates the horizon under the disc. Rotate the water mask with camera bank. Clip the disc against the horizon and carry color into the original waves. Hold out the petal using the saved coverage channel. Inspect the narrow gap where the petal crosses the sun and reflection. A bright line around the edge indicates a bad mask or the wrong clock.

The envelope starts at 51.05 seconds. The disc reaches the water near frame 1364. The added light clears by 59.12 seconds. The rest of the island approach stays on its existing twilight grade.

### A screen behind glass

Use [the background camera](../film/heart/welcome/HANDOFF.md#background-television). Project the moving plate into the display plane. Restore the mullions and original glass response in front. The adjacent wall has continuous warm fluting with no framed print, mount or shadow. Keep its indirect light. Check the upper and lower edges of both windows for drift. Unproject the TV to check each source picture in order. Do this on the screening encodes too.

### Give the spiral time

Track the projected bright center in pixels at output resolution. A smooth distance curve can still move a feature too quickly across the screen. Key the log of the field width. At frames 2826 and 3086 constrain position, first derivative and second derivative to the incoming curve. Check that distance is always increasing and the visible center slows as it approaches the middle.

The peak falls from 20.13 to 14.25 pixels per frame. Travel from the edge to within 48 pixels of center grows from 3.46 to 4.67 seconds. This keeps the outer web and the heart on their original beats. [The lens notes](../film/heart/space/README.md) explain how the procedural Blender scenes supply depth, gas and stars.

### Return to daylight

Use the fading point as a visual match for the flower center. Morning light comes up between 147.26 and 149.81 seconds. In the [Morning reel](../film/heart/sunrise/HANDOFF.md), keep the entrance clear of invented scenery. Match the horizon to the existing church view. Fill the marked parking stalls and keep the striped access aisles open.

Watch the pair on the right. At frame 3612 the nearer walker is about to glance back. At 3639 the head has turned and the hand opens. At 3678 the hand is down and the pair continue. Test those beats without defocus first. Watch for weight passing over a still shoe, a head turn that leads the shoulders and a shadow that stays attached at the curb. Check that people stepping into shade disappear behind the correct pillar or door.

The background is soft even during the clearest view from 150.48 to 153.54 seconds. Pull farther out of focus as the blossom touches down near 155.44 seconds. Preserve the lettering and end on the flower. Check the last picture without a presentation fade.

## Rebuild only these changes

If the revised Invitation already exists, [apply only the Morning ending](../film/heart/sunrise/HANDOFF.md#rebuild-the-set) to that file. The steps below reproduce the preceding revision from its source.

Use absolute paths on private storage. Set `F` to the checkout, `PREVIOUS` to the previous Invitation master with final audio, `DAY` to the original Daylight master and `TV` to the prepared silent ten-second plate. Unpack the 193 petal coverage frames directly in `MASKS`. Do not use a movie with the new sunset already applied. Set `WORK` to a fresh directory. Keep the previously approved files until final verification.

Prepare `WORK/scale` using the [space setup](../film/heart/space/README.md#rebuild) through the motion test. That step uses the original source master and Blender scenes. Run the following with the same Python and FFmpeg builds as the retained master.

```sh
export ONE_PETAL_WORK="$WORK"
export PYTHONPATH="$F/film:$F${PYTHONPATH:+:$PYTHONPATH}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p "$WORK/harbor"
for first in 1200 1296 1368
do
    python -m heart.harbor.sunset "$PREVIOUS" "$MASKS" "$WORK/harbor" "$first" || exit 1
done
python -m heart.revision porch "$DAY" "$TV" "$WORK"
cd "$WORK/scale" || exit 1
SRC="$F/film/heart/space"
export PYTHONPATH="$SRC:$F/film/recut/space:$PYTHONPATH"
for group in 0 1 2 3
do
    python "$SRC/reveal.py" "$PREVIOUS" reels --group "$group" || exit 1
done
python "$SRC/reveal.py" "$PREVIOUS" reels
python -m heart.revision join "$PREVIOUS" "$WORK" "$WORK/finished.mp4"
```

The join checks all six replacements, time stamps, compressed picture identity within the protected ranges, decoded audio identity and a full decode. To check an existing result while the reels are available, run `python -m heart.revision verify "$PREVIOUS" "$WORK" "$WORK/finished.mp4"`. Use the [playback checks](studio/archive/STATUS-HISTORY.md#invitation-checks) on every export.

For a later change to the TV alone, start from the newest master and use the background TV replacement command. Never reapply the harbor light to that master.
