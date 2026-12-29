"""Produce the private city occlusion cache for the lettering renderer."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import zipfile

import cv2
import numpy as np

if __package__:
    from .build_masks import EAST, WEST, H, W, Stage, ease, fill
else:
    from build_masks import EAST, WEST, H, W, Stage, ease, fill

PROBES = [1417, 1462, 1490, 1545, 1585, 1590, 1610, 1615, 1630, 1635,
          1650, 1661, 1667, 1673, 1681, 1688, 1692, 1697, 1703, 1717,
          1736, 1766, 1792, 1802, 1832, 1849, 1860, 1872, 1888, 1908]
CLOCK = range(1392, 1922)


def complete(front):
    """Repair single-column holes between roof caps."""
    ret = fill(front.copy())
    top = (ret > 90).argmax(axis=0)
    top[~(ret > 90).any(axis=0)] = H
    yy = np.arange(H, dtype='i4')[:, None]
    limit = cv2.medianBlur(top.astype('f4').reshape(1, -1), 5).ravel()
    ret[yy > limit[None, :]+2] = 255
    return ret


def river(mask, cam):
    # A line of sight can meet visible water on both sides of a foreground
    # island, ferry or pier. Keep disjoint connected spans up to the horizon.
    cols = np.arange(W)
    h = 540 + (960*cam[11]/cam[12]+cam[5]*(cols-960))/cam[8]
    horizon = np.ceil(h+4.)[None, :]
    y = np.arange(H)[:, None]
    visible = np.where(y >= horizon, 255-mask, 0).astype('u1')
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    visible = cv2.morphologyEx(visible, cv2.MORPH_OPEN, kernel)
    # Remove small mesh gaps, while retaining navigable inlets.
    _, labels, stats, _ = cv2.connectedComponentsWithStats(np.uint8(visible > 128), 8)
    keep = np.uint8(stats[:, cv2.CC_STAT_AREA] > 3600)
    keep[0] = 0
    return visible * keep[labels]


def compose(s, i, city, n):
    raw = s.draw(i, city, passes=n)
    if city == EAST:
        elev = raw.pop('river')
        active = complete(raw.pop('city'))
        hmax = river(elev, s.track.at(city, i))
        if 'liberty' in raw:
            hmax[raw['liberty'] > 0] = 0
        if i > 1634:
            hmax = np.uint8(hmax*(1.-ease(i, 1634., 1657.)))
        raw['river'] = hmax
        raw['city'] = active
    else:
        raw['metro'] = complete(raw['metro'])
        raw['ridge'] = complete(s.draw(i, city, passes=2, ridge_only=True))
    return raw


def write_member(z, name, data, compression=zipfile.ZIP_STORED):
    part = zipfile.ZipInfo(name, (2026, 12, 29, 0, 0, 0))
    part.external_attr = 0o600 << 16
    z.writestr(part, data, compress_type=compression)


def store(z, pic, frame, tag, table):
    # Crop transparent borders. The sparse masks archive quickly.
    x, y, w, h = cv2.boundingRect(pic)
    if not w or not h:
        table[tag] = []
        return
    img = pic[y:y+h, x:x+w]
    ok, data = cv2.imencode('.png', img, [cv2.IMWRITE_PNG_COMPRESSION, 3])
    if not ok:
        raise ValueError(tag)
    write_member(z, f'{frame:04d}/{tag}.png', data.tobytes())
    table[tag] = [x, y, w, h]


def run(s, pane, filename, frames, n):
    records = {}
    start = time.perf_counter()
    with zipfile.ZipFile(filename, 'x') as z:
        for j, i in enumerate(frames):
            entry = {'anchors': s.track.anchors(i), 'masks': {}}
            m = entry['masks']
            if 1392 <= i < 1687:
                for name, mask in compose(s, i, EAST, n).items():
                    store(z, mask, i, name, m)
            if 1660 <= i < 1922:
                for name, mask in compose(s, i, WEST, n).items():
                    store(z, mask, i, name, m)
            if 1660 <= i < 1724:
                buf = cv2.imread(str(pane/f'pane{i}.png'), cv2.IMREAD_UNCHANGED)
                if buf is None or buf.shape != (H, W) or buf.dtype != np.uint8:
                    raise ValueError(f'Invalid glass mask at {i}')
                store(z, buf, i, 'glass', m)
            records[str(i)] = entry
            if j % 10 == 0:
                print(i, j+1, round(time.perf_counter()-start, 2), filename.stat().st_size, flush=True)
        index = {'schema': 'cities.v1', 'width': W, 'height': H,
                 'samples': n*s.scale*s.scale, 'entries': records}
        data = json.dumps(index, sort_keys=True, separators=(',', ':'))
        write_member(z, 'tracks.json', data, zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(filename) as z:
        if z.testzip() is not None or json.loads(z.read('tracks.json')) != index:
            raise ValueError('Invalid output')
    with filename.open('rb') as handle:
        sha = hashlib.file_digest(handle, 'sha256').hexdigest()
    print('verified', len(frames), filename.stat().st_size, sha)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('sources', 'camera', 'library', 'panes', 'output'):
        p.add_argument(key, type=Path)
    p.add_argument('--samples', type=int, choices=(4, 8), default=8)
    p.add_argument('--preview', action='store_true')
    a = p.parse_args()
    cv2.setNumThreads(1)
    s = Stage(a.sources, a.camera, a.library)
    try:
        run(s, a.panes, a.output, PROBES if a.preview else CLOCK, a.samples)
    finally:
        s.close()


if __name__ == '__main__':
    main()
