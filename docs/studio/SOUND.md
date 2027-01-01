# Sound and spoken script

Studio home is [README.md](README.md). This page is a short working map. The detailed commands and checks live in [the Heart sound handoff](../../film/heart/sound/HANDOFF.md).

## Clear soundtrack

The [master comparison](../STATUS.md#clear) confirms the same sound as Journey and Light. Keep the narration from east to west across the glass and the complete sentence over the spiral. Preserve the optional caption track for screenings. The six titles were picture layers.

## Light soundtrack

Light preserves every Journey master audio packet, all 19 caption events and the same voice timing. Render with [the original mix](../../film/heart/lettering/delivery/README.md) and check [both prints](archive/STATUS-HISTORY.md#light). Let the words pass through the glass on the two directional cues. The separate chapters have short audio tapers at excerpt cuts. Keep the unbroken master for assembly.

## Journey soundtrack

Journey carries the entire West mix on the same 24 fps clock. Preserve 2,000 samples per picture per channel. The two directional cues begin at 67.805 and 70.893 seconds. The church screen adds pictures only. [Assemble](../../film/heart/journey/release.py) with the approved WAV. For screenings, use the 19 original caption events, disabled by default. Check the [playback comparisons](../../film/heart/journey/playback.py) and [delivery results](archive/STATUS-HISTORY.md#journey).

## West baseline

East to West runs 162 seconds at 1920 by 1080 and 24 fps. Its master, two playback copies and 19 caption cues passed the [film checks](archive/STATUS-HISTORY.md#east-to-west). Preserve the underlying Morning WAV and its edit package. Use the private audio archive for voices, score and recovery data.

The sound clock is 48,000 samples per second. Each 24 fps frame spans exactly 2,000 samples. Count sample ranges as start inclusive and end exclusive. The expected WAV is stereo, 24 bit PCM, 7,776,000 samples per channel. Use one continuous clock for score, dialogue, captions, spoken landmarks, picture and final mux.

## East to West sound cue handoff

The new reading, printed mix, captions and script are in the completed private edition. The [West handoff](../../film/heart/west/README.md) gives the picture join and two kinds of audio checks. Keep the preceding cuts as archives.

The West recovery uses the Morning mix, a clean unducked base restored from the approved pickup archive, and the approved cue source. The implementation is `film/heart/west/speech.py`. Use a fresh private output directory and keep all source inputs and outputs outside the checkout.

```sh
export PYTHONPATH="$PWD/film:$PWD"
python -m heart.west.speech "$MORNING_WAV" "$CLEAN_BASE_WAV" "$APPROVED_CUE" "$NEW_AUDIO_DIR"
```

The module checks that the clean base matches Morning immediately before and after the edit. It replaces only the exclusive interval from 65.68 to 73.90 seconds, writes the composite, then reopens it and verifies exact PCM round-trip identity. The placement manifest records digests for the source mix, clean base, cue interval and result. Confirm the rebuilt mix is sample-identical to Morning outside that interval. The two-part east/west directional cue is the sole phrase change. It is saved with 19 captions, two replaced marks out of 25 landmarks, and the approved script. Keep all spoken text and private source details out of this repository.

This cue uses an approved existing voice take. Reuse its authorized source and established room and mix treatment. For any future new voice, approve script, pronunciation, voice choice and delivery first, then obtain documented performer consent and usage rights before recording or generating. Keep releases and source material private. Do not imitate a real person without explicit permission. The West mix is not integrated into a complete film or approved for release. Technical checks do not grant public release rights.

The tested backup holds both takes, the clean base, edited dry phrasing, replacement print and placement map. For sample-exact recovery verify the internal archive checksums and the source PCM digest. Insert the 394,560 stereo sample pairs at [3152640, 3547200) without changing either adjacent region. Compare every signed sample with the final WAV and compare its digest with the placement map. The hash representation is interleaved little-endian signed 32-bit PCM with 24-bit input left-justified. The media and map remain private.

## Working sequence

1. **Start from the approved master.** For a picture-only change, carry forward the lossless soundtrack from the latest approved master. Confirm the edit is still 162 seconds at 24 fps before using it. Keep prior masters intact.
2. **Keep source material in its authorized private store.** Use only owner-provided or otherwise authorized project recordings, score, room response, captions and timing files. Keep source audio, voice takes, scripts, timed text, intermediate mixes and reports outside this public checkout. Never put private file locations, private links, speaker identities, voice IDs, contact details or credentials in code, logs or documentation. Do not obtain protected music or recreate a missing part from memory. If a source is unavailable, ask the owner to provide it through an authorized private channel.
3. **Lock the spoken script before mixing.** Preserve the approved words, speaker order, pronunciation and delivery. The established delivery is warm, close and unhurried, addressed to one listener, without an announcer read. Do not add words to fill a gap. The owner listens to and approves any new reading before it becomes the master.
4. **Choose the reproduction route.** For the delivered Morning version, its bit exact recovery uses the approved base WAV and matching edit package with `heart.sound.pickups`. The edit manifest checks the source and all six stereo edits by PCM digest and bounds. The documented `heart.sound.crossing` rebuild is the alternate recovery route for Morning. Keep both routes as archived Morning methods. For East to West, use the recovery command above with a clean base from the approved pickup archive. The prior Morning methods remain available in [the Heart sound handoff](../../film/heart/sound/HANDOFF.md).
5. **Keep the musical bed stable.** The production edit derives speech and score from the existing mix and score. It retains original score tempo, joins on the score clock, carries chord decays across joins, and uses short fades or held voiced cycles where a phrase needs more room. Keep attacks clear and pauses intact. Use the measured room return consistently. Keep the city and water cues in their established picture positions and retain the clear landing pause. Do not change cue count, source order or placement just to fill space.
6. **Move all text timing with the voice.** Keep the caption interval and each spoken landmark attached to the same phrase shift as its waveform. Keep the approved final SRT and spoken cue table together with the matching WAV. Do not copy their text or identifying labels into a public log. West has 19 captions and 25 spoken timing marks, with two marks replaced for its slot 9 cue and the other 23 unchanged. The earlier Crossing base has its own 16-caption and 19-mark files. Do not mix the two timing sets.
7. **Check speech and captions.** Inspect the spoken phrases against the approved script, confirm each caption follows the audible phrase and each word mark falls inside its caption. Confirm ordering, no overlap, clear phrase boundaries, and silence during the landing. A speech recognizer can flag possible missed or changed words, but it does not replace listening to the finished mix. Listen through transitions and the final ending at normal speed.
8. **Measure and verify the WAV.** Reopen the written WAV and confirm stereo PCM 24 bit, 48 kHz, 7,776,000 samples per channel and a 162 second duration. The recorded -16 LUFS and -1.3 dBTP check applies to the Morning master. Confirm finite samples and the documented unchanged ranges. Morning's verifier also makes a temporary 320 kbps AAC encode, decodes it and checks both channels for sample alignment and level. Apply the whole-mix meter and encode checks when West is integrated into a complete film.
9. **Mux without touching picture.** Map the source video stream and approved WAV, copy video, encode the audio as ALAC, preserve the 48 kHz clock, and strip unrelated metadata and chapters as shown in the handoff. Do not render or resize pictures for a sound-only replacement. Reopen the result and compare its decoded audio to the reference WAV. Check video packet/frame identity and presentation timing. If an optional caption stream is added, compare its decoded text and timings with the approved SRT and confirm it is off by default.
10. **Recheck after every later encode.** Playback AAC is lossy, so compare decoded two-channel audio to the WAV in overlapping windows and require zero measured sample offset. Recheck integrated loudness and true peak on the encoded delivery. Keep the WAV as the sound reference for later picture-only versions.

## Edit decisions

- Preserve sample-identical regions and source phrasing wherever no approved change requires an edit.
- Make the smallest approved phrase edit. Match its beginning and ending to the surrounding score, and preserve the consonant attack, natural pauses and room decay.
- Keep script, waveform, captions and spoken landmarks as one timed change. Reject a pass if any one of them drifts or overlaps the next phrase.
- Keep the established route cues and landing pause. Recheck the city and open-water cues against the finished picture after any timing change.
- A picture change in the final 15 seconds does not itself authorize a sound change. Compare the final soundtrack and duration with the approved reference before accepting a new master.

## Authoritative implementation references

- `film/heart/west/README.md` gives the parent join, mux and comparisons. Use `film/heart/sound/HANDOFF.md` for its earlier Crossing base.
- `film/heart/sound/pickups.py::assemble` checks the six approved final edits against the source, signed PCM digests and exclusive sample bounds.
- `film/heart/sound/crossing.py::run`, `splice`, and `text_tracks` rebuild the base, limit the replacement interval, and keep captions and word marks aligned.
- `film/heart/sound/edit.py::speech`, `captions`, `preserve`, `check`, `master`, and `save` apply the clock, preserve source ranges, check speech-caption timing, and meter the WAV.
- `film/heart/sound/verify.py::verify` and `encoded` check the final narration files and AAC decode alignment.
- `film/heart/compare.py::sound` checks encoded playback against the WAV by channel and time window. `film/heart/west/viewing.py` prepares the screenings and chapters.
- `film/heart/test_invitation.py::TimingTest` and `RecordingTest` cover fictional timing examples, exact PCM restoration, edit bounds and protected sound windows. They do not replace listening review.
- `docs/STATUS.md` records the latest private playback check. `docs/HANDOVER.md` points new work at Journey and the archived sources.

## Limits and open items

Use the existing private recordings and tested backup. The repository holds the mix method and checks. Verify applicable rights before any new use or public release. A separate approval is required for new spending. Save the mix and edit materials in the [approved private destination](WORKFLOW.md#private-delivery).
