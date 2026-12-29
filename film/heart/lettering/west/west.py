"""Surveyed holdouts for the two city views, crossing glass and water.

Configure with the private city-masks ZIP once before processing the shot.
Frame numbers follow the full film, zero based. Masks are 1920 by 1080,
float32. A one in a holdout hides the letter. A one in through() or water()
means full transmission or a usable reflection.
"""
from functools import lru_cache
import json
import os
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np

H, W = 1080, 1920
_INDEX = None
_FILE = None
_DEFAULT = Path(__file__).with_name('city-masks.zip')
_WING_FILE = None
_WING_INDEX = None
_EAST = ('city', 'window', 'spire', 'liberty')
_WEST = ('metro', 'tower', 'wheel', 'dome', 'balloon')


def _open(path, schema):
    z = ZipFile(path)
    try:
        index = json.loads(z.read('tracks.json'))
        if (index.get('schema'), index.get('width'), index.get('height')) != (schema, W, H):
            raise ValueError('Unsupported city mask cache')
        entries = index.get('entries')
        if not isinstance(entries, dict) or not entries:
            raise ValueError('Missing city mask exposures')
    except Exception:
        z.close()
        raise
    return z, entries


def configure(filename=None, *, wing=None):
    """Bind a private city cache and optional lake wing. Return frame count."""
    global _FILE, _INDEX, _WING_FILE, _WING_INDEX
    path = Path(filename or os.environ.get('ONE_PETAL_WEST_MASKS', _DEFAULT))
    z, entries = _open(path, 'cities.v1')
    try:
        extra = _open(wing, 'cities.wing.v1') if wing else (None, None)
    except Exception:
        z.close()
        raise
    close()
    _FILE, _INDEX = z, entries
    _WING_FILE, _WING_INDEX = extra
    return len(_INDEX)


def _wing(i):
    global _WING_FILE, _WING_INDEX
    if _WING_FILE is None:
        path = Path(_FILE.filename).with_name('city-wing.zip')
        path = Path(os.environ.get('ONE_PETAL_WEST_WING', path))
        _WING_FILE, _WING_INDEX = _open(path, 'cities.wing.v1')
    return _WING_FILE, _WING_INDEX[str(i)]['masks']['wing']


def close():
    """Release both archives and all cached masks."""
    global _FILE, _INDEX, _WING_FILE, _WING_INDEX
    for z in (_FILE, _WING_FILE):
        if z is not None:
            z.close()
    _FILE = _INDEX = _WING_FILE = _WING_INDEX = None
    _layer.cache_clear()
    _through.cache_clear()


def _row(i):
    if not isinstance(i, (int, np.integer)):
        raise TypeError('Supply an integer film frame')
    if _INDEX is None:
        configure()
    key = str(i)
    if key not in _INDEX:
        raise KeyError(f'No city holdout exposure at {i}')
    return _INDEX[key]


def _smooth(i, first, stop):
    t = min(1., max(0., (i - first) / (stop - first)))
    return t * t * (3. - 2. * t)


def _blank(one=False):
    return np.full((H, W), 1. if one else 0., dtype=np.float32)


@lru_cache(maxsize=10)
def _layer(i, tag):
    rect = _row(i)['masks'].get(tag)
    array = np.zeros((H, W), 'u1')
    archive = _FILE
    if tag == 'wing' and i >= 1660:
        archive, rect = _wing(i)
    if rect:
        x, y, w, h = rect
        if not (0 <= x < x + w <= W and 0 <= y < y + h <= H):
            raise ValueError(f'Invalid {tag} bounds at {i}')
        data = archive.read(f'{i:04d}/{tag}.png')
        img = cv2.imdecode(np.frombuffer(data, 'u1'), cv2.IMREAD_GRAYSCALE)
        if img is None or img.shape != (h, w):
            raise ValueError(f'Invalid {tag} mask at {i}')
        array[y:y+h, x:x+w] = img
    return array


def _optical(mask, radius):
    if radius <= 0:
        return mask
    return cv2.GaussianBlur(mask, (0, 0), radius, borderType=cv2.BORDER_REPLICATE)


def anchors(i):
    """Camera projection of named 3D points in full-resolution pixel units."""
    return {k: tuple(v) for k, v in _row(i)['anchors'].items()}


def landmark(i, name, blur=.58):
    """Isolate a cutout independently of the crossing exposure.

    Options include liberty, spire, window, tower, wheel, dome, balloon,
    metro, city, ridge and the optional near wing. Use through(i) once
    for reflected typography.
    """
    if name not in _EAST + _WEST + ('ridge', 'wing'):
        raise ValueError(f'Unknown silhouette {name}')
    return _optical(_layer(i, name).astype('f4') * (1./255.), blur)


@lru_cache(maxsize=1)
def _through(i):
    # Reconstruct the release focus pull and transmission, including
    # each opaque rail and nonuniform window in the surveyed office facade.
    if i <= 1660:
        return _blank()
    if i >= 1722:
        return _blank(True)
    cover = 1. - _layer(i, 'glass').astype('f4') * (1./255.)
    cover *= 1. - .58 * _smooth(i, 1694, 1718)
    radius = .29 + 26. * _smooth(i, 1681, 1720)**2.4 + 79. * _smooth(i, 1686, 1712)
    if radius > .45:
        div = 1 if radius < 2.2 else 2 if radius < 6. else 4
        if div > 1:
            cover = cv2.resize(cover, (W//div, H//div), interpolation=cv2.INTER_AREA)
        cover = cv2.GaussianBlur(cover, (0, 0), radius/div)
        if div > 1:
            cover = cv2.resize(cover, (W, H), interpolation=cv2.INTER_LINEAR)
    return np.clip(1. - cover, 0., 1.)


def through(i):
    """Visibility of the far city through the actual moving window."""
    return _through(i).copy()


def _single(i, scene, ridge, blur):
    if scene == 'east':
        # The approaching office facade has taken the eastern title out.
        if i > 1686:
            return _blank(True)
        tags = _EAST
    elif scene == 'west':
        if i < 1660:
            return _blank(True)
        tags = _WEST + (('ridge',) if ridge else ())
    else:
        raise ValueError('Choose east, west, or auto')
    merged = _layer(i, tags[0]).copy()
    for tag in tags[1:]:
        cv2.max(merged, _layer(i, tag), dst=merged)
    return _optical(merged.astype('f4') * (1./255.), blur)


def foreground(i, bgr, scene='auto', *, ridge=False, blur=.58):
    """Environment holdout before the separate flying petal pass.

    Default is the match-dissolve between the two cities. For a title
    revealed by the reflection use through(i)*(1-foreground(i,bgr,'west')).
    Set ridge=True if it should be behind the far mountains as well.
    """
    if bgr is not None and bgr.shape[:2] != (H, W):
        raise ValueError('1920 by 1080 frame expected')
    if scene == 'auto':
        if 1660 < i < 1722:
            a = _single(i, 'east', ridge, blur)
            b = _single(i, 'west', ridge, blur)
            return a + (b-a) * _through(i)
        scene = 'east' if i <= 1660 else 'west'
    return _single(i, scene, ridge, blur)


def water(i, scene='auto', *, blur=1.4, inset=3):
    """Conservative reflection matte for the Hudson or the Strip lake.

    The ferry and shore are exclusions in the Hudson. The default switches
    at the window. Pass 'west' explicitly during the transition and combine
    with through(i) once, after the reflection.
    """
    if scene == 'auto':
        scene = 'east' if i < 1660 else 'west'
    if scene not in ('east', 'west'):
        raise ValueError('Choose east, west, or auto')
    key = 'river' if scene == 'east' else 'lake'
    permission = _layer(i, key)
    if inset:
        k = 2 * inset + 1
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        permission = cv2.erode(permission, kernel)
    return _optical(permission.astype('f4') * (1./255.), blur)
