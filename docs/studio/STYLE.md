# One Petal visual direction

[Studio](README.md) · [Journey settings](journey/profile.json) · [Type](TYPE.md) · [Timing](SCENES.md)

## What makes the film recognizable

The viewer follows one small pink petal. It remains identifiable when the scale changes from molecules to landscapes and out to the heart. At the end, that same warm color leads back to the blossom. Preserve the quiet pause at the landing. Let a look, a footstep and a moving reflection carry the story in the background.

Use realistic dimensional cinematography for this film. Most scenes combine modeled surfaces, physical light and depth with separate foregrounds, reprojected views, optical finishing and type. The TV is supplied moving footage. The human figures are anonymous designs for a wide view. A close portrait needs its own face, performance and lighting review.

**Continuity rules.** Hold the visible subject and the spoken noun together. Carry motion across boundaries through a physical surface or matching depth. Use light appropriate to the place. Follow reference evidence at the real buildings. Keep the windows plain where the artwork was removed. Do not add plants, generic advertising, hotel lettering or props to solve a composition problem. Preserve the existing horizon and survey. Keep the flower and the words distinct.

## Clear

Leave the petal and the landscape unobstructed. Let the viewer follow the reflection through the two cities and the stars into the heart. Preserve the [existing information and closing lines](TYPE.md#clear). The six lettering treatments below belong to the earlier study.

## Light 02

Use [six quiet cues in five pauses](TYPE.md#light-cue-sheet). Restore a wordless microscopic opening and departure. Let the lifted petal, ridge and water each hold one thought. Carry EAST to WEST through the glass with three clear frames between them. Let the galaxy illuminate YOU and leave room for the existing heart phrase. Keep the Strip, church arrival and closing blossom free of added titles.

Build each word from one upright alphabet. Take its color and texture from the petal, leaves, water, city windows or the film’s own sky. Let the camera reveal the word and the real subject hide a stroke. Keep the whole line together. Review [the three study frames per cue](../../film/heart/lettering/editorial/shots.json) and the full move with sound. Add verified visuals beside the [placement sketches](TYPE.md#placement-sketches) in the existing project tab. Link to the [shared techniques](TYPE.md#light-recipes).

## Journey

The [Journey profile](journey/PROFILE.md) builds on the West clock and the Morning physical set. Keep one sharp subject through the city change. Its edges catch the local light and its central fold stays darker. At the lake, judge the turn against the distant tower before inspecting individual lamps. Wait for the second greeting at the door. In the closing shot the camera never shifts the focus away from the flower.

The Journey design records cover OP01 to OP22. Read the matched pairs first when deciding whether to repeat an effect. The short [playbook](journey/PLAYBOOK.md) points to the scene-specific controls.

## East to West

The [West profile](style.json) inherits the set, performance and type from [Morning](archive/style-morning.json). Cross the Hudson toward the lit upper floors with a recognizable skyline above a distinct waterline. Let the office glass reveal the second location. Separate the gold shore from the blue and purple landmarks with unlit glass and darker foreground metal. Hold the lake and tower in one moving view before following the fountain wave. See the [camera, surfaces and sources](../../film/heart/west/README.md).

Maintain the settled reference blur from the first daylight frame through the last. Crop and move the scenery before the nominal 8.55 px depth filter. Only then lay in the sharp 3D flower, contact shadows and type. Check the earliest doorway, visitors and reflected windshields as carefully as the landed frame. For this edition skip step 7 of the earlier Morning settings below and use [the constant iris](../../film/heart/west/ending.py).

## How to judge the picture

| Look here | Build and check |
| --- | --- |
| [Molecular opening](../../film/micro/METHOD.md) | Start with measured structure. A cellulose repeat is 1.038 nm. Use seeded placement, actual relief, a soft key, broad sky, bounce and sampled shutter. Follow the approved mean brightness through a scale change. Scrub for popping noise or folds. |
| [Pangyo](../../film/bloom/temple/HANDOFF.md) | Read the footprint, roof, tower openings and distant ridges together. Check edges against the source angles. Preserve the record of earlier staging liberties in that handoff. Do not infer a new site feature from an older artistic choice. |
| [Path to water](../../film/heart/reproject.md) | Let the wall fill the view, bury the joints in warm sand, then use masonry to occlude the tower reveal. Follow the river reflection until the horizon opens. Compare texture speed, bank and the petal's size across both sides. |
| [Harbor and boulevard](../../film/heart/boulevard/README.md) | Project the sun with the water horizon, keep the petal occlusion and roll toward real window glass. Use the glass to expose the night Strip. Let the balloon, tower and fountains read in sequence. Watch the city climb for slipping lights. |
| [Entrance](../../film/heart/welcome/HANDOFF.md#background-television) | Keep the display behind the mullions with reflections restored. Check all four corners, local church footage in order and silent playback. Recheck the adjacent plain window in the final encoding. |
| [Galaxy and heart](../../film/heart/space/README.md) | Use the two procedural Blender scenes and the simulated web. Exclude telescope photographs. Match speed and acceleration in log field width at the first spiral. Check the nucleus for a sideways lurch, then hold the heart through the line. |
| [Blossom](../../film/heart/fall/README.md) | Preserve the original mesh, 34 stamens, veins, tissue and light. Millimetres matter here. Trace the stone shadow under the cup, sepal and rolled petal. Two damped rebounds at contact must not look like floating. |

## Morning, from location to lens

1. **Survey.** Use the existing footprint, measured slope, curb, porches and stalls. Offset the camera relative to the site origin by (10.04, -35.20, 5.56) m. Use a 51.1° horizontal field with heading -13.79°, pitch 4.49° and zero roll. The foreground is in millimetres, the lot in metres. Check the pavement near both bottom corners. An earlier mesh ended inside the shot.
2. **Light.** Normalize the key vector (0.949, -0.313, 0.644) as in [set.py](../../film/heart/sunrise/set.py). The key has energy 5.84, angular diameter 1.30° and linear RGB (1, .817, .614). World strength is .171. Keep direct light, porch shade and reflected roofs coherent. A second exposure carries the people's effect on the scene.
3. **Human scale.** Fit a wardrobe and an independent stride to each of the 13 adult rigs. [Arrivals](../../film/heart/sunrise/arrivals.py) owns the ordered jacket and skirt swatches, fit, route and shader details. First compare the navy 273A50, ivory E9E0CE, rose AB6D68 and slate 464B57 under identical light. These are material inputs. Projected pixel colors depend on light and the finish. Anchor the pattern to the rest mesh to prevent fabric swimming.
4. **Performance.** Adapt the 60 Hz walk to the length and direction of each step. Check shoe plants, slope and a short pause in the [body solve](../../film/heart/sunrise/gait.py). Eyes lead the hand and the other person answers later. Check frames 3612, 3639 and 3678 with the lens open, then at screening focus. In the fitting room these are frames 85, 112 and 151. The private armatures are a study. Production poses still come from the scene solve.
5. **Vehicles.** Keep wheel centers and spots. Mix eight body profiles with different roofs, rakes, glazing and fasciae. The near row uses deliberately arranged finishes in [vehicles.py](../../film/heart/sunrise/vehicles.py). Read the reflections across the paint, windshield, cabin and dark tire separately. Clear coat weight 1, roughness .067 and IOR 1.56 sit above a .201 to .271 base roughness. Rubber roughness is .64. Test 84 parked positions, door sightlines and clear access aisles. The lens sees part of the property.
6. **Exposure.** Keep the clean 3200 × 1800 plate and its depth. Render the moving layer at 2048 wide with a half-frame shutter, fixed seed 125 and the matching empty exposure for **each** sample count. A different density changes the noise even in still areas. Check reflected light and masks before the blur. Run the [moving checks](../../film/heart/sunrise/HANDOFF.md#restore-and-inspect-the-moving-pass).
7. **Optics.** Use [lens.py](../../film/heart/sunrise/lens.py) for crop, depth, gesture reveal and landing. Clear the view between 147.70 and 150.48 seconds. Hold a base blur parameter of 3.21 through 153.54. Soften the background through 156.16 and drift softer until 161.92. The aperture is mixed with depth between 17 and 35 m and extended over the guest masks. Treat this as a screen-space control. It is separate from the physical camera.
8. **Finish.** Apply the aperture in linear RGB, then the warm gain, shoulder, gamma, 16-bit BGR conversion, inherited finish and restrained upper-right light. Composite the premultiplied blossom after the background, then the verse and invitation. [Type](TYPE.md) contains exact positions and edge treatment. The flower remains sharp. Review shadows under the feet before softening them and never soften the lettering to match the background.

## How to change the style

Start a separate [profile](templates/style.json) for a new visual language. Give it its own scale, texture, light, movement, type, pacing and sound decisions. Carry only the explicitly selected traits. Compare the same establishing frame, readable mid-shot and quiet close, plus one motion test. Record the approved differences before promoting a sample. No draft style changes the values for an existing release.

Use [setup](SETUP.md) to determine the minimum rebuild. The settings file is a checked description of the implemented picture. Change the source and update the record together. Editing the record alone cannot change a film.
