# East to West

A new private edition on the Morning clock, 3,888 frames at 24 fps. Keep Morning and the earlier builds. Save private media outside the checkout. Follow the [studio restore](../../../docs/studio/SETUP.md) before editing. This record tracks work in progress.

## Focus

Compare the settled foreground just after the verse to the same roof, white car, doorway and tree edges in earlier frames. The reference is close to the setting around frame 3776. The old move let the focus settle at 3.21 px before returning to the softer background. Use a constant 8.55 px nominal radius on the 1920 by 1080 image, applied after camera movement. Retain the near and far multipliers of 1.226 and 0.756, the expanded cast matte and the linear exposure. This separates the people and chrome highlights from the building. Never filter the flower, verse or invitation. Keep the original light transition on the first 12 frames.

Restore the [Morning exposures and foreground](../sunrise/HANDOFF.md). Validate the full foreground checksum file in the plates folder. Build the final reel with a new output path.

```sh
python -m heart.west.ending "$ONE_PETAL_WORK/output/ending.mp4"
```

The Morning renderer retains its time-dependent iris for archival matches. The West lens shares the same set, actors, lighting, timing and lettering. No new planting, signage or geometry in the closing shot.

## Materials and clock

Use the indexed sky pair from the existing world pack, the three road and paving maps from the Strip pack, and the four original petal textures from the bloom pack. Check each against its pack manifest before use. Restore the original aerial exposures 865 through 884. Keep the survey, visible traffic and foreground separate so camera and focus changes do not require rebuilding unrelated shots. Use the [harbor](../harbor/README.md), [boulevard](../boulevard/README.md) and [flight](../air/README.md) setup. The flight sampler needs a power of two. Use 64 for this pass.

## Voice replacement

Two reads were prepared once with the original voice. The second was chosen by listening in sequence. Reuse the private source. Re-running the audio work below does not contact a provider. Use the original unducked base from the edit archive, the previous complete mix and the selected spoken file. The one phrase is stretched at 0.91 speed, edited at a low-energy gap and placed against the windows and the reflection at 67.75 and 70.82 s. Keep the initial consonant and the decay. Ride the strong first vowel and slightly raise the quieter half. Make the edit on the voice before adding the same measured hall and bed. The new edit interval is [65.68, 73.90) seconds. The end leaves the next existing voice untouched.

```sh
python -m heart.west.speech "$MORNING_WAV" "$PICKUPS/Base/base.wav" "$READ" "$NEW_AUDIO"
```

The placement file contains the exclusive sample bounds, timing marks and lossless checksums. Check the cue between both neighboring lines at normal speed. Retain the previous phrase only in its archive. For the new release, update subtitle 9, two spoken landmarks, the spoken sheet and the title of the travel excerpt. Recheck after encode.

## Manhattan harbor build

This production pass replaces the New York harbor source from Heart frame 1464 through 1723. It carries Manhattan into the office glass, where the new Strip image begins blending at frame 1660. After frame 1723, use only the Strip camera through frame 2003. Source pictures before frame 1464 and from frame 2004 through 3527 remain untouched. Reuse the inherited animated petal pass at 64 samples per pixel.

With the existing harbor city, garden, Statue, world sky and map data restored as described in the [harbor guide](../harbor/README.md), make the ferry and plaza meshes, compile the West renderer and render the production interval.

```sh
python -m heart.west.river
python -m heart.west.campus
bash film/heart/west/hudson.sh
python -m heart.west.harbor 1464:1724 --samples 32 --width 1920 --threads 4
```

The Harbor renderer writes the West view with alpha from frame 1660 for the existing `route.py` glass composite. The current `Hudson` camera follows the shore toward the office window. The compiled `HARBOR_WEST` scene adds animated ferry movement, west-shore sky haze, layered office illumination and reflected water. The plaza model adds low pool forms, trees, a ribbed transit pavilion and restrained rooftop detail. Public visual references are the [9/11 Memorial backgrounder](https://911memorial.org/sites/default/files/inline-files/2023%20Backgrounder.pdf#page=3) and the [Oculus transportation hub](https://www.panynj.gov/wtc/en/local/learn-about-wtc/oculus-transportation-hub.html). They inform broad architecture and site context. No memorial lettering is modeled.

The separate closing change holds the nominal iris radius at 8.55 output pixels across frames 3528 through 3887. The West ending code applies it after camera movement and keeps the flower and type overlays outside the filter. The existing [ending command](#focus) builds this reel.
