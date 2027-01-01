"""Validate the illustration list, then print the inherited master frame numbers."""

import json
import os
from pathlib import Path

root = Path(os.environ['F'])
records = Path(os.environ['K']) / 'Finishing' / 'One Petal - Design records.json'
book = json.loads(records.read_text())
shots = json.loads((root / 'docs/studio/scenes.json').read_text())['scenes']
keys = {s['id'] for s in shots}
codes = {d['code'] for d in book['designs']}
frames = set()
assert len(codes) == len(book['designs']) == 14
for n, design in enumerate(book['designs'], 1):
    assert design['code'] == f'OP{n:02d}'
    assert design['shot'] in keys
    assert set(design['ids']) <= set(book['lessons'])
    assert set(design['related'].split(', ')) <= codes
    assert len(design['frames']) == len(design['labels']) == len(design['steps']) == 3
    assert (root / design['source']).is_file()
    for frame in design['frames']:
        assert 0 <= frame < 3888
        if frame < 3528:
            frames.add(frame)
print(*sorted(frames))
