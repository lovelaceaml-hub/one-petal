# Sound for the two minute edit

Run the audio edit with NumPy, SciPy, SoundFile and FFmpeg. Use the original uncompressed stereo WAV, the score and the mixing data together. Keep the original and the result in private storage outside all checkouts.

```bash
python film/music/recut_sound.py --mix "$ORIGINAL_MIX" --out "$NEW_MIX"
```

Use a new output name ending in `.wav`. The command also writes a timing and level report with the same stem and a `.json` suffix. The master has 5,760,000 samples per channel, 24-bit stereo at 48 kHz. At 24 frames per second each picture covers 2,000 samples.

## Editing choices

The first 12.5 seconds preserve the original samples. The recorded opening handoff then blends into the revised placement. The score stays at its recorded tempo. The edit follows the original beats and lets sustained chords decay across each join. The isolated fifth note stays with the landing at 63.75 seconds. At the daytime return the four quiet chords play with a trace of leaf and tree air from the opening. The evening insects are filtered out of the returning chords.

Both original voices stay in their original order. The source has a mono voice and mono room return over a stereo score. The edit reapplies the original level envelopes to the score and uses the stereo difference to measure the gain applied to the mix. That allows the backing track to be subtracted. The measured hall response removes the original room tail, which is reapplied after the timing changes. The edit lengthens voiced sounds at matching cycles and leaves the attacks clear.

The route uses separate cues for the mountains, desert, city and ocean. The conjunction stays attached to the last word, with the initial sibilant over the water. The script checks that phrases stay separate, that all original lines appear, that the opening samples match and that the master passes the level check. Keep any encoded copies private.
