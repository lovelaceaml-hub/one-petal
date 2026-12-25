# What we learned

Newest first within each part. One row each: what happened, why, what helps.

## Pictures
| What happened | Why | What helps |
| --- | --- | --- |
| Faint rings on dark backgrounds in the finished clip | 8 bit video cannot hold slow changes from dark to darker. The rendered pictures were smooth | The film is written as 10 bit HEVC from unrounded pictures. The H.264 copy gets fine grain, a different one in each color channel. The same grain in all three still left steps of color |
| The petal showed double for four frames as it came loose | A dissolve between two pictures of the same thing | The scene renders the petal itself until both show the same outline and light, then hand over in one frame |
| The petal looked like a shell a metre wide at the church | Its size was set by the picture, not by the place | Size and shadow come from its real place in the scene. It has to touch the ground |
| A sharp object in front of a moving scene looks pasted on | It had no blur of its own | Give every layer the shutter of the scene behind it |
| Words covered the emblem of the church | They were placed before the final camera was there | Place words with the finished picture, and check them at each moment of their time |
| Drawn scenes looked "clearly computer made" though each part was good | All lamps the same brightness, all surfaces equally clean, light that changes in the wrong direction | Compare whole pictures with photographs at 100 percent, by someone who did not build them |
| The night in the scene became dusk | Two parts of one scene used different clocks | One clock for sun and sky, from `spec.py` |
| Stills passed and the moving clip did not | Flicker, ghosts and jumps show only in movement | Always look at 10 or more consecutive frames in final quality |

## Programs
| What happened | Why | What helps |
| --- | --- | --- |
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
| Commands through GitHub's GraphQL were refused from a cloud session | The connection allows only the REST part | Use `gh api repos/OWNER/REPOSITORY/...` |

## Working together
| What happened | Why | What helps |
| --- | --- | --- |
| Builders could not answer the coordinator | Sessions started by another one cannot send messages back | Comments in the pull request of the branch. All sessions share one GitHub account, and GitHub does not wake the coordinator for comments of its own account, so a watcher looks for them. See [WORKING-TOGETHER.md](WORKING-TOGETHER.md) |
| Notes lay only on one temporary machine | They were kept out of Git because they held private paths | Clean documents here, in the same push as the work |
| Two people changed the same file | A shared file without an owner | One owner for each folder, small changes to shared files, named in the pull request |
