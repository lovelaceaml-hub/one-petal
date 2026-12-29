# Reopen Journey

[Picture steps](EFFECTS.md) · [Runtime and dependencies](../../../docs/studio/journey/RECOVERY.md) · [Directions](README.md) · [Private transfer](../../../docs/studio/WORKFLOW.md#private-delivery)

Use the smallest part of the process that can answer the question. Begin with the earlier master, scene archives and approved sound. Keep files, captions, images, cue text, contacts, private library links and check reports outside Git. Keep the West, Morning and earlier inputs in their existing homes.

## Choose a starting point

| Intent | Minimum material | First check |
| --- | --- | --- |
| Watch the cut | One AVC screening | Check the line in the heart. English captions start off. |
| Change captions only | Master, mixed WAV, revised SRT | Confirm all 19 cues. The mix has 2,000 stereo sample frames per picture. |
| Adjust one camera or a material | Scene ZIP, appropriate base and [handoff](README.md), West master | Compare the same shutter centre at 1080p before replacing a reel. |
| Change the crowd performance | Arriving together, Morning sources, movement code and survey | Inspect the fitted shoes and timing. Changes in the Blender study must be carried to the performance solver. |
| Change only the final aperture | Six stored motion packs, Morning 01, 02, 09, 10, 11, original foreground and set | Reuse the Cycles light differences. Recheck focus for the entire shot. |
| Change the heart lettering | West master and numerical field from the checked cosmos pack | Re-expose the unlettered field. Check the central cavity without the old title. |
| Reopen the full edit | All the above, matching source revisions, West city, aerial and original Harbor packs | Keep the old cut and produce in a fresh work area. Use [the precise intervals](EFFECTS.md#1-preserve-the-cut). |

## 1. Establish the stage

Run the full rebuild in one Bash session, starting at the repository root. For a partial repair use only the relevant steps. Follow the separate Blender and picture environments in the [runtime guide](../../../docs/studio/journey/RECOVERY.md). Set CODE to the revision with the release helpers. Use absolute paths for these inputs.

| Variable | Location |
| --- | --- |
| WORK, DELIVERY | Two empty, separate private directories outside the checkout and earlier editions. Use local storage with hard links for both. Only WORK is disposable. |
| PYTHON, DEPS | Picture interpreter and its package directory |
| LIBRARY | Private project root containing Final/West, Final/Morning and Recovery |
| SCENES, MOTION | The three Journey scene ZIPs and the six motion ZIPs, each group with its checksum list in its own folder |
| INDEX, PACKS, COSMOS_PACKS | The earlier production log's `records/Stage` directory, the four release parts below and the folder containing the cosmos part |
| PRIOR_REVIEW | The earlier production log's `records/Review` directory, for unchanged arrival exposures only |

Verify each private download against its trusted checksum list. Preserve the earlier log intact. Export the full source tree to include the shaders, fonts and decision records. Use fresh paths for a replacement edition. Never unpack private data into the active checkout.

```sh
set -euo pipefail
umask 077
REV=$(git rev-parse --verify "$CODE^{commit}")
STAGE="$WORK/stage"
RESTORED="$WORK/restored"
REVIEW="$WORK/records/Review"
OUT="$REVIEW"
WEST_FOLDER="$LIBRARY/Final/West"
MORNING="$LIBRARY/Final/Morning/Finishing"
WEST="$WEST_FOLDER/One Petal - West Master.mp4"
CITY_INPUTS="$WEST_FOLDER/Finishing/West city inputs.zip"
AERIAL_INPUTS="$WEST_FOLDER/Finishing/West aerial inputs.zip"
DEST="$DELIVERY/One Petal - Journey Master.mp4"
VIEW="$DELIVERY/One Petal - Journey.mp4"
COMPACT="$DELIVERY/One Petal - Journey Compact.mp4"
MIX="$DELIVERY/Sound/One Petal - Journey.wav"
SRT="$DELIVERY/Sound/One Petal - Journey.srt"
STILLS="$DELIVERY/Stills"
CHAPTERS="$DELIVERY/Chapters"
STUDIES="$DELIVERY/Studio/Studies/Motion"
PERFORMANCE="$STUDIES/Two greetings.mp4"
PORT="$WORK/log/port"
RIVER="$WORK/log/river"
LAKE="$WORK/log/lake"
WALK="$WORK/log/walk"
mkdir -p "$STAGE" "$REVIEW" "$WORK/log" "$WORK/records/Stage" "$WORK/output" "$WORK/heart"
mkdir -p "$DELIVERY/Sound" "$STUDIES"
cp -n "$WEST_FOLDER/One Petal - West.wav" "$MIX"
cp -n "$WEST_FOLDER/One Petal - West.srt" "$SRT"
cmp "$WEST_FOLDER/One Petal - West.wav" "$MIX"
cmp "$WEST_FOLDER/One Petal - West.srt" "$SRT"
git archive "$REV" | tar -xf - -C "$STAGE"
cd "$STAGE"
export ONE_PETAL_WORK="$WORK" ONE_PETAL_ROOT="$STAGE"
export PYTHONPATH="$DEPS:$STAGE/film:$STAGE" PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"$PYTHON" -m heart.journey.stage "$STAGE" "$INDEX" --source "$PACKS"
"$PYTHON" -m heart.journey.stage "$STAGE" "$INDEX"
for name in world.fe28c4d9.json bloom.5f8c1911.json vegas.565d2b6f.json
do
    cp "$INDEX/$name" "$WORK/records/Stage/"
done
```

INDEX is the private recovery directory of three release manifests. PACKS holds their four matching tar.zst parts from the scene-data release. This offline [selective loader](stage.py) validates the pinned indices, then verifies every required file in the stage. A clean stage needs all four parts. The second command can verify an existing stage with no pack downloads. Only missing files are restored. A changed file requires investigation. The selector never copies unused files from a World or Bloom pack.

| Index | Part | Restored subset |
| --- | --- | --- |
| world.fe28c4d9.json | world-d0fd7279308b4e89.tar.zst | 36 headers, libraries and local links for Embree and TBB |
| world.fe28c4d9.json | world-ca997eb92241d77a.tar.zst | Two sky arrays |
| bloom.5f8c1911.json | bloom-4b0979f8066934e8.tar.zst | Four texture arrays |
| vegas.565d2b6f.json | vegas-9f5fea675eb2b98b.tar.zst | 28 cache files and 42 material inputs |

The full render here used 112 verified entries in this subset. A separate [numerical field utility](../space/stage_matter.py) uses only webB.bin in cosmos-ff8b4a91cc55a55b.tar.zst. It verifies the entire archive and the extracted field. It does not install historical sky imagery. The staged toolchain also needs the original checked fonts and shaders. Do not use the machine's default Embree at link time.

## 2. Recover a scene or make a replacement backup

Each of the three archives has a read-first note, source credit, common production identifier and internal checks. Keep the outer checksum list with them. The [source verifier](sources.py) compares the exact member order and individual contents before extracting anything. Recheck the output bytes. Run it on the folder and use a **different empty** folder for extraction.

```sh
"$PYTHON" -m heart.journey.sources check "$SCENES"
"$PYTHON" -m heart.journey.sources check "$SCENES" --root "$RESTORED"
```

| Group | Contents | Dependencies |
| --- | --- | --- |
| 01 | Liberty and cove Blender scenes, island, landscape, cove exports, new survey and source note | [Liberty](liberty/HANDOFF.md), [Harbor](harbor/HANDOFF.md), 155 original meshes, map and city pack |
| 02 | Boulevard Blender file, camera transforms, terrace mesh and lamp streams | [Street](strip/HANDOFF.md), prior district materials, terrain and 20 aerial frames |
| 03 | Cast Blender study, individual settings, soles and greeting checks, exposure identity | [Arrivals](arrivals/HANDOFF.md), Morning scene and walk inputs, separate revised motion archives |

Match the 14 named library dependencies against their stored hashes. The scene record includes 9 staged material checks and 19 street buffers for validation. It does not duplicate those large inputs. Keep the source notice and original license next to the media. All map and design reference views remain reference material. Open Blender sources with automatic script execution disabled.

### Restore the existing edit

The scene verifier extracts into RESTORED. The renderers read from WORK. Restore the cast first because [the motion loader](arrivals/restore.py) requires an empty `WORK/walk` and uses hard links within that filesystem. It checks Morning's studio and walking inputs, set packs 01, 02, 09, 10 and 11, then the six **Journey** motion packs 03 through 08. Run the [West checks](../west/inputs.py) before installing the flight mesh, city and aerial inputs. Checking a West ZIP alone does not install its files.

```sh
ONE_PETAL_WORK="$WORK/walk" "$PYTHON" -m heart.journey.arrivals.restore "$MORNING" --motion "$MOTION"
"$PYTHON" - "$WORK" "$RESTORED" "$SCENES" "$LIBRARY" "$CITY_INPUTS" "$AERIAL_INPUTS" <<'PY'
import json, sys
from pathlib import Path
from zipfile import ZipFile
from heart.journey import sources
from heart.west import inputs

work, restored, scenes, library, city, aerial = map(Path, sys.argv[1:])
with ZipFile(scenes / sources.PACKS['harbor'][0]) as archive:
    record = json.loads(archive.read(sources.MANIFEST))
for name, digest in record['shared_library'].items():
    path = library / name
    if not path.resolve().is_relative_to(library.resolve()) or sources.digest(path) != digest:
        raise ValueError(name)

def install(name, data):
    path = work / name
    if path.is_symlink() or not path.resolve().is_relative_to(work.resolve()):
        raise ValueError(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open('xb') as target:
            target.write(data)
    if path.read_bytes() != data:
        raise ValueError(name)

for kind, path in [('city', city), ('aerial', aerial)]:
    inputs.verify(path, stage=work / 'stage')
    with ZipFile(path) as archive:
        for name in inputs.CATEGORIES[kind]:
            install(name, archive.read(name))
for group, (_, names) in sources.PACKS.items():
    for name in names:
        install(name, (restored / name).read_bytes())
PY
"$PYTHON" -m heart.journey.sources check "$SCENES" --work "$WORK"
```

The shared Harbor notice must match on both copies. The final check compares the restored scene files with the source ZIPs. The [street rebuild](EFFECTS.md#2-stage-the-optical-layers) separately checks the 19 generated buffers in `WORK/strip/mesh`. The West checker’s `--work` option expects the older street layout, so use its stage check here. Keep the 14 library files in their original layout, including West pickup and the Harbor source archive. The first render uses the saved meshes. Only source reconstruction and repacking need the 155 original GLBs and `maps.zip` unpacked from `Recovery/Heart - harbor sources.zip` under `WORK/original` with member paths preserved.

For **new acting**, omit `--motion "$MOTION"`, skip the `cast` group in the install loop and omit the final full-scene comparison against the old cast. Follow the [arrival handoff](arrivals/HANDOFF.md) after its restore step. Run it in a subshell with `ONE_PETAL_WORK="$WORK/walk"` exported. Capture the actual exposure commands' output in WALK for step 8. For a replacement archive, give the sole and greeting audits `--report "$ONE_PETAL_WORK/soles-v2.json"` and `--report "$ONE_PETAL_WORK/greeting-motion.json"` respectively. Keep the other scenes on the original work root.

Next follow [the optical layers through assembly](EFFECTS.md#2-stage-the-optical-layers). Return here for viewing copies, prints and review. Keep the 38 office plates through the [window checks](#check-the-rail-and-the-window-lights).

### Optional replacement backup

For a new scene version set SCENE_CODE to the full commit used for that version. Keep the archived scene revision distinct from the release helper revision REV. Use new private directories for NEW_SCENES, SECOND_COPY and NEW_TABLES. Recheck all three groups against the work files and test a separate restore after the street buffers are built.

```sh
CAST_RECORD="$WORK/walk/output/One Petal - Cast and fleet.json"
"$PYTHON" -m heart.journey.sources pack "$NEW_SCENES" "$WORK" "$LIBRARY" "$SCENE_CODE"
"$PYTHON" -m heart.journey.sources check "$NEW_SCENES" --work "$WORK" --root "$SECOND_COPY"
"$PYTHON" -m heart.journey.records "$NEW_TABLES" "$CAST_RECORD"
"$PYTHON" -m unittest heart.journey.test_recovery
```

CAST_RECORD is the cast and fleet JSON. NEW_TABLES must be unused. [The six tables](records.py) record 772 shutter centres including the 64-frame double view, every emission, 13 editorial groups, seven chapters, seven study ranges, 13 arrivals, eight action marks and 84 cars. Coordinates are metres in **separate local surveys**. The common frame and petal projection join the two views. The camera table uses positive distance in mm. In the emissions table the film faces negative Z. Drift and target use mm per frame. Turn is the coefficient of the quadratic sweep term in [the grain solver](pollen.py). Beat is seconds per step, stride is metres and lift is metres. A cue may lie outside the shot because a route can start in progress. The cast register holds the full source units.

## 3. Inspect movement and sound

The first command is optional. To inspect an earlier cut, give [playback](playback.py) the original West master plus the completed revised groups. Each group must already have a raw-frame receipt and pass codec and time checks. The partial splice is temporary. The final verification command always reads the assembled master. Keep separate chapter fades out of the film. Avoid joining the chapters to make a movie.

```sh
"$PYTHON" -m heart.journey.playback "$WEST" "$MIX" clip "$WORK/preview" spark --reels "$WORK/output" --threads 1
ONE_PETAL_WORK="$WORK/walk" "$PYTHON" -m heart.journey.arrivals.details "$PERFORMANCE" 3573 3709
```

Run the comparison after building the arrival lens and finishing library in [the ending step](EFFECTS.md#4-print-join-and-verify). The [performance comparison](arrivals/details.py) shows the same Cycles lighting change twice, before defocus and at the approved lens setting. It crops to the lot for inspection and omits the hero, lettering and sound. The comparison alone cannot establish visibility in the finished film. Look again with the subject in place.

| Chapter | Frames, stop excluded | Listen and watch |
| --- | --- | --- |
| 01 | 0 to 630 | Separation, texture and the change from a single blossom to distance |
| 02 | 630 to 1278 | A turn along the bricks, cover at the pyramid, river and open water on the spoken sea cue |
| 03 | 1278 to 1764 | Torch and strings, then the east and west cues across the glass |
| 04 | 1764 to 2137 | Name spoken while the landmarks remain clear, bank over the lake, return to the higher path |
| 05 | 2137 to 2520 | One open door and the supplied moving churches inside the television |
| 06 | 2520 to 3402 | Galaxy reveal, expanding heart and the quiet line at centre |
| 07 | 3402 to 3888 | Flower returns, two different greetings, the landing shadow, verse and invitation |

## 4. Print the screenings and check them

Use DEST for the assembled HEVC and ALAC master. Keep its approved mix. A viewing copy has AVC picture with 320 kb/s stereo AAC and an optional English track. The compact version keeps the full 1920 by 1080 raster and uses two passes to fit the transfer budget. Retain the high-bitrate copy and lossless-sound master. For previously printed clips, skip the corresponding generation line and run the verification line.

```sh
screen_journey() { "$PYTHON" -m heart.journey.playback "$DEST" "$MIX" "$@"; }
screen_journey movie "$SRT" "$VIEW" --threads 3 >"$WORK/log/screen-full"
screen_journey movie "$SRT" "$COMPACT" --threads 3 --compact >"$WORK/log/screen-small"
screen_journey clip "$CHAPTERS" 01 02 03 04 05 06 07 --threads 2
screen_journey clip "$CHAPTERS" 01 02 03 04 05 06 07 --verify >"$WORK/log/check-chapters"
screen_journey clip "$STUDIES" island glass return light spark west ocean --threads 2
screen_journey clip "$STUDIES" island glass return light spark west ocean --verify >"$WORK/log/check-studies"
```

Excerpts cut the PCM at exact sample numbers. A 160 ms fade enters and a 230 ms fade clears the last edge of each separate excerpt unless it ends with the film. The film uses its own last fade. Both channels are checked independently inside each clip. Outside the fade regions the measured offset must be zero. Compare the full picture against the intended frame on all three planes at 1080p. Watch all joins with sound. Inspect low points of the similarity trace before accepting the edit. Full screening checks include the mix, colour tags, track clocks, subtitle disposition, picture identity after adding sound and captions, and the offset over overlapping two-second windows.

Read both clip logs. Each of the seven chapter and seven study rows must have `basis` equal to `joined master`, `source` equal to the SHA-256 of DEST and `sha256` equal to its own delivered excerpt digest. Verify using DEST without `--reels` even for an early print. The silent acting comparison has a separate inventory entry. Both screening receipts must name the same master digest and carry the same `srt_sha256` as the delivered SRT. Check the text and timing of the 19 cues on readback. The [archive check](evidence.py) in step 9 enforces the file matches. Preserve the first line of the compact log, `Compact analysis passed`, before its JSON receipt.

Finish in the private One Petal project under Media Production. Preserve the checks, archive reconstruction commands, source version, research decisions and completed film links in the private register. Leave the last finished edition in its history.

### Recover the full-size files through a limited transfer

Keep a single, captioned 1080p compact movie for immediate viewing. If a file exceeds the service limit, make a split ZIP of that original file in a fresh directory. The master and higher-rate screening are independent. These commands read back each stored payload and compare its bytes with the original by length, CRC and SHA-256.

```sh
"$PYTHON" -m recut.archive "$DEST" "$DELIVERY/Master archive" --title 'One Petal - Journey'
"$PYTHON" -m recut.archive "$VIEW" "$DELIVERY/Screening archive" --title 'One Petal - Journey Screening' --screening
```

Keep each matching numbered set together with its final ZIP and instructions. Read the instructions before extracting. Verify every part against its online copy, check the extracted movie against the recorded digest and use the subtitle menu on the screening copy. Use the master for later picture and sound work. Transferring a set of volumes preserves the original encoding.

## 5. Make a print for a still image

Use [the artwork exporter](artwork.py) while the source layers are still mounted. Point WEST_FOLDER to the folder containing the earlier master, original Stills directory and Finishing checksum list. Use a new STILLS folder. Set the active picture interpreter, stage and work paths as in step 1. The heart needs the numerical field in the current working directory. The return uses the separate arrival workspace. Its original moving foreground is regenerated one picture at a time.

```sh
cd "$WORK/heart"
make_artwork() { "$PYTHON" -m heart.journey.artwork "$WEST_FOLDER" "$STILLS" "$@"; }
make_artwork base
make_artwork route
make_artwork cities
make_artwork heart
ONE_PETAL_WORK="$WORK/walk" make_artwork return --threads 3
make_artwork check --reels "$WORK/output" --receipt "$REVIEW/Stills.json"
```

| Set | Selection | Comparison |
| --- | --- | --- |
| Base | Temple, church entrance, galaxy | Validate the West file bytes against its checksum list. Compare the reopened RGB samples. |
| Route | 705, 857, 1034, 1252 | Check the last trace of a grain against the masonry, haze and bright sea. |
| Cities | 1462, 1558, 1643, 1692, 1818, 1912 | Compare the clocks with the [camera atlas](../../../docs/studio/builders/README.md#journey). Keep the office reflection at 1692. |
| Heart | 3258 | Look at the spacing and colour inside the small central clearing. |
| Return | 3633, 3731, 3887 | Check separation, first contact and the last held frame. |

The 17 PNGs store three 16-bit channels at 1920 by 1080. Fourteen revised images use the actual compositing path, including the 16-bit print before conversion to HEVC. Some inputs have lower native precision. The exporter reopens each file, hashes the decoded samples in blue, green, red order and matches the exact input at that frame in the reel log. It refuses a changed print under an existing name. The gallery uses the renderer's imagery. For matched comparisons in the [field book](../../../docs/studio/builders/README.md#film-guide-and-matched-frames), decode the assembled movies instead. Pass the JSON from the assembly command to the frame collector. Keep the separate progress log out of that JSON.

## 6. Follow the silhouette at playback speed

The petal can disappear against pink windows even when both images are well exposed. While the moving foreground still exists, [rank the weakest moments](silhouette.py) in each of the five city groups. Reuse the setup in step 1. Keep the report with the private review records.

```sh
for start in 1296 1368 1536 1692 1908
do
  "$PYTHON" -m heart.journey.silhouette "$WORK/output" "$start" "$REVIEW/Silhouette $start.json"
done
```

At each frame, find the real moving outline in the foreground alpha. Look five pixels inside and six outside along its local normal. Reject touches where the fold turns back on itself. Compare gently softened colours on the decoded picture. The report records median CIE76 distance, brightness separation, the lower quartile of distance and area covered. This is an approximate display-space estimate. The contact sheet and normal-speed viewing decide the edit.

Review weak locations with half a second of lead and tail. Check a narrowing petal against its turn. On the lake, check pink against pink and the instant the fountain passes the lower edge. If attention strays, try reducing only the competing light, then restore the surrounding scene. Rebuild the foreground exposure for that interval and repeat the review with sound before choosing.

## 7. Check the first view of the galaxy

Review the moment the bright core enters the frame, before the wide view gives way to many galaxies. Use the camera curve and then the decoded 10-bit picture. The optical test works on the full-length master at 24 fps. Use a new output name for each run.

```sh
"$PYTHON" "$STAGE/film/heart/space/test_motion.py"
"$PYTHON" -m heart.journey.spiral "$WEST" "$REVIEW/Spiral West.json"
"$PYTHON" -m heart.journey.spiral "$DEST" "$REVIEW/Spiral Journey.json"
```

1. Read the [flight curve](../space/flight_curve.py) at fractional frames. The retained path takes 4.672 seconds from the edge to within 48 pixels of centre. Peak visible speed is 14.25 pixels per frame. Peak acceleration is 0.40 pixels per frame squared.
2. Inspect 2895 through 3036 inclusive. [The checker](spiral.py) projects the nucleus, compares the bright centre with the model every 12 frames once in view and predicts the next image using the expected scale and shift. The report records the largest horizontal offset, changes in mean brightness and residual motion. A low residual means that the planned motion accounts for most of the change on screen.
3. The earlier master measured 3.84 pixels or less in horizontal offset. Its largest step in mean brightness was 0.91 on a 255 scale. The 95th percentile ratio of compensated to stationary error was 0.262. Repeat on the joined master. Any failed check calls for a closer look. Watch this span and its lead-in at speed with sound. Keep the source curves and export diagnosis separate.

### Check the rail and the window lights

Keep `WORK/strip/camera.npy` and all 38 RGBA plates from `WORK/port/prints/01686.png` through `01723.png`. After making the compact screening, run [the same measurement](windows.py) on each decoded film.

```sh
"$PYTHON" -m heart.journey.windows "$DEST" "$REVIEW/Windows Master.json"
"$PYTHON" -m heart.journey.windows "$COMPACT" "$REVIEW/Windows Compact.json"
```

1. Watch the last rail across frames 1686 through 1724. The test compares the black office mask and a clear layer over a constant grey field at 185, with identical coating and focus. It excludes the petal. Compare rail contrast with the moving image at that row. Mask loss must be zero from 1722 onward.
2. Use the measured camera at frame 1859. The near rectangle runs from (194, 350) to (280, 443) and the far one from (505, 346) to (654, 454), excluding the right and lower edges. Project the samples onto the two measured façade planes and follow the same windows with the moving camera. After 1.25 px Gaussian smoothing, compare the 90th percentile of one-frame Rec.709 luma reversals over 1848 through 1872. A reversal measures the smaller of two changes in opposite directions. Frames 1847 and 1873 provide the outside samples. Check the median, peak and frame 1860, where the renderer changes from 48 to 64 samples. Review both films in motion at those instants.

## 8. Record the accepted exposures

Save each renderer's output to a private log. Preserve the process order within a log and list later replacement passes last. Retain the sample settings and commands separately. After the checks and before clearing the plates, run [the time and image inventory](times.py). The original first Harbor pass covered the island. The second used revised glass lighting over the Hudson. Keep the accepted plate hash and log lines from the same pass.

```sh
times_for() { "$PYTHON" -m heart.journey.times "$@"; }
times_for harbor "$WORK/port/prints" "$PORT" "$RIVER" --output "$OUT/Harbor.csv"
times_for lake "$WORK/boulevard" "$LAKE" --output "$OUT/Lake.csv"
if test -s "$WALK"
then
    times_for arrivals "$WORK/walk/daylight/company" "$WALK" --output "$OUT/Arrivals.csv"
else
    "$PYTHON" - "$PRIOR_REVIEW/Arrivals.csv" "$WORK/walk/daylight/company" "$OUT/Arrivals.csv" <<'PY'
import csv, hashlib, sys
from pathlib import Path
old, company, output = map(Path, sys.argv[1:])
data = old.read_bytes()
rows = list(csv.DictReader(data.decode('utf-8').splitlines()))
if [int(row['frame']) for row in rows] != list(range(3535, 3888)):
    raise ValueError('Incomplete arrival inventory')
for row in rows:
    path = company / ('d' + row['frame'] + '.npz')
    with path.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    if path.stat().st_size != int(row['bytes']) or digest != row['sha256']:
        raise ValueError(path.name)
with output.open('xb') as target:
    target.write(data)
PY
fi
```

For each city, list all accepted logs before `--output`. Include the 64-sample worker in the lake inventory. Combine fresh arrival exposure logs in process order into a single WALK file. For unchanged stored motion leave WALK absent. The fallback above checks all 353 restored exposures against the earlier verified inventory and preserves its original measurements. Record their reuse in the diary. New exposures require their own render logs.

The Harbor inventory checks 48 samples, dimensions, image means and channel counts. It records the 64 transmission mattes, including the fully opaque opening and clear last two frames. For a retake with the same rounded mean the final listed matching exposure wins. The Strip launcher prints elapsed time but omits samples, so the sample column for that camera follows the recorded command ranges. Six aerial handles came from the existing edited film inputs. The Cycles inventory differences cumulative wall and CPU clocks at each saved pose. The first frame of each sample group includes initialization. It starts after the seven inherited empty frames. Compare with the motion report and restore the six archives before releasing the cache.

For a small check use `--test 1660 1692 1722` in place of the output argument for the city passes. A test leaves no CSV. Do not add durations of concurrent jobs to estimate total waiting time or a bill. Keep the complete CSVs in Review, separate from the six creative timing tables.

## 9. Keep a review record with the cut

Use [the private archive builder](evidence.py) once the screenings, chapter checks and still comparisons are complete. Keep the edited groups through this step. Work in a new private folder. Record the revision containing the actual helpers, separate from each scene's source revision. Use the same WORK, REVIEW, OUT and PYTHONPATH settings throughout.

1. Preserve the three checked JSON index files from step 1 unchanged in `records/Stage` under WORK. Keep the production diary in `records/Journey.txt` and the source and dependency instructions in `records/source-recovery.md`. Use neutral role codes for people.
2. Save the 13 movie groups and their `.checks.json` files together in `output`. Use the filenames from the [printing steps](EFFECTS.md#4-print-join-and-verify), including `ending.mp4`. Capture standard output of the actual assembly in `log/assemble`. Keep standard error separate. Preserve the four screening and clip logs created in step 4.
3. Put the three exposure inventories from step 8, the still check, five silhouette checks, both spiral checks, both window checks and both [whole-film scans](EFFECTS.md#6-compare-one-movement-across-editions) in REVIEW. Each continuity report must match the complete input by SHA-256. In this pass a second Strip process picked up the 64-sample run from 1860. Confirm its result on an existing frame before switching thread counts.
4. DELIVERY is the directory containing the master and both viewing copies. Use the filenames in [the inventory](evidence.py). Put the mix and matching SRT in Sound, the 17 prints in Stills, the seven numbered movies in Chapters and the seven named excerpts in Studio/Studies/Motion. Include the separate silent acting comparison there as `Two greetings.mp4`. Reopen the joined master to check every excerpt, even when made before assembly.
5. Restore only the prepared, silent ten-second television inset from the retained editing materials. Point `INSET` to the MKV. Recheck the perspective of the television in all three full movies and chapter 05. The [panel comparison](panel.py) samples the screen through the original camera at every frame from 2232 to 2471. Chapter 05 starts at film frame 2137. The check also compares the view with a deliberate five-second time shift. A still or wrongly timed inset should fail. Retain the inset digest in the private report.
6. Produce the private ZIP and reopen it. Compare the digest of each online copy with its local file before releasing the scratch data.

```sh
"$PYTHON" -m unittest heart.journey.test_evidence heart.journey.test_recovery heart.journey.test_windows
"$PYTHON" -m heart.journey.panel "$INSET" "$DELIVERY" "$WORK/records/Review/Television.json"
"$PYTHON" -m heart.journey.evidence "$WORK" "$DELIVERY" "$DELIVERY/Studio/Journey production log.zip" "$REV"
```

Start at README.md inside the archive. Use manifest.json for file hashes, sample clock and picture accounting. The archive contains the records and checks. Keep the actual films and scene packs separately. The six creative timing tables travel with the [studio inputs](../../../docs/studio/builders/README.md#journey). To investigate a shot, first read the relevant time row, then inspect a few frames of the corresponding study and listen to its chapter before restoring the scene.
