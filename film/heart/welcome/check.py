"""Check the lobby at all 24 Hz samples. Optional private proof, no sound."""
from pathlib import Path
import argparse
import os
import subprocess
import time

import av
import cv2
import numpy as np

from recut.picture import Reader
from heart.welcome import (
    FIRST, STOP, DISPLAY, Rays, Screen, glass, points, project,
)
from heart.welcome.porch import aperture
from heart.welcome.programme import CW, CH, HEIGHT, H, W, art
from heart.welcome import playback


def geometry():
    # Check the printable artwork against the actual 3D clear openings.
    _, _, logo, word = art()
    samples = logo + word
    v, u = np.where(samples > .05)
    tx = ((u + .5) / W - .5) * CW
    tz = (.5 - (v + .5) / H) * CH + HEIGHT
    clear = []
    edges = []
    left, top = playback.LEFT, playback.TOP
    mx = (np.float64([left, left + playback.WIDTH]) / W - .5) * CW
    mz = (.5 - np.float64([top, top + playback.HEIGHT]) / H) * CH + HEIGHT
    for i in range(FIRST, STOP):
        mat, eye = project(i)
        for side in [False, True]:
            rays = Rays(i, side)
            y, x = rays.area
            assert 0 <= y.start < y.stop <= 1080 and 0 <= x.start < x.stop <= 1920
            a = aperture(rays) if side else rays.mask()
            assert np.isfinite(a).all() and a.min() >= 0 and a.max() <= 1.000001
            # Round-trip a grid of local points through the shifted lens.
            rx, rz = rays.at(DISPLAY)
            pixel = points(mat, rx[::13, ::13], DISPLAY, rz[::13, ::13])
            yy, xx = np.ogrid[y.start:y.stop:13, x.start:x.stop:13]
            assert np.abs(pixel[..., 0] - xx - .5).max() < .004
            assert np.abs(pixel[..., 1] - yy - .5).max() < .004
        if playback.ON <= i <= 1744:
            for depth in (.115, .167):
                k = (depth - eye[1]) / (DISPLAY - eye[1])
                x = eye[0] + (mx - eye[0]) * k
                z = eye[2] + (mz - eye[2]) * k
                # The whole movie fits between the remaining metal posts.
                assert np.abs(x).max() < .8715
                edges.append(glass(x, z, central_pane=True).min())
        if 1558 <= i <= 1745:
            for depth in [.115, .167]:
                factor = (depth - eye[1]) / (DISPLAY - eye[1])
                gx = (tx - eye[0]) * factor + eye[0]
                gz = (tz - eye[2]) * factor + eye[2]
                clear.append(glass(gx, gz).min())
    print('Lens and masks checked for', STOP - FIRST, 'frames.')
    print('Smallest clear margin in the sustained view, metres', round(float(min(clear)), 4))
    assert min(clear) > .007
    print('Minimum movie edge clearance, metres', round(float(min(edges)), 4))
    assert min(edges) > .014


def proof(folder):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'foyer.mp4'
    player = Reader(os.environ['DAY'])
    display = Screen()
    cmd = [
        'ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
        '-threads', '1', '-filter_threads', '1', '-f', 'rawvideo',
        '-pixel_format', 'bgr48le', '-video_size', '1920x1080', '-framerate', '24',
        '-i', 'pipe:0', '-an', '-vf', 'scale=out_color_matrix=bt709:in_range=pc:out_range=tv,format=yuv420p',
        '-threads', '1', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14',
        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
        '-movflags', '+faststart', str(path),
    ]
    panel, previous = [], None
    tic = time.monotonic()
    start, end = 1500, 1796
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for i in range(start, end):
                src = player(i)
                a = display.read(i, player)
                assert a.dtype == np.uint16 and a.shape == src.shape
                if i < FIRST or i >= STOP:
                    assert a is src
                else:
                    main = Rays(i)
                    side = Rays(i, porch=True)
                    outside = np.ones(a.shape[:2], bool)
                    outside[main.area] = False
                    outside[side.area] = False
                    # No projectors or glows outside the two window rectangles.
                    if not display.focus or not 1535 < i < 1736:
                        assert not np.any(np.bitwise_xor(a, src)[outside])
                    if 1558 <= i <= 1740:
                        delta = (a[main.area].astype('f') - src[main.area]) / 257.
                        if not display.has_movie:
                            assert float(delta[..., 1].mean()) > 14
                        else:
                            assert np.abs(delta).mean() > 1
                            frame = display.show.image(i)[playback.IMAGE]
                            assert np.array_equal(frame, display.show.pictures[i-playback.ON])
                        dr = cv2.resize(delta, (448, 170), interpolation=cv2.INTER_AREA)
                        if previous is not None:
                            panel.append((i, np.abs(dr - previous).mean()))
                        previous = dr
                    if i in (1559, 1583, 1628, 1670, 1702, 1735, 1748, 1752, 1756, 1761, 1764, 1768):
                        cv2.imwrite(str(folder / ('sample%04d.png' % i)),
                                    np.uint8(a[205:919, 353:1756] / 257. + .5))
                proc.stdin.write(a.tobytes())
                if i % 24 == 0:
                    print(i, 'elapsed', round(time.monotonic() - tic, 1), flush=True)
        finally:
            proc.stdin.close()
            display.close()
            player.close()
        assert proc.wait() == 0
    peak = max(panel, key=lambda w: w[1])
    print('Peak successive change inside the registered display', peak)
    assert .001 < peak[1]
    if not display.has_movie:
        assert peak[1] < 20.
    with av.open(str(path)) as verified:
        stream = verified.streams.video[0]
        assert stream.average_rate == 24 and len(verified.streams.audio) == 0
        stream.codec_context.thread_count = 1
        count = 0
        for frame in verified.decode(stream):
            assert frame.pts * frame.time_base == count / stream.average_rate
            assert not frame.is_corrupt
            count += 1
    assert count == end - start
    print('Decoded samples', count)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--proof', type=Path)
    args = p.parse_args()
    geometry()
    if args.proof is not None:
        proof(args.proof)
