# What we learned

Newest first within each part. One row each: what happened, why, what helps.

## Pictures
| What happened | Why | What helps |
| --- | --- | --- |
| Moving toward the TV hid the doorway and pulled attention away from the invitation | The larger camera move and a bright picture competed with the lettering | Keep the entrance camera, dim the display and project the four corners against both faces of the window posts on all 240 frames |
| The stucco arches bent on two frames as the porch lamps switched on | The motion estimate followed a moving edge of light across stationary masonry | Reproject both neighbouring camera views onto the facade and the back of the porch, then interpolate their light inside the affected arch |
| The city looked generic under rows of invented glowing signs | Large rectangles hid the building outlines and the water | Block the shot against the actual road survey. Keep the tower and balloon in frame through the spoken destination, then bank over the lake |
| A pyramid corner ran across the picture in a few exposures | The camera passed very close to the masonry | Track the width of the visible stone courses and ease the clock at their fastest point |
| The river went nearly dark on the way to the sea | Looking straight down removed the visible reflection of the sky | Carry the wave detail through the tilt with a narrow, moving reflection in world coordinates |
| The sea cue sounded while land was still visible | A single recording covered two short views | Give each noun a place in the edit and watch its whole syllable over the intended landscape, including both cloud banks |
| The camera lurched on the way out of the spiral | A short interval contained a sharp change of speed in log distance | Match both endpoint velocities, check acceleration over the whole interval and compare projected movement to the curve |
| The near ridge briefly lost its shape | The unlit surface passed the lens at dusk | Project the original elevation samples into the scene before the petal and measure the result through the transition |
| Two computers disconnected on the same six-frame interval | The shadow margin covers far more surface samples than the camera sees when it first touches the cuticle | Estimate the whole grid. Keep every height, evaluate material bytes only at ray hits, and compare the two shadow trees before rendering. |
| A star changed six frames before the spiral appeared | The previous disc modulated the light of the nearer stars | Check the whole exposure interval. For this shot, replace 1509 to 1629 and compare 1508 and 1630 with independent renders. |
| The shadow moved a few pixels between different jobs rendering the same time | The editor preference did not set interpolation on keys inserted by Python | Set the stored curves to linear and compare shutter samples of isolated frames with the full batch. |
| The flower setup stopped before the release | The moving shadow starts while the petal is attached, before any separate screen layer exists | Use the flower position until the lift starts. Test the actual world pose at every quarter frame across the release before building the flower. |
| Faint rings on dark backgrounds in the finished clip | 8 bit video cannot hold slow changes from dark to darker. The rendered pictures were smooth | The film is written as 10 bit HEVC from unrounded pictures. The H.264 copy gets fine grain, a different one in each color channel. The same grain in all three still left steps of color |
| The petal showed double for four frames as it came loose | A dissolve between two pictures of the same thing | The scene renders the petal itself until both show the same outline and light, then hand over in one frame |
| The petal looked like a shell a metre wide at the church | Its size was set by the picture, not by the place | Size and shadow come from its real place in the scene. It has to touch the ground |
| A sharp object in front of a moving scene looks pasted on | It had no blur of its own | Give every layer the shutter of the scene behind it |
| The petal slid like a sticker although it moved | Its shape changed by only about one percent per frame, and a push to the side did not bend it | The sideways push also turns, leans and folds it. Measure where it holds still, then look at that second frame by frame |
| A gray double edge around the moving petal | The blur counted the turning and bending, not the way it travels over the picture | Count the travel too, with steps of at most 1.5 pixels |
| Clouds between two places flickered, though every single picture was beautiful | The place between them stood for four frames only | Write down the mean brightness of every frame. No step above about 12 of 255 levels, and every place stays for at least half a second |
| Words covered the emblem of the church | They were placed before the final camera was there | Place words with the finished picture, and check them at each moment of their time |
| Drawn scenes looked "clearly computer made" though each part was good | All lamps the same brightness, all surfaces equally clean, light that changes in the wrong direction | Compare whole pictures with photographs at 100 percent, by someone who did not build them |
| The night in the scene became dusk | Two parts of one scene used different clocks | One clock for sun and sky, from `spec.py` |
| Stills passed and the moving clip did not | Flicker, ghosts and jumps show only in movement | Always look at 10 or more consecutive frames in final quality |

## Sound
| What happened | Why | What helps |
| --- | --- | --- |
| A city cue disappeared during a correction to the ocean line | The city and sea phrases sounded similar and shared a take | Check the dry recording against the full travel list. Protect the two sample ranges independently and listen to both phrases in the finished movie. |

## Programs
| What happened | Why | What helps |
| --- | --- | --- |
| An earlier title study and the current film use the same receipt revision | Clear reuses five clean picture groups from Light. Each edition selects different frame ranges | Compare the receipt with the intended plan using `verify --plan`. Keep the original source revision for checking historical archive manifests |
| The renderer crashed with some data files | Embree reads a few bytes past the end of a buffer, and the file ended at a page border | Map one page more behind it, as `npy()` in `film/world/pc/pc.cpp` does |
| A program built on one machine crashed on another | It used instructions the other processor does not have | Build for AVX2 and pick AVX-512 only while running. Never commit compiled programs |
| Memory reached 10.9 GB for a 4K frame of the city | The whole picture was kept in one piece | Render the picture in smaller parts |
| A scene ran only in the folder it was made in | Full paths were stored in its cache | Work out paths from the place of the file, and correct stored ones |

## Rendering on GitHub
| What happened | Why | What helps |
| --- | --- | --- |
| A run stopped before the first picture: "key" and "email" in tables of colors | Color numbers spelled them by chance, and the check looked for the kind of a table beyond its head | Fixed on 25 December 2026. Look at the actual match before changing a check, and test that a real key is still found |
| A test failed on GitHub and never at home | It depended on the timing of a few seconds | Tests wait for an event, not for a clock |
| A repaired test went on failing in other pull requests | The repair lay in one large open pull request | Bring a repair that concerns everyone to `main` at once, in a small pull request of its own |
| One stopped data step made 18 jobs fail | They all need that data | Read the first failure only. The others follow from it |
| Results could not be stored for a while | GitHub allows a limited number of calls an hour | The kit packs several frames in one file and waits when it is told to |
| A joined clip had plain dark pictures in the middle | Frames that are missing are filled with a flat color, so that a test does not stop | Count the frames of each part before joining, and delete filled pictures before joining again |
| One job of a run took three times as long as the others | Setting up the machine took 18 minutes, the pictures themselves did not | Look at the steps of the job before stopping it |
| Commands through GitHub's GraphQL were refused from a cloud session | The connection allows only the REST part | Use `gh api repos/OWNER/REPOSITORY/...` |

## Working together
| What happened | Why | What helps |
| --- | --- | --- |
| Builders could not answer the coordinator | Sessions started by another one cannot send messages back | Comments in the pull request of the branch. All sessions share one GitHub account, and GitHub does not wake the coordinator for comments of its own account, so read them before starting and before finishing. See [WORKING-TOGETHER.md](WORKING-TOGETHER.md) |
| Direct messages to some builders were refused | A cloud session may not write into another one that has, or once had, the owner's computer attached | Comments in the pull request, agreed with the owner. Attach the owner's computer to one session only |
| Every scene branch clashed in `film/assets/SOURCES.csv` | Each one adds lines at the end of the same list | Join it with Git's `union` merge, then check that no line was lost: `echo 'film/assets/SOURCES.csv merge=union' >> .git/info/attributes` in your own copy |
| Notes lay only on one temporary machine | They were kept out of Git because they held private paths | Clean documents here, in the same push as the work |
| Two people changed the same file | A shared file without an owner | One owner for each folder, small changes to shared files, named in the pull request |
