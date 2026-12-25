# Where the film stands

Last change: 25 December 2026, about 21:45 UTC, by the coordinator.

| Part | Time | State |
| --- | --- | --- |
| Atoms to petal skin | 0 to 9.5 s | Brought in with [pull request 8](https://github.com/lovelaceaml-hub/one-petal/pull/8). All 228 frames rendered at 960x540 as a motion test, clip handed to the owner. Not seen in motion at 4K yet |
| Blossom | 8.9 to 13 s | First moving clip made and reviewed. In repair |
| Pangyo Temple | 13 to 22.9 s | In repair after the first review (`scene-temple`) |
| Great Wall and Giza | 22.1 to 28 s | In repair after its review |
| Paris, ocean, Grand Canyon | 28 to 34.1 s | Brought in with [pull request 4](https://github.com/lovelaceaml-hub/one-petal/pull/4). HD clip handed to the owner. Sharper canyon walls wait in [pull request 11](https://github.com/lovelaceaml-hub/one-petal/pull/11), frames 742 to 818 are to be rendered again and checked for flicker |
| Las Vegas from the air | 33.4 to 41.8 s | In repair after the second review (`scene-strip`) |
| Church | 41.8 to 54.9 s | First moving clip made. In repair after its review |
| Out to the edge of the universe | 54.1 to 71.6 s | Built. Its data has to be uploaded once when it is final (about 5 GB) |
| Ending | 70.9 to 78.75 s | First moving clip made and reviewed. In repair |
| Petal, words, scale bars, joining | whole film | Works, also in 10 bit. The owner found the petal too stiff. A new motion that bends, swings and turns over is on branch `petal-motion`, a trial over Paris is rendering. Release and landing are in repair and will be joined with it |
| Sound | whole film | Music and both voices are mixed. Nobody has judged the voices by ear except the owner |
| Media for the owner | | First package handed over on 25 December 2026: 4 clips, 24 stills, previews, sound. The coordinator copies media into the private folder in Google Drive. One part of the first package is there, the rest waits for its download |
| Rendering on GitHub | | Works with up to 40 machines. Small runs only |

## Next
1. Show the owner the petal in its new motion, then bring it into the whole flight.
2. Look at the new canyon walls in motion. Bring in the temple and the Strip when each is ready, and check their joins.
3. Render the blossom, church and ending clips again after their repairs.
4. Show the owner four finished 4K stills, then clips with sound.
5. The final film, after a yes of the owner. It is planned at about 202 machine hours at 4K, an estimate that already holds the measured times of the opening, and needs the answer of GitHub Support first.

## Known faults across scenes
- The light dips shortly between 41.5 and 41.8 s, where the city meets the church. The church should start a little brighter.
- The petal lies over the Eiffel Tower between about 29.5 and 30.0 s. The new motion moves it to the left there, not checked yet. Turning the camera does not help, see `film/world/pc/HANDOFF.md`.

Questions for the owner are at the end of [PLAN.md](PLAN.md).
