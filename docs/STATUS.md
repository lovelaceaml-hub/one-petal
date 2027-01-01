# Where the film stands

## Clear

**Current private master.** The film runs 2:42 at 1920 by 1080 and 24 fps. See the [review order](HANDOVER.md#clear), [lettering decisions](studio/TYPE.md#clear) and [restoration procedure](../film/heart/lettering/README.md#clear).

| Check | Verified result |
| --- | --- |
| Picture | All 3,888 frames decoded. Five HEVC Main 10 groups covering 236 frames match Light. The other 3,652 picture packets match Journey. |
| Retired titles | All 472 decoded frames across the six former title ranges match Journey pixel for pixel. The six comparison frames differ from the lettered Light print. |
| Preserved repairs | All 161 frames in the two [repairs](../film/heart/clear.json) match Light pixel for pixel. Samples at the heart, verse, invitation and final frame also match Light. |
| Sound | All 1,899 ALAC packets and their timing match both earlier masters. The 48 kHz audio matches the original 7,776,000 samples per channel. |

The 236 frames include neighbors needed for video compression. The two repairs affect 161 frames.

| Screening | Verified result |
| --- | --- |
| Full | Mean SSIM 0.992184, minimum 0.972902 at frame 2794. |
| Compact | Mean SSIM 0.979291, minimum 0.933006 at frame 48. |
| Both | Each contains 3,888 frames and 19 caption events. All 322 audio windows per print had zero measured offset. Integrated loudness was -16.1 LUFS and peak was -1.2 dBTP. |
| Chapters | Seven parts cover the 3,888 pictures once each. Across 302 audio checks the measured offset was zero. Minimum picture SSIM was 0.953716. |

**Recovery check, 29 December 2026.** A fresh assembly from Journey and the five clean groups matched the complete 438,678,819-byte master by SHA-256. The second verification checked the saved receipt against the Clear plan. A fresh comparison of the 103,928,736-byte viewing copy reproduced the compact picture and audio results above. The private register lists full digests. Keep the supplied SRT with its 19 optional cues and keep the two sets of recovery volumes separate.

Public release is a separate decision.

## Earlier editions

The measurements of each earlier edition are kept in [checks of earlier editions](studio/archive/STATUS-HISTORY.md).

| Edition | Length | What it is now |
| --- | --- | --- |
| [Light](studio/archive/STATUS-HISTORY.md#light) | 2:42 | Lettering study. Clear keeps its two picture repairs |
| [Journey](studio/archive/STATUS-HISTORY.md#journey) | 2:42 | Source of picture, sound and captions for Clear |
| [East to West](studio/archive/STATUS-HISTORY.md#east-to-west) | 2:42 | Parent of Journey |
| [Morning](studio/archive/STATUS-HISTORY.md#morning-checks) | 2:42 | Parent of East to West |
| [Invitation](studio/archive/STATUS-HISTORY.md#invitation-checks) and [Heart](studio/archive/STATUS-HISTORY.md#earlier-heart-close-up-162-seconds-at-24-fps) | 2:42 | Earlier cuts of the same film |
| [Daylight](studio/archive/STATUS-HISTORY.md#daylight-120-seconds-at-24-fps) | 2:00 | The first longer cut |
| [First cut](studio/archive/STATUS-HISTORY.md#earlier-verified-1080p-cut) | 1:18.75 | Source of the early scenes |
