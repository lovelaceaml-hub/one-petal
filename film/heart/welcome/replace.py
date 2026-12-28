"""Replace only the dusk television in a retained Heart master.

This works after the rendering cache has been retired. Supply two original
lossless-sound masters and a local video. No third-party video is bundled.
"""

import argparse
import hashlib
import os
import struct
import subprocess
import tempfile
from contextlib import ExitStack
from fractions import Fraction
from pathlib import Path

import av
import cv2
import numpy as np
from heart import edit
from heart.welcome import Screen
from recut import deliver
from recut.picture import Reader, writer

START, SPLIT, STOP = 2148, 2352, 2520
COUNT = edit.CUTS[-1]
CLOCK = 1000


def parameter_sets(track):
    """Match the HEVC bitstream parameters but allow different encoder notes."""
    data = track.codec_context.extradata
    if len(data) < 23 or data[0] != 1 or data[21] & 3 != 3:
        raise ValueError('Expected a four-byte length HEVC configuration')
    fields = [data[:22]]
    pos = 23
    for _ in range(data[22]):
        kind, number = struct.unpack_from('>BH', data, pos)
        pos += 3
        for _ in range(number):
            (length,) = struct.unpack_from('>H', data, pos)
            pos += 2
            if kind & 63 in (32, 33, 34):
                fields.append(data[pos : pos + length])
            pos += length
    if pos != len(data) or len(fields) < 4:
        raise ValueError('Incomplete VPS, SPS or PPS')
    return tuple(fields)


def packets(container, track, index, length):
    """Verify independent reel boundaries in decode and presentation order."""
    if track.frames != length or track.time_base != Fraction(1, 24000):
        raise ValueError('Unexpected picture clock')
    j = 0
    for packet in container.demux(track):
        if packet.dts is None:
            continue
        if packet.dts != (j - 2) * CLOCK or not 0 <= packet.pts < length * CLOCK:
            raise ValueError('Unexpected decode or presentation timestamp')
        if j == 0 and not (packet.is_keyframe and packet.pts == 0):
            raise ValueError('Reel needs a closed picture group at the start')
        packet.pts += index * CLOCK
        packet.dts += index * CLOCK
        j += 1
        yield packet
    if j != length:
        raise ValueError('Incomplete replacement reel')


def splice(master, replacements, output):
    """Interleave the original lossless audio and the two revised picture reels."""
    if output.exists() or tuple((a, b) for a, b, _ in replacements) != (
        (START, SPLIT),
        (SPLIT, STOP),
    ):
        raise ValueError('Use two complete evening reels and a new output path')
    splice_reels(master, replacements, output)


def splice_reels(master, replacements, output, *, extra_cuts=()):
    """Copy untouched packets. Subdivide only on verified, closed picture groups."""
    extra_cuts = tuple(extra_cuts)
    if any(type(i) is not int or not 0 < i < COUNT for i in extra_cuts):
        raise ValueError('Subdivisions must be interior frame numbers')
    cuts = sorted(set(edit.CUTS).union(extra_cuts))
    allowed = set(zip(cuts, cuts[1:]))
    ranges = [(a, b) for a, b, _ in replacements]
    if (output.exists() or not ranges or ranges != sorted(set(ranges))
            or not set(ranges).issubset(allowed)):
        raise ValueError('Use distinct complete reels in order and a new output path')
    boundaries = {i for pair in ranges for i in pair}
    owners = {i: a for a, b in ranges for i in range(a, b)}
    with ExitStack() as stack:
        source = stack.enter_context(av.open(str(master)))
        video, audio = source.streams
        config = parameter_sets(video)
        reels = {}
        for left, right, path in replacements:
            reader = stack.enter_context(av.open(str(path)))
            (stream,) = reader.streams
            if parameter_sets(stream) != config:
                raise ValueError('Use the same HEVC encoder parameters as the original')
            reels[left] = iter(packets(reader, stream, left, right - left))
        target = stack.enter_context(
            av.open(
                str(output),
                'w',
                format='mp4',
                options={'video_track_timescale': '24000', 'movflags': '+faststart'},
            )
        )
        out_v, out_a = (target.add_stream_from_template(track) for track in (video, audio))
        out_v.codec_context.codec_tag = 'hvc1'
        j = 0
        for p in source.demux(video, audio):
            if p.dts is None:
                continue
            if p.stream.index == audio.index:
                p.stream = out_a
            else:
                if p.dts != (j - 2) * CLOCK:
                    raise ValueError('Original decode time')
                if j in boundaries and not (p.is_keyframe and p.pts == j * CLOCK):
                    raise ValueError('Heart master has different cut points')
                if owners.get(j) != owners.get(p.pts // CLOCK):
                    raise ValueError('A picture crosses the edit')
                if j in owners:
                    p = next(reels[owners[j]])
                p.stream = out_v
                j += 1
            target.mux(p)
        if j != COUNT or any(next(gen, None) is not None for gen in reels.values()):
            raise ValueError('Incorrect number of pictures')


def verify(master, replacements, result):
    before = deliver.check(master, COUNT)
    for left, right, path in replacements:
        before[left:right] = deliver.check(path, right - left, silent=True)
    if before != deliver.check(result, COUNT):
        raise ValueError('The original pictures or supplied edits changed during the join')
    if deliver.audio_hash(master) != deliver.audio_hash(result):
        raise ValueError('The soundtrack changed')
    # Decode the entire picture track including both sides of every cut.
    subprocess.run(
        [
            *deliver.FFMPEG,
            '-threads',
            '2',
            '-i',
            str(result),
            '-map',
            '0:v:0',
            '-an',
            '-f',
            'null',
            '-',
        ],
        check=True,
    )
    changed = sum(b - a for a, b, _ in replacements)
    print(
        COUNT - changed,
        'retained pictures,',
        changed,
        'checked replacement pictures, unchanged lossless sound',
        flush=True,
    )


def render(daylight, clip, seconds, threads, work, focus=None, background=False):
    # A supplied movie is mandatory. Never select the old welcome graphic here.
    if background:
        # Daylight contains the original ungraded approach. Reapply the
        # same sky as the adjoining Invitation reel before replacing it.
        from heart.invitation import twilight
    player = Screen(movie=clip, start=seconds, focus=focus, background=background)
    base = Reader(daylight)
    reels = []
    try:
        for left, right in ((START, SPLIT), (SPLIT, STOP)):
            path = work / f'{left:04d}-{right:04d}.mp4'
            with writer(path, right - left, threads) as pipe:
                for i in range(left, right):
                    j = i - 720
                    q = player.read(j, base)
                    if background:
                        q = twilight(q, i, None)
                    still_frame = 2346 if background else (2328 if player.focus else 2316)
                    if i == still_frame and not cv2.imwrite(
                        str(work / 'screen.png'), q
                    ):
                        raise OSError('Still export failed')
                    pipe.write(np.ascontiguousarray(q))
            deliver.check(path, right - left, silent=True)
            reels.append((left, right, path))
    finally:
        player.close()
        base.close()
    return reels


def replace(master, daylight, clip, output, seconds=0.0, threads=3, focus=None, background=False):
    if background and focus is not None:
        raise ValueError('Choose one entrance camera.')
    if threads < 1 or output.exists() or output.suffix.lower() != '.mp4':
        raise ValueError('Use a new MP4 path and one or more threads')
    still = output.with_suffix('.png')
    if still.exists():
        raise FileExistsError('Use a new name for the screen still')
    deliver.check(master, COUNT)
    deliver.check(daylight, 2880)
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        work = Path(td)
        parts = render(daylight, clip, seconds, threads, work, focus, background)
        candidate = work / 'movie.mp4'
        splice(master, parts, candidate)
        verify(master, parts, candidate)
        # Same filesystem. A concurrent export cannot overwrite an earlier one.
        os.link(work / 'screen.png', still)
        try:
            os.link(candidate, output)
        except OSError:
            still.unlink()
            raise
    with output.open('rb') as f:
        print('Master SHA-256', hashlib.file_digest(f, 'sha256').hexdigest())


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('master', 'daylight', 'clip', 'output'):
        cli.add_argument(key, type=Path)
    cli.add_argument('--seconds', type=float, default=0.0)
    cli.add_argument('--background', action='store_true',
                     help='Play ten seconds on the TV with the original wide entrance camera.')
    cli.add_argument('--threads', type=int, default=3)
    cli.add_argument(
        '--close-up',
        dest='focus',
        type=Path,
        help='Cycles entrance layers, also set by ONE_PETAL_CLOSE',
    )
    replace(**vars(cli.parse_args()))
