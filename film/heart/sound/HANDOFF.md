# Heart soundtrack and captions
Finished. The six recorded edits use the same clock as the wide entrance.

## Final narration

For a picture change, retain the lossless sound from the latest master. For an audio rebuild, take the base WAV and the Pickups folder from the private editing package. The base is also reproducible with [Crossing](#crossing) below. Use the stored base for an exact match across different versions of the audio libraries.

```sh
export PYTHONPATH="$PWD/film:$PWD"
python -m heart.sound.pickups "$PICKUPS/Base/base.wav" "$PICKUPS" "$FINAL_WAV"
python -m heart.test_invitation
```

The edit list holds sample bounds and checksums of signed PCM, with both channels interleaved. Six complete stereo intervals carry the new readings, score and room sound. The assembler verifies the source, each edit, the complete result and the file after reopening. The short room return after the approach ends before the original piano attack. Use the matching final SRT with 19 captions and the timing table with 25 marks.

To replace the base sound without encoding any pictures, use the joined wide master as input. Check the output against the final WAV. Keep the private recordings, timed text and all review files outside the checkout.

```sh
ffmpeg -nostdin -n -i "$WIDE_MASTER" -i "$FINAL_WAV" -map 0:v:0 -map 1:a:0 \
  -c:v copy -tag:v hvc1 -c:a alac -sample_fmt s32p -video_track_timescale 24000 \
  -map_metadata -1 -map_chapters -1 -movflags +faststart "$MASTER"
python -m heart.playback "$MASTER" "$VIEW" --threads 3
python -m heart.compare "$MASTER" "$VIEW" "$FINAL_WAV"
```

Run the comparison on the two-track view. If adding optional subtitles, then check the decoded subtitle stream against the final SRT, confirm the track is off by default and compare every video packet with the two-track view.

## Crossing

The timing and caption files come from the original Heart release. Set the variables below to private paths outside version control. Set `MUSIC` to the existing score folder including its voice subdirectory.

```sh
python film/heart/sound/crossing.py --music "$MUSIC" --mix "$ORIGINAL_MIX" \
  --daylight "$DAYLIGHT_WAV" --heart "$HEART_WAV" --captions "$HEART_SRT" \
  --words "$HEART_CSV" --out "$CROSSING"
```

Keep all four outputs together. The WAV is stereo PCM at 48 kHz and 24 bits. The SRT contains 16 captions. The CSV contains 19 word marks. The JSON records the active parts of each phrase.

The only audio edit runs from 33.30 to 37.60 seconds. The desert cue starts at 34.588 seconds. Keep the city cue over Paris at 42.678 seconds and the open water cue at 51.888 seconds, each once. Every sample outside the edit must match the earlier Heart WAV. Check the city and ocean phrases by listening to the finished movie. Verify that both marks are in the captions and the CSV.

## Earlier Heart mix

### Rebuild

Use NumPy, SciPy, SoundFile and FFmpeg with its Rubber Band filter. Point the input variables at the original 78.75 second stereo mix, the lossless Daylight WAV and the two Daylight timing files. Set the output variable to a new private directory outside the checkout. Keep the audio, subtitle text, timing files and reports out of the repository.

```bash
python film/heart/sound/edit.py --mix "$ORIGINAL_MIX" --daylight "$DAYLIGHT_WAV" \
  --captions "$DAYLIGHT_SRT" --words "$DAYLIGHT_CSV" --out "$SOUND_OUTPUT"
python film/heart/sound/verify.py --daylight "$DAYLIGHT_WAV" \
  --captions "$DAYLIGHT_SRT" --words "$DAYLIGHT_CSV" --out "$SOUND_OUTPUT"
```

The editor writes the WAV, SRT, spoken cue CSV and JSON report with the stem `heart-final`. The verifier checks the original sample ranges and caption timing, encodes a temporary 320 kbps AAC copy, decodes it and reports measured delays and levels.

### What changed

The two recorded voices, the score, the field sound and the measured room are all from the existing project. The editor uses the Daylight speech processing without changing any words. The same time shift moves a line, its caption and its individual word cues.

The extended journey places the recorded tower gust at 46.21 seconds. The sea cue spans 51.888 through 52.639. A broader piano phrase accompanies the harbor. The strings return as the camera approaches the statue. The returning piano theme falls near the final petal landing. More than two seconds of release follow the last word.

The Daylight samples are identical over 0 to 29.25 seconds, 89.5 to 114 seconds and 142 to 147 seconds of this edit. The second interval begins at 59.5 in Daylight, the third at 104. The single note at the first landing is at 93.75.

### Checks

The 24-bit stereo master has 7,776,000 samples per channel. All 16 captions and 19 reference cues passed the timing checks. The measured integrated loudness was -16.0 LUFS for the WAV and the AAC test. The corresponding true peaks were -1.3 and -1.1 dBTP. The decoded AAC had no measured sample offset in either channel. Repeat the sound check on any separately encoded movie.

The verifier also exposes its alignment check to `python -m heart.compare`. Use this after the final playback encode to catch a shift introduced during multiplexing. It compares both channels separately in overlapping two-second windows against the reference master WAV.
