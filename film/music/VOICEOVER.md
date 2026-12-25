# Voiceover (script approved 25 December 2026; three voices share the film)

Three warm, unhurried voices, Nora, Alexander and Alexandra, close to the microphone, each speaking to one person. Each carries one part of the story, and all three join for the last line. No announcer tone. The voice repeats the words on screen when they are on screen, so the two never compete. It is silent at 45.0 s when the petal lands.

| Starts | Must end by | Line | On screen at the same time | Voice |
|---|---|---|---|---|
| 0.9 | 3.4 | Love made this. | Love made this. | Nora |
| 8.0 | 11.0 | Every petal, made with care. | nothing | Nora |
| 15.3 | 18.0 | New Jerusalem Pangyo Temple, South Korea. | the same place name | Alexandra |
| 18.6 | 21.0 | Love travels far. | Love travels far. | Alexander |
| 23.6 | 26.6 | Across mountains and deserts, | nothing | Alexander |
| 28.4 | 30.6 | cities and seas, | nothing | Alexander |
| 33.6 | 36.6 | all the way to Las Vegas. | Las Vegas | Nora |
| 47.6 | 49.2 | You are invited. | You are invited. | Alexandra |
| 49.5 | 52.4 | 6720 West Sahara Avenue. | the address | Alexandra |
| 57.6 | 60.6 | The love that holds the earth, | nothing | Alexander |
| 62.8 | 65.6 | and every star, | nothing | Alexander |
| 67.9 | 70.4 | God is love. | God is love. | Alexander |
| 73.7 | 76.2 | We love because he first loved us. | the verse | Nora |
| 76.4 | 78.4 | Come and see. | end card | All three together |

## Recording, 25 December 2026
- ElevenLabs, model Eleven v4, default settings, 44.1 kHz mono MP3 at 128 kbps. The untouched files stay with the owner (`voice/original/`, not in this repository).
- Voices from the ElevenLabs library: Nora (soft, calm, motherly), Aurora (calm and steady), Alexander (warm and grounded). No real person known to the project was cloned.
- Full script prompt: `[warmly]`, then the 14 lines above with `[long pause]` between them. Two takes per voice.
- Alexandra (young, natural, conversational) was added the same day with one full take. The number was written as "Sixty-seven twenty" from the start, so no address take was needed.
- Address prompt: `[warmly] All the way to Las Vegas. [long pause] You are invited. [long pause] Sixty-seven twenty West Sahara Avenue. [long pause] The love that holds the earth,`. Two takes per voice. Needed because every full take read the number as "six thousand seven hundred twenty".
- `voice/takes.json` says which take each line uses, `voice/mix.py <voice>` places the lines and mixes them under the score. Five starts moved by up to 0.25 s so that no line runs into the next: 15.2, 18.85, 49.45, 73.55 and 76.65 s are the final starts.
- The voice recordings and every mix that holds them stay out of this repository and off GitHub. The film joined on GitHub has the music alone (`score.wav`); the mix `together` is put onto the finished film at home.
- To make the finished mix: `python film/music/voice/mix.py together --out FOLDER` writes `mix_together.wav`. It needs ffmpeg, the packages numpy, scipy and soundfile, and the recordings. With the score and the takes of 25 December 2026 its sha256 begins with `7f51084af2da2123`. Earlier mixes of the same name have another cast.
- Mix names: `together` (Nora, Alexander and Alexandra, as in the table) and one name per single voice. The owner chose this cast on 25 December 2026 and asked for Nora on "all the way to Las Vegas". Aurora was recorded too and is not used in the film.
- Measured: -16.1 to -16.2 LUFS, true peak -1.3 dBFS, 78.75 s, no voice from 40.0 to 47.4 s (the petal lands at 45.0 s). A speech checker (Whisper small) wrote down all 14 lines correctly from the mixes. Nobody has judged the sound by ear yet.
