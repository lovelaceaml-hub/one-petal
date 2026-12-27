"""Play the lead-in and return around a native video player in the wooden TV wall."""

import argparse
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np
from heart.welcome import CW, DISPLAY, HEIGHT, Screen, W, mix, project, vector
from heart.welcome.close import ease, lens
from heart.welcome.close import render as composite
from heart.welcome.playback import HEIGHT as ph
from heart.welcome.playback import IMAGE, WIDTH
from heart.welcome.short import signature
from recut import deliver
from recut.look import LINES, gate, ink
from recut.picture import Reader

from .exposure import exposure
from .inside import PIX, PX, PY, Inside, panel_ready, room

# The narrator begins speaking again at the invitation. There is time for a clean
# music release before the native player and a new attack before the invitation.
ST = 1542
JOIN = 1584
STOP = 1779
EXTRA = 48
RETURN = 24
A = JOIN + EXTRA
R = JOIN - RETURN


class Ready:
    def image(self, i):
        # One continuous green surface, then the church name on the way out.
        a = panel_ready()
        q = signature(150 + 0.51 * (i - 1543))
        a[IMAGE] = cv2.resize(q, (WIDTH, ph), interpolation=cv2.INTER_AREA)
        return a

    def close(self):
        pass


def target(i):
    z, _, _, s, c = lens(i)
    _, eye = project(i)
    s *= z
    k = s * (-eye[1]) / (DISPLAY - eye[1])
    cx = 960 + k * (3 * CW / W - eye[0]) + eye[0] * s
    cy = 540 + s * (c - eye[2]) - k * (HEIGHT - eye[2])
    return float(k * CW * WIDTH / W), float(cx), float(cy), eye


class Entrance(Screen):
    """Use the existing monitor with a card that signals the player handoff."""

    def __init__(self, folder):
        self.show = Ready()
        self.has_movie = True
        self.focus = folder


class Projection:
    def __init__(self, master, daylight, focus, wall):
        self.main = Reader(master)
        self.base = Reader(daylight)
        self.monitor = Entrance(focus)
        self.wall = wall

    def close(self):
        self.main.close()
        self.base.close()
        self.monitor.close()

    def outside(self, i):
        return composite(i, self.monitor, exposure(i, self.base), lettering=False)

    def draw(self, i, p):
        from heart.welcome.close import load, reverse_map
        from recut.look import finish

        # Start with the facade camera's current screen size and lens shift.
        # Move the nodal point to the green wall and adjust focus independently.
        join = ease(p, 0.002, 0.16)
        if p <= 0.002:
            return self.outside(i)
        if p >= 0.99999:
            return self.wall.astype('u2') * 257
        size, cx, cy, eye = target(i)
        new = math.exp((1 - p) * math.log(size) + p * math.log(1008.0))
        u = cx + (960 - cx) * p
        v = cy + (540 - cy) * p
        old = DISPLAY - eye[1]
        # Move past the glass in perspective. Avoid a visible focus jump
        # by interpolating camera disparity instead of world-space distance.
        tr = ease(p, 0.00, 0.948)
        sensor = 1 / ((1 - tr) / old + tr / 2.225)
        arc = ease(p, 0.02, 0.86)
        ox = eye[0] + (3 * CW / W - eye[0]) * arc
        oz = eye[2] + (HEIGHT - eye[2]) * arc
        ray = Inside(new, sensor, ox, oz, u, v)
        panel = self.monitor.show.image(i)
        dim = ease(p, 0.20, 0.93)
        panel = mix(panel, panel_ready(), dim)
        indoor = room(ray, panel).astype('f')
        mask = ray.aperture()
        if mask.min() > 0.99999:
            return np.uint16(indoor * 257.0)
        # Match the two-pass Cycles sensor to the interior rays at the glazing.
        neg, depth = load(self.monitor.focus)
        ds = (sensor - DISPLAY) / sensor
        scale = 1.0 / (ds * ray.unit)
        xcenter = ox + ds * (ray.cx - ox + (960.0 - u) * ray.unit)
        zcenter = oz + ds * (HEIGHT - oz + (v - 540.0) * ray.unit)
        y, x = np.mgrid[:1080, :1920].astype('f') + 0.5
        ax, ay = reverse_map(
            depth,
            ray.eye,
            float(scale),
            float(zcenter),
            (x + float(xcenter * scale)).astype('f'),
            y,
        )
        exterior = cv2.remap(
            neg, ax.astype('f'), ay.astype('f'), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
        )
        exterior = finish(exterior, i).astype('f') / 257.0
        # Silvery twilight reflection holds in the sash until the camera
        # focuses through it. Glazing scatter leaves the name legible.
        glass = cv2.GaussianBlur(exterior, (0, 0), 2.0)
        light = (
            indoor * vector(0.852, 0.861, 0.829)
            + glass * 0.122
            + (exterior - glass) * 0.18
            + vector(10.0, 8.0, 6.0)
        )
        q = mix(light, indoor, ease(p, 0.0, 0.51))
        # Slight progressive defocus in the foreground aluminium. Blur the
        # premultiplied edge instead of diffusing the film behind it.
        transparency = 1.0 - mask
        bg = exterior * transparency[..., None]
        sigma = 0.36 + 10.4 * ease(p, 0.04, 0.72)
        if sigma > 2.5:
            div = 2 if sigma < 5 else 4

            def soft(q):
                sm = cv2.resize(q, (1920 // div, 1080 // div), interpolation=cv2.INTER_AREA)
                return cv2.resize(
                    cv2.GaussianBlur(sm, (0, 0), sigma / div),
                    (1920, 1080),
                    interpolation=cv2.INTER_LINEAR,
                )
        else:

            def soft(q):
                return cv2.GaussianBlur(q, (0, 0), sigma)

        t = soft(bg) + q * (1.0 - soft(transparency))[..., None]
        if join < 1.0:
            # Edge feathering into the same camera for the start and finish.
            scale2 = new / size
            dx = u - 0.5 - scale2 * (cx - 0.5)
            dy = v - 0.5 - scale2 * (cy - 0.5)
            old = cv2.warpAffine(
                self.outside(i),
                np.float32([[scale2, 0.0, dx], [0.0, scale2, dy]]),
                (1920, 1080),
                flags=cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_REPLICATE,
            )
            t = mix(old.astype('f') / 257.0, t, join)
        return np.uint16(np.clip(t * 257.0 + 0.5, 0.0, 65535.0))

    def frame(self, j, lead):
        if lead:
            if j <= ST:
                return self.main(j + 720)
            if j >= A - 1:
                return self.wall.astype('u2') * 257
            if j <= 1574:
                return self.outside(j)
            return self.draw(j, ease(j, 1574, A - 2))
        if j <= R + 1:
            return self.wall.astype('u2') * 257
        if j >= 1625:
            return self.monitor.apply(j, self.base(j))
        # Retrace the approach with one camera. Draw type once in screen space
        # after the last section of the window frame is in view.
        k = 1625
        motion = 1 - ease(j, R + 1, 1625)
        picture = self.draw(k, motion)
        if j >= 1590:
            # At 1590 the foreground jamb is still at the top of the frame.
            # Delay the first fade by twelve frames to keep the words on plaster.
            power = gate(j, 1602, 1658, 10, 15)
            if power > 0:
                ink(
                    picture,
                    LINES['invite'],
                    960,
                    170.0,
                    'light',
                    83,
                    power,
                    align='center',
                    shadow=0.65,
                )
        return picture


def render(lead, stage, folder):
    index = range(ST, A) if lead else range(R, STOP)
    tag = 'arrival' if lead else 'departure'
    path = folder / (tag + '.mkv')
    cmd = [
        'ffmpeg',
        '-nostdin',
        '-loglevel',
        'error',
        '-threads',
        '1',
        '-filter_threads',
        '1',
        '-f',
        'rawvideo',
        '-pix_fmt',
        'bgr48le',
        '-s',
        '1920x1080',
        '-framerate',
        '24',
        '-i',
        'pipe:0',
        '-vf',
        'scale=out_color_matrix=bt709:in_range=pc:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p10le',
        '-an',
        '-threads:v',
        '2',
        '-c:v',
        'ffv1',
        '-level',
        '3',
        '-g',
        '1',
        '-color_range',
        'tv',
        '-color_primaries',
        'bt709',
        '-colorspace',
        'bt709',
        '-color_trc',
        'bt709',
        '-n',
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        try:
            for j in index:
                a = stage.frame(j, lead)
                assert a.shape == (1080, 1920, 3) and a.dtype == np.uint16
                p.stdin.write(np.ascontiguousarray(a))
                if j % 24 == 0:
                    print(tag, j, flush=True)
        finally:
            p.stdin.close()
        assert p.wait() == 0
    print('rendered', path.name, len(index), flush=True)


def setup(lead):
    if lead:
        return 'arrival', 0, 2262, 90, 2352, '01 - Journey to the television.mp4', 7670
    return 'departure', 2499, 3888, 219, 1608, '03 - Invitation and return.mp4', 11100


def audio(lead, path, wave):
    # Fade out the score before the final 1.6 seconds of silence on the arrival.
    # The return picks up a second of the existing music before the next line.
    t = setup(lead)[4]
    if lead:
        filt = 'atrim=end_sample=4627200,asetpts=PTS-STARTPTS,afade=t=out:ss=4584000:ns=43200:curve=qsin,apad=whole_len=4704000'
    else:
        filt = 'atrim=start_sample=4560000,asetpts=PTS-STARTPTS,afade=t=in:ss=0:ns=43120:curve=qsin'
    subprocess.run(
        [
            *deliver.FFMPEG,
            '-threads',
            '1',
            '-i',
            str(wave),
            '-map',
            '0:a:0',
            '-af',
            filt,
            '-c:a',
            'pcm_s24le',
            '-map_metadata',
            '-1',
            str(path),
        ],
        check=True,
    )
    assert deliver.info(path)[0]['duration_ts'] == t * 2000


def encode(lead, folder, master, wave):
    tag, j, k, n, count, filename, kbps = setup(lead)
    assert k - j + n == count
    out = folder / filename
    if out.exists():
        raise FileExistsError(out)
    chunk = folder / (tag + '.mkv')
    edit = folder / (tag + '.wav')
    audio(lead, edit, wave)
    tmp = folder / (tag + '-working.mp4')
    # Normalize the frame counter before and after the splice. FFV1 is 10 bit too.
    trim = f'trim=end_frame={k}' if lead else 'trim=start_frame=0'
    seek = [] if lead else ['-ss', str(j / 24.0)]
    main = f'[0:v]{trim},setpts=N/(24*TB)[main];'
    bridge = f'[1:v]trim=end_frame={n},setpts=N/(24*TB)[bridge];'
    order = '[main][bridge]' if lead else '[bridge][main]'
    graph = (
        main
        + bridge
        + order
        + 'concat=n=2:v=1:a=0,settb=1/24000,setpts=1000*N,zscale=rangein=limited:range=limited:dither=ordered,format=yuv420p[out]'
    )
    args = [
        *deliver.FFMPEG,
        '-threads',
        '1',
        '-filter_complex_threads',
        '1',
        *seek,
        '-i',
        str(master),
        '-threads',
        '1',
        '-i',
        str(chunk),
        '-i',
        str(edit),
        '-filter_complex',
        graph,
        '-map',
        '[out]',
        '-fps_mode',
        'cfr',
        '-r',
        '24',
        '-c:v',
        'libx264',
        '-threads:v',
        '2',
        '-preset',
        'fast',
        '-tune',
        'film',
        '-b:v',
        str(kbps) + 'k',
        '-profile:v',
        'high',
        '-level:v',
        '4.1',
        '-g',
        '48',
        '-keyint_min',
        '12',
        '-bf',
        '3',
        '-color_range',
        'tv',
        '-color_primaries',
        'bt709',
        '-colorspace',
        'bt709',
        '-color_trc',
        'bt709',
        '-x264-params',
        'colorprim=bt709:transfer=bt709:colormatrix=bt709',
        '-passlogfile',
        str(folder / (tag + '-x264')),
    ]
    subprocess.run([*args, '-pass', '1', '-an', '-f', 'null', '-'], check=True)
    print(tag, 'first pass', flush=True)
    subprocess.run(
        [
            *args,
            '-pass',
            '2',
            '-map',
            '2:a:0',
            '-c:a',
            'aac',
            '-b:a',
            '320k',
            '-ar',
            '48000',
            *deliver.TAIL,
            str(tmp),
        ],
        check=True,
    )
    deliver.check(tmp, count, master=False)
    if tmp.stat().st_size > 104857600:
        raise ValueError('Streaming reel exceeds the transfer size')
    tmp.replace(out)
    print(tag, count, out.stat().st_size, flush=True)


def build(master, daylight, wave, focus, folder):
    if folder.exists():
        raise FileExistsError('Use a fresh folder for each screening')
    deliver.check(master, 3888)
    deliver.check(daylight, 2880)
    if deliver.audio_hash(master) != deliver.audio_hash(wave):
        raise ValueError('The soundtrack does not match the film')
    folder.mkdir(parents=True)
    wall = room()
    if not cv2.imwrite(str(folder / 'wall.png'), wall):
        raise OSError('Could not write the aligned player background')
    print('Player aperture fractions', PX / 1920, PY / 1080, PIX / 1920, PIX / 1920, flush=True)
    stage = Projection(master, daylight, focus, wall)
    try:
        for lead in (True, False):
            render(lead, stage, folder)
            encode(lead, folder, master, wave)
    finally:
        stage.close()


if __name__ == '__main__':
    cv2.setNumThreads(1)
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('master', 'daylight', 'wave', 'focus', 'folder'):
        parser.add_argument(name, type=Path)
    build(**vars(parser.parse_args()))
