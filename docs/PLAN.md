# The plan

## Clear

Open the illustrated storyboard in the project Directory. Follow the blossom through the ridge, water and city lights and into the spiral without the six added titles. Let the spoken crossing carry the change of place. Keep the two opening repairs, the church footage, the heart, the verse and the final invitation. The [scene map](studio/SCENES.md) and [recovery plan](../film/heart/clear.json) use frames 0 through 3887 at 24 fps. Review the private 1080p film before changing a shot.

## East to West

This earlier edit introduced the city plates and narration carried forward into Journey and Clear. In the private register, follow the shot code to its example and the corresponding field lesson. The [studio setup](studio/SETUP.md), [frame map](studio/SCENES.md), [sound cues](studio/SOUND.md) and [type settings](studio/TYPE.md) are the working directions. The plans below preserve earlier decisions.

Use the 3D harbor and lake to identify each city. Leave a full pause between the two parts of the spoken crossing. Carry the same pink petal through the window, across the fountains and toward the church. Use real landmark shapes without commercial labels. The television plays the supplied exterior montage silently in the scene. Return through the blossom to the full daytime lot. Keep the foreground sharp and hold one depth setting behind it. See [the approved destination](studio/WORKFLOW.md#private-delivery) before handing off the private files.

## Heart revision

Use the [shot notes](SHOT-NOTES.md) alongside the illustrated plan in the private review folder. For each revision, identify what should hold the eye, the word or beat it belongs to, and the motion to preserve on each side. Save the reference timestamp and a frame from the resulting film in the private guide.

Keep Flight 1 and the existing 1080p film. Follow the Great Wall paving to sand, round a pyramid to reveal Paris, then look down at the Seine and up over the ocean. Reach Liberty Island at twilight and Manhattan at night. Follow the reflection in an office window onto the Strip. Stay over the traffic long enough to see the tower, balloon and fountains before turning for the church. Use the real landmarks without hotel names or logos.

Make the first galaxy appear smoothly. Use the original Blender galaxies. Form a heart at the declaration of love. Return to a daylight church through the gently falling blossom. Fill the lot with modern vehicles. Give the arrivals independent timing and keep them gently out of focus. Finish on the landed flower. Keep the petal, the entrance and the invitation in view. The television plays quietly behind the glass in the same MP4. Use the church exteriors from the supplied introduction. Keep the city cue over Paris. Time the single ocean cue to visible open water. Carry the invitation from the petal to the lit windows and the entrance, then complete the spoken thought over the spiral.

The 162-second length, the precise scene timings and the choice of landing place are editorial decisions. See [the revised clock](../film/heart/HANDOFF.md).

## Daylight revision

The owner requested 1920x1080, a slower journey with speech timed to the visible terrain, a smoother pullback through the galaxies to the whole sphere, and a daylight return to the church with parked cars and people entering. Retain the blossom and bring the daylight entrance into focus through it. This last shot is the exception to the earlier people restriction. Keep the figures anonymous.

The revised edit runs 120 seconds at 24 fps. The length, shot timings and number of walkers are editorial choices. Use [the current timing](../film/recut/timing.py), [the space camera](../film/recut/space/flight_curve.py) and [the revision notes](../film/recut/HANDOFF.md). The alignment of the original 78.75 second scenes in `film/spec.py` still controls source sampling. Use the original voice choices for the private review.

## Source plan

The owner chose the original plan on 25 December 2026 and changed the target to 1920x1080 on 26 December. The shot times and camera table below describe the source edit.

### Original direction
- One unbroken zoom without a cut: an atom in a cherry blossom, the New Jerusalem Pangyo Temple in South Korea, a low flight past landmarks, the Las Vegas Strip, the World Mission Society Church of God in Las Vegas, out past the observable universe, back into the blossom, the name of the church.
- A warm public invitation with few words. The church in Las Vegas is the center of it: "this is where the true invitation is".
- The petal lands by the entrance of the church.
- The church looks as it does today.
- The end card has three lines: the name of the church, 6720 W Sahara Ave, Las Vegas, and "We love because he first loved us." 1 Jn 4:19. No time and no website.
- The highest possible level of detail, in every scene. See [STANDARD.md](STANDARD.md).
- Voices: Nora and Alexander only. One of them alone says "Come and see". The lines and the cast are in `film/music/VOICEOVER.md`.
- Prepare four finished 1080p stills (temple, Strip, church, final blossom) and moving chapters with sound. The owner approved finishing the private 1080p film on 26 December.
- Build the galaxies directly in Blender. Keep the camera path and the timing of the return to the blossom. Do not use telescope photographs or extend the ending.
- Rendering uses cloud machines, up to 40 at GitHub at a time. The own computer of the owner is not used.
- The coordinator merges (25 December 2026). Everything that is learned is written down here.

## Source format
1920x1080, 24 frames per second, 1890 frames, 78.75 s. 64 beats per minute, 21 bars of 3.75 s, D major. The finished film is 10 bit HEVC, with a H.264 copy for places that need it.

## Shot boundaries (seconds)
0, 3.75, 7.5, 11.25, 15, 20.25, 22.5, 25.25, 28, 31, 33.75, 37.5, 45, 52.5, 57, 60, 62.5, 66.25, 69.75, 74, 78.75

## Text timing (seconds)
| Text | In | Out |
|---|---|---|
| Love made this. | 0.2 | 3.6 |
| New Jerusalem Pangyo Temple, South Korea | 15.1 | 17.9 |
| Love travels far. | 18.2 | 21.2 |
| Las Vegas | 34.0 | 37.0 |
| You are invited. | 47.6 | 52.1 |
| 6720 W Sahara Ave, Las Vegas | 48.6 | 52.1 |
| God is love. | 67.75 | 70.95 |
| End card, all lines together | 73.5 | 78.75 |

Scale bars: 1 NANOMETER, 10 MICROMETERS, 1 CENTIMETER, 10 METERS (temple only), 10,000 KILOMETERS, 100,000 LIGHT YEARS. Bring each in at 800 px or less and remove it near 120 px. No bar during the flight, at the church or after the galaxy. Labels at least 40 px, main lines at least 60 px, 8 percent in from the edges.

## Pull-out curve (time, log10 of frame width in meters), monotone cubic
45 1.380, 52.5 1.146, 53.4 1.55, 54.3 2.75, 56.25 5.7, 57.3 7.25, 58.5 7.65, 59.5 9.5, 60.65 12.1, 61.65 13.15, 62.75 15.9, 64.3 20.1, 64.9 21.2, 66.1 21.6, 67.05 23.5, 67.85 25.1, 68.75 26.5, 69.75 27.3

Computed peak: 1.32 times per frame. Whole Earth 1.17 s, whole galaxy 1.04 s.

## Places
- Temple 37.3839 N, 127.1087 E. Curved front about 53 m wide, facing about 28 degrees. Seven floors above ground. Height is an estimate, solved from the official photo. Light at 07:00 to 07:30 local, sun 10 to 16 degrees up.
- Church 36.14498 N, 115.23897 W, front faces south. Main box 44.2 x 32.6 m, about 5.8 m high. Entrance tower 18 ft wide, projecting 8 ft, starting 48 ft from the west corner. Porch 17 x 8 ft on each side. Entrance center about 14 m west and 14 m south of building center.
- The church sits 7.33 km due west of Sahara Ave at Las Vegas Blvd.
- Enter Las Vegas from the southeast over a ridge, heading about 320 degrees, then bend about 50 degrees left. The turn from the canyon happens in dark desert.
- Arrival: one curve of about 1.2 km radius, lens aimed at the entrance early. Frame width 24 m easing to 14 m during the hold.
- Sky for the pull-out: 11 April 2027 07:00 UTC. Church scene: evening of Saturday 10 April 2027, sun 4 to 6 degrees down.

## Still open for the owner
- Nora or Alexander for "Come and see". Nora is in the mix now.
- Whether the front of the church looks right.
- Whether the plan at ElevenLabs allows public use of the voices.
