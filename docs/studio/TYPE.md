# Typography

This specification maps typography across the 1920 by 1080, 24 fps, 162 second Heart timeline. The token values live in [type.json](type.json). It distinguishes source-clock recipes, live overlays, inherited picture type, and the current ending.

## Reading order and layers

- The morning verse is the first overprint in the current ending. In the active sunrise route its baselines are 926 and 989 px. It fades in from 151.40 to 155.34 seconds.
- The final card begins at 155.85 seconds. Its invitation row enters later, from 157.85 seconds. All three text rows have separate opacity gates. The card is drawn after background defocus and after the foreground petal composite, so glyph edges stay sharp.
- The previous final renderer used verse baselines 876 and 944 px. Those belong to `heart.last.type_over` when called directly. The active sunrise route draws its own verse through 155.34 seconds, then delegates to that function for the card. Do not use the old verse placement for the current sunrise verse.
- The entrance sign is world lettering. It is modeled as physical letter outlines in the church set and receives scene lighting, camera framing and optical defocus. The source identifies the outlines as Hind Bold. It is not rendered by the foreground font helper.
- Optional film captions are a separate subtitle stream. They are not burned into these frames and are off by default in the screening encode. The subtitle renderer chooses their appearance. Keep source caption text and timing files in private storage.
- At Heart frames 2232 through 2471, the in-world television carries 240 frames of the current silent local footage. It maps to Daylight frames 1512 through 1751 at a 720-frame offset. The 162-second renderer selects this local clip at offset zero. Its lettering, if present in the footage, is part of that image and has no font token in this renderer. The earlier programmed title in `welcome/short.py::title` is not the current television picture. That earlier project-made introduction used Inter Medium and Source Sans 3 Bold plus the entrance emblem. It is not a style for the final card.

The current ending route is [sunrise/lens.py](../../film/heart/sunrise/lens.py), `Lens.picture` and `lettering`. It paints the verse at its newer sunrise coordinates through 155.34 seconds. From that point it calls [heart/last.py](../../film/heart/last.py), `type_over`, for the final card. The previous direct `heart.last.exit_scene` route uses the older verse coordinates. [fall/composite.py](../../film/heart/fall/composite.py), `compose`, puts the foreground petal over the optical background before the type pass. [recut/look.py](../../film/recut/look.py), `font`, `lettering`, `ink`, and `paint`, owns the raster and paint behavior.


## Timeline map

| Heart time | Current picture and typography source | Clock and status |
| --- | --- | --- |
| 0 to 27.75 s | Daylight input, copied by `heart/edit.py::frames` from source frames 0 to 665 | Same 24 fps frame numbers. The current Heart edit does not add a type overlay here. Any lettering is inherited from the Daylight picture. |
| 27.75 to 89.5 s | Travel path and background plates | `heart/route.py::frame` grades and composites pictures. It does not call `recut.look.titles`. The source-clock title recipe below documents the earlier Recut/Daylight render, not a new Heart overlay. |
| 89.5 to 114 s | Church approach with TV inset | Current ten second TV picture spans Heart frames 2232 to 2471. Daylight frames are Heart frame minus 720. The silent local footage is picture media inside the modeled TV. |
| 114 to 142 s | Galaxy pullback | At Heart frames 2736 to 3407, `heart/edit.py::cosmic` maps its background reader index to `2016 + (frame - 2736) * 20 / 28`. The superimposed centered line uses the Heart clock, not that retimed reader index. |
| 142 to 147 s | Flower return | No live typography call in `heart/edit.py::frames`. |
| 147 to 162 s | Morning arrivals and final card | Current sunrise route uses the Heart clock directly. Verse, then final card. |

The earlier source-clock overlay in [recut/look.py](../../film/recut/look.py), `titles`, has three presets. It is reached by `recut.picture.frames` for its 309 to 1527 range. It is not called by the current `heart/route.py` travel path. Keep this distinction when rebuilding the original 78.75 second source or tracing inherited Daylight lettering. The earliest main copy record is carried in the input image. The first explicit title preset in `recut.look.titles` is the temple place line, source key `place`, at 14.68 to 19.12 seconds, x 144, baseline 894, Inter Medium 48 px. The next main preset is at 20.04 to 23.46 seconds, centered at x 960, baseline 893, Inter Display Light 81 px. Its scale bar is camera-sized and tracks the source frame width. The later place line is at 52.40 to 56.32 seconds, x 144, baseline 917, Inter Medium 50 px. All use the cubic smoothstep gate and 4x Lanczos glyph mask described above. They sit directly over the graded moving picture. `recut.look.finish` applies a title-linked extra falloff during these source-clock title windows. `recut.timing.source(frame)` affects only scale-bar width. Title gates and positions use the output frame clock.

The original assembly's broader title layout is separately recorded in [assemble.py](../../film/assemble/assemble.py), `LAY` and `card`. It is an inherited source recipe, not a live overlay from the revised Heart editor. The assembly used two-times glyph sampling, warm-white RGB ink and a two-radius shadow mask with 26 px and 5 px blur scales. Its reusable layout presets were main at 76 px, centered at x 50 percent and baseline 83 percent. Place at 42 px, x 7.5 percent and baseline 84.5 percent. Invitation at 84 px, centered at baseline 54.5 percent. And address at 44 px, centered at baseline 94.5 percent. The older source card had five rows at 62, 62, 42, 42 and 40 px. Source key `main` at 0.2 to 3.6 seconds is not drawn by `recut.look.titles`. The current Heart opening copies the Daylight input directly and does not redraw it.

[heart/edit.py](../../film/heart/edit.py), `cosmic`, adds a centered Inter Display Light 79 px line at x 960, baseline 542, tracking 0.005, default warm-white ink and shadow opacity 0.82. Its gate is 134.22 to 137.90 seconds with 0.68 second fade in and 0.76 second fade out. It is pixel-locked over the moving and retimed galaxy background. The global picture grade continues underneath it.

## Reusable system

Use the three Inter files in `film/assets/fonts` for overprinted film type. The current Inter builds identify themselves as version 4.000 in their OpenType name tables. `OFL-Inter.txt` gives the SIL Open Font License 1.1. The repository does not record a more specific download or source revision for these files.

| Token | Face | File | Use |
| --- | --- | --- | --- |
| `light` | Inter Display Light, 300 | `InterDisplay-Light.otf` | Large verse and invitation line |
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

Pillow renders a grayscale glyph mask at four times the requested size, then reduces it with Lanczos. The local mask includes 54 px padding around a block. The glyph baseline is retained through Pillow's `ls` anchor. Tracking defaults to zero. When nonzero, horizontal tracking is `size_px * tracking` screen pixels between characters. Alignment is left, center or right around the supplied x coordinate.

The compositor uses 16-bit display-space BGR image arrays. Ink colors in the registry are written as RGB 8-bit triples, then reversed and expanded by 257 for BGR painting. The card's warm invitation and verse-reference colors are distinct from the default warm white. Shadow is a mask, not a separately colored outline. It is the clipped sum of Gaussian blurs with sigma 5 and 19 pixels and weights 0.99 and 1.70. `shadow_opacity` multiplies that mask and row alpha before the underlying image is darkened. The glyph mask then composites the ink color over it.

The `scrim_tint_bgr16` values are already in BGR channel order and in 16-bit code-value units. They are mixed into the 16-bit display image through the sloped mask. Keep these color conventions explicit when editing values.

## Tweak and verify

Change values in the registry only when the matching implementation is intentionally updated. Text itself stays in the existing source registry in `film/spec.py`. This specification refers to those copy keys without duplicating the private location or organization details. For a size or placement change, render the affected existing test frames with `heart.sunrise.lens` and check the invitation onset, peak, fade, line bounds, contrast against the moving background, and clearance from the petal. Check the entrance sign in motion as a world layer. Confirm optional captions remain a separate disabled track. Do not use a still alone to judge sign focus or the alpha fades.

The current code has unit coverage for agreement between the sunrise lettering route and `type_over` for the late card frames in [sunrise/test_exposure.py](../../film/heart/sunrise/test_exposure.py). Optional subtitle preservation and default-off state are checked by [sunrise/screening.py](../../film/heart/sunrise/screening.py), `audit`. This document was checked against source and font metadata without rendering or accessing private media.
