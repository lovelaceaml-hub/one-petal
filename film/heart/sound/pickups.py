"""Apply the six recorded phrase edits to a fresh Crossing WAV.

The input folder holds private audio and a versioned edit list. Nothing
in the list selects a file path or runs a command.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

import numpy as np
import soundfile as sf

from . import edit

# Exclusive sample bounds are on the final 48 kHz clock. Protect the
# original city and sea cues, the landing note and the closing verse.
INTERVALS = ((6.62, 14.05), (65.68, 71.75), (90.26, 93.64),
             (105.63, 112.35), (114.705, 119.52), (123.95, 129.21))


def digest(data):
    return hashlib.sha256(data.astype('<i4', copy=False).tobytes()).hexdigest()


def pcm(path, frames):
    with sf.SoundFile(path) as source:
        if (source.samplerate != edit.SR or source.subtype != 'PCM_24'
                or source.channels != 2 or len(source) != frames):
            raise ValueError('Expected a 48 kHz, stereo 24-bit edit of the specified length')
        return source.read(dtype='int32')


def assemble(base, folder, output):
    if output.exists() or output.suffix.lower() != '.wav':
        raise ValueError('Choose an unused WAV path')
    if any((p / '.git').exists() for p in output.resolve().parents):
        raise ValueError('Keep private output outside the checkout')
    spec = json.loads((folder / 'edits.json').read_text(encoding='utf-8'))
    if spec.get('version') != 1:
        raise ValueError('Unknown edit list version')
    samples = pcm(base, edit.N)
    if digest(samples) != spec['source_pcm']:
        raise ValueError('Wrong base mix')
    for i, ((start, end), row) in enumerate(zip(INTERVALS, spec['cuts'], strict=True), 1):
        a, b = edit.S(start), edit.S(end)
        if [a, b] != row['bounds']:
            raise ValueError('A cut falls outside its window')
        data = pcm(folder / f'cut-{i:02d}.wav', b-a)
        if digest(data) != row['pcm']:
            raise ValueError('A recorded edit is missing or damaged')
        samples[a:b] = data
    if digest(samples) != spec['result_pcm']:
        raise ValueError('Check the version of the recorded edits')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        path = Path(td) / 'test.wav'
        sf.write(path, samples, edit.SR, subtype='PCM_24')
        if not np.array_equal(pcm(path, edit.N), samples):
            raise ValueError('Lossless sample check failed')
        os.link(path, output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('base', 'folder', 'output'):
        parser.add_argument(key, type=Path)
    assemble(**vars(parser.parse_args()))
