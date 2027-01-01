"""Read sampled frame clocks once at the native 24 fps source cadence."""

import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path

from narrative import BRIDGES, CHAPTER_FRAMES, QUIET
from board import records
import av


def digest(f):
    with f.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_clocks(shots):
    shots = records(shots).values()
    required = {i for v in CHAPTER_FRAMES for i in v}
    for times, labels, codes in QUIET.values():
        required.update(times)
    for v in BRIDGES.values():
        for item in v[3:5]:
            required.update(item[0])
    return sorted({int(i) for r in shots for i in r['frames']} | required)


def grab(movie, destination, shots, subset=None, width=1280, clean_plates=None, reuse=None):
    movie, destination = Path(movie), Path(destination)
    clocks = read_clocks(shots) if subset is None else sorted(set(subset))
    if width <= 0 or width % 16:
        raise ValueError('Sample width must be a positive multiple of 16')
    if any(i < 0 or i >= 3888 for i in clocks):
        raise ValueError('Requested a picture outside the 24 fps master')
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    manifest = destination / 'pictures.json'
    fingerprint = digest(movie)
    state = dict(fps=24, first=0, stop=3888, width=width, sha256=fingerprint, frames={})
    import os

    if clean_plates:
        # Use the project's own verified two-window compositor on the unmodified
        # source. A finished film already has these repairs and needs no patch.
        os.environ['ONE_PETAL_CLEAN'] = str(Path(clean_plates).resolve())
        from clean import active, restore
        import cv2
        from PIL import Image

        cv2.setNumThreads(1)
        state['restoration_sha256'] = digest(Path(clean_plates))
    if reuse and not manifest.exists():
        reuse = Path(reuse)
        original = json.loads((reuse / 'pictures.json').read_text())
        if (
            original['sha256'] != fingerprint
            or original['width'] != width
            or original.get('restoration_sha256')
        ):
            raise ValueError('Reusable proof must match the unmodified movie and width')
        for i in clocks:
            if clean_plates and active(i):
                continue
            dst = destination / f'{i}.jpg'
            src = reuse / f'{i}.jpg'
            info = original['frames'].get(str(i))
            if not info or not src.exists() or digest(src) != info['sha256']:
                continue
            if not dst.exists():
                os.link(src, dst)
            state['frames'][str(i)] = info
    if manifest.exists():
        existing = json.loads(manifest.read_text())
        if existing.get('restoration_sha256') != state.get('restoration_sha256'):
            raise ValueError('Use a fresh cache when the restoration changes')
        for k in state.keys() - {'frames'}:
            if existing[k] != state[k]:
                raise ValueError('Use a new folder when the source or proof size changes')
        state['frames'] = existing['frames']

    def ready(i):
        f = destination / f'{i}.jpg'
        return f.exists() and digest(f) == state['frames'].get(str(i), {}).get('sha256')

    clocks = [i for i in clocks if not ready(i)]
    with av.open(str(movie)) as inp:
        st = inp.streams.video[0]
        if (st.codec_context.width, st.codec_context.height, st.average_rate, st.frames) != (
            1920,
            1080,
            24,
            3888,
        ):
            raise ValueError('Wrong master format')
        st.codec_context.thread_count = 1
        before = -1000
        for k, i in enumerate(clocks):
            pl = Fraction(i, 24) / st.time_base
            if pl.denominator != 1:
                raise ValueError('Fractional video clock')
            if i - before > 28:
                inp.seek(int(pl), stream=st)
                it = inp.decode(st)
            frame = next(f for f in it if f.pts >= pl)
            if frame.pts != pl or frame.time_base != st.time_base:
                raise ValueError(f'Expected film frame {i}')
            if clean_plates and active(i):
                bgr = frame.reformat(format='bgr24', src_colorspace='ITU709').to_ndarray()
                rgb = cv2.cvtColor(restore(i, bgr), cv2.COLOR_BGR2RGB)
                img = Image.fromarray(
                    cv2.resize(rgb, (width, 9 * width // 16), interpolation=cv2.INTER_AREA)
                )
            else:
                img = frame.reformat(
                    width=width,
                    height=9 * width // 16,
                    format='rgb24',
                    src_colorspace='ITU709',
                    interpolation='AREA',
                ).to_image()
            file = destination / f'{i}.jpg'
            staged = file.with_suffix('.part')
            img.save(staged, 'JPEG', quality=93, subsampling=0)
            staged.replace(file)
            state['frames'][str(i)] = {
                'pts': frame.pts,
                'clock': str(frame.time_base),
                'sha256': digest(file),
            }
            before = i
            if not k % 10:
                manifest.write_text(json.dumps(state, indent=2) + '\n')
    manifest.write_text(json.dumps(state, indent=2) + '\n')
    print(f'{len(clocks)} new, {len(state["frames"])} distinct source clocks', flush=True)
    return state


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('movie', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('shots', type=Path)
    parser.add_argument('--subset', nargs='+', type=int)
    parser.add_argument('--width', type=int, default=1280)
    parser.add_argument('--clean-plates', type=Path)
    parser.add_argument('--reuse', type=Path)
    grab(**vars(parser.parse_args()))
