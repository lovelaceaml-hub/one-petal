# Rebuilding the Heart edit

The shared tool changes concern [setup](../../tools/setup_cloud.sh) and the [delivery guide](../../tools/README.md). A hosted join check can reuse FFmpeg when FFprobe and all four encoders are available. Otherwise setup installs the system package with bounded network waits. The scene versions, locks and render request are unchanged.

Start with the [Clear rebuild](lettering/README.md#clear) for the current film. This page covers the underlying Heart and Invitation edits. For the earlier Morning ending, use [the studio setup](../../docs/studio/SETUP.md) and [sunrise](sunrise/HANDOFF.md). The Invitation tools work with the existing Heart and Daylight masters and preserve the 24 fps timeline.

Heart runs for 162 seconds at 24 pictures per second, from frame 0 through 3887. Use the private Daylight 1080p master and its matching recording. Keep the earlier editions intact. Times below are on the Heart clock unless the column says Daylight.

| Time in seconds | Pictures, inclusive | Action |
| --- | --- | --- |
| 0 to 27.75 | 0 to 665 | Daylight opening and temple |
| 27.75 to 32.375 | 666 to 776 | Follow the path down the Wall into sand |
| 31.5 to 40.583 | 756 to 973 | Rise over the plateau, pass the corner of the middle pyramid |
| 38.833 to 49.083 | 932 to 1177 | See Paris past the stones, fly under the tower and over the Seine |
| 48.333 to 71.833 | 1160 to 1723 | Open sea, Liberty Island, Manhattan, office windows |
| 69.167 to 83.5 | 1660 to 2003 | Follow the reflection to the Strip, balloon, tower and fountains |
| 83.5 to 89.5 | 2004 to 2147 | Existing aerial route to the church |
| 89.5 to 114 | 2148 to 2735 | Daylight from 59.5 with the television in the background |
| 114 to 142 | 2736 to 3407 | Stars, first galaxy, outer web and heart |
| 142 to 147 | 3408 to 3527 | Opening of the last flower, Daylight from 104 |
| 147 to 162 | 3528 to 3887 | Falling flower, morning church, landing and final hold |

The times overlap where both sets contribute to the same picture. The route and narration share the marks in the [sound handoff](sound/HANDOFF.md). The first water word follows the tilt up to the horizon. The 13-second boulevard reel begins in the window reflection and gives way to a six-second climb toward the church. Keep the same heart throughout the line about love.

For the current edition use [East to West](west/README.md). It takes the completed Morning master as input and rejoins the existing flight. The following instructions describe earlier source builds.

## Invitation

For a change of TV program alone, use the [two-reel replacement](welcome/HANDOFF.md#background-television) on the Invitation master. The full procedure below also reproduces the changes to the petal and evening light. Use the previous Heart master as input. Repeating the color adjustment on Invitation would double it.

1. Restore the [final narration](sound/HANDOFF.md#final-narration) and set `FINAL_WAV` to that audio file. Set `HEART` to the earlier 10-bit Heart master, `DAY` to the Daylight master, `CLIP` to the local short and `WORK` to private scratch storage. Use new output filenames.
2. Use the alpha channel in the [flight images](air/README.md) for 1297 to 1419 and 1921 to 2147 inclusive. The optical coverage follows the actual bend and shutter. The tool also reads small, single-channel 8-bit coverage images in the same boxes. The rest of the source renders can remain archived.
3. Replace the mix without decoding the picture. Encode the six affected reels, then join them to the untouched ones.

```sh
export PYTHONPATH="$PWD/film:$PWD"
export ONE_PETAL_WORK="$WORK"
ffmpeg -nostdin -n -i "$HEART" -i "$FINAL_WAV" -map 0:v:0 -map 1:a:0 \
  -c:v copy -tag:v hvc1 -c:a alac -sample_fmt s32p -video_track_timescale 24000 \
  -map_metadata -1 -map_chapters -1 -movflags +faststart "$WORK/mix.mp4"
for first in 1296 1368 1908 2004 2148 2352
do
  python -m heart.invitation "$WORK/mix.mp4" "$WORK/revised" render \
    "$DAY" "$CLIP" "$WORK/flight/tissue" "$first" --threads 2
done
python -m heart.invitation "$WORK/mix.mp4" "$WORK/revised" join "$INVITATION"
python -m heart.test_invitation
python -m heart.welcome.test_movie
```

A rose adjustment inside the original petal alpha keeps it visible against the harbor glare. The evening color follows the horizon and eases away as the camera turns above the roof. The shape of the sky mask changes on the approach to protect the facade and lamps. The two entrance reels are rebuilt from Daylight. Their playback never leaves the continuous camera view. No part of the separate online screening enters the film.

The master join tests HEVC parameter sets, closed reel boundaries, decode and presentation clocks, picture hashes and the lossless audio. The following sections describe reconstruction of the earlier Heart inputs.

## Private inputs

Use the [earlier build](../recut/HANDOFF.md) for packages, original full-size layer format, light table, environment variables and data setup. Use a separate writable `ONE_PETAL_WORK` outside the checkout. Put the repository root and `film` on the Python path. Set `DAY` to the Daylight master and `M` to the 78.75-second source master. Restore the checked bloom, world and Vegas data using the tools in this project. Retain the original agency and artist notices with the finished film. Never store the recording, footage, private captions, locations of private files or delivery URLs in the repository.

| Folder under source/layers | Source key | Pictures, inclusive |
| --- | --- | --- |
| petal | 387d9e70 | 548 to 985 |
| world | 73259d6d | 550 to 723 |
| vegas | 530a7cbb | 820 to 987 |
| ending | 5f8c1911 | 1710 to 1777 |
| seine | 8b0dc872 | 940 through 1178 on the survey cadence |

Use the matching light table in `source/light-387d9e70.npy`. All 144 Paris frames are already rendered and checked. The asset names in the draft carry the survey key. They include the passage through the ironwork at full cadence. Restore those images before requesting any new rendering. Use the [survey notes](reproject.md) for the exact schedule, depth checks and missing-view handling.

## Travel

Build the original 1080p world engines and restore their data first. Use an empty output directory for changed cameras. A completed depth image of the correct size is reused, so make a fresh set when changing poses. These commands render only the wall and pyramid exposures needed by the edit.

```sh
export PYTHONPATH="$PWD/film:$PWD${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
D="$ONE_PETAL_WORK/road/plates"
bash film/heart/build_optics.sh
python -m heart.ranges wall giza paris --threads 2
python -m heart.pathtrace wall "$D/wall" 666:729:3 729:753:2 753:779:2 778 --width 1920 --samples 8 --threads 3 --shutter 12
python -m heart.pathtrace giza "$D/giza" 756:798:2 798:846:3 846:894:3 894:930:2 930:955 955:976:2 --width 1920 --samples 8 --threads 3 --shutter 12
python -m heart.reproject_check --holdout wall 669 3 --holdout giza 810 3 --holdout paris 968 2
```

The [petal](air/README.md), [statue](liberty/README.md), [city](harbor/README.md) and [boulevard](boulevard/README.md) are separate builds. After both New York models are ready, make the park, sea and reflections with the following commands. Both cities contribute to frames 1660 through 1723. Retain the extra glass channel from the harbor camera.

```sh
python film/heart/harbor/gardens.py
bash film/heart/harbor/bay.sh
python -m heart.harbor.port 1160:1724 --samples 8 --threads 2
```

The paving and sand share the camera tilt. An advected field catches the last bricks in drifting sand. On the close passage at Giza, each row of stone is located in the survey coordinates. The far sky beyond the stone changes first. Paris is visible as the near corner moves away. A small amount of light from each course extends under its moving edge to keep the old valley from forming a halo. Later, the reflection in the Seine follows the same wave normals and camera projection as the incoming sea.

## City pass

Use fresh work folders for changed city backgrounds and the flight petal. To update an existing Heart build that still has the earlier signs, keep the plates through frame 1489 and the aerial flight from 2004. Run the new harbor camera for 1490 through 1723, the boulevard camera for 1660 through 2003 and the petal for 1630 through 2003. The clocks overlap by design. Inspect the reflection in motion and encode the four reels from 1368 to 2004 exclusive. Regenerate the Manhattan and Strip stills and the harbor, lights, preview and strip clips.

The new survey mesh contains 2,969,257 triangles. The ten initial 1920 by 1080 renders with nine samples averaged 15.711 seconds each in a shared CPU workspace. Peak resident memory reported by that process was 1,112 MiB. The camera keeps the balloon envelope and tower in the picture for 5.46 seconds. The real silhouettes and fountain layout carry the geography. The individual light patterns, traffic, building surfaces and jets are an interpretation of the location. There are no commercial signs in the new view.

## Church and space

The current [wide shot](welcome/HANDOFF.md#background-television) includes the supplied silent church footage on the television in the film. The project-made short and separate player were earlier options. For the earlier close-up camera, extract the three entrance layer archives under one folder. Export `ONE_PETAL_CLOSE` pointing to that folder and `ONE_PETAL_SCREEN` pointing to the local introduction before encoding or saving stills. Set `ONE_PETAL_SCREEN_START=0` unless selecting another in point. To update only the TV in an existing master, follow the [two-reel procedure](welcome/HANDOFF.md).

Use the [lobby](welcome/HANDOFF.md), [galaxy camera](space/README.md) and [blossom](fall/README.md) instructions. The galaxy camera file goes in `space/pullback.mkv`. Only geometry and rendered light from the original Blender galaxy builds feed this camera. It does not use telescope photographs.

The point of light after the heart crosses two reels. Keep `last_light` on the same absolute clock for both. The light expands at the center of the picture from frame 3361 through 3435. It falls away as the flower opens. To revise that effect, encode 2736 through 3527 together, join those two reels and check the interval 2736 to 3528. Rebuild both the sky and morning clips. A single repeated picture at 3397 in the earlier encode was very hard to see in the dark. Check every picture even when the cuts look clean.

For the morning arrival, use the existing building, original camera coordinates and the [new vehicle meshes](cars/HANDOFF.md). The camera has room for a final optical push. The people move separately through actual openings, using the parked geometry for shadows. See [walking checks](people/HANDOFF.md).

```sh
dst="$ONE_PETAL_WORK/daylight"
mkdir -p "$dst"
g++ -O3 -march=native -std=c++17 -fPIC -shared film/recut/visitors.cpp -o "$dst/visitors.so"
python -m heart.daylight_set --size 2880 --samples 29 --threads 3 --out "$dst/b"
python -m heart.cars.test_fleet "$dst"
python -m heart.people.test_walking --all --parking "$dst/parked.json" --models "$dst/cars.npz"
```

The church and the arriving groups have different degrees of defocus. Keep the sign readable until the flower reaches the sill. The lettering and its shade fully clear the last 34 pictures.

## Finish and check

For the viewing encoder, use FFmpeg with zscale, libx264, SSIM and the usual AAC and ALAC codecs. The final comparison uses the same NumPy, SciPy and SoundFile packages as the sound edit. The soundtrack must be in `sound/heart-final.wav`. It is 24-bit stereo at 48 kHz. All command intervals here use an inclusive start and an exclusive end. `heart.edit.CUTS` lists the allowed reel boundaries. Set `MASTER`, `VIEW`, `STILLS` and `ARCHIVE` to new private output locations.

```sh
python -m heart.edit encode 0 3888 --threads 2
python -m heart.edit join 0 3888 --out "$MASTER"
python -m heart.check "$MASTER" "$ONE_PETAL_WORK/check/master"
python -m heart.playback "$MASTER" "$VIEW" --threads 3
python -m heart.check "$VIEW" "$ONE_PETAL_WORK/check/view" --view
python -m heart.compare "$MASTER" "$VIEW" "$ONE_PETAL_WORK/sound/heart-final.wav"
python -m heart.stills "$STILLS"
```

To review specific sections, set `CLIPS` to a new private output folder. Each of these passages can be built as soon as its constituent reels are ready.

```sh
python -m heart.excerpts "$CLIPS" wall river harbor lights preview strip welcome sky morning
python -m heart.check "$CLIPS/City-Lights.mp4" "$ONE_PETAL_WORK/check/lights" --start 1536 --end 2148 --view
```

The Wall clip begins in the incoming cloud at frame 612 so the first word of the line is complete. It runs through the ocean at 1296 exclusive. Check both ends with sound and compare the first frame with the master. The clips fade sound for 0.22 seconds at the start and 0.49 seconds at a cut. The last clip preserves the end of the mix. Use the whole mix for the film. Check the clips for dark edges at the pyramid, traveling reflections on the water, the change of exposure as the window clears and the last few frames of the high view over the fountains. A repeated luma image now fails the check.

The join verifies the order and contents of every picture packet, and compares the complete lossless audio with the corresponding range of samples. The check decodes in presentation order, measures changes across every pair, flags flash and speed outliers and draws review sheets. Inspect marked passages at full size in motion. A threshold alone cannot certify camera movement. The playback copy retains 1920 by 1080 at 24 fps. Ordered dithering reduces banding when going from the 10-bit master to 8-bit AVC. The separate comparison checks each decoded picture against the master, reports the lowest similarity score, compares the lossless mix to the source and measures stereo time offsets in overlapping windows. Review the weakest shots in motion. Keep the 10-bit file for future edits.

Only use `python -m recut.archive "$MASTER" "$ARCHIVE" --title "One Petal - Heart"` if a transfer requires parts. The archive check streams every part back in order and compares both the compressed directory record and the extracted SHA-256.

## Lessons

Look at the outline of the pyramid while adjusting the camera. The closest blocks pass through the frame much faster than the distant city. Slowing the survey clock at the corner keeps the reveal continuous. Likewise, the close view of the Seine needs fine changes in reflected light to communicate that the camera is still moving. The same wave spectrum can illuminate the river and sea without introducing a second horizon.
