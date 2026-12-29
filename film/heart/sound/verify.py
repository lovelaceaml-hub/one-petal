"""Independently decode Heart's delivery files and test a private stereo AAC encode."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
import soundfile as sf
if __package__:
    from . import edit
else:
    import edit


def alignment(x, y):
    """Estimate sample delay by comparing the same instants at nearby offsets."""
    test = x[128:-128:32].astype(np.float64)
    test /= np.sqrt(np.dot(test, test))
    scores = []
    for offset in range(-32, 33):
        probe = y[128+offset:len(x)-128+offset:32].astype(np.float64)
        scores.append(np.dot(test, probe)/np.sqrt(np.dot(probe, probe)))
    return int(np.argmax(scores))-32, round(float(np.max(scores)), 7)


def encoded(audio, path):
    with tempfile.TemporaryDirectory(dir=path.parent) as work:
        target = Path(work)/'audio.m4a'
        ff = ['ffmpeg', '-nostdin', '-v', 'error', '-filter_threads', '1', '-threads', '1']
        subprocess.run(ff + ['-i', path, '-map_metadata', '-1', '-c:a', 'aac',
                             '-b:a', '320k', '-threads', '1', target], check=True)
        probe = subprocess.check_output(['ffprobe', '-v', 'error', '-of', 'json',
            '-show_entries', 'stream=codec_name,sample_rate,channels,start_pts,duration_ts,time_base',
            target])
        stream = json.loads(probe)['streams'][0]
        if (stream['time_base'] != '1/48000' or stream['start_pts'] != 0 or
                stream['duration_ts'] != edit.N or stream['codec_name'] != 'aac' or
                int(stream['sample_rate']) != edit.SR or stream['channels'] != 2):
            raise ValueError('Unexpected encoded sample count or format')
        data = subprocess.check_output(ff + ['-i', target, '-f', 'f32le',
                                              '-threads', '1', 'pipe:1'])
        decoded = np.frombuffer(data, dtype='<f4').reshape(-1, 2)
        if not edit.N <= len(decoded) < edit.N+1024:
            raise ValueError('Unexpected AAC padding')
        decoded = decoded[:edit.N]
        offsets, correlation = zip(*(alignment(audio[:, c], decoded[:, c]) for c in (0, 1)))
        if any(offsets) or min(correlation) < .99:
            raise ValueError('Check AAC alignment')
        loud, true_peak = edit.original.meter(decoded)
        return dict(lufs=loud, dBTP=true_peak, offsets=offsets, correlation=correlation)


def verify(directory, reference_path, caption_path, word_path):
    path = directory/'heart-final.wav'
    assets = json.loads(path.with_suffix('.json').read_text())
    if (assets['samples'] != edit.N or assets['sample_rate'] != edit.SR or
            assets['frames'] != edit.DURATION*edit.FPS):
        raise ValueError('Unexpected report duration')
    srt, cues, spans = edit.captions(caption_path, word_path)
    if (path.with_suffix('.srt').read_text() != srt or
            path.with_suffix('.csv').read_text() != cues):
        raise ValueError('Caption text or times differ')
    audio = edit.original.read(path)
    if sf.info(path).subtype != 'PCM_24':
        raise ValueError('Expected PCM 24 bit')
    reference = edit.original.read(reference_path)
    edit.check(audio, reference, assets['anchors'], spans)
    # Verify the fifth note independently of the chapter boundaries.
    onset = audio[edit.S(93.67):edit.S(94.03)]
    old = reference[edit.S(63.67):edit.S(64.03)]
    if not np.array_equal(onset, old):
        raise ValueError('Landing moved')
    del reference
    loud, true_peak = edit.original.meter(audio)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    data = dict(sha256=digest, samples_per_channel=len(audio), unchanged=edit.LOCKED,
                captions=len(spans), spoken_cues=len(edit.WORDS), landing=93.75,
                pcm=dict(lufs=loud, dBTP=true_peak), aac=encoded(audio, path))
    print(json.dumps(data, indent=2))
    for entry in (data['pcm'], data['aac']):
        if abs(entry['lufs']+16)>.2 or entry['dBTP'] >= -1.:
            raise ValueError('Review loudness and true peak')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='Private Heart output directory')
    parser.add_argument('--daylight', type=Path, required=True, help='Daylight master WAV')
    parser.add_argument('--captions', type=Path, required=True, help='Daylight SRT')
    parser.add_argument('--words', type=Path, required=True, help='Daylight spoken cue CSV')
    args = parser.parse_args()
    verify(args.out, args.daylight, args.captions, args.words)
