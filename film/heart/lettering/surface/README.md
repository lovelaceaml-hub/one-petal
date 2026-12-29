# Lettering on water

Three shots use light from the moving letters. In OP29, each stroke of **SEAS** reaches the ocean. In OP30 and OP32, the night skyline and the fountains stay brighter than the light they receive from **EAST** and **LAS VEGAS**.

```mermaid
flowchart LR
    M[Original frame] --> W[Existing wave detail]
    T[Projected letters] --> R[Reflected light]
    W --> R
    A[Water mask] --> R
    M --> B[Water with reflected light]
    R --> B
    B --> C[Visible letters]
    T --> C
    H[Buildings or horizon] --> C
    C --> F[Restore foreground petal]
```

## Reuse the pass

1. Decode the original 1920 by 1080 picture as unsigned 8 bit BGR. Use its zero based frame index at 24 fps.
2. Render a transparent lettering layer at the same size. Supply float32 BGRA with display color from 0 to 255 and alpha from 0 to 1. Multiply the color by alpha exactly once. Include the bevels, moving highlights and intended fade. Keep the environment, glow and petal off this layer.
3. Select the surface and permission mask from the table. A mask is a float32 image of shape `(1080, 1920)`. One permits reflected light. Zero preserves the plate. The city reader needs its private shot cache loaded once before this step.
4. Call `reflect(i, plate, letters, axis, kind, amount=1., water=None)`. This returns an independent float32 BGR plate from 0 to 255. The letter faces are still waiting to be placed.
5. Composite visible letters over the result, cutting them with the foreground matte. Restore the petal from the original picture over both layers. Round to 8 bit only at the output stage.

| Shot | Surface | Permission | Suggested first test | Review frames |
| --- | --- | --- | --- | --- |
| OP29 | `sea` | `east.foreground(i, plate)` or automatic | 1.08 | 1237, 1259, 1285 |
| OP30 | `hudson` | `west.water(i, 'east')` | 1.00 | 1596, 1631, 1658 |
| OP32 | `lake` | `west.water(i, 'west')` | 1.00 | 1806, 1849, 1886 |

Set `axis=None` for all three shots. For a manual water plane supply the pixel row of the surface at x 960. When the letters sink, keep the water plane fixed to the camera horizon. In the OP29 study a baseline 13 pixels below water left a distracting bright seam when used as the axis. Raising the smaller italic line by 24 pixels kept the shapes open.

The following fragment assumes the render process has loaded the scene readers, the projected letters, and the independent foreground petal matte.

```python
from surface import reflect

water = east.foreground(i, plate)
lit = reflect(i, plate, letters, None, "sea", 1.08, water)
visible = (1.0 - water)[:, :, None]
ink = letters[:, :, :3] * visible
coverage = letters[:, :, 3:4] * visible
frame = ink + lit * (1.0 - coverage)
frame += (plate - frame) * petal_matte[:, :, None]
```

## Adjust the light

**Ocean.** The camera lens and bank reproduce the waterline used by the foreground matte. The optical horizon has a 6.2 pixel offset to reach the last distant water row. A close reflection catches the lower edge of a letter. A broader reflection takes over as the water nears the camera. Luminance gradients from the moving water bend both samples and pick up small bright crests. Start by changing `amount` in steps of 0.1. A bright, readable second word means the effect is too strong.

**Hudson.** The first usable water pixels estimate the bank. The pass integrates each letter vertically to make slender streaks that follow the waterfront. The mask removes the ferry and shore. It also fades as the facade approaches. The city reader owns this fade.

**Lake.** The distant edge of the cove sets the plane. The projected letter columns fan out toward the viewer. A luminance rolloff protects existing bright jets and leaves the darker water available. For a later reuse behind the transition window, apply the glass transmission once to the reflected contribution and once to the visible letters.

**Limits.** This is a compositing approximation using the rendered surface. It cannot reconstruct offscreen letters or discover occluders absent from the mattes. Without a city mask, either city mode preserves the plate unchanged. If the lettering becomes very large, reduce the city gain or revisit the reference cap heights of 298 and 174 pixels in `_city`. The quarter size source integrates fine letter detail. The actual water sampling, matte and output remain at full resolution.

## Check a change

Run `python test_surface.py -v` from this module with the film package on the Python import path. Dependencies are NumPy, OpenCV and the existing film camera modules. Synthetic checks cover unchanged dry pixels, exact repeatability, linear gain before clipping, premultiplied alpha, missing masks, empty letters and invalid arguments. No film files are needed.

Review a continuous piece of each shot at 24 fps with the effect on and off. Inspect where the ocean meets the letter feet, where the ferry crosses the Hudson and where the fountain crosses the reflected light. A film frame minus the original plate before compositing the letters reveals the exact affected area. Increase that difference sixfold for a private diagnostic view. Keep these previews with the private production materials.
