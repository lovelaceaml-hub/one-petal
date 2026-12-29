"""Transmitted light and double exposures from the photographed plates.

The Blender meshes supply the projected silhouettes. Surface colour comes
from the movie on both sides of every edge. There is no second line, outline,
specular animation, shadow or independent motion for individual letters.
"""
from functools import lru_cache
import os
from pathlib import Path
import cv2 as cv
import numpy as np
import clean
import east
import petal
import west
from east.ridge import ridge
from petal.bud import flora
from space.cosmo import expose
from surface import reflect
from .choreography import cues
from .engine import H, W, font, shoot, smooth

PX = np.arange(W, dtype='f')[None, :] + .5
PY = np.arange(H, dtype='f')[:, None] + .5


@lru_cache(1)
def sources():
    dst = Path(os.environ['ONE_PETAL_TEXTURES'])
    with np.load(dst/'tissue.npz', allow_pickle=False) as z:
        return {name: z[name].astype('f') for name in z.files}


def sample(frame, x, y):
    u, v = np.broadcast_arrays(x, y)
    return cv.remap(frame, np.float32(u), np.float32(v), cv.INTER_LINEAR,
                    borderMode=cv.BORDER_REFLECT_101).astype('f', copy=False)


def tstep(v, low, high):
    t = np.clip((v-low)/(high-low), 0., 1.)
    return t*t*(3.-2.*t)


def channel(a):
    return a[..., None]


def grey(pic):
    return cv.cvtColor(pic, cv.COLOR_BGR2GRAY).astype('f', copy=False)


def area(coverage):
    x, y, w, h = cv.boundingRect(cv.compare(coverage, .00015, cv.CMP_GT))
    if not w:
        return None
    return np.s_[max(0, y-4):min(H, y+h+4), max(0, x-4):min(W, x+w+4)]


def planted(i, cue, coverage):
    """Map an iris of the original hillside with the actual camera matrix."""
    p = cue.word
    f = font(False)
    pens, w = f.pens(p.text, p.gap)
    left = f.data['bounds'][f.index[p.text[0]]][0]
    right = f.data['bounds'][f.index[p.text[-1]]][2]
    x0 = p.x + p.cap*p.skew*(left-.5*w)
    x1 = p.x + p.cap*p.skew*(pens[-1]+right-.5*w)
    face = np.float32([[x0, p.y-p.cap], [x1, p.y-p.cap], [x1, p.y], [x0, p.y]])
    m = cv.getPerspectiveTransform(face, cue.corners)
    # Fine coverage is filtered in projection space before the trees cut it.
    a = cv.warpPerspective(coverage, m, (W, H), flags=cv.INTER_LINEAR)
    a = cv.GaussianBlur(a, (7, 7), .67+.50*smooth(i, 669, 692))
    return a


def wall_face(i, pic, cue, sl):
    unit = np.float32([[0., 0.], [1., 0.], [1., 1.], [0., 1.]])
    a = cv.getPerspectiveTransform(cue.corners, unit).astype('f')
    x, y = PX[:, sl[1]], PY[sl[0]]
    d = 1./(a[2, 0]*x+a[2, 1]*y+a[2, 2])
    u = (a[0, 0]*x+a[0, 1]*y+a[0, 2])*d
    v = (a[1, 0]*x+a[1, 1]*y+a[1, 2])*d
    # The canopy and distant snow overlap in the upper part of each letter.
    image = sample(sources()['trees'], 13.+655.*u+.32*(i-655), 130.+129.*v-40.*u)
    density = 1.08+.56*tstep(v, .28, 1.)
    near = np.float32([71., 77., 64.]) + channel(density)*(image-np.float32([100., 100., 86.]))
    haze = tstep(grey(pic[sl]), 153., 236.)*(.05+.28*tstep(v, .98, .12))
    return np.float32(near + channel(haze)*(pic[sl]-near))


def blossom_face(i, cue, pic, sl):
    # The veins are a crop of the actual petal before it separates.
    p = cue.word
    u = (PX[:, sl[1]]-p.x)/p.cap
    v = (PY[sl[0]]-p.y)/p.cap+1.
    tex = sample(sources()['tissue'], 392.+u*99.+.22*(i-295), 144.+203.*v-17.*u)
    tint = np.float32([228., 234., 249.])
    vein = (tex-np.float32([204., 205., 223.]))*.98
    sky = (pic[sl].astype('f')-144.)*.135
    return tint+vein+sky-channel(tstep(v, .36, 1.))*np.float32([4., 12., 2.])


def ocean_face(i, cue, pic, sl):
    # Turn the evening water up into the face about its own moving horizon.
    x, y = PX[:, sl[1]], PY[sl[0]]
    line = east.waterline(i, x)
    v = (line-y)/cue.word.cap
    mirrored = sample(pic, x-1., line+51.+1.56*(line-y))
    water = grey(mirrored)
    delta = water - cv.GaussianBlur(water, (0, 0), 5.2)
    density = tstep(v, .0, .84)
    fog = np.float32([118., 126., 146.])-np.float32([15., 32., 53.])*channel(density)
    shade = (mirrored-133.)*.46+channel(delta)*.59
    return fog + shade + .18*(pic[sl].astype('f')-180.)


def city_face(i, cue, pic, sl):
    # Lift the corresponding rows of the live window facades into the sky.
    # Use their own white balance and motion inside the illuminated strokes.
    p = cue.word
    x, y = PX[:, sl[1]], PY[sl[0]]
    v = np.clip(1.+(y-p.y)/p.cap, 0., 1.)
    eastern = cue.n == 30
    room = sample(pic, x, y+.89*p.cap)
    luma = grey(room)
    low = cv.GaussianBlur(luma, (0, 0), 4.7)
    local = np.clip(luma-low, -66., 151.)
    tint = np.float32([213., 207., 197.] if eastern else [172., 199., 223.])
    sky = np.float32([61., 38., 23.] if eastern else [31., 21., 19.])
    brightness = (1.-.37*channel(tstep(v, .1, 1.)))
    ambient = (pic[sl].astype('f')-sky)*.35
    city = (.29 if eastern else .37)*(room-sky)+channel(local)*.49
    return tint*brightness + ambient + channel(.26+1.06*tstep(v, .0, .89))*city


def composite(i, bgr):
    pic = clean.restore(i, bgr)
    cue = next(cues(i), None)
    if cue is None or cue.density < .00001:
        return pic
    n = cue.n
    word, box = shoot(cue.word)
    a = cv.extractChannel(word, 3)
    if n == 36:
        output = expose(i, pic, a, box, phase=(i-2960.)/105., strength=cue.density)
        return np.clip(output, 0., 255.)
    if n == 26:
        a = planted(i, cue, a)
    sl = area(a)
    if sl is None:
        return pic
    a *= cue.density
    if n == 24:
        face = blossom_face(i, cue, pic, sl)
        shield = flora(i, pic)
    elif n == 26:
        face = wall_face(i, pic, cue, sl)
        shield = ridge(i, pic)
    elif n == 29:
        face = ocean_face(i, cue, pic, sl)
        shield = east.foreground(i, pic)
    elif n in (30, 31):
        face = city_face(i, cue, pic, sl)
        shield = west.foreground(i, pic, 'east' if n == 30 else 'west', blur=.72)
        if n == 31:
            a *= west.through(i)
    else:
        raise ValueError('Unknown cue')
    # The sky contributes to the exposed lettering. Air and sunlight at
    # the waterline grade both the direct image and its scattered return.
    a *= (1.-shield)
    tint = np.float32(np.clip(face, 0., 255.))
    out = pic.astype('f')
    flying = petal.foreground(i, pic)
    if n in (29, 30, 31):
        word.fill(0.)
        word[sl][:, :, :3] = tint * channel(a[sl])
        word[:, :, 3] = a
        kind, strength = {29: ('sea', 1.16), 30: ('hudson', .48), 31: ('lake', .31)}[n]
        water = shield if n == 29 else west.water(i, 'east' if n == 30 else 'west')
        if cv.countNonZero(water):
            out = reflect(i, pic, word, None, kind, strength, water)
            out += (pic-out)*channel(flying)
    visible = channel(a[sl]*(1.-flying[sl]))
    out[sl] += (tint-out[sl])*visible
    return np.clip(out, 0., 255., out=out)
