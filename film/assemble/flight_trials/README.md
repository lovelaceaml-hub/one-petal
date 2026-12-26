# Trial flights of the petal, near and far

The owner on 26 December 2026: "Will it also be designed to look like its part of the environment? right now it just looks overlayed. Maybe the camera and the petal distance and path needs to be more fluid and varied." And to the question how strong: **"Bold near and far"**.

| File | Idea |
| --- | --- |
| `flight_before.py` | today: always 9 to 10 cm from the lens |
| `flight_1.py` | the petal leads, the camera follows: it runs a little ahead on the same path |
| `flight_2.py` | told in moments: where the petal is and how large, one moment after the other |
| `flight_3.py` | real air: a light thing with drag, wind, gusts and its own weight. The camera is a heavier body that follows |

Each has `state(t)` with x, y (part of the picture), w (width as a part of the picture width, the petal is 13 mm wide), and pan, tilt, roll of the lens in degrees. All three cover 28.0 to 34.0 s and join today's flight before and after.

**State:** first versions, seen by the coordinator as small contact sheets, given to the owner side by side as a small clip. **The owner chose flight 1 on 26 December 2026**, from that small clip. Nobody has compared them at full size.

    python film/assemble/flight_trials/bench.py film/assemble/flight_trials/flight_3.py OUT        # quick preview with a simple petal, needs OpenCV and ffmpeg

The preview needs the finished pictures of the scene without the petal, 960x540, as `bg/00672.jpg` to `bg/00817.jpg` beside `bench.py`. They are in the draft release `frames-1920x1080-final-world`; make them smaller first. `bg/` is not kept in Git.

To see a trial with the real petal: `PETAL_FLIGHT=film/assemble/flight_trials/flight_3.py` before `petal_layer.py` and `assemble.py`.

## The light of the place (`../petal_light.py`, `../petal_light.npy`)
A map of light for every picture from 672 to 817, taken from the finished scene, so that the petal gets the colour of the sky, the sun behind the tower and the haze in front of it. `petal_layer.py` and `assemble.py` on this branch use it. **State: works in first trials, was still being tuned when the work was paused, and was never seen in motion.**

## Go on here
1. Take the chosen flight, `flight_1.py`, into `../petal_flight.py` (`_flight()`), and compare `petal_layer.py` with the one on `work-2026-12-26`: that one holds the repaired release from the blossom and the landing at the church, and has to stay. Only flight and light come from here.
2. Render the petal for 672 to 817 at 1920x1080 and look at it in motion with the scene behind it.
3. Then the rest of the flight, 11.75 to 44.6 s. The camera's answer has to go into the scenes themselves in the end, up to 4 degrees; the turned finished picture is only for trying out.
