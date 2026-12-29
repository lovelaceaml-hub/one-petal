# Typography

This specification maps typography across the 1920 by 1080, 24 fps, 162 second Heart timeline. The token values live in [type.json](type.json). It distinguishes source-clock recipes, live overlays, inherited picture type, and the current ending.

## Journey heart reel

The [Journey lettering](#journey-light-and-timing) was printed, decoded and screened in a 144-frame reel. This record covers that reel. See [production status](../STATUS.md) for the full film. The [type register](type.json) keeps the earlier recipes intact alongside `edition_specific_additions.journey_heartlight`.

| Frames at 24 fps, stop excluded | Picture entering the Journey heart reel |
| --- | --- |
| 3203 to 3221 | 18 frames from the same positions in East to West |
| 3221 to 3313 | 92 fresh exposures of the heart volume, with the light and lettering pass below |
| 3313 to 3347 | 34 matching East to West frames |

All 144 pictures pass through the new encoder. The 52 matching pictures come from West before encoding. Keep them distinct from the 2,196 untouched West picture packets outside the 13 [Journey replacement groups](journey/decisions.json). Six early groups add drifting grains to the West picture. Five city groups rebuild the view, with West water at the entrance. The heart is the twelfth group. The last group changes the arrivals and keeps the fixed West lens, verse and closing card. See [the edit map](../../film/heart/journey/EFFECTS.md#1-preserve-the-cut) for exact boundaries.

## Environmental type direction

Partial occlusion can direct attention. Use tracked 3D letter placement, scene masks, different focal planes and light from the shot. Give the viewer a reading interval before or after a key stroke goes behind something. A word can be fully obscured during the move. Check it through time, with the original sound. Evaluate accessible captions separately. See the [visual production standard](WORKFLOW.md#visual-production-standard).

## East to West baseline

West inherits the lettering, baselines, tracking, alpha gates and anti-aliasing from Morning. Its [constant iris](../../film/heart/west/ending.py) affects the distant entrance lettering before the foreground composition. Keep the final two overlays outside the depth filter. Only the ninth optional subtitle is retimed. The script sheet keeps DejaVu Sans Mono at 9 pt for the time, Noto Sans Bold at 8.25 pt for the voice, Liberation Serif at 13.65 pt for speech and Noto Sans at 8.7 pt for the view. Embed the fonts. Use [the screening check](../../film/heart/west/viewing.py) to compare recovered SRT with the approved file and verify the default flag.

## Shared Morning, West and Journey ending

- The morning verse is the first overprint in the current ending. In the active sunrise route its baselines are 926 and 989 px. It enters over 0.60 seconds starting at 151.40 and fades out over the last 0.48 seconds before 155.34.
- The final card begins at 155.85 seconds. Its invitation row enters later, from 157.85 seconds. All three text rows have separate opacity gates. The card is drawn after background defocus and after the foreground petal composite, so glyph edges stay sharp.
- The previous final renderer used verse baselines 876 and 944 px. Those belong to `heart.last.type_over` when called directly. The active sunrise route draws its own verse through 155.34 seconds, then delegates to that function for the card. Do not use the old verse placement for the current sunrise verse.
- The entrance sign is world lettering. It is modeled as physical letter outlines in the church set and receives scene lighting, camera framing and optical defocus. The source identifies the outlines as Hind Bold. It is not rendered by the foreground font helper.
- Optional film captions are a separate subtitle stream. They are not burned into these frames and are off by default in the screening encode. The subtitle renderer chooses their appearance. Keep source caption text and timing files in private storage.
- At Heart frames 2232 through 2471, the in-world television carries 240 frames of the current silent local footage. It maps to Daylight frames 1512 through 1751 at a 720-frame offset. The 162-second renderer selects this local clip at offset zero. Its lettering, if present in the footage, is part of that image and has no font token in this renderer. The earlier programmed title in `welcome/short.py::title` is not the current television picture. That earlier project-made introduction used Inter Medium and Source Sans 3 Bold plus the entrance emblem. It is not a style for the final card.

The [Journey arrival finisher](../../film/heart/journey/arrivals/finish.py) applies the inherited lettering after assembling the moving cast, entrance and foreground. The [West lens](../../film/heart/west/ending.py) inherits the lettering functions in [sunrise/lens.py](../../film/heart/sunrise/lens.py), `Lens.picture` and `lettering`. It paints the verse at its newer sunrise coordinates through 155.34 seconds. From that point it calls [heart/last.py](../../film/heart/last.py), `type_over`, for the final card. The previous direct `heart.last.exit_scene` route uses the older verse coordinates. [fall/composite.py](../../film/heart/fall/composite.py), `compose`, puts the foreground petal over the optical background before the type pass. [recut/look.py](../../film/recut/look.py), `font`, `lettering`, `ink`, and `paint`, owns the raster and paint behavior.


## Heart timeline and inherited West type

| Heart time | Base picture and typography source | Clock and status |
| --- | --- | --- |
| 0 to 27.75 s | Daylight input, copied by `heart/edit.py::frames` from source frames 0 to 665 | Same 24 fps frame numbers. The current Heart edit does not add a type overlay here. Any lettering is inherited from the Daylight picture. |
| 27.75 to 89.5 s | Travel path and background plates | `heart/route.py::frame` grades and composites pictures. It does not call `recut.look.titles`. The source-clock title recipe below documents the earlier Recut/Daylight render, not a new Heart overlay. |
| 89.5 to 114 s | Church approach with TV inset | Current ten second TV picture spans Heart frames 2232 to 2471. Daylight frames are Heart frame minus 720. The silent local footage is picture media inside the modeled TV. |
| 114 to 142 s | Galaxy pullback | At Heart frames 2736 to 3407, `heart/edit.py::cosmic` maps its background reader index to `2016 + (frame - 2736) * 20 / 28`. The original centered line uses the Heart clock. Journey replaces the central exposure using the same frame clock. |
| 142 to 147 s | Flower return | No live typography call in `heart/edit.py::frames`. |
| 147 to 162 s | Morning arrivals and final card | Current sunrise route uses the Heart clock directly. Verse, then final card. |

The earlier source-clock overlay in [recut/look.py](../../film/recut/look.py), `titles`, has three presets. It is reached by `recut.picture.frames` for its 309 through 1526 range. It is not called by the current `heart/route.py` travel path. The 120 second Daylight renderer inherits the first 309 pictures from the earlier 78.75 second cut. Its new temple and departure titles are visible in Morning, while its earlier travel label was replaced with the route. The earliest main copy record is carried in the input image. The first explicit title preset in `recut.look.titles` is the temple place line, source key `place`, at 14.68 to 19.12 seconds, x 144, baseline 894, Inter Medium 48 px. The next main preset is at 20.04 to 23.46 seconds, centered at x 960, baseline 893, Inter Display Light 81 px. Its scale bar is camera-sized and tracks the source frame width. The later place line is at 52.40 to 56.32 seconds, x 144, baseline 917, Inter Medium 50 px. All use the cubic smoothstep gate and 4x Lanczos glyph mask described above. They sit directly over the graded moving picture. `recut.look.finish` applies a title-linked extra falloff during these source-clock title windows. `recut.timing.source(frame)` affects only scale-bar width. Title gates and positions use the output frame clock.

The original assembly's broader title layout is separately recorded in [assemble.py](../../film/assemble/assemble.py), `LAY` and `card`. The inherited lettering is already present when the Heart editor reads the source. The assembly used two-times glyph sampling, warm-white RGB ink and a two-radius shadow mask with 26 px and 5 px blur scales. Its reusable layout presets were main at 76 px, centered at x 50 percent and baseline 83 percent. Place at 42 px, x 7.5 percent and baseline 84.5 percent. Invitation at 84 px, centered at baseline 54.5 percent. And address at 44 px, centered at baseline 94.5 percent. The older source card had five rows at 62, 62, 42, 42 and 40 px. Source key `main` at 0.2 to 3.6 seconds is not drawn by `recut.look.titles`. The current Heart opening copies the Daylight input directly and does not redraw it.

In the preserved Heart and West editions, [heart/edit.py](../../film/heart/edit.py), `cosmic`, adds a centered Inter Display Light 79 px line at x 960, baseline 542, tracking 0.005, default warm-white ink and shadow opacity 0.82. Its gate is 134.22 to 137.90 seconds with 0.68 second fade in and 0.76 second fade out. It is pixel-locked over the moving and retimed galaxy background. The global picture grade continues underneath it.

## Where the earlier type actually appears

Match a source frame and a film frame before changing the face or timing. The [machine-readable examples](type.json) include the source clock, output position, track, gate and sample frame for each item. These marks are text on screen, separate from the narration cues.

| Example frame | Render path | Appearance at 1920 by 1080 |
| --- | --- | --- |
| 26 | Original opening, inherited through Daylight | Centered Light 76 px at x 960, baseline 896.4. Original gate 0.20 to 3.60 s. Fade 0.35 in, 0.45 out |
| 397 | Daylight temple | Medium 48 px at (144,894). The 10 m rule starts at (144,944). Its Medium 37 px label sits at (144,1004) with 0.062 em spacing. Gate 14.68 to 19.12 s |
| 531 | Daylight departure | Centered Light 81 px at (960,893). Gate 20.04 to 23.46 s |
| 2385 | Evening invitation | Centered Light 84 px at (960,588.6). Detail in Regular 44 px at (960,1020.6) with 0.01 em spacing. Keep the private copy in the approved source |
| 2622 | Original measurement | Left-aligned Medium 40 px at (144,1023.84) with 0.06 em spacing and a separate horizontal scale rule |
| 3016 to 3067, approximately | Current cosmic scale | Same size and location. The current space camera calculates the rule width at every frame |
| 3258 | West and Journey heart comparison | Both editions center Light 79 px on baseline 542. Compare the steady West ink to the settled ivory light in Journey. |

For the evening invitation, subtract 720 frames from the film frame, then pass that frame through [the Daylight source curve](../../film/recut/timing.py) and divide by 24. The original invitation spans 47.6 to 52.1 s, and the detail 48.6 to 52.1 s. Source fades last 0.45 s. Film frame centers are inside those gates from 2318 and 2349 through 2446 respectively. Interpolation and the faint fade edges can change the first readable frame. Do not retime a layer of source lettering using the later morning invitation.

**Measurement rules.** The [original assembler](../../film/assemble/assemble.py) divides the real length by the current field width and multiplies by 1920. Place the nominal 4 px line at 7.5 percent of the picture width and 89.5 percent of its height. Fade the original small and large marks against log width at 90, 135, 720 and 900 px. The approximate windows before the opacity threshold are frames 60 to 96, 169 to 206, 261 to 294 and 2604 to 2648. The temple has its own tracked width. The [new space rule](../../film/heart/space/lens.py) fades against screen width at 95, 193, 728 and 936 px. Its [label](../../film/recut/space/lens.py) uses three-times sampling with Lanczos reduction and paired shadow blurs at 26 and 4 px. Keep units and length tied to the current lens.

## Reusable system

Use the three Inter files in `film/assets/fonts` for overprinted film type. The current Inter builds identify themselves as version 4.000 in their OpenType name tables. `OFL-Inter.txt` gives the SIL Open Font License 1.1. The repository does not record a more specific download or source revision for these files.

| Token | Face | File | Use |
| --- | --- | --- | --- |
| `light` | Inter Display Light, 300 | `InterDisplay-Light.otf` | Heart line, large verse and invitation line |
| `regular` | Inter Regular, 400 | `Inter-Regular.otf` | Verse reference and card detail row |
| `medium` | Inter Medium, 500 | `Inter-Medium.otf` | Card organization row |

Sizes, tracking, baseline positions, colors and opacity are shot-specific values in the registry. Reuse the face tokens and raster method. For a new shot, choose size and placement against the frame, then store those values as a separate shot preset. Do not silently change the current ending to match another section.

The physical entrance sign uses stored outlines, not a font installed at render time. [vegas/hd/front.py](../../film/vegas/hd/front.py), `sign`, says its source lettering is Hind Bold and describes the outlines as OFL. Its placement and bevel are in world metres. The emblem beside it is traced curve geometry. Keep both in the scene layer.

Other files in the font folder are not active ending faces. Archivo Black and Source Sans 3 Black have license notices in the folder but are not used by the ending type. Source Sans 3 Bold is used by the separate TV introduction, not by this ending.

## Layout and timing

Coordinates are output screen pixels. Baselines are measured from the top of the frame. The current sunrise verse baseline is 926 and its reference baseline is 989, at x 112 and 114. The card uses left aligned rows at x 112 to 115. The card invitation baseline is 787, organization row 873, and detail row 945. The older direct final renderer used verse baselines 876 and 944. These are code coordinates, not optical top edges.

The current card darkening field is limited to the left 66 percent of the frame and starts at 52 percent of frame height. The sunrise verse uses `falloff(False)` from `sunrise/lens.py`, with its own slope and lower-field mask. A soft sloped mask attenuates the picture below that boundary. This leaves the blossom area at right visually open. Treat this as the current ending's text field, not as a universal title-safe rectangle. The recorded origin and baseline values define the placement. Inspect the full line bounds after any wording or size change.

Each row uses a smoothstep fade in and fade out. Fade durations and row gates are recorded in the registry. The verse fades out before the card begins. The three card row gates overlap one another as the card builds. `amount` controls the scrim using the greater of verse and organization-row opacity. Alpha is a unit interval multiplier. It is not a subtitle cue opacity or an encoded 8-bit color alpha.

## Raster, color and shadow

Pillow renders a grayscale glyph mask at four times the requested size, then reduces it with Lanczos. The local mask includes 54 px padding around a block. The glyph baseline is retained through Pillow's `ls` anchor. Tracking defaults to zero. The nominal horizontal spacing is `size_px * tracking`. The renderer rounds it to whole pixels at the four-times scale before reduction. Alignment is left, center or right around the supplied x coordinate.

The compositor uses 16-bit display-space BGR image arrays. Ink colors in the registry are written as RGB 8-bit triples, then reversed and expanded by 257 for BGR painting. The card's warm invitation and verse-reference colors are distinct from the default warm white. Shadow is a mask, not a separately colored outline. It is the clipped sum of Gaussian blurs with sigma 5 and 19 pixels and weights 0.99 and 1.70. `shadow_opacity` multiplies that mask and row alpha before the underlying image is darkened. The glyph mask then composites the ink color over it.

The `scrim_tint_bgr16` values are already in BGR channel order and in 16-bit code-value units. They are mixed into the 16-bit display image through the sloped mask. Keep these color conventions explicit when editing values.

## Tweak and verify

Change values in the registry only when the matching implementation is intentionally updated. Shared copy stays in `film/spec.py`. Journey keeps the same heart phrase in `heartlight.COPY` as the original `heart.edit.cosmic`. This specification refers to those copy keys without duplicating the private location or organization details. For a size or placement change, render the affected existing test frames with `heart.sunrise.lens` and check the invitation onset, peak, fade, line bounds, contrast against the moving background, and clearance from the petal. Check the entrance sign in motion as a world layer. Confirm optional captions remain a separate disabled track. Do not use a still alone to judge sign focus or the alpha fades.

The current code has unit coverage for agreement between the sunrise lettering route and `type_over` for the late card frames in [sunrise/test_exposure.py](../../film/heart/sunrise/test_exposure.py). Optional subtitle preservation and default-off state are checked by [sunrise/screening.py](../../film/heart/sunrise/screening.py), `audit`. Run `python docs/studio/audit.py` at the repository root to compare the public records with the renderer source. This check uses no private media. Test failure cases with `python -m unittest discover -s docs/studio -p test_audit.py`. Use [the reel tests](../../film/heart/journey/test_light.py) and [the screening checks](../../film/heart/journey/REOPEN.md#4-print-the-screenings-and-check-them) separately for image and playback verification.

## Journey light and timing

For a repeat print use [heartlight.py](../../film/heart/journey/heartlight.py) and the `WORDS` branch in [release.py](../../film/heart/journey/release.py). Compare the entry at 3221, the travelling highlight at 3229, the settled line at 3258 and the handoff at 3313 against the same frames in West.

The addition uses the existing `light` face token, Inter Display Light, at 79 output pixels with 0.005 tracking. It uses the same 4x grayscale mask and Lanczos reduction as `recut.look.lettering`. The intended center is x 960 with baseline y 542. After rounding, the [glyph test](../../film/heart/journey/test_light.py) expects the measured block center at x 959.5. At four-times sampling the spacing rounds to two raster pixels, equivalent to 0.5 output px. With 54 px of padding the block begins at y 409. Horizontal placement uses the measured glyph width. The block stays still while the light moves.

The source interval is Heart frames `[3221, 3313)`, at 24 fps. That is 134.208333 through 138.041667 seconds, with 92 pictures. The text gate controls the shadow and bypasses painting when zero. It rises over 17 frames from 3221 and falls over the final 19 frames ending at 3312. The ink itself follows the separate reveal below. At 3221 and 3312 the type pass leaves the fresh exposure unchanged. A distinct under-type veil gate rises over 14 frames and falls over the final 18 frames. Each frame gets its own left-to-right letter reveal. Per glyph position `u` runs from zero at the left edge to one at the right edge. The reveal age is `smoothstep(clamp((frame - 3222 - 4.25u) / 15))`. It fades down with `1 - smoothstep(frame, 3293, 3312)`. A moving glint follows `(frame - 3224) / 21` and is gated between frames 3221 and 3254 with 10 and 12 frame edge durations.

The base is a freshly exposed central heart volume with no earlier title in that plate. The camera render is graded through the existing `look.finish` curve at mapped source time `2016 + (frame - 2736) * 20 / 28`. The letter overlay itself uses the absolute Heart frame. At each edge `frame()` blends the new exposure against the same West frame. A four-frame rise starts at 3220. A five-frame fall ends at 3313. The outer frames return directly from the West reader.

A soft elliptical field controls contrast. Its calculation covers rows 190 through 825 and columns 420 through 1499. The ellipse is centered at (960, 518), with radii 251 by 90 px. The lightfield value is `exp(-0.90r) * clamp((4.30-r)/1.24, 0, 1)`, where `r` is normalized squared distance. It reduces high frequency detail using a 3.75 px Gaussian ambient image, attenuates local contrast, and adds a small BGR shade. The shape stays part of the moving volume.

The picture array is 16-bit BGR. The ivory tint starts at BGR (244, 250, 255). Divide each channel by 255 for the light calculation, then scale the result to the 16-bit range. A 6.30 px Gaussian spread of the glyph mask creates the light bloom. The shadow mask comes from the shared type raster and is scaled by the frame gate and 0.56 before the added light. Subtract the glint strength times BGR (0.215, 0.096, 0.006) to warm the base ivory as the light moves. These factors preserve dimensional detail behind the text while keeping the whole line readable.

The image pass does not read, rewrite or burn subtitles. The [Journey viewing copies](../../film/heart/journey/playback.py) use the West mux. Keep captions as a separate optional English `mov_text` subtitle stream with its default flag clear. The West mux preserves the 19 approved caption cues and compares recovered text with the supplied SRT. The caption strings and SRT remain outside this public specification. See [viewing.py](../../film/heart/west/viewing.py), `mux` and `screening`, for those protected settings.
