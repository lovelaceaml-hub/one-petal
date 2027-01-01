"""Read every saved mask and compare camera projections with the recovery data."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile

import cv2
import numpy as np

if __package__:
    from .archive import CAMERA, check
    from .build_masks import H, W, WEST, Track
    from .pack import CLOCK, PROBES
else:
    from archive import CAMERA, check
    from build_masks import H, W, WEST, Track
    from pack import CLOCK, PROBES


def check_anchor(frame, item, tag, rect, img, values):
    """Measure a projected survey point against its own rendered edge."""
    spans = {'spire': (1568, 1656), 'tower': (1660, 1856), 'liberty': (1392, 1499)}
    if tag not in spans or tag not in item['anchors']:
        return
    lo, hi = spans[tag]
    u, v = item['anchors'][tag]
    if not (lo <= frame < hi and 0 <= round(u) < W and 0 <= round(v) < H):
        return
    x, y, w, h = rect
    # Only read a local window around each anchor.
    left, top = max(0, round(u)-x-4), max(0, round(v)-y-4)
    right, bottom = min(w, round(u)-x+5), min(h, round(v)-y+5)
    if right <= left or bottom <= top:
        raise ValueError(f'Lost survey point {tag} at {frame}')
    rows, cols = np.nonzero(img[top:bottom, left:right] > 28)
    delta = np.hypot((x+left+cols+.5)-u, (y+top+rows+.5)-v)
    if not len(delta) or delta.min() > 2.:
        raise ValueError(f'Projected point more than two pixels off {tag} at {frame}')
    values.setdefault(tag, []).append(float(delta.min()))


def verify(mask_archive, recovery, preview=False, wing=None):
    cv2.setNumThreads(1)
    check(recovery)
    with ZipFile(recovery) as data, tempfile.TemporaryDirectory() as tmp:
        camera = Path(tmp)/CAMERA
        camera.write_bytes(data.read(CAMERA))
        track = Track(camera)
        reference = np.load(BytesIO(data.read('sources/lens.npy')))
        derived = np.stack([track.at(WEST, i) for i in range(1660, 2004)])
        if derived.shape != reference.shape:
            raise ValueError('Inconsistent lens records')
        errors = np.abs(derived-reference)
        if errors[:, :3].max() > .000001 or errors[:, 3:].max() > 2.e-8:
            raise ValueError('Strip lens drift')
        print(f'Maximum camera error in metres {errors[:, :3].max():.4g}, basis {errors[:, 3:].max():.4g}')
        with ZipFile(mask_archive) as z:
            index = json.loads(z.read('tracks.json'))
            count, available, total = {}, {}, 0
            points = {}
            if (index.get('width'), index.get('height'), index.get('schema')) != (W, H, 'cities.v1'):
                raise ValueError('Invalid city cache')
            entries = index['entries']
            frames = PROBES if preview else list(CLOCK)
            if sorted(map(int, entries)) != frames:
                raise ValueError('Wrong exposure range')
            for i in frames:
                item = entries[str(i)]
                if item['anchors'] != track.anchors(i):
                    raise ValueError(f'Camera anchors differ at {i}')
                tags = item['masks']
                expected = set()
                if i <= 1686:
                    expected.update(('river', 'city'))
                if i < 1507:
                    expected.add('liberty')
                if 1492 <= i <= 1686:
                    expected.update(('spire', 'window'))
                if i >= 1660:
                    expected.update(('lake', 'ridge', 'metro', 'tower', 'balloon', 'wheel', 'dome'))
                if 1660 <= i <= 1723:
                    expected.add('glass')
                if expected != set(tags):
                    raise ValueError(f'Unexpected masks at {i}')
                for tag, rect in tags.items():
                    count[tag] = count.get(tag, 0)+1
                    if rect:
                        x, y, w, h = rect
                        if not (0 <= x < x+w <= W and 0 <= y < y+h <= H):
                            raise ValueError(f'{i} {tag} leaves frame')
                        raw = z.read(f'{i}/{tag}.png')
                        img = cv2.imdecode(np.frombuffer(raw, 'u1'), cv2.IMREAD_UNCHANGED)
                        if img.shape != (h, w) or img.dtype != np.uint8 or not img.any():
                            raise ValueError(f'Invalid {i} {tag} payload')
                        check_anchor(i, item, tag, rect, img, points)
                        available.setdefault(tag, []).append(i)
                        total += 1
                    if tag == 'glass':
                        full = np.zeros((H, W), 'u1')
                        if rect:
                            full[y:y+h, x:x+w] = img
                        raw = data.read(f'panes/pane{i}.png')
                        alpha = cv2.imdecode(np.frombuffer(raw, 'u1'), cv2.IMREAD_UNCHANGED)
                        if not np.array_equal(full, alpha):
                            raise ValueError(f'Glass differs at {i}')
            if len(z.namelist()) != total+1:
                raise ValueError('Unexpected files in mask cache')
            print(f'{len(entries)} frames, {total} PNGs, {index["samples"]} main samples')
            for tag, scores in sorted(points.items()):
                print(f'{tag} covered {len(scores)} anchors, max delta {max(scores):.2f} px')
            for key in sorted(count):
                sel = available.get(key, [])
                cases = f'first {min(sel)}, last {max(sel)}' if sel else 'empty'
                print(f'{key:9s} visible {len(sel):3d} of {count[key]:3d}, {cases}')
    with mask_archive.open('rb') as f:
        print(f'SHA-256 {hashlib.file_digest(f, "sha256").hexdigest()}')

    if wing is not None:
        check_wing(wing)


def check_wing(path):
    with ZipFile(path) as z:
        index = json.loads(z.read('tracks.json'))
        if (index.get('width'), index.get('height'), index.get('schema')) != (W, H, 'cities.wing.v1'):
            raise ValueError('Invalid wing cache')
        entries = index['entries']
        if sorted(map(int, entries)) != list(range(1660, 1922)):
            raise ValueError('Wrong wing exposure range')
        stored = 0
        for key, entry in entries.items():
            rect = entry['masks']['wing']
            if not rect:
                continue
            x, y, w, h = rect
            if not (0 <= x < x+w <= W and 0 <= y < y+h <= H):
                raise ValueError(f'Wing crop leaves frame at {key}')
            payload = z.read(f'{key}/wing.png')
            img = cv2.imdecode(np.frombuffer(payload, 'u1'), cv2.IMREAD_UNCHANGED)
            if img is None or img.shape != (h, w) or img.dtype != np.uint8 or not img.any():
                raise ValueError(f'Invalid wing at {key}')
            stored += 1
        if len(z.namelist()) != stored+1:
            raise ValueError('Unexpected files in wing cache')
        print(f'Wing {len(entries)} exposures, {stored} PNGs')
    with path.open('rb') as f:
        print(f'SHA-256 {hashlib.file_digest(f, "sha256").hexdigest()}')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mask_archive', type=Path)
    p.add_argument('recovery', type=Path)
    p.add_argument('--preview', action='store_true')
    p.add_argument('--wing', type=Path)
    verify(**vars(p.parse_args()))
