# The church television
Finished, used in Clear. Background mode projects ten seconds of silent local video on the TV through the existing entrance lens.

## Background television

The right window now shows the fluted wall. Leave its mount, print and shadow geometry out. The glass, window posts, indirect light and independent TV remain in place. Check frames 2263 through 2490 for a stationary wall behind the moving glass. For the full three-shot revision see [the rebuild order](../../../docs/SHOT-NOTES.md#rebuild-only-these-changes).

For the approved exterior montage use the prepared silent 24 fps inset from the private editing package at offset zero. The master supplies the [final narration](../sound/HANDOFF.md#final-narration). Set `FINAL_WAV` to its lossless stereo recording for the comparison. An earlier master requires the sound replacement in that guide.

Start with the private Invitation master, the original Daylight master and a local video. This path does not require the archived close-up layers. Pick the in point in seconds with at least ten seconds remaining. The video stream is the only input from that file.

```sh
export PYTHONPATH="$PWD/film:$PWD"
export ONE_PETAL_WORK="$WORK"
python -m heart.welcome.test_movie
python -m heart.test_invitation
python -m heart.welcome.replace "$INVITATION" "$DAY" "$CLIP" "$NEW" --background --seconds 0
python -m heart.playback "$NEW" "$VIEW" --threads 3
python -m heart.compare "$NEW" "$VIEW" "$FINAL_WAV"
```

A soft start lights the green surround while the first image is held. Exactly 240 pictures run at Heart 2232 through 2471 inclusive, corresponding to Daylight 1512 through 1751. The last image holds briefly as the camera clears the roof. The inset is 384 by 216 texels on the wide panel and reaches about 205 pixels across in the 1920-wide picture. Both glazing intersections and both porch switches are tested. The camera never cuts to the TV. The project-made introduction uses its own renders of the temple and the arriving groups. The same projector accepts a different local clip.

Keep all source movies, the stereo recording, rendered stills and picture archives outside the checkout. The examples below describe the earlier Close-up study and the separate online screening.

Keep the original Daylight and Heart master files, the separate short, the stereo mix, the three entrance archives and the new close-up master. Keep all media outside this checkout. The private screenings include voices. Public presentation is a separate decision.

## Earlier close-up edit

There is no need to rerender the journey, skyline, parking lot, galaxies or flower. Start with the 10-bit HEVC Heart and Daylight masters. Pick a ten-second or longer local clip approved for this edit. A stream or web address cannot be passed to the decoder.

Use the Python packages and FFmpeg build described in the [Daylight guide](../../recut/HANDOFF.md). In an empty private work directory, extract the three entrance ZIP files into one folder. It should contain `negative.png`, `depth.png` and `letters/01143.png` through `letters/01250.png`. The camera and these graded crops suffice for this edit. No Blender job is needed. Set the input and output variables below to private paths. Use a new output name.

```sh
export PYTHONPATH="$PWD/film:$PWD"
export ONE_PETAL_WORK="$WORK"
export ONE_PETAL_CLOSE="$WORK/entrance"
g++ -O3 -march=native -std=c++17 -fPIC -shared film/recut/finish.cpp -o "$WORK/finish.so"
python -m heart.welcome.test_movie
python -m heart.welcome.check
python -m heart.welcome.replace "$MASTER" "$DAY" "$CLIP" "$NEW" --seconds 0 --threads 3
python -m heart.check "$NEW" "$WORK/changed"
python -m heart.playback "$NEW" "$VIEW" --threads 3
python -m heart.check "$VIEW" "$WORK/changed-view" --view
python -m heart.compare "$NEW" "$VIEW" "$WAV"
```

The input offset is in seconds. The decoder uses all 236 samples from Daylight 1543 through 1778 at 24 fps. It fits the full display aspect into the TV and ignores the clip's sound, captions and attachments. Reject a clip too short to supply the requested interval. Choose an offset with a recognizable start, then check that the image clears the window and the lift. The resulting master and 16-bit still have the same stem. To use the wider study lens, unset `ONE_PETAL_CLOSE`. A `--close-up` directory overrides the environment.

The edit touches Heart 2148 to 2351 and 2352 to 2519. These are independent HEVC groups. The tool checks the decoder configuration, picture hashes and timestamps, copies the entire original audio, checks the PCM hash and decodes across both joins. The other 3,516 video packets pass through byte for byte. Newly compressed shots can differ between CPUs and encoders. A clean rebuild from the private archives reproduced every sample of the full-resolution still and the entire stereo recording. The repeated two-reel encode measured 66.48 dB PSNR against the private master across the changed section.

## Build the close-up from the scene

The original source for the dusk view is the graded Daylight picture. Subtract 720 from the Heart frame to get the Daylight index. The monitor is 3.04 metres wide, 1.47 metres behind the glass. The central pane is uninterrupted in the movie version. The window, room, lights and wood are artistic interpretations. When the porch lights switch on, two separate arch exposures at Daylight 1565 and 1575 are interpolated from their neighbours in world coordinates. Use `Screen.read` to include this correction. The camera narrows the field of view on the approach, follows the sill with the Cycles depth pass, and returns to the original camera before the ascent. Draw the invitation and address once, after projection.

To rebuild the two camera plates from scratch, use the Vegas Blender Python environment with OpenEXR and the original Vegas data. Render to a fresh directory. To rebuild the backgrounds behind the lettering, restore the Vegas plates from key `530a7cbb` for 1143 through 1250 to `source/layers/vegas`. For the ten-second project-made short, use the morning scene and bloom plates 321 through 411 from key `2be733b2`.

```sh
python -m heart.welcome.entrance "$ONE_PETAL_CLOSE" --threads 3
python -m heart.welcome.plates "$ONE_PETAL_CLOSE"
python -m heart.welcome.short "$CLIP"
```

On the full film path set `ONE_PETAL_SCREEN` to the local clip, `ONE_PETAL_SCREEN_START` to the starting second and `ONE_PETAL_CLOSE` to the entrance layer directory. With neither screen nor close-up selected, the original wide graphic remains available for historical comparisons. Every worker owns its own video cache.

`python -m heart.welcome.check --proof "$WORK/foyer"` uses `DAY` and the selected settings to render a 296-frame silent review starting at Daylight 1500. The optical test checks 254 lens positions and both faces of the glazing. The movie cleared the frame by at least 17.4 mm during the view through the glass. The selected still is Heart 2328. The projected picture reaches 658 pixels across.

## The online screening

The three-part presentation is a separate way to show the official introduction in its own player with sound. It requires an internet connection. Play the first movie, advance to the native player, then advance to the return. The speaker can finish the introduction or advance earlier. If automatic playback is blocked, start that panel manually. The film and online soundtracks play in sequence.

```sh
python -m heart.welcome.screening "$MASTER" "$DAY" "$WAV" "$ONE_PETAL_CLOSE" "$WORK/screening"
```

This builds the two private 1080p Drive reels and the wood wall. It needs the same masters, entrance layers and WAV. The first reel is 98 seconds and the last is 67 seconds. Extra camera time and a short overlap on the existing music leave the spoken lines intact. The midpoint has no fixed running time. The first and third pages use the whole 16:9 canvas. On the middle page set the wall full size, then place the complete native player at 23.75% from the left and top with 52.5% of the canvas width and height. Keep controls and sound available, with nothing over the player. The official player is linked separately and is never downloaded or mixed into these two movies. See the private watch guide for the link. Retain the two MP4s. The intermediate FFV1 pictures, PCM trims and encoder logs can be retired after checking the result.

## Continuous screening on a computer

The private presentation requires the viewer to advance twice. The separate browser player follows the same camera and switches on the ended event at each cut. It defaults to the first ten seconds of the official upload, with a full playback option. Streaming requires the provider and an internet connection. There are no external video or sound files in this package. A viewer can return to the invitation at any point. The controls for the official player stay visible and accessible.

To make the private package, use the same screening folder as above. Supply the English captions on the 162-second clock and the final blossom PNG. The tool prepares two WebVTT files containing nine and seven cues. The return uses the original recording from second 95. The subtitles change clocks at the gap between speech lines. Keep every part of the screening outside the checkout.

```sh
python -m heart.welcome.player.test_player
python -m heart.welcome.player.package "$WORK/screening" "$SRT" "$FLOWER" "$WORK/film.zip"
python -m heart.welcome.player.play --folder "$WORK/screening"
```

Use a new ZIP name. The package contains the necessary files only. Add `--controls-only` when the two reels are already in the private destination. Unpack that smaller archive alongside the reels. Run the packaged Python launcher to supply an HTTP origin for the official player. It uses the Python 3.9 or newer standard library, listens only on loopback and exposes the nine named assets. Ctrl+C ends the server.

[Official program](https://watvmedia.org/en/media/we-do) · [YouTube player events and end times](https://developers.google.com/youtube/iframe_api_reference)

To test without outside streams, substitute an event fixture for the iframe in the test browser only. Verify the input and return with the project's own ten-second introduction. Check early exit, retry, playback blocked, full program, caption switching, the 16:9 player position and the narrow layout separately. A local test cannot establish availability of the live stream.
