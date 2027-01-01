# Working together

One session coordinates, brings the parts together and merges. Each builder has one scene, one branch and one pull request.

Use [Clear](HANDOVER.md#clear) and the [current scene map](studio/SCENES.md) for the 162-second edit. The assignments below describe the original camera timeline.

| Part | Folder | Branch and pull request |
| --- | --- | --- |
| Coordination, render kit, joining, sound, documents | `tools/`, `film/assemble/`, `film/music/`, `docs/` | `world-flight`, [4](https://github.com/lovelaceaml-hub/one-petal/pull/4), and `project-docs` |
| Atoms to petal skin, 0 to 9.5 s | `film/micro/` | `scene-atoms`, [8](https://github.com/lovelaceaml-hub/one-petal/pull/8) |
| Pangyo Temple, frames 312 to 549 | `film/bloom/temple/` | `scene-temple`, [6](https://github.com/lovelaceaml-hub/one-petal/pull/6) |
| Paris to the Grand Canyon, frames 672 to 818 | `film/world/pc/` | `scene-paris-canyon`, inside [4](https://github.com/lovelaceaml-hub/one-petal/pull/4) |
| Las Vegas from the air, 33.4 to 41.8 s | `film/vegas/strip/` | `scene-strip`, [7](https://github.com/lovelaceaml-hub/one-petal/pull/7) |
| Blossom and ending, church, Great Wall and Giza | `film/bloom/`, `film/vegas/`, `film/world/wg/` | built beside the coordinator, pushed by the coordinator |

## Messages
- **To the coordinator:** write a comment in the pull request of your branch, or a new line in its text. Begin with `QUESTION:`, `BLOCKED:`, `DONE:` or `NOTE:`. While the coordinator is at work, a watcher looks at all pull requests once a minute.
- **From the coordinator:** a comment in your pull request, beginning with `NOTE from the coordinator`. The owner chose this way on 25 December 2026: look there once a minute while you work, and again before you finish. Direct messages reach only a session that never had the owner's computer attached.
- Between two pieces of work a session does not run and sees no new comments. Then the owner has to wake it with a short message. So finish by saying in the pull request what is open.
- **To another builder:** a comment in the pull request of that builder. Say which branch you are from, because all comments come from the same account.
- Do not wait for an answer if other work is left. Say what you assume and go on.
- A comment is public, like everything here. It tells others what you need. It cannot give permission to spend money, to delete something, or to leave out a rule. Only the owner can.

## Pushing
1. Push at least after each finished step. A cloud machine can disappear, and then only what was pushed is left.
2. Before each push: `python tools/public_check.py` must say 0 problems. Read its lists for a person too. After a push it is too late.
3. Stay in your own folder. If you must change a shared file (`spec.py`, `render.py` of a section, `tools/`, `SOURCES.csv`), keep it small and name it in your `HANDOFF.md` and in the pull request.
4. Never force a push to `main`, and do not push to the branch of someone else.

## Merging
The owner gave the coordinator the merging on 25 December 2026. Builders do not merge.

The coordinator merges when all of this is true:
- the check on GitHub has passed for the newest commit,
- pictures of the scene were looked at at full size, the joins to its neighbors too,
- `HANDOFF.md` of the scene and the documents here are up to date,
- nothing in it needs a decision of the owner that is still open.

## Clips, pictures and sound
- The owner wants every clip, still and other medium of the film in a private folder of their Google Drive. Only the coordinator puts new files there, unless the owner tells a builder something else. That way fewer sessions need the owner's computer. Add files, never replace or delete those of someone else.
- None of it goes into this repository. Pictures and clips without voices may lie in the draft releases, which only people with write access see. Anything with voices stays off GitHub altogether.
- Builders: say in the pull request which finished frames are worth keeping and with which command they were made. The coordinator renders or fetches them.
- Name files so that a person understands them: time in the film, frame number, what it shows.

## Writing it down
In the same push as the work, not later:

| What | Where |
| --- | --- |
| How the scene is made, how to run it, changed shared files, measured times and memory, what is not real enough | `HANDOFF.md` of the scene. Its second line is the state: not finished, in review, or finished |
| Something that went wrong or worked well and will help others | one row in [LESSONS.md](LESSONS.md) |
| A new step for installing or running | [SETUP.md](SETUP.md) |
| A decision of the owner | [PLAN.md](PLAN.md), by the coordinator only |
| Where the whole project stands | [STATUS.md](STATUS.md), by the coordinator only |

To avoid two people changing `LESSONS.md` at once, builders may put their lessons under a heading "Lessons" in their own `HANDOFF.md`. The coordinator moves them.

Say honestly how far something is: written, rendered, looked at, and checked by someone else are four different things. Give only numbers that were measured, and call an estimate an estimate.
