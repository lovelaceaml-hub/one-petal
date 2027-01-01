# East to West

A new private edition on the Morning clock, 3,888 frames at 24 fps. Keep Morning and the earlier builds. Save private media outside the checkout. Follow the [studio restore](../../../docs/studio/SETUP.md) before editing. See the [completed film checks](../../../docs/studio/archive/STATUS-HISTORY.md#east-to-west) and [delivery record](../../../docs/studio/WORKFLOW.md#private-delivery).

## Focus

Compare the settled foreground just after the verse to the same roof, white car, doorway and tree edges in earlier frames. The reference is close to the setting around frame 3776. The old move let the focus settle at 3.21 px before returning to the softer background. Use a constant 8.55 px nominal radius on the 1920 by 1080 image, applied after camera movement. Retain the near and far multipliers of 1.226 and 0.756, the expanded cast matte and the linear exposure. This separates the people and chrome highlights from the building. Never filter the flower, verse or invitation. Keep the original light transition on the first 12 frames.

Restore the [Morning exposures and foreground](../sunrise/HANDOFF.md). Validate the full foreground checksum file in the plates folder. Build the final reel with a new output path.

```sh
python -m heart.west.ending "$ONE_PETAL_WORK/output/ending.mp4"
```

The Morning renderer retains its time-dependent iris for archival matches. The West lens shares the same set, actors, lighting, timing and lettering. No new planting, signage or geometry in the closing shot.

## Materials and clock

Use the indexed sky pair from the existing world pack, the three road and paving maps from the Strip pack, and the four original petal textures from the bloom pack. Check each against its pack manifest before use. Restore the original aerial exposures 865 through 884. Keep the survey, visible traffic and foreground separate so camera and focus changes do not require rebuilding unrelated shots. Use the [harbor](../harbor/README.md), [boulevard](../boulevard/README.md) and [flight](../air/README.md) setup. The flight sampler needs a power of two. Use 64 for this pass.

### Private city recovery

The two private input ZIPs have separate roles. The city archive carries the prepared meshes, attribution, map snapshot and Blender petal export. Its 555 cropped foregrounds cover 1450 through 2004 with extra frames at either end of the 540-frame cut. The aerial package carries the 20 original exposures used to rejoin the older path. The full numbered building cache and the two source models for Liberty remain in the original harbor package. The two newer ZIPs contain no recorded sound, film master, provider keys or compiled tools.

Match each whole ZIP to the private delivery checksum list. Check the exact member list and internal digests before restoring to a fresh private working directory. Read the saved input record to distinguish the render revision from the later code used to package it. Check the staged textures and sky maps against the nine expected hashes. A full check with the work directory also requires the 19 regenerated boulevard buffers. For a changed edit, put the results in a separate directory.

```sh
python -m heart.west.inputs check "$CITY_INPUTS"
python -m heart.west.inputs check "$AERIAL_INPUTS"
# Once staged inputs and geometry have also been restored
python -m heart.west.inputs check "$CITY_INPUTS" --stage "$STAGE" --work "$ONE_PETAL_WORK"
python -m heart.west.inputs check "$AERIAL_INPUTS" --stage "$STAGE" --work "$ONE_PETAL_WORK"
```

To reissue an archive, use `python -m heart.west.inputs build city "$ONE_PETAL_WORK" "$STAGE" "$NEW_CITY_ARCHIVE" "$REVISION"` with a fresh destination and the full checked SHA. For the aerial plates use `aerial` in place of `city`. Keep the archive in the verified private production folder and preserve the accompanying source credits.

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

## Las Vegas Boulevard

The sightline runs north over the eastern shore of the lake. Keep the west-side arcade on the left, the iron tower and the blue balloon on the right, the observation wheel behind and to the left of the ironwork, and the spherical display beyond the resort. The slow view holds the balloon and tower together for 5.42 seconds of the pass. Do not add property names, advertising or billboard text. The blue exosphere is a procedural animation mapped onto a curved shell. The hotel facade, mansards, dormers, covered drive, arch, plaza canopies, pool and railings are geometry. The west return of the large X-shaped building is reconstructed from its opposing wing. Window light and street activity are art direction, not a record of a particular night.

Start with the original [boulevard data and geometry tools](../boulevard/README.md). Preserve the working directory of the base edition. The West mesh has its own subdirectory and the shared library is named `promenade.so`. Run in a fresh process to reset the placement seeds.

```sh
python -m heart.west.architecture
bash film/heart/west/promenade.sh
python -m heart.west.strip --camera-only
python -m heart.west.strip --frames 1740,1794,1882,1936,1952 --size 1280x720 --threads 2 --samples 12 --out "$ONE_PETAL_WORK/review/strip"
```

The assembled set has 3,383,059 static triangles, 117,452 light samples and 12,318 tree instances. Keep the original terrain and building identifiers. `parterre.py` follows the surveyed decks around Flamingo, approaches and driveways. Never assume a bridge is parallel to the image plane. `neon.hpp` distinguishes facade material, light source and view-dependent glints. The tower needs negative space between trusses. Retain the unlit edges, cooler upper glints and the warm platforms. The amber facade uses suite openings, shadows behind the bays and decorative ribs. Avoid a uniform wash on the glass.

The west water curve launches perpendicular to the nozzle row, following the row tangent only for the small oscillation. Keep contiguous birth times and separate the drop position from the shutter time. The low and high streams use different breakup, trajectory and reflection widths. Check the smaller pool at the tower base for radial streaks. Check glass, tower, lake and fountain motion at normal speed and on single frames. The final six source frames must match the retained aerial flight before applying the petal.

```sh
for spec in '1660 1860 32' '1860 2004 40'
do
    set -- $spec
    python -m heart.west.strip --size 1920x1080 --threads 4 --out "$ONE_PETAL_WORK/boulevard" --samples "$3" --start "$1" --end "$2"
done
python -m heart.west.strip --verify
```

Use an empty output directory for a changed build. Production skips already rendered files for recovery. Never keep draft frames there. Restore the original flight for the last part of the turn. The frame-1660 alpha plane is clear and the glass completely transmits the far image from 1722. The petal uses one foreground pass across both scenes. Keep the near color and alpha premultiplied in exposure space for the rack through the glass.

### Visual reference register

Use the [aerial boulevard composition](https://www.maxwellfineart.com/photo/the-heart-of-the-strip-las-vegas-fine-art-print/) for relative framing of the lake, fountain envelopes, warm facade, wheel and blue sphere. The [property listing](https://www.visitlasvegas.com/listing/paris-las-vegas/34575/) and [building directory](https://www.skyscrapercenter.com/building/paris-las-vegas/10645) clarify the massing and ironwork. The [plaza reference](https://www.laszlofoto.com/ballys) separates the long glass arcade from the low market roofs. The [venue filing](https://www.sec.gov/Archives/edgar/data/1795250/000162828026007760/sphr-20251231.htm) supplies the sphere dimensions. These are visual references only. Do not bundle downloaded reference photographs, signage, display content or names in a render package.

### Focus through the window

Use [the West composite](city.py) for all new city pictures. The earlier composite stays available in [route.py](../route.py). The doorway into the Strip is a real set of near occluders. In the first pass the expanding sill and posts competed with the far lights at frames 1704 through 1716. Keep the room sharp through 1692. Increase the extra radius from 0 to 68 output pixels by 1715. Reduce near coverage by up to 55 percent from 1697 to 1718. Apply that reduction to the premultiplied light and coverage together, then insert the unchanged foreground. The two earlier reels end before any of these changes.

Compare the tower, spinning wheel, fountain edge and pink petal from 1692 through 1723. The near bars should widen and go soft while the far geometry stays registered. The final two window masks must be completely clear. Compare two full-speed encodes with the same audio. Check glare and a close-up of the crossing in addition to the motion residual. A smaller residual alone can hide a blurry far image.

### Follow the sky over the lake

The receiving reel has the [twilight pass](../invitation.py) on top of the route grade. The camera itself meets the older flight at 1998. Match the look as well as the motion. In `match_twilight`, leave 1937 unchanged and ease the new sky layer in with a cubic smoothstep through 1974. Apply the full original twilight function from there through 2003. Use that function's original frame index and the `flight/tissue` alpha to protect the petal. Do this in the 16-bit composite after the main grade. Rebuild only reel 1908, then assemble and verify again. The 3D plates and the original foreground can be reused.

Check the five decoded frames centered on 2004 at 480 by 270, using BT.709 conversion, area reduction and grayscale. Compare the middle pair and look for a step in the sky. The mean gray values for 2003 and 2004 after matching were 77.16 and 77.30. Inspect the moving bank too. A position match on the raw plates can miss an exposure discontinuity in the final movie.

## Join just the selected pictures

The source is the 162-second Morning HEVC master with ALAC. The 900 selected frames are [1464, 2004) and [3528, 3888). The first break is inside the earlier camera reel and starts on a closed picture group. The 19 original editorial groups stay intact. Build the new pieces from the final production plates and the checked foreground. Do not send the WAV or the footage to a renderer.

```sh
reels="$ONE_PETAL_WORK/output"
for start in 1464 1536 1692 1908
do
    python -m heart.west.release "$reels" reel "$start" --threads 2
done
# The focus step above supplies the fifth reel, ending.mp4.
python -m heart.west.release "$reels" assemble "$MORNING_MASTER" "$WEST_WAV" "$WEST_MASTER"
python -m heart.west.viewing "$WEST_MASTER" "$WEST_WAV" "$WEST_MOVIE" film "$WEST_SRT" --previous "$MORNING_MOVIE"
python -m heart.west.viewing "$WEST_MASTER" "$WEST_WAV" "$WEST_COMPACT" film "$WEST_SRT"
python -m heart.west.viewing "$WEST_MASTER" "$WEST_WAV" "$EXCERPT" clip 1548 2137
```

Check positive durations, 24 fps, BT.709 primaries, transfer and matrix. A raw RGB input can lose the transfer and primaries on the way to AVC. Require all three tags on the output. For master splices, validate VPS, SPS and PPS, both time orders, the absence of open groups and every picture hash. Verify the prior lossless audio before replacing it, then compare the decoded final movie against the signed 24-bit print. Check frames 1463 and 1464, 1535 and 1536, 1691 and 1692, 1907 and 1908, 2003 and 2004, 3527 and 3528 in motion.

The full AVC version shares its parameter sets with Morning. A smaller base CRF changes the PPS. Keep CRF 14 and use a 1.26 rate-control zone for the two refreshed groups. The external AVC boundaries are 1419, 2041 and 3497, with 2875 earlier pictures retained. The smaller screening uses two passes over the master with a size allowance for stereo AAC, captions and movie tables. Keep English selectable, default off. Compare every recovered caption and every frame against the new master. Listen across the reflection and check both channels for offset. Leave the earlier screening intact.

For the twilight correction on the compact film, retain the two-pass encode outside [1895, 2039). These are closed AVC groups at 24 fps. Use the compact encoder settings on the corrected master for the 144 pictures, CRF 26 with a constant zone of 1.18422. Check the codec headers before committing the splice. A fresh fast pass on the short excerpt can change its initial quantizer. Verify all 3,744 retained packets, remux the WAV and SRT, then check the 100 MiB limit and all decoded pictures. A new two-pass encode from the corrected master remains an option when the picture groups change.

Chapter boundaries in frames are 0, 630, 1278, 1764, 2137, 2520, 3402 and 3888. The third and fourth chapters now divide in the pause after the crossing. The previous cut at 1705 fell inside the new phrase. Reuse the other unaffected chapters after checking their hashes. A chapter may fade its sound only at its outside handles.

Run `python -m unittest heart.west.test_release heart.test_invitation` for fast checks without assets. For the private audio recovery, see [the sound record](../../../docs/studio/SOUND.md) and the private edit archive. The compressed delivery, master and recovery material belong in separate locations within the private edition.

## Compare the moving TV with the supplied montage

Restore the silent prepared exterior montage from the existing private editing materials. The following check accepts the full film or the separate chapter with its original start frame. Use an empty private destination for the optional proof.

```sh
python -m heart.west.television "$PREPARED_INSET" "$WEST_MASTER" --proof "$PRIVATE_TV_PROOF"
python -m heart.west.television "$PREPARED_INSET" "$WEST_MOVIE"
python -m heart.west.television "$PREPARED_INSET" "$CHURCH_CHAPTER" --start 2137
```

Match film pictures 2232 to 2471 to inset pictures 0 to 239. Subtract 720 from the film frame to evaluate the entrance camera. Map 96 by 54 interior pixel centers through the 3D display projection. Blur both at the same comparison scale, remove the outer edge and compare normalized luminance. Inspect the weakest frame and compare the median with an intentional five-second offset. The difference helps catch a frozen or misplaced movie. The chapter test found a median correlation of 0.998135. The five-second offset reduced it to 0.086408. These are measurements of the inset, separate from the frame and sound checks on the full movie. The proof sheet shows selected matched pairs and their window surround.
