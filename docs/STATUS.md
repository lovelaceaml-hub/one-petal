# Where the film stands

**Paused on 26 December 2026.** This page shows the state of `main` before the pause. The newest state, what is open and how to go on: [HANDOVER.md on the branch `work-2026-12-26`](https://github.com/lovelaceaml-hub/one-petal/blob/work-2026-12-26/docs/HANDOVER.md).

Last change: 25 December 2026, about 22:35 UTC, by the coordinator.

| Part | Time | State |
| --- | --- | --- |
| Atoms to petal skin | 0 to 9.5 s | Brought in with [pull request 8](https://github.com/lovelaceaml-hub/one-petal/pull/8). All 228 frames rendered at 960x540 as a motion test, clip handed to the owner. Not seen in motion at 4K yet |
| Blossom | 8.9 to 13 s | First moving clip made and reviewed. In repair |
| Pangyo Temple | 13 to 22.9 s | In repair after the first review (`scene-temple`) |
| Great Wall and Giza | 22.1 to 28 s | In repair after its review |
| Paris, ocean, Grand Canyon | 28 to 34.1 s | Brought in with [pull request 4](https://github.com/lovelaceaml-hub/one-petal/pull/4) and [pull request 11](https://github.com/lovelaceaml-hub/one-petal/pull/11). The sharper canyon walls are rendered in HD and no single frame stands out. The ocean is on screen for four frames only and the clouds around it flicker: to be repaired |
| Las Vegas from the air | 33.4 to 41.8 s | In repair after the second review (`scene-strip`) |
| Church | 41.8 to 54.9 s | First moving clip made. In repair after its review |
| Out to the edge of the universe | 54.1 to 71.6 s | Built. Its data has to be uploaded once when it is final (about 5 GB) |
| Ending | 70.9 to 78.75 s | First moving clip made and reviewed. In repair |
| Petal, words, scale bars, joining | whole film | Works, also in 10 bit. The owner found the petal too stiff. The new motion (branch `petal-motion`) bends, swings and turns over. An HD clip from Paris to the canyon is handed to the owner, no answer yet. The values are joined with the repaired release and landing, which are still being checked |
| Sound | whole film | Music and both voices are mixed. Nobody has judged the voices by ear except the owner |
| Media for the owner | | First package handed over on 25 December 2026: 4 clips, 24 stills, previews, sound. The coordinator copies media into the private folder in Google Drive. One part of the first package is there, the rest waits for its download |
| Rendering on GitHub | | Works with up to 40 machines. Small runs only |

## Next
1. After the answer of the owner, bring the new motion of the petal into the whole flight.
2. Repair the clouds around the ocean (30.4 to 31.2 s). The owner chooses between a sharp canyon and one with a little blur. Bring in the temple and the Strip when each is ready, and check their joins.
3. Render the blossom, church and ending clips again after their repairs.
4. Show the owner four finished 4K stills, then clips with sound.
5. The final film, after a yes of the owner. It is planned at about 202 machine hours at 4K, an estimate that already holds the measured times of the opening, and needs the answer of GitHub Support first.

## Known faults across scenes
- The light dips shortly between 41.5 and 41.8 s, where the city meets the church. Decided: the church starts at the light of the city and only gets brighter. Calculated, not rendered yet.
- From 30.4 to 31.2 s the picture goes dark, bright, dark, bright, dark, partly within one frame.
- Between frames 245 and 246 the fine veins of the petal switch from crisp to soft. They should fade.

Questions for the owner are at the end of [PLAN.md](PLAN.md).
