# Heart soundtrack and captions
Finished. The Crossing tools edit a stereo mix and the matching caption and word tracks together.

## Crossing

The timing and caption files come from the original Heart release. Set the variables below to private paths outside version control. Set `MUSIC` to the existing score folder including its voice subdirectory.

```sh
python film/heart/sound/crossing.py --music "$MUSIC" --mix "$ORIGINAL_MIX" \
  --daylight "$DAYLIGHT_WAV" --heart "$HEART_WAV" --captions "$HEART_SRT" \
  --words "$HEART_CSV" --out "$CROSSING"
```

Keep all four outputs together. The WAV is stereo PCM at 48 kHz and 24 bits. The SRT contains 15 captions. The CSV contains 18 word marks. The JSON records the active parts of each phrase.

The two joins cover 33.30 through 37.60 seconds and 41.55 through 45.60 seconds. The first leaves the second noun on its own at 34.588 seconds. The second restores the score under the transition to Paris and removes the similar-sounding city cue. The word for open water stays at 51.888 seconds. Every sample outside the two joins matches the earlier Heart WAV. The invitation, both voices and the ending keep their original timing.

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
