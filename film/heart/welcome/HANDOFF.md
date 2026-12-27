# Dusk welcome
State: rendered and checked separately. The final film is assembled by the coordinator.

Use the original graded Daylight master at 1920 by 1080 and 24 frames per second. The picture index for this layer is the **Daylight** position. Subtract 720 frames from the Heart position in the dusk sequence. Frames outside 1525 through 1778 pass through unchanged. No media, sound, local paths or private links belong in this directory.

Set `PYTHONPATH` to the project's film directory. Set `DAY` to the private Daylight master. The renderer uses the same PyAV, NumPy, Pillow, OpenCV and SciPy environment as the previous edit. Each worker owns a separate decoder for the video on the wall.

```python
from heart.welcome import Screen

lobby = Screen()
try:
    for i, picture in evening:
        yield i, lobby.apply(i - 720, picture)
finally:
    lobby.close()
```

The input picture is a BGR array with 16 bits per channel. Render after the dusk grade. The display plays a new green welcome sequence with the original facade emblem, the project's Source Sans font and an excerpt of the animated temple already in the film. The small program is silent. The film's existing soundtrack and address stay intact. No outside introduction, logo file or photograph is required.

The measured glazing, trim and porch are from the near church model. The screen is 3.04 metres wide and stands 1.47 metres behind the front glass. Rays hit the bezel, wood and wall at different depths. The porch view uses the same wood with a separate botanical print. The two interiors are artistic additions. Reflections include details from the retained exterior render. The treatment assumes this viewpoint and the original ascent. Recheck both window masks if changing the camera, room lighting or petal path.

Run `python -m heart.welcome.check` for the optical checks. The test covers both window masks and projection at 254 instants. It checks clearance between the actual visible artwork and the mullions throughout the sustained view. The minimum measured clearance was 28.2 mm.

For a local review, run `python -m heart.welcome.check --proof "$ONE_PETAL_WORK/welcome"`. This writes a silent 296-frame proof starting at Daylight 1500 and several close views in the private work directory. Verify the panel comes on with the foyer lights, the original film lettering stays clear, and the TV rises behind the upper frame as the camera departs. The proof is for review only. Use the renderer on the full precision master for final delivery.

The private proof decoded at 24 fps with all 296 presentation timestamps in order. The camera test checked the exact array dimensions, aperture margins and lens projection. The proof test checked the complete picture outside both projected rectangles against the original on every frame. It also checked green light throughout the sustained view. During the test the Python process reported a resident memory high water mark of 476472 KiB and FFmpeg reported 282284 KiB. These are separate readings during an overlapping run. The proof reached source frame 1776 at 126.9 seconds on a shared four-core host. No shared renderer or source asset changed.

## Lessons

Track the two clear apertures instead of the outer opening alone. A panel can look correctly placed on a frontal frame yet slide over a trim strip on the ascent. Use both the near and far edges of the rebate as depth tests. Keep every word inside a single view between uprights.
