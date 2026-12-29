"""Read the six title windows and resolve their 24 fps movie and voice clocks."""

import json
import re
from pathlib import Path
from narrative import PAUSES, WORDS, CHAPTERS, REFERENCE


def chapter(frame):
    return next(i for i, (_, start, stop) in enumerate(CHAPTERS, 1) if start <= frame < stop)


def records(path):
    raw = json.loads(Path(path).read_text())
    if isinstance(raw, dict):
        raw = raw.get('shots') or raw.get('designs') or []
    keyed = {s['code']: s for s in raw}
    if len(raw) != len(PAUSES) or keyed.keys() != PAUSES.keys():
        raise ValueError('The active register needs exactly the six selected titles')
    out = {}
    for k, slot in PAUSES.items():
        s = keyed[k]
        a, b = s['start'], s['stop']
        samples = s['frames']
        if not (
            0 <= a < b <= 3888 and len(samples) == 3 and a <= samples[0] < samples[1] < samples[2] < b
        ):
            raise ValueError('Check the three clocks in ' + k)
        word = s.get('words', '')
        proposed = word if k == 'OP36' and word.isalpha() else WORDS[k]
        hero = (s.get('hero') or s.get('word') or proposed).strip().upper()
        if k != 'OP36' and hero != WORDS[k]:
            raise ValueError('Unexpected title in ' + k)
        if (s.get('accent') or '').strip() or not hero or (k == 'OP36' and len(hero.split()) != 1):
            raise ValueError('Use a single line for ' + k)
        labels = s.get('labels') or ['Enter', 'Main beat', 'Leave']
        if len(labels) != 3 or not all(isinstance(x, str) and x.strip() for x in labels):
            raise ValueError('Check the action labels for ' + k)
        out[k] = dict(
            labels=labels,
            code=k,
            start=a,
            stop=b,
            frames=samples,
            hero=hero,
            pause=slot,
            techniques=s.get('techniques') or [REFERENCE[k][0]],
        )
    return out


def cues(path):
    # Only the clock lines are needed. A phrase start is distinct from a word onset.
    lines = Path(path).read_text(encoding='utf-8-sig').splitlines()
    marks = {}
    for n, line in enumerate(lines[1:], 1):
        m = re.match(r'(\d+):(\d+):(\d+),(\d+)\s+-->', line)
        if not m or not lines[n - 1].isdigit():
            continue
        h, t, s, ms = map(int, m.groups())
        marks[int(lines[n - 1])] = (h * 3600 + t * 60 + s) * 1000 + ms
    if marks.get(9) != 67805:
        raise ValueError('Recheck the shared city line in the revised mix')
    return dict(OP24=marks[2], OP26=marks[5], OP29=marks[8], OP30=marks[9], OP31=70893, OP36=marks[16])
