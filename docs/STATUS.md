# Where the film stands

## Clear

**Current private master.** The film runs 2:42 at 1920 by 1080 and 24 fps. See the [review order](HANDOVER.md#clear), [lettering decisions](studio/TYPE.md#clear) and [restoration procedure](../film/heart/lettering/README.md#clear).

| Check | Verified result |
| --- | --- |
| Picture | All 3,888 frames decoded. Five HEVC Main 10 groups covering 236 frames match Light. The other 3,652 picture packets match Journey. |
| Retired titles | All 472 decoded frames across the six former title ranges match Journey pixel for pixel. The six comparison frames differ from the lettered Light print. |
| Preserved repairs | All 161 frames in the two [repairs](../film/heart/clear.json) match Light pixel for pixel. Samples at the heart, verse, invitation and final frame also match Light. |
| Sound | All 1,899 ALAC packets and their timing match both earlier masters. The 48 kHz audio matches the original 7,776,000 samples per channel. |

The 236 frames include neighbors needed for video compression. The two repairs affect 161 frames.

| Screening | Verified result |
| --- | --- |
| Full | Mean SSIM 0.992184, minimum 0.972902 at frame 2794. |
| Compact | Mean SSIM 0.979291, minimum 0.933006 at frame 48. |
| Both | Each contains 3,888 frames and 19 caption events. All 322 audio windows per print had zero measured offset. Integrated loudness was -16.1 LUFS and peak was -1.2 dBTP. |
| Chapters | Seven parts cover the 3,888 pictures once each. Across 302 audio checks the measured offset was zero. Minimum picture SSIM was 0.953716. |

**Recovery check, 29 December 2026.** A fresh assembly from Journey and the five clean groups matched the complete 438,678,819-byte master by SHA-256. The second verification checked the saved receipt against the Clear plan. A fresh comparison of the 103,928,736-byte viewing copy reproduced the compact picture and audio results above. The private register lists full digests. Keep the supplied SRT with its 19 optional cues and keep the two sets of recovery volumes separate.

Public release is a separate decision.

## Light

**29 December 2026. Previous lettering study.** The film runs 2:42 at 1920 by 1080 and 24 fps. [Start here](HANDOVER.md#light) for the review order. Use the [cue sheet](studio/TYPE.md#light-cue-sheet) for placement and the [build record](../film/heart/lettering/README.md#light) for restoration.

| Element | Measured result |
| --- | --- |
| Master | 3,888 decoded pictures. The 22 rebuilt HEVC Main 10 groups contain 1,004 frames. The remaining 2,884 picture packets match Journey exactly. |
| Composition | Two clean intervals and six title windows. Of 633 requested frames, 623 had a visible pixel change at the compositor. This count differs from the group size. |
| Sound | All 1,899 ALAC packets are retained. The 48 kHz stereo master matches the original 7,776,000 samples per channel. |
| Full screening | Mean SSIM 0.992247, minimum 0.972742 at frame 2794. |
| Compact screening | Mean SSIM 0.979446, minimum 0.932965 at frame 48. |
| Both screenings | No measured offset across 322 audio windows per print. Integrated loudness -16.1 LUFS and peak -1.2 dBTP. The 19 English caption events are optional and default to off. |
| Chapters | The seven parts cover 0 through 3887 once each. No measured audio lag. Minimum picture SSIM 0.954598. Chapter 07 reuses its verified parent file. |
| Stills | Ten separate 16-bit PNGs. The title studies use frames 298, 663, 1253, 1636, 1717 and 3019. The four other views show the temple, Strip, church and final blossom. |

The optional [five-moment review clip](../film/heart/review_light.py) is 48 seconds and 1,152 pictures. It presents excerpts at speed and keeps the last sentence intact. All 92 stereo alignment comparisons had zero measured offset. Mean picture SSIM was 0.986122. Use the full print to judge transitions between chapters.

Watch the moving edges and the quiet gaps in context. The closing church scene and the television footage retain their parent frames. The departure restoration uses neighbouring exposures to estimate the previously hidden texture. Retain the first edition's source study for comparison. Viewer approval and permission for distribution remain separate from these technical checks.

## Journey

**29 December 2026. Source for Clear and Light.** This film runs 162 seconds at 1920 by 1080 and 24 frames per second. The [handover](HANDOVER.md#journey), [source recipe](studio/journey/PROFILE.md) and [rebuild procedure](../film/heart/journey/REOPEN.md) refer to one timeline. Use the viewing sheet or Current in the private register.

| Element | Check on the finished film |
| --- | --- |
| Master | HEVC Main 10, BT.709. The joined film decoded to 3,888 pictures. The 13 replacement ranges account for 1,692 frames. The other 2,196 compressed picture packets match East to West. The 19 original groups keep their timing. |
| Sound | The 24-bit lossless stereo track matches the original 48 kHz WAV, 7,776,000 samples per channel. Both viewing prints use AAC at 48 kHz. |
| Full playback | Mean SSIM 0.992150, minimum 0.972902 at frame 2794. Both channels had zero measured lag in 322 windows. Integrated loudness -16.1 LUFS, peak -1.2 dBTP. |
| Compact playback | Mean SSIM 0.979180, minimum 0.928528 at frame 48. Both channels had zero measured lag in 322 windows. Integrated loudness -16.1 LUFS, peak -1.2 dBTP. |
| Captions and television | Both H.264 prints contain the 19 original English cues, off by default. All 240 TV pictures match their timed reference on the master, both screenings and chapter 05. The lowest median correlation was 0.997408. |
| Motion checks | No exact duplicate neighbors. The first spiral has the same 142-frame motion as the previous master. Both window checks last detect the office structure on frame 1718. |
| Recovery | The intact compact screening and the five-part master and six-part high-rate screening ZIP sets are in private storage. Restoring each ZIP reproduced the original movie. The two one-piece large files remain in the private workspace. |
| Motion | The Harbor has 428 checked backgrounds. The Strip has 344, including six aerial matches. The overlap covers 64 pictures. The camera joins the aerial with matching position and velocity at 83.25 seconds. |
| Return | The 353 changing cast layers and 352 neighboring pairs passed the movement checks. All 360 foreground sources matched their recorded digests. The background uses an 8.55 px nominal iris for the entire return. |
| Extras | Seven chapters and seven edits with sound were compared against the joined film. The acting comparison is silent and separate. Fourteen revised prints match their inputs before movie encoding. Three prints come from the preserved source. All 17 are 16-bit RGB at 1920 by 1080. |
| Records | A viewing sheet, camera atlas, 22 illustrated studies, editable design data and a separate archive of checks accompany the film. The private [restore procedure](../film/heart/journey/REOPEN.md) identifies the work files and packet comparisons. |

The shorelines and sightlines use map and photographic references. The new cities are modeled interpretations. Facade detail, traffic, lighting, jets and figures are art-directed. A public live map connection was unavailable during production. The [camera references](../film/heart/journey/harbor/HANDOFF.md#reference-index) and the private atlas distinguish observed views from new geometry. At the closing camera scale, only part of the set of 84 parked vehicles is visible. The 13 animated visitors were designed for the soft wide shot.

Keep the source notices with the film. Check third-party media and attribution separately before any broader release. The public repository stores methods only.

## East to West

**28 December 2026. Previous edition.** Use History in the private studio register or the private project archive. This is the exact parent of Journey. See the [West handoff](HANDOVER.md#east-to-west) and [West recipe](../film/heart/west/README.md). Preserve the Morning master for comparison and restoration.

| Scope | Checked result |
| --- | --- |
| Master | HEVC Main 10, BT.709, 3,888 decoded pictures. The five replacements cover frames 1464 to 2003 and 3528 to 3887 inclusive. The other 2,988 compressed picture packets match the parent. The 19 edit groups remain contiguous. |
| Sound | The 24-bit ALAC track matched every sample of the 48 kHz stereo WAV. The edit between 65.68 and 73.90 seconds restored exactly from the private voice archive. The rest of the WAV matches Morning. New reading at 67.805 s and 70.893 s. |
| Full playback | Mean SSIM 0.991643, minimum 0.950502 at frame 1274. Both channels had zero measured lag in 322 windows. Integrated loudness -16.1 LUFS, peak -1.2 dBTP. |
| Compact playback | Mean SSIM 0.978166, minimum 0.926594 at frame 48. Both channels had zero measured lag in 322 windows. Integrated loudness -16.1 LUFS, peak -1.2 dBTP. |
| Captions and excerpts | All 19 optional English cues recovered exactly from both films. Checked each cue in each channel against the WAV. Seven numbered clips cover the full picture without a gap. Use the continuous movie for the continuous mix. |
| City and window | Checked the 260 Manhattan and 344 boulevard exposures including the six retained frames, the 64 overlap masks and both joins. Tower and balloon stay together for 5.42 seconds. The near window softens before it crosses the lake. |
| Display | The [moving display test](../film/heart/west/README.md#compare-the-moving-tv-with-the-supplied-montage) checked all 240 pictures on the television. Median luminance correlation in the master was 0.998213, minimum 0.954558. The supplied church exteriors play silently in the scene. |
| Final shot | All 360 frames use one 8.55 px nominal radius. The people and parked cars remain in the depth pass throughout. The flower, contact, verse and invitation retain their original timing. |
| Records | The private verification file, [setup notes](studio/SETUP.md), [guide builders](studio/builders/README.md), illustrated examples, measurements, [type](studio/TYPE.md) and [change record](studio/CHANGES.md) keep the new cut separate from earlier editions. |

The city sets are 3D reconstructions. Some lighting and facade detail is inferred. All 84 occupied positions are on the set. A portion is in view. The 13 figures are designed for the soft wide view. The inherited site and movement measurements remain in the [parent checks](#morning-checks). Keep this edit private pending any separate distribution decision. The source review and credit requirements remain in force.

## Morning checks

The 28 December 2026 Morning edit is the archived parent of East to West. The film, master and compact screening run 162 seconds at 1920 by 1080, 24 fps. The [handoff](HANDOVER.md#morning) and [changes](studio/CHANGES.md) point to the reusable records. These checks document the delivery. They leave creative approval with the owner.

| What was checked | Result |
| --- | --- |
| Picture | 3,888 master pictures. The first 3,528 compressed pictures match the revised Invitation master byte for byte. Only the final 360 changed. The church display, plain window, sky, earlier arrival and galaxy sequence retain their original timing |
| Sound and captions | The decoded lossless mix matches the approved 48 kHz stereo WAV. The viewing copies retain their earlier sound and all 19 caption cues. Both channels aligned at zero sample lag over every spoken window in each copy |
| Viewing copies | The independent AVC group starts at 3497. The earlier 3,497 compressed pictures in each copy match its own predecessor. The first 31 pictures of the group retain the earlier composition. Mean frame SSIM against the converted master was 0.99144 for the full screening and 0.97697 for the compact screening. The comparison measures encoding fidelity |
| Movement | Checked 353 exposures and 352 adjacent pairs, 348 multi-frame step holds and four paused feet. The 13 fitted rigs reopened at all 360 instants with at most 1.142 mm of difference from the solve. Seven people crossed a threshold |
| Ground and distance | In 361 sampled poses the nearest conservative vehicle clearance was 0.113 m. The curb proxy allowed a 9 mm overlap. The measured minimum was about 2 mm into that proxy. Recheck contact before changing camera distance or shoes |
| Rebuild | All 11 set archives checked. Seven selected samples restored both clean and lettered composites. Eight retraced foregrounds matched the recorded hashes. The master uses its own split archive |

See the [delivery checks](studio/builders/README.md#recheck-a-delivery) and the private verification report for file digests and frame comparisons. The [source audit](studio/REGISTRY.md#what-was-checked-for-morning) distinguishes recorded hashes from the files checked in this pass. No render is scheduled.

## Invitation checks

The [preceding picture revision](SHOT-NOTES.md) retains 3,023 of 3,888 compressed pictures byte for byte and the original lossless stereo track. The wide entrance was rebuilt from Daylight. The side window was checked across 228 frames, including 186 unobstructed views. The 240 moving TV frames are unchanged in timing. The spiral now takes 4.67 seconds from entry to within 48 pixels of center. See the earlier measurements below for comparison.

Check the city cue at 42.678 seconds against the Eiffel Tower and the sea cue at 51.888 against open water. Verify each of the 240 frames on the display from frame 2232 through 2471. The TV should contribute only pictures. Use the [final sound procedure](../film/heart/sound/HANDOFF.md#final-narration) when rebuilding from the earlier base.

The [wide entrance](../film/heart/HANDOFF.md#invitation) and [local TV](../film/heart/welcome/HANDOFF.md#background-television) share the Heart clock. The background option uses the original entrance lens. The earlier close-up measurements below apply only to that camera.

* Run `python -m heart.welcome.test_movie` to check all four corners of the display at both faces of the window posts over 240 samples. The synthetic source exercises a nonzero in point, a different aspect ratio and a 30 fps time base.
* Run `python -m heart.test_invitation` to check caption and cue alignment, alpha coverage, grade boundaries and invalid reel requests.
* Check the stream configuration, timestamps, packet hashes, sound and full decode when joining. Measure picture similarity and sample alignment against the matching master after encoding. Always review the transition, landing and departure in motion.

## Earlier Heart close-up, 162 seconds at 24 fps

The close-up edit has a 10-bit HEVC master with 24-bit lossless stereo and an H.264 playback copy with stereo AAC. Each is 1920 by 1080. The join retained the bitstreams of 17 picture reels and used the new invitation for the other two. It retained 3,516 pictures and replaced 372. A smaller streaming encode is available too. The master and both playback encodes decoded in order through 3,888 unique video packets. No adjoining pair had identical reduced luminance images. All twelve 16-bit stills were checked against the selected movie frames.

The stereo master matched all 7,776,000 samples per channel of the 48 kHz WAV. The playback check measured -16.0 LUFS and -1.1 dBTP. All 322 channel windows matched the source without a measured shift. Across the entire H.264 copy, the mean structural similarity to the 10-bit master converted to 8-bit was 0.990925. The lowest score was 0.954065 at frame 1280. The smaller Drive copy averaged 0.974663 with its minimum of 0.920252 at frame 48. The measurements compare the two encodes. The camera and visual changes need their own review.

| Film time | What to watch |
| --- | --- |
| 0:00 to 0:27.75 | The existing Flight 1 opening and temple |
| 0:27.75 to 0:41 | The brick path turns to sand, the camera rounds the pyramid and Paris appears |
| 0:41 to 0:54 | Flight under the tower to the Seine, with open water under the word “seas” at 51.888 seconds |
| 0:54 to 1:10.5 | The torch at twilight, lower Manhattan at night and the first reflected lights |
| 1:10.5 to 1:29.5 | The Strip, the fountain lake and the climb to the church |
| 1:29.5 to 1:54 | The evening invitation, moving film on the green television and ascent |
| 1:54 to 2:22 | Stars, the first spiral, the outer web and the heart of light |
| 2:22 to 2:42 | The flower opens, falls in front of the morning church and settles on the stone |

The camera passes the entrance sign and settles on one clear pane. The projected 16:9 television picture reaches 658 pixels across. The church clip runs 15.5 seconds. Its 372 frames decoded in order. All 56 sampled channel windows aligned to the recording. The project-made introduction in the downloaded edit is independent of the original streaming player in the online screening.

The lamps change in two bays at frames 2285 and 2295. Both exposures use the neighbouring camera positions to keep the arches in place. A repeat build from the private layers produced the same full-size still and the same lossless audio. Its 372 rebuilt pictures measured 66.48 dB PSNR against the new master.

The separate online screening approaches the TV for 98 seconds and resumes for 67 seconds. The native player occupies 52.5% of the width and height of the 16:9 wall, centred in the green surround. Both movie files decoded in order, with 386 and 264 sound checks respectively. The three screens and their order were checked against the saved presentation. Live playback of the outside video depends on the viewer’s connection and browser.

The private [continuous player](../film/heart/welcome/HANDOFF.md#continuous-screening-on-a-computer) has an optional ten-second or full introduction and a return to the invitation. Tests used the two finished local reels, a controlled player event and the project short in place of the network stream. The cloud browser could not connect to the live player. Confirm external playback on the screening connection.

The 40-worker Paris job returned all 144 checked images. The camera now frames the complete tower and the illuminated balloon together for 5.46 seconds. The city uses the existing survey and individually modeled landmarks. The signs from the earlier study are gone. See [the Strip shot](../film/heart/boulevard/README.md).

The first spiral reaches the center region in 3.46 seconds. Its measured peak speed is 20.13 pixels per frame. The stars and galaxy light come from the [Blender scenes](../film/heart/space/README.md). The morning shot includes 84 filled parking positions, eight vehicle designs and independently timed arrivals. The people and light patterns are artistic interpretations. The camera ends on the flower with the final 34 frames clear of type.

The private delivery includes the movies, a WAV, 16 captions, 19 reference word timings, nine clips with sound, twelve full-size pictures and source notices. The complete [handoff](../film/heart/HANDOFF.md) covers the overlapping camera intervals, which differ from the viewing times above. Keep the earlier editions. The owner still has the final say on the church likeness and public use.

## Daylight, 120 seconds at 24 fps

The private master passed the join checks for 2,880 picture packets and 5,760,000 stereo samples at 48 kHz. A second pass decoded every frame in presentation order. No adjacent pair had identical reduced luminance pictures. This revision uses the previous 1080p master, the original camera layers and Flight 1. The [edit guide](../film/recut/HANDOFF.md) contains the layer keys, rebuild order, join and review commands. The picture clock starts at zero. The last column includes the end picture of each section.

| Section | Start in seconds | Frame range |
| --- | ---: | --- |
| Opening to flower | 0 | 0 to 308 |
| Flight and temple | 12.875 | 309 to 575 |
| Mountain, desert and Paris approach | 24 | 576 to 1007 |
| Tower and sea | 42 | 1008 to 1127 |
| Canyon, ridge and Las Vegas | 47 | 1128 to 1526 |
| Landing, invitation and Earth | 63.625 | 1527 to 2015 |
| Galaxies, web and sphere | 84 | 2016 to 2495 |
| Blossom and return to the church | 104 | 2496 to 2879 |

* The Wall now has 3.56 seconds and Giza has 4.35. The Paris approach lasts 3.35 seconds. Forty workers finished all 120 pictures for the new tower and sea move. The spoken sea cue spans 44.428 to 45.179 seconds. The petal follows the original light and trajectory. The new dusk shading uses the original terrain under the ridge at 1233 through 1257.
* The [new pullback](../film/recut/space/README.md) stays on a continuous curve in log distance. From the spiral to the sphere it takes 294 frame intervals, up from 119. The maximum change in log scale per frame fell from 0.10292 to 0.03078. The maximum change in speed fell from 0.01506 to 0.00104 per frame. The galaxies come from the original Blender scenes.
* The last shot uses the existing church in daylight. All 84 parking positions on the near set have vehicles, including those behind the camera. Marked aisles stay open. Fourteen original articulated figures approach. Five cross an entrance before the last picture. The walking test checked 241 instants and found at least 0.265 m of clearance from vehicles.
* Use the matching stereo mix and 16 subtitle cues. The private delivery includes four sound excerpts and eight 16-bit stills. Keep the production notices with the film. Permission for public use of the recorded voices is still a separate decision.

## Earlier verified 1080p cut

The edit continues the joined work on `work-2026-12-26`. It runs for 78.75 seconds at 24 frames per second. The six sections use 24 adjacent camera intervals. The join preserved every coded picture and its original display time. A separate sample comparison confirmed the complete 48 kHz stereo mix. Keep the mix and all review copies private.

| Section | First and last frame | Pictures | Samples per channel |
| --- | --- | ---: | ---: |
| Atom to blossom | 0 to 267 | 268 | 536,000 |
| Petal and temple | 268 to 532 | 265 | 530,000 |
| Great Wall to Las Vegas | 533 to 894 | 362 | 724,000 |
| Strip and invitation | 895 to 1337 | 443 | 886,000 |
| Earth, original Blender galaxies and cosmic web | 1338 to 1719 | 382 | 764,000 |
| Last blossom | 1720 to 1889 | 170 | 340,000 |
| **Total** | **0 to 1889** | **1,890** | **3,780,000** |

### What changed in motion

* The pullback clears the pigment, fibers, outer folds and pollen before the flower appears. The fine detail softens gradually at 245 to 246. The recovered surface between 135 and 140 sits between the same surrounding frames. The first 268 pictures have no repeats or black frames.
* Flight 1 uses the same release, turns, bending and landing as the approved motion. The camera follows the leading petal. Light comes from the measured scene along its path. The two identical background plates in the haze at 672 and 673 carry different views of the turning petal. The camera passes under the Paris ironwork at 717 to 724 and clears the clouds into a continuous sun reflection at 728 to 751.
* The first flight review covered 672 to 817. The next covered 282 to 1070. All 789 pictures in the latter review changed and none was black. The sharpest changes followed the arch crossing overhead. [The score check](https://github.com/lovelaceaml-hub/one-petal/actions/runs/51952612162) uses the stored pictures. No voice track goes into a draft.
* The Vegas review covered 802 to 1317. All 516 pictures changed and none was black. The city grows steadily brighter through 996 to 1004. Its average Rec. 709 luma rose from 86.3 to 95.6 with a largest change of 2.35 on a scale of 0 to 255. Near the door, the repaired concrete edge holds at 1058, 1186 and 1266. The second lamp comes on at 1126. The lens rises past the roof at 1273 and the departing petal leaves below the frame.
* The space edit uses the [new galaxy models](../film/cosmos/HANDOFF.md). Its lens images at 1509 to 1629 supersede the older study. The last blossom, invitation and ending words keep their original timing.

For the brightness check, decode to RGB with the recorded Rec. 709 matrix and range, area average to 416 by 234, then weight the three channel means by 0.2126, 0.7152 and 0.0722. In this finished edit the largest change between neighboring pictures measured 11.18 at the Wall, 14.96 in the Giza cloud and 8.65 on the way into Paris. The corresponding intervals are 548 to 563, 660 to 672 and 672 to 690. The original four-frame Paris opening reached 56.4 in the comparison test. The replacement takes 18 frame intervals.

## Source and render history

[Run 51940806977](https://github.com/lovelaceaml-hub/one-petal/actions/runs/51940806977) retained the matching camera layers. The Strip and church now have all 516 backgrounds. The 741 light measurements matched an independent local calculation byte for byte. Forty workers ran the petal pass together at 12:23:57 UTC. A second worker lost contact on the opening at 135 to 140. See the [surface memory repair](../film/micro/HANDOFF.md#first-contact-at-frame-135) and its regression check.

[Run 51949066916](https://github.com/lovelaceaml-hub/one-petal/actions/runs/51949066916) finished all six missing opening views at 1920x1080, including frame 135. All 2,993 camera and petal images were read back and checked. These are overlapping source layers. The film has 1,890 pictures. The galaxy replacement below takes the place of 121 earlier space views.

The owner stopped 4K at 05:50 UTC on 26 December. Run 51902335056 ended as cancelled with zero active workers. Keep all four scene packs, Flight 1, the wider Paris reveal and both model repairs. The private mix stays outside GitHub.

The 76 matching camera pictures cover 0 to 19, 52 to 65, 110 to 124, 142 to 157, 183 to 189, 1060 to 1061, 1289 and 1294. The twofold Lanczos reduction retains these frames. Motion checks across their boundaries showed no jump in lighting. Earlier 1080p tests have older scene keys and remain available for comparison.

[Run 51906218711](https://github.com/lovelaceaml-hub/one-petal/actions/runs/51906218711) from 8e43362 used 40 distinct workers together at 06:04 UTC. The 76 carried pictures matched the independently reduced copies byte for byte. No source packs needed rebuilding. A three-second selection from the five finished opening stretches preserved the first 144,000 samples of each channel. This selection has cuts. Use the complete camera range for the continuous opening.

The original plan covered 2,917 new layer images across 40 camera jobs and 40 petal jobs. The measured lighting links the two stages. Each of the 741 light readings uses 40 by 40 source pixels per cell. Tests for camera framing, lighting, release cost and the owner restriction passed.

The [separate flight check](../tools/README.md#saving-the-flight-review) saved the score-only test for 282 through 1070. Reopening that draft confirmed 789 frames at 24 fps and 1,578,000 samples per channel from the score. It leaves the camera and lighting stores alone.

### Galaxies made in Blender

The active cut replaces 121 images from 1509 through 1629. The camera moves through the solar neighborhood and the Milky Way, then pulls back through a simulated distribution of galaxies. The new executable uses 111 Cycles disc layers, two clouds of moving-camera star samples and twelve original models for the remote clusters. Other views, from the approach to Earth through the return to the blossom, keep the existing picture timing. Earlier space studies are historical.

Reopening both editable scenes found no image textures or external libraries. The animated scene has 1,396,298 star points. The other scene lays out the twelve distant models. Individual views and a three-frame integration test ran with just seven numerical files. For reproduction and dependencies see the [space scene guide](../film/cosmos/HANDOFF.md). An updated source list keeps all references for material that is still used. The older provenance stays in the ledger.

All 111 Cycles views and 121 final lens exposures are complete. In a second 1080p run from the packaged code, the spiral at 1556 matched every pixel. At the two joins, 1508 and 1630, the maximum difference from the original backgrounds was one level out of 255. All 382 frames in the new space chapter are distinct. The original 764,000 stereo sample pairs were preserved.

The 170-frame blossom chapter at 1720 through 1889 kept the original 340,000 stereo sample pairs exactly. The invitation and the verse end on the original film clock. The owner approved private finishing at this resolution.

### Checking the 1080p edit

Compare the completed edit above with its background plates. The peak change in average Rec. 709 luma across the 1080p backgrounds was 11.22 for the Wall (548 to 563), 14.96 for Giza (660 to 672) and 8.70 for Paris (672 to 690), on a scale of 0 to 255. The dark ridge stays visible on the way into the valley.

The [lossless chapter join](../tools/README.md#finishing-a-1080p-film-from-checked-chapters) is a separate manual step. The local synthetic test kept all 20 pictures and 40,000 samples per channel. It rejected missing and reversed chapters and a second write to the same name. This step changes no rendering keys.

## Previous 4K review

The native test from 9f02276 stopped on 26 December after two defects showed up at full size. Forty distinct runners had been working together at 04:03 UTC. Keep the source archives and the 72 matching opening frames. Rebuild the affected layers from the current branch. Do not use the older church or petal for the new clips.

The black triangle on the walk to the left of the church door was a missing 55 cm of concrete. A center test dropped an entire slab that straddled the west wall. Clipping to the wall restores the missing surface. The existing curbs, stops, slab joints and random sequence stay put. Native camera tests at 1058 and 1266 showed the pavement behind the previous opening. Check again in motion.

The close-up at 270 showed a sharp line across the base of the petal. The detailed mesh now wraps relief and tint across the angle boundary. The moving surface tapers the angular ripple near its pole. The original five camera survey points, rigid attachment and contact geometry stay fixed. The flight controls in petal_motion.py are unchanged. Tests on 1,029 frame times found no change to the bend outside the 1.9 mm correction region. All 193 contact poses matched exactly. Run `python tools/test_release.py` with the blossom packages to repeat the seam, contact and shutter checks.

The first full 1956 pixel petal window at 270 took 46 minutes 9 seconds including about 4 minutes 36 seconds of scene setup on four cores. For the native test only, plan the 36 early windows by their pixel area, including both passes at 294 through 305. Keep each image separately. The updated plan assigns 138 camera jobs and 40 petal jobs, with the native light test between them. This is an estimate. No final film has been joined.

Two short tests from the opening kept the original sound sample for sample. All 12 decoded 4K pictures matched the separate test files across a test join. The check rejected a deliberate swap of presentation times.

The saved world and city source manifests matched the digests of all six archive parts. A simulated space worker with limited disk stored all 12 test frames in three batches and stopped before a new batch when no room remained. Empty light measurements fail the retry check.

The release check now uses a real Blender camera, lens and animated mesh. The 27 shutter samples agreed between one-frame jobs and the continuous release. A saved light table can be reused on a matching retry after checking its digest, frame numbers and values. A strict native join stops if the flying petal needs that table and it is missing. The 10 bit export now declares the BT.709 transfer and primaries in the video stream as well as the container.

The first native setup stored world and city data. The blossom setup found a missing position while the shadow was still attached to the flower. The first run was stopped. The corrected world pose passed the quarter-frame check, including the shutter times before the release. The second run can keep the world and city sources.

The owner requested the highest quality only. The HD check was cancelled during setup. Use native 3840x2160 at final quality throughout. The closing blossom at frame 1800 was rendered and composed at that size. The full test keeps the camera layers separately in drafts. It does not join or publish the film. The approval for the finished film still follows review of the clips with sound.

### From the flower to the church

The camera now uses flight 1 through the whole journey. Its acceleration and heading come from the actual flower, world and city routes. The selected trial at 28 to 34.0417 seconds is unchanged. The original release and landing match at all sampled times. The 10 meter scale at the temple was measured again through the new lens.

At the canyon exit the camera lowers the distant ridge in the view direction, bringing its image up to the Strip skyline. Both skies use the Strip palette. The warm band follows the bank of the lens. The approach to the church carries the same streetlights and moving headlights through frames 996 to 1027. A native projection test at 999, 1004, 1015 and 1027 found finite, nonempty lamp images. Check the moving result once the backgrounds are available.

The native pass measures reflected light on the 4K backgrounds, including both dissolves, before rendering the petal. The fill meter samples behind the petal even when it flies to one side. The closing blossom and the church invitation have been composed at full size. The church picture uses its existing native background and a newly rendered petal. The light gradient now continues below the mathematical horizon. The shared traffic lanes were checked through frame 1027. The full native test has been planned. Check the runs for its result.

## Checking the size of the moving petal

The frame checker used to expect a fixed width. It would turn away 31 valid HD frames at 715 to 739 and 776 to 781. The check now reads both the distance and the shutter margin from the same flight as the renderer. The small Strip and church test finished all 516 frames on 40 machines. The old join was stopped to keep the earlier credits file. All frames were read back and the review clip was joined privately at its native 960x540.

## Flight 1 and the first camera test

Flight 1 drives the real lens and the petal over Paris, the ocean and the canyon. The scene light table now starts at the Great Wall. The release and landing keep their approved motion. The first stretch checked was 672 to 817, every frame with sound.

In the 960x540 scene comparison, the largest mean brightness jump in the Paris reveal fell from 56.4 levels between 677 and 678 to 8.7 across the new reveal. The Great Wall entrance peaked at 11.1 and Giza's exit at 14.8. These were background checks before compositing. The original Strip and church test reached 40 separate machines at once after the data was ready (run 51885094923).


**In review, 26 December 2026.** Work resumed from `work-2026-12-26` on a separate branch. The table records the starting point. See [the handover](HANDOVER.md).

The first motion test request covers the original Strip and church cameras, frames 802 to 1317, at 960x540. The planner can assign a long single-scene draft to 40 workers in one wave. It counts setup and scene data toward the same limit. A request is not evidence that workers ran or that pictures passed review.

| Part | Time | State at the pause |
| --- | --- | --- |
| Atoms to petal skin | 0 to 9.5 s | An older version was seen as a clip. The newest one (finer folds, grain) was seen as stills by its maker only |
| Blossom | 8.9 to 13 s | Repair done by its builder, the second outside look is missing. The first clip shows the state before the repair |
| Pangyo Temple | 13 to 22.9 s | Two reviews, all faults worked on. Five 4K stills. An outside look at the newest ones is missing |
| Great Wall and Giza | 22.1 to 28 s | Seen as a small clip on 26 December 2026, every third frame looked at: the new ledges of the Giza plateau (627 to 645) render. The change to Paris at 28.1 s is too quick. New 4K stills 562 and 586 |
| Paris, ocean, Grand Canyon | 28 to 34.1 s | Calm clouds and a slower evening are in, seen as a small clip on 26 December 2026. Not yet judged at 1920x1080 |
| Las Vegas from the air | 33.4 to 41.8 s | Five looks. 826, 906, 962, 1002 passed, 850 repaired after it. No clip yet |
| Church | 41.8 to 54.9 s | Repair far along. New 4K stills 1186 and 1250. No clip of the new state yet |
| Out to the edge of the universe | 54.1 to 71.6 s | Finished by its builder. Its data (7 files, 4.3 GB) is on GitHub since 26 December 2026 |
| Ending | 70.9 to 78.75 s | Repair done by its builder, the second outside look is missing |
| Petal | 11.25 to 53.6 s | Turning and bending approved by the owner. Of three trial flights near and far for 28 to 34 s the owner chose number 1. It is not built into the film yet |
| Joining, words, scale bars | whole film | Works, also in 10 bit |
| Sound | whole film | Music and both voices are mixed. Only the owner has judged the voices by ear |
| Rendering on GitHub | | Works with up to 40 machines, by hand or by a push. Small runs only |

## Faults recorded at the original pause

The 1080p checks at the top of this page supersede these earlier findings.

- The light dips shortly between 41.5 and 41.8 s, where the city meets the church. Decided: the church starts at the light of the city and only gets brighter. Calculated, not rendered yet.
- From 30.4 to 31.2 s the picture went dark, bright, dark, bright, dark. Repaired in the newest state, to be checked in motion.
- Between frames 245 and 246 the fine veins of the petal switched from crisp to soft. They should fade. To be checked in the newest state.

Questions for the owner are at the end of [PLAN.md](PLAN.md).
