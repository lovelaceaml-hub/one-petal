# Rendering the film on GitHub's free machines

**Current cut.** [Restore Clear](../film/heart/lettering/README.md#clear) from Journey with [two repair ranges](../film/heart/clear.json). This uses the [3,888-frame clock](../film/heart/edit.py) and requires no render request. Its seven chapter files are viewing excerpts. The original six-part join and the render tests below use earlier timelines.

New clips, contact sheets and credit files in draft releases include a run and attempt number such as `.r1234-1`. Files with the same name are refused in a clips release. Every upload checks that the release is still a draft. The kit also preserves frames and data on a filename clash, accepting a retry only when all bytes match. A change of camera motion invalidates the scene and petal frames, while the keys for reusable source data stay separate.


## Owner review on 26 December 2026

The owner requested a 40-machine test of the renderer at full quality. The separate manual input `native_review` only accepts an owner dispatch from a working branch, on the public project, for all scenes at 1920x1080 with final settings, every frame, using matching code. It stops if the plan exceeds 90 machine hours. It stores only layers in draft releases. It cannot invoke the join or attest to a Support decision. No voices enter the workflow. An ordinary push cannot select this mode. Keep the review private. The finished film needs a separate yes after the review.

The planner checks the request before it can add a file to a draft. For the opening and city it looks for matching final images already saved at twice the width and height. It verifies their archive digests, reduces them once with Lanczos and checks the 1080p images. Existing 1080p images are kept. The planner then assigns only missing frames to the workers. Earlier movies and the original files stay in place.

### Checking the native test

The petal is almost one third of the width of the picture at release. The earlier 4K close-up used six tiles. The current plan uses the area of the 1080p window. During the handoff at 294 to 305, the flower camera and the flying camera each have work to finish before the first combined PNG appears. In a native job containing any of 270 to 305, allow at least 120 minutes for a new PNG and store each completed picture immediately. The total job limit stays at 320 minutes. These settings apply when the plan is made. A plan already running uses its original settings.

The scene jobs feed one light measurement job. At 1920x1080 it uses 40 by 40 source pixels per light sample. In each of the two dissolves it combines the scene pictures exactly where the compositor does. A checksum ties the light table to every petal worker. The table stays in draft storage. The petal key includes the three background keys and the measurement code.

On retry, an existing matching light table is read back and verified against its stored checksum and the list of 741 frames. A damaged table stops the test. The kit keeps temporary download links out of error reports. The release and shutter checks run before making blossom data, with the same Blender packages as the scene.

The space scene can have more than 300 frames on one machine. After unpacking its data, the worker checks the free bytes and leaves room for an archive and the compiler. If needed it renders fewer pictures at once inside that same job. It stores finished pictures before continuing, with the original camera, sampling and resolution. A light table with a blank measurement is rejected on a retry, just as on the first measurement.

For private review, set `NATIVE_REVIEW=true` before looking up the matching frame keys. Check the light table with `SIZE=1920x1080 python tools/native_light.py get` and the digest from the measurement job, set `ONE_PETAL_LIGHT` to that file, then use `tools/check_frames.py` on the local frames and `film/assemble/assemble.py --strict` at 1920x1080. Missing layers and resizing are errors in strict mode. Keep the private sound mix outside the project.

### Saving the flight review

After inspecting 672 to 817 and then the entire flight, an owner can use the separate manual input `flight_clip` with `all`, `282-1070`, step 1, `1920x1080`, `final` and `same` on the review branch. Leave all other switches off. This uses one worker. The planner and all rendering jobs stay off. The clip stops at frame 1070. Only the 10 bit clip and its credits go into a draft. Its audio is the matching lossless excerpt of the score in this repository. A missing camera, a different archive checksum or a missing light table stops the check. Leave the original scene archives untouched.

## Default for all other large runs

**Ask GitHub Support before a large run under the ordinary policy.** One final 4K render takes between about 180 and 500 machine hours, not measured on GitHub yet. Whether that is allowed is a gray area. The [terms](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features#actions) allow the free machines only for work on the software project in the repository, forbid a burden out of proportion to its benefit, and name no number. They also say that Actions may only be used to develop and test your applications, and that excessive use in a public repository can take the free machines away from your whole account. The penalty can fall on the whole account, not only on this repository: GitHub may stop jobs, take the machines away, disable the repository, and in some cases suspend or close the account.

On 25 December 2026 the owner asked for up to 40 machines at a time. That makes a run faster. It does not make the total work smaller, so the line for the total work below stays. How many machines GitHub really gives at a time depends on the plan of the account; the others wait in line.

The 6 hours are our own line, not a number from GitHub, and a smaller run is not promised to be allowed either. The workflow holds to it: a run that is planned for more than 6 machine hours, making the scene data included, stops before any machine renders, unless the person who starts it ticks "GitHub Support has agreed to this load". It looks at one run at a time. Cutting a large render into small runs to stay under the line would be the same load without the yes.

The film is cut into parts. Up to 40 machines render frames at the same time and store them, a few to a file. A last machine joins them into a clip with the music. Nothing starts by itself. Machines of the standard kind are free only while the repository is public. In a private repository the render does not start.

Who can see what: the code, the names in the commits, the plan and the logs of every run are open to everyone. Frames, clips, contact sheets and the prepared scene data go only into draft releases, which people who can write to the repository see. There is one for each part (`frames-SIZE-QUALITY-PART`), one for the clips (`clips-SIZE-QUALITY`) and one for the data (`scene-data`). Pressing "Publish release" on a draft opens it to everyone.

The voices never go into Git or onto GitHub: not the recordings, not a mix that holds them, and not a film made with one. To make sure of that, no film and no sound at all goes in, except the score and the sound of the hall. The clips made here have the music alone. The voices come in at home, see "The voices" below.

## What to ask GitHub Support
Send this, and wait for the answer before any run of more than 6 planned machine hours. A draft of the whole film at 1920x1080 already takes about 17.

> We make a film of 78.75 seconds entirely with the code in one public repository. We would like to render it with GitHub Actions on standard Linux runners of the free kind. Your terms say that Actions is for developing and testing applications, and that excessive use can be restricted, so we ask first. One final render would take between about 180 and 500 machine hours, not measured on GitHub yet, on up to 40 machines at a time, spread over about a day. We expect to need it once, and at most a few times. The workflow starts only by hand. Frames go into draft releases of the same repository, an estimated 20 to 30 GB, and are deleted when the film is approved. Do your terms allow this use, and is there a limit we should stay under?

The first look at full size (about 5 machine hours) gives real times. If they lie far from this estimate, tell Support the new number.

## Before every push
The public repository exists and has its first commit. The project folder is not a Git folder, and it holds much that must stay at home. So never start a new history there with `git init`. Work in a clone, and let Git bring over what `.gitignore` lets through:

```
git clone https://github.com/OWNER/REPOSITORY one-petal-public && cd one-petal-public     # once
git config user.name "One Petal"            # once. Every commit shows this name to everyone
git config user.email NOREPLY-ADDRESS       # once. The one that GitHub shows under Settings, Emails. It ends in users.noreply.github.com

git pull                                    # from here on, every time
git rm -rfq .                               # empties the clone, so that nothing old stays behind
git --work-tree=PROJECT-FOLDER add -A       # takes the files from the project folder
git restore .                               # and puts them here
bash tools/setup_cloud.sh plan              # once, with Python 3.13: installs numpy and three more packages, best in a Python environment of its own
git status                                  # read what is new, changed and gone
git commit -m "What changed, in one line"
PRIVATE_WORDS='a name|another name' python tools/public_check.py
python tools/data.py check bloom world vegas
git push                                    # only after both checks. After a push it is too late
```

Push only when the first check says 0 problems **and** someone has read its lists "FOR A PERSON TO LOOK AT". If something is wrong, `git reset --soft origin/main` takes back the commit that is not pushed yet. Put it right in the project folder and go on at `git rm`.

What the first check does:
- It reads the files, also those inside zip, npz, gz, bz2, xz and tar, what is staged, every earlier commit, the commit texts, and the names in them. A packed file that it cannot open is marked in its list.
- Every picture, archive and other file that is not text needs a line in `film/assets/SOURCES.csv`.
- Every film and every sound is a problem, whatever it is called and whatever `SOURCES.csv` says, except `film/music/score.wav` and `film/music/voice/hall.wav`. What is in these two it cannot hear. That is why they are on the list for a person, and why each must match the sha256 in its line of `SOURCES.csv`: put a new number there only after listening.
- Links to a work session or chat and names of assistants are a problem in a file, in its name, and in the text inside a picture. In commits, and in the names of branches and tags, they are listed and counted in the last line, but do not count as problems: whether they stay is the owner's decision. The owner has accepted the attribution lines in commits.

What a later commit takes out stays in the history and is published with it. In a repository that was never pushed, deleting the folder `.git` and starting again takes it out. After a push it no longer does: whoever has a copy keeps it. A key that was pushed once must be replaced where it was made.

GitHub repeats these checks on one machine at every push, which takes a few minutes. In a private repository those minutes count against the monthly allowance.

## Before the first render
1. In the repository settings, under Actions: require approval for all outside contributors, and allow only actions pinned to a full commit id. Turning pull requests off, or limiting them to collaborators, is the stricter choice.
2. The free machines cannot make the data of the part "cosmos": it needs more disk than GitHub promises. So this is done once in the project folder, where `film/cosmos/data` lies. Sign in with `gh auth login`, then run this there. CLONE is the folder of the clone from above: the kit asks Git which files belong to the film.
   ```
   GIT_DIR=CLONE/.git GIT_WORK_TREE=. GH_REPO=OWNER/REPOSITORY PRIVATE_WORDS='a name|another name' python tools/data.py prepare cosmos
   ```
   It writes `tools/cosmos.pack.json`, which has to go into the next push, and it uploads about 5 GB. It renders 18 tiny pictures first and stores nothing if one is wrong, if a file is not on the list in `data.py`, has no line in `film/assets/SOURCES.csv`, or holds something private. Until this is done, leave out "cosmos" and "all". Every other part gets its data by itself, from public addresses. Each file has a checksum, except the snow ridge height map, which a public survey server cuts out anew each time.

## A test render
Actions, Render, Run workflow. The settings already there render a few small frames of one part. For a look at the whole film choose section `all`, step `48`, size `960x540`, quality `draft`. The page of the run shows the plan and the time it should take. The very first run also makes the scene data, and the page names that time separately. The clip and small contact sheets are in the draft release `clips-960x540-draft`. In a clip of one part, plain purple means that the neighbouring part has no frame there yet, which is normal where two parts melt together.

## Full-size planning for older tests

These limits apply to the earlier 4K path. See the [current delivery instructions](../docs/studio/WORKFLOW.md#private-delivery) for the 1080p film.

1. Check the displayed estimate, including setup, before any request. A simulated full-size sample every 48 frames with fresh data now exceeds six machine hours with the new Cycles pass. The automatic test checks both sides of this boundary. The church camera renders directly today. Earlier versions also need four clean views of the building.
2. When GitHub Support has said yes: choose `all`, step `1`, size `3840x2160`, quality `final`, tick "GitHub Support has agreed to this load", and tick "full size film" if the 4K film should be joined too. The join at full size stops while a license in `film/assets/SOURCES.csv` still holds a remark with the word "confirm", except for the voices, which are not in it. Frames that were already made by the same code are not made again. 37 of the 2993 pictures lie outside the fades and are never shown. They cost about 2 machine hours and are kept as a reserve in case a fade is moved.
3. When the film is approved, save it and `CREDITS.txt` somewhere else and delete the drafts whose names begin with `frames-`. They hold the lossless frames, an estimated 20 to 30 GB. Before the film is shown in public, settle the credits, see below.

## The voices
They come in at home, in two steps. Both need ffmpeg and Python with the packages in `tools/lock/pictures.txt`. The first also needs the package soundfile and the recordings in `film/music/voice/original`, which only the owner has.

```
python -m pip install soundfile
python film/music/voice/mix.py together --out FOLDER                                     # writes FOLDER/mix_together.wav, in about 10 seconds
python tools/add_sound.py film.3840x2160.10bit.mp4 FOLDER/mix_together.wav one-petal.mp4       # the clip comes from the draft release
```

The mix holds the score too, so make it again when `score.wav` changes. An MP3 of it works as well, but sounds a little worse.

At final quality the join makes each clip twice. `film.SIZE.10bit.mp4` (HEVC) has four times finer color steps, so smooth dark places stay smooth: keep and upload this one. `film.SIZE.mp4` (H.264) plays everywhere. Fine grain dissolves the rings that 8 bits would draw there.

`add_sound.py` copies the picture as it is, without encoding it again. It counts the pictures and the sound that really arrive, and stops if the clip did not come down complete or if both are not equally long. It writes `one-petal.CREDITS.txt`, where the voices are named: this one belongs to the film with voices. It also names every question that is still open in `film/assets/SOURCES.csv`, for example whether the plan for the voices covers public use. Settle it before the film is shown in public. `.gitignore` hides the mix and every film, and `public_check.py` calls them a problem if they get into Git anyway.

## Finishing a 1080p film from checked chapters

**Original 78.75-second edition only.** The following join ends at frame 1889. For Clear, restore the private 10-bit master or use the [current recovery steps](../film/heart/lettering/README.md#clear).

Run this step only on the private computer after approval. Keep every media path outside the repository. Give the chapters in order. Each must have closed groups of pictures, 24 frames per second, a 24000 Hz video clock, 10 bit HEVC tagged hvc1 with BT.709 colour and its exact share of the 48 kHz stereo mix in 24 bit ALAC.

```
python tools/finish.py --mix MIX.wav --out FILM.mp4 CHAPTER1.mp4 CHAPTER2.mp4 CHAPTER3.mp4 CHAPTER4.mp4 CHAPTER5.mp4 CHAPTER6.mp4
```

The chapter ranges in this edit are 0 to 267, 268 to 532, 533 to 894, 895 to 1337, 1338 to 1719 and 1720 to 1889, inclusive. The command also accepts shorter sections on the same clock. To keep the picture unchanged it copies the compressed video and encodes one continuous lossless soundtrack from the original 24 bit WAV. It verifies each chapter against the corresponding samples, checks the order and display time of all 1,890 pictures, compares all 3,780,000 stereo samples and decodes the result. It refuses an existing destination. The command has no upload step and refuses to run in Actions.

Use `python tools/test_kit.py finish` for a check with small synthetic inputs. Keep the credits with the master and read the section below before any public screening.

## The credits

The current space scene uses [original Blender models](../film/cosmos/HANDOFF.md). The standard source list omits the 37 historical telescope images. Keep the remaining credits with the video, including the geographic data, astronomical catalogue, other source material and any voices in the mix. Their original details remain in the source ledger. The last blossom and the verse keep their original length. Check the voice plan before any public use.

### Earlier photographic studies

Older space studies use pictures from [ESO](https://www.eso.org/public/outreach/copyright/), [ESA/Hubble](https://esahubble.org/copyright/) and NOIRLab. Keep those studies separate. Their original credit requirements, including visible attribution, still apply to those versions. Use `tools/add_sound.py --earlier-galaxies` with the usual three paths to recover that credit list. Do not use an older galaxy study as a current master.

## Render missing frames again
Start the workflow again with the same choices. It looks at what is stored and renders only the rest. A frame that stops its program, or that brings nothing for a long time, is set aside, tried once more, and named at the end of the job; the frames behind it are still made. A stored file that is damaged is named by the last step, renamed to `damaged...`, and its bad frames are rendered at the next start.

After a change to a scene, its scans, its fonts or the versions in `lock/` the old frames no longer count, and the machines make new scene data. To keep the old frames anyway, for example after a change that cannot be seen, choose keep `any`. To render some frames again without a change, delete their files in the draft release first: the file name says section, code, first and last frame. The compiler and a few fonts come from the system without a version of ours. If they change, nothing notices.

GitHub allows 1000 files in one release. A part needs at most about 340 for each version of its code, so after the second or third version the plan may stop. It then prints one command that deletes the files of older code and leaves the others alone.

GitHub answers 1000 requests an hour for one repository. When they are used up, a step says so and waits for the next hour. A transfer that gets no answer is stopped and tried again.

## At home

The hosted join check first looks for FFprobe and the FFmpeg encoders libx264, libx265, alac and aac. When any are missing, setup installs FFmpeg and limits network waits per attempt. The system and Python installation steps log separately. The pinned Python package hashes and the local setup remain the same.
Set `ONE_PETAL_STORE` to a folder and the same programs use that folder in place of GitHub. They need a Git checkout, that is the clone, and changes count before they are committed. In the project folder put `GIT_DIR=CLONE/.git GIT_WORK_TREE=.` before each command, as above. `setup_cloud.sh` installs system packages, so use it on Ubuntu 24.04 or in a container; `--list` only shows them. Five small frames, from nothing to the clip:

```
bash tools/setup_cloud.sh micro
bash tools/setup_cloud.sh join
export ONE_PETAL_STORE=/tmp/store SECTION=micro RANGE=100-104 STEP=1 SIZE=480x270 QUALITY=draft
python tools/plan.py
RUNS=100-104/1 python tools/job.py render
python tools/job.py join
```

Every other part needs its scene data once, before `job.py render`: `python tools/data.py get bloom` (or `world`, `vegas`; the plan names it). This loads and builds for a while.

Ctrl-C ends `job.py`, `data.py` and `add_sound.py` together with every program they have started. Frames that are stored stay. Those made since the last stored file are lost, usually less than half an hour of work.

| Program | What it does |
| --- | --- |
| `setup_cloud.sh SECTION` | installs what one part needs. `lock/` names every Python package with version and sha256 |
| `data.py check, get, prepare` | loads, checks, makes and stores the scene data. `sources.csv` lists addresses and checksums |
| `plan.py` | shares the frames out by measured time (`timings.csv`). `--prove` shows that every frame is covered once |
| `job.py render, join` | the work of one machine |
| `add_sound.py` | puts the finished mix with the voices under the finished film, at home |
| `check_frames.py` | finds frames that are missing, damaged, black or the wrong size |
| `public_check.py` | looks for private or too large files, films and sounds, missing credits, texts and names before a push |
| `gitignore.txt` | the finished `.gitignore` of the project |
| `test_kit.py` | tests the kit itself: slow machines, a full release, bad frames, a sudden stop, damaged files, a used up hour, planted private data, films and voices, packed files, a missing font, the credits, and the 10 bit film. It runs in the clone |

### Retimed camera test

See the [daylight camera notes](../film/recut/HANDOFF.md) for the optional 1080p crossing pass. It samples the original 3D sets at the new presentation times. It does not start an assembly or replace the world layers.
