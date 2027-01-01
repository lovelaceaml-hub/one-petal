# Trial flights of the petal, near and far

The film uses Flight 1. The first 146-frame review, the full 789-frame flight and the score-only check are complete. See [the final measurements](../../../docs/STATUS.md).

## Original trials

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

## The chosen flight

On the review branch, `../petal_flight.py` uses flight 1 by default. The camera turns before rendering the scene. There is no trial crop or enlargement in the film. The two ends keep the original takeoff and landing.

The table `../petal_light.npy` covers frames 530 to 817. Each row stores 48 by 27 samples of light, the sun, the light that gets past foreground beams and a cloud estimate. The ocean uses its own sunset clock. The shadow turns gradually when entering and leaving cloud. Use `--tracked` when rebuilding the table from pictures that already include the camera response.

The owner asked for native 4K throughout. `../journey.py` keeps this trial unchanged. Before and after the trial it reads the other three camera paths, follows acceleration and turning with the same spring and meets the original motion at the release and landing. `tools/native_light.py` meters the actual native pictures, and keeps the table separate from the trial. Inspect every frame of the resulting 4K clips.
