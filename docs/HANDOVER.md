# Pick up here

## Clear

**Start with the Directory at the project root.** Play the current film, Clear, with sound. It runs 2:42 at 1080p and 24 fps. Open the One Petal tab in the Video Editing Field Guide for the illustrated plan. Use History for earlier cuts. Follow the [directory checks](studio/WORKFLOW.md#keep-the-front-page-short) when anything moves or changes.

1. Watch the blossom lift at 0:12, the ridge at 0:28 and the water at 0:52. Follow the spoken line across the glass from Manhattan to Las Vegas at 1:06 to 1:13. Watch the spiral at 2:05. All [six former titles](studio/TYPE.md#clear) should be absent.
2. Check the opening and departure against Light. Keep the scale marks, temple location, television picture, heart message, verse and invitation. Listen for the same narration through each transition.
3. Start any rebuild with the [Clear instructions](../film/heart/lettering/README.md#clear), original Journey master and [two repair intervals](../film/heart/clear.json). Compare the [master checks](STATUS.md#clear) before [private delivery](studio/WORKFLOW.md#private-delivery). Release still requires a separate decision.
4. For an exact copy, restore the master or high-rate screening from its own volumes and compare the SHA-256 with the register. For an edit, verify the receipt against the Clear plan before changing a frame. Keep the original receipt with the original cut.
5. The film is ready for private review. Resolve location and likeness, voice use, the television excerpt and source credits before any public release. Nothing is scheduled.

## Work from this repository

`main` holds the newest state of everything. Make a new branch from it for each piece of work. The older scene branches are history.

```bash
git clone https://github.com/lovelaceaml-hub/one-petal && cd one-petal
git checkout -b short-name-of-the-work
python docs/studio/audit.py
```

- **Restoring or changing Clear** needs the private Journey master, its WAV and the assembly kit, not a render. Follow [Restore Clear](studio/SETUP.md#restore-clear).
- **Building one of the early scenes** from source uses the older 1,890-frame clock. Follow [SETUP.md](SETUP.md). The opening needs no download, so it is the best first test.
- **Rendering on GitHub** is not needed for Clear and nothing is scheduled. If a scene has to be rendered again, read [tools/README.md](../tools/README.md) first. A push that changes `tools/render_request.json` starts a render, so leave that file alone otherwise.

## Decisions of the owner that stay

- The film is finished at 1920 by 1080. The 4K render was stopped on 26 December 2026.
- A warm public invitation with few words. The closing verse is 1 John 4:19. The address stays. No time and no website.
- The highest level of detail. See [STANDARD.md](STANDARD.md), also for what never appears in a picture.
- Voices: Nora and Alexander only. "Come and see" is said by Nora.
- The petal flies on flight 1, "Bold near and far": it leads and the camera follows. How it turns and bends (`film/bloom/petal_motion.py`) is approved. It lands by the entrance.
- The six environmental titles of Light stay out of the film.
- Ask before anything that costs money, deletes something or changes who can see something.

## Still open for the owner

- Does the front of the church look right to somebody who knows it? Compare Clear at 1:33 and 2:33.
- Were the voices made under an ElevenLabs plan that allows public use?
- Who approves a public showing, and where is it shown? The television excerpt and the source credits belong to that decision.

## What is not here, and why

- **The film, voices, mixes, masters and stills** are in the owner's private project folder. Start there with its Directory. Anything with voices never goes to GitHub.
- **Scene data and rendered frames** are too large for Git. They are in draft releases that only people with write access see, with a second copy in the private folder.
- Pictures of places used only for comparing are not kept anywhere, because their owners do not allow it.

## Before you push

Run `python tools/public_check.py` and the tests in `python tools/test_kit.py` that touch your change. If you change code that another scene also uses, render one small frame of that scene too. Everything here can be read by everyone.

## Earlier editions

The pick-up steps of Light, Journey, East to West, Morning, Invitation, Daylight and the first 78.75-second cut are in [earlier pick-up guides](studio/archive/HANDOVER-HISTORY.md).
