"""Reproject the first spiral from the original Blender scene without redoing the web.

Run in the staged lens directory. Keep the approved 24 fps source master.
The four groups below start on independent pictures in the original edit.
"""
import argparse
import time
from contextlib import ExitStack
from pathlib import Path

import av
import cv2
import numpy as np

from flight_curve import FIRST, LAST, REVEAL
from lens import Camera
from heart.welcome.replace import packets, parameter_sets
from recut import deliver
from recut.look import finish
from recut.picture import Reader, writer

# Half-open boundaries of independent picture groups in the retained master.
BOUNDS = (2819, 2867, 2915, 2963, 3107)
GROUPS = tuple(zip(BOUNDS, BOUNDS[1:]))
COUNT = LAST + 1 - FIRST
LOW, HIGH = FIRST + REVEAL[0], FIRST + REVEAL[-1]


def render(master, work, index, threads):
    first, stop = GROUPS[index]
    out = work / f'core-{first}.mp4'
    if threads < 1 or out.exists():
        raise ValueError('Use a free output path and at least one thread')
    prior = Reader(master)
    cam = Camera(1920, web=False)
    start = time.monotonic()
    try:
        with writer(out, stop - first, threads) as pipe:
            for i in range(first, stop):
                if LOW <= i <= HIGH:
                    rgb = cam.render(i)
                    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
                    image = finish(bgr, 2016 + (i - FIRST) * 20 / 28)
                else:
                    image = prior(i)
                if image.dtype != np.uint16 or image.shape != (1080, 1920, 3):
                    raise ValueError('Expected a full-resolution 16-bit working image')
                pipe.write(np.ascontiguousarray(image))
                if i % 8 == 0 or i + 1 == stop:
                    print(i, stop - 1, round(time.monotonic() - start, 2), flush=True)
        deliver.check(out, stop - first, silent=True)
    finally:
        prior.close()


def assemble(master, work):
    """Keep both bookends, the cosmic web and the heart bit for bit."""
    output = work / f'{FIRST}-{LAST + 1}.mp4'
    if output.exists():
        raise FileExistsError(output)
    expected = deliver.packets(master, 3888)[FIRST:LAST + 1]
    with ExitStack() as stack:
        src = stack.enter_context(av.open(str(master)))
        track = src.streams.video[0]
        config = parameter_sets(track)
        segments = {}
        owners = {}
        for a, b in GROUPS:
            path = work / f'core-{a}.mp4'
            expected[a-FIRST:b-FIRST] = deliver.check(path, b-a, silent=True)
            source = stack.enter_context(av.open(str(path)))
            (stream,) = source.streams
            if parameter_sets(stream) != config:
                raise ValueError('Different HEVC parameter sets')
            segments[a] = iter(packets(source, stream, a-FIRST, b-a))
            owners.update({i: a for i in range(a, b)})
        mux = stack.enter_context(av.open(str(output), 'w', format='mp4',
            options={'video_track_timescale': '24000', 'movflags': '+faststart'}))
        video = mux.add_stream_from_template(track)
        video.codec_context.codec_tag = 'hvc1'
        count = 0
        for packet in src.demux(track):
            if packet.dts is None:
                continue
            i = packet.dts // 1000 + 2
            if i < FIRST:
                continue
            if i > LAST:
                break
            if i != FIRST + count or packet.dts != (i-2)*1000:
                raise ValueError('Reel clock mismatch')
            frame = packet.pts // 1000
            if i in (FIRST, *BOUNDS) and (frame != i or not packet.is_keyframe):
                raise ValueError('Source group is not independent')
            if not FIRST <= frame <= LAST or owners.get(i) != owners.get(frame):
                raise ValueError('Frame crosses the join')
            if i in owners:
                packet = next(segments[owners[i]])
            else:
                packet.pts -= FIRST * 1000
                packet.dts -= FIRST * 1000
            packet.stream = video
            mux.mux(packet)
            count += 1
        if count != COUNT or any(next(s, None) is not None for s in segments.values()):
            raise ValueError('Incomplete group')
    if deliver.check(output, COUNT, silent=True) != expected:
        raise ValueError('A compressed picture changed in the join')
    return output


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('master', type=Path)
    cli.add_argument('work', type=Path)
    cli.add_argument('--group', type=int, choices=range(len(GROUPS)))
    cli.add_argument('--threads', type=int, default=1)
    args = cli.parse_args()
    args.work.mkdir(exist_ok=True, parents=True)
    if args.group is None:
        print(assemble(args.master, args.work))
    else:
        render(args.master, args.work, args.group, args.threads)
