# Sound and spoken script

Studio home is [README.md](README.md). This page is a short working map. The detailed commands and checks live in [the Heart sound handoff](../../film/heart/sound/HANDOFF.md).

## Current approved baseline

The current picture is the 162 second, 1920 by 1080, 24 fps Revised Invitation with the Morning arrival picture change in the final 15 seconds. Keep the approved sound master on its existing clock when changing picture only. Do not rebuild or retime sound to follow a picture revision unless the owner approves a sound change. The latest verified finish reports 162 seconds, 24 fps, and 19 captions. Do not copy private review metadata or identifiers into this repository.

The sound clock is 48,000 samples per second. Each 24 fps frame spans exactly 2,000 samples. Count sample ranges as start inclusive and end exclusive. The expected WAV is stereo, 24 bit PCM, 7,776,000 samples per channel. Use one continuous clock for score, dialogue, captions, spoken landmarks, picture and final mux.

## Working sequence

1. **Start from the approved master.** For a picture-only change, carry forward the lossless soundtrack from the latest approved master. Confirm the edit is still 162 seconds at 24 fps before using it. Keep prior masters intact.
2. **Keep source material in its authorized private store.** Use only owner-provided or otherwise authorized project recordings, score, room response, captions and timing files. Keep source audio, voice takes, scripts, timed text, intermediate mixes and reports outside this public checkout. Never put private file locations, private links, speaker identities, voice IDs, contact details or credentials in code, logs or documentation. Do not obtain protected music or recreate a missing part from memory. If a source is unavailable, ask the owner to provide it through an authorized private channel.
3. **Lock the spoken script before mixing.** Preserve the approved words, speaker order, pronunciation and delivery. The established delivery is warm, close and unhurried, addressed to one listener, without an announcer read. Do not add words to fill a gap. The owner listens to and approves any new reading before it becomes the master.
4. **Choose the reproduction route.** For a bit exact restore, use the owner-held base WAV and its matching edit package with `heart.sound.pickups`. The edit manifest checks the source and all six stereo edits by PCM digest and bounds. For a fresh reconstruction, use `heart.sound.crossing` to recreate the Crossing base, then apply the approved final edits. Use the handoff commands and matching source versions. A rebuilt base may differ across audio library versions, so prefer the stored base when exact matching matters.
5. **Keep the musical bed stable.** The production edit derives speech and score from the existing mix and score. It retains original score tempo, joins on the score clock, carries chord decays across joins, and uses short fades or held voiced cycles where a phrase needs more room. Keep attacks clear and pauses intact. Use the measured room return consistently. Keep the city and water cues in their established picture positions and retain the clear landing pause. Do not change cue count, source order or placement just to fill space.
6. **Move all text timing with the voice.** Keep the caption interval and each spoken landmark attached to the same phrase shift as its waveform. Keep the approved final SRT and spoken cue table together with the matching WAV. Do not copy their text or identifying labels into a public log. Final narration expects 19 captions and 25 spoken timing marks. The earlier Crossing base has its own 16-caption and 19-mark files. Do not mix the two timing sets.
7. **Check speech and captions.** Inspect the spoken phrases against the approved script, confirm each caption follows the audible phrase and each word mark falls inside its caption. Confirm ordering, no overlap, clear phrase boundaries, and silence during the landing. A speech recognizer can flag possible missed or changed words, but it does not replace listening to the finished mix. Listen through transitions and the final ending at normal speed.
8. **Measure and verify the WAV.** Reopen the written WAV and confirm stereo PCM 24 bit, 48 kHz, 7,776,000 samples per channel and a 162 second duration. The build targets -16 LUFS integrated and less than -1 dBTP. The recorded final master check reports -16 LUFS and -1.3 dBTP. Confirm finite samples and the documented unchanged ranges. The verifier also makes a temporary 320 kbps AAC encode, decodes it and checks both channels for sample alignment and level.
9. **Mux without touching picture.** Map the source video stream and approved WAV, copy video, encode the audio as ALAC, preserve the 48 kHz clock, and strip unrelated metadata and chapters as shown in the handoff. Do not render or resize pictures for a sound-only replacement. Reopen the result and compare its decoded audio to the reference WAV. Check video packet/frame identity and presentation timing. If an optional caption stream is added, compare its decoded text and timings with the approved SRT and confirm it is off by default.
10. **Recheck after every later encode.** Playback AAC is lossy, so compare decoded two-channel audio to the WAV in overlapping windows and require zero measured sample offset. Recheck integrated loudness and true peak on the encoded delivery. Keep the WAV as the sound reference for later picture-only versions.

## Edit decisions

- Preserve sample-identical regions and source phrasing wherever no approved change requires an edit.
- Make the smallest approved phrase edit. Match its beginning and ending to the surrounding score, and preserve the consonant attack, natural pauses and room decay.
- Keep script, waveform, captions and spoken landmarks as one timed change. Reject a pass if any one of them drifts or overlaps the next phrase.
- Keep the established route cues and landing pause. Recheck the city and open-water cues against the finished picture after any timing change.
- A picture change in the final 15 seconds does not itself authorize a sound change. Compare the final soundtrack and duration with the approved reference before accepting a new master.

## Authoritative implementation references

- `film/heart/sound/HANDOFF.md` gives the current finish, Crossing rebuild, mux and comparison commands.
- `film/heart/sound/pickups.py::assemble` checks the six approved final edits against the source, signed PCM digests and exclusive sample bounds.
- `film/heart/sound/crossing.py::run`, `splice`, and `text_tracks` rebuild the base, limit the replacement interval, and keep captions and word marks aligned.
- `film/heart/sound/edit.py::speech`, `captions`, `preserve`, `check`, `master`, and `save` apply the clock, preserve source ranges, check speech-caption timing, and meter the WAV.
- `film/heart/sound/verify.py::verify` and `encoded` check the final narration files and AAC decode alignment.
- `film/heart/compare.py::sound` checks encoded playback against the WAV by channel and time window. `film/heart/playback.py::make` creates the separate playback copy.
- `film/heart/test_invitation.py::TimingTest` and `RecordingTest` cover fictional timing examples, exact PCM restoration, edit bounds and protected sound windows. They do not replace listening review.
- `docs/STATUS.md` records the latest published playback check. `docs/HANDOVER.md` points new work at the revised Invitation and current sound handoff.

## Limits and open items

The repository documents source-based reconstruction and deterministic restoration, but contains no private recordings or final delivery media. A new voice take, script change, music replacement, or sound redesign needs the owner's approval and authorized private source material. No new provider call or generation is part of this workflow. For the current picture-only Morning arrival revision, retain the approved sound master and verify its sync after mux.
