# Clear and Light picture finishing

For the current film use [the Clear plan and five groups](../README.md#clear). The Light commands below describe the earlier study and its eight ranges.

Use the approved [Journey master](../../journey/REOPEN.md) as the source. This pass keeps its 3,888-picture clock, 19 editing sections, 48 kHz stereo mix and optional subtitles. The replacement unit is an independently decodable group of HEVC pictures. Journey has 91 of them.

## Prepare one edit

Start in the repository root. Keep media, receipts and scratch outside Git. Use the same Python, PyAV, OpenCV and FFmpeg with libx265 as Journey. The commands assume these private paths are already set in the shell.

| Variable | Supply |
| --- | --- |
| SOURCE | Original Journey master with HEVC Main 10 and lossless ALAC |
| MIX and SRT | Original Journey WAV and SRT |
| WORK | Private scratch folder on a local filesystem |
| PRINTS | Empty private folder for this edition |
| PLAN | A JSON file with a revision key and half-open intervals |
| RENDERER | Importable, trusted local compositor as module:function |

A short example plan follows. Frame 708 is included and frame 709 belongs to the next beat.

```json
{"revision":"v1","ranges":[[617,709],[801,915]]}
```

The renderer receives a zero-based frame number and a writable 1080 × 1920 × 3 BGR image. Return the complete composited image or return `None` to retain the source. Mode `u8` receives uint8 and accepts uint8 or float32 in the range 0 to 255. Mode `f32` receives float32 on that same scale. Mode `u16` receives uint16 and accepts uint16 or float32 from 0 to 65535. Each call must use absolute frame time. A worker may start at any independent group.

[The image conversion](pixels.py) applies changes to the native 10-bit video planes. Subtract the input from the returned image in display space, apply the Rec.709 matrix and add the resulting change to the original Y, Cb and Cr. A three-tap horizontal filter and two-tap vertical filter keep the original chroma sample locations. Every unchanged sample reaches the encoder input intact. Changed groups still undergo lossy HEVC encoding. Untouched groups keep their original compressed packets.

## Render, interrupt and resume

```sh
set -eu
umask 077
export PYTHONPATH="$PWD/film:$PWD${PYTHONPATH:+:$PYTHONPATH}"
export ONE_PETAL_WORK="$WORK" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=heart.lettering.delivery
CACHE="$WORK/groups"
NOTES="$WORK/records"
mkdir -p "$CACHE" "$NOTES" "$PRINTS"
python -m "$D" scan "$SOURCE" "$PLAN" > "$NOTES/plan.json"
python -m "$D" render "$SOURCE" "$PLAN" "$CACHE" \
  --renderer "$RENDERER" --mode u8 --crf 9 --threads 2
```

The scanner verifies the original film digest and closed picture groups. The renderer calls the compositor only in the requested intervals. It keeps neighboring images in the same group for the HEVC encoder. When none of the requested pixels change, it stores just a receipt and the original group survives assembly. The `requested`, `changed`, `replaced` and `retained` fields on the master receipt distinguish these counts.

For a particular batch append `--window 600 900` to render whole groups touching that window. For parallel workers use distinct group start numbers from the scan with `--starts`. A completed group and its checksum receipt appear as one directory. Run the same command after interruption. Completed groups must pass verification before reuse. A hidden temporary directory from a hard stop has no effect on the selection. Keep changed compositor code, geometry or settings in a fresh cache with a new revision. The revision is the editor’s identifier for all dependencies.

The tested Light option is `--crf 9`. The default `--crf 12` uses Journey’s setting. Both must match the original HEVC parameter sets. Keep the input range and BT.709 matrix tags on the raw video pipe. Specifying only the output tags allowed a second matrix conversion in a colour probe. The regression fixture now checks encoded and decoded saturated colour.

## Assemble and recheck

```sh
MASTER="$PRINTS/One Petal - Light Master.mp4"
python -m "$D" join "$SOURCE" "$PLAN" "$CACHE" "$MIX" "$MASTER" \
  --receipt "$NOTES/master.json"
python -m "$D" verify "$SOURCE" "$MIX" "$MASTER" \
  --receipt "$NOTES/master.json" --plan "$PLAN"
```

Join checks all replacement group receipts against the requested schedule. It uses [the shared splicer](../../welcome/replace.py), validates all packet groups, checks every decoded picture and compares every lossless sound packet and 7,776,000 samples per channel. Save the JSON with the master. The verification command can repeat those checks without the group cache. Pass `--plan` to check both the revision key and the exact ranges. Clear and Light 02 share a key and use different ranges. Without that option the verifier checks only the plan saved in the receipt. It uses the saved packet digests for the changed groups. Its raw exposure hashes document encoder input and cannot be regenerated from the compressed master alone.

## Make the two screenings and chapters

```sh
python -m "$D" movie "$MASTER" "$MIX" "$SRT" "$PRINTS/One Petal - Light.mp4" \
  --threads 3 --receipt "$NOTES/high.json"
python -m "$D" movie "$MASTER" "$MIX" "$SRT" "$PRINTS/One Petal - Light Compact.mp4" \
  --threads 3 --compact --receipt "$NOTES/compact.json"
python -m "$D" chapters "$MASTER" "$MIX" "$PRINTS/Chapters" \
  --threads 2 --records "$NOTES/chapters"
python -m "$D" chapters "$MASTER" "$MIX" "$PRINTS/Chapters" \
  --verify --records "$NOTES/chapters"
```

Run these commands consecutively to limit disk use. Each encode streams frames to a temporary MP4. A hard link publishes a successful print without another full copy. Retire the disposable HEVC group cache once its verified master and independent receipts are secured. The full screening stage also needs temporary space for a silent H.264 stream. Account for both the unbroken final files and any separately requested recovery volumes when estimating free disk. A 2 GB temporary budget above the final files covers the usual working set on this clock. Measure free space after every stage when working on a constrained machine.

The [Journey screening routines](../../journey/playback.py) compare the complete picture and stereo print against the new master and mix. Both whole screenings carry the 19 original English cues, off by default. The compact file uses two encoding passes and must fit below 100 MiB. The seven separate chapter files keep the existing boundaries, wind down gently at excerpt cuts and use stereo AAC. Review chapters with `--keys 03 04` for just the crossing. A retry verifies existing chapters and creates missing ones. Use a fresh directory for another edition and keep the matching records.

Run `python -m unittest heart.lettering.delivery.test_delivery` from the configured root for a three-group synthetic splice, zero-change precision tests, colour tests and receipt checks. This test has no dependence on the private film. A full print still needs the real master comparison and a motion review.
