"""Checks finished frames: each one is there, opens, has the right size and is not black. Names the ones that must be rendered again.
python tools/check_frames.py --frames DIR --section S [--range 530-671] [--step 1] --size 3840x2160      pictures in DIR/S/00530.png or DIR/00530.png
python tools/check_frames.py --section all --size 3840x2160 --quality final                              frames in the store (GitHub release): only that they are there and complete"""
import os, sys
import kit                       # first: it says what to do when a package is missing
import numpy as np
from PIL import Image

def fault(path, section, f, size):
    """What is wrong with one picture, or None."""
    if not os.path.exists(path): return 'is missing'
    try:
        with Image.open(path) as im: im.verify()            # compares the checksums inside the file. load() does not, and shows a picture with changed bytes
        im = Image.open(path); im.load(); a = np.asarray(im)
    except Exception: return 'does not open'
    W, H = map(int, size.split('x'))
    if section == 'petal':                                 # a square cut-out with a see-through ground, 1.5 petal widths wide or a little more. It fades in, so its first frames may be empty
        from assemble import petal_flight as track
        t = f / kit.spec.FPS
        w = track.place(t)[2] * W * track.canvas(t)
        if a.ndim != 3 or a.shape[2] != 4 or a.shape[0] != a.shape[1] or a.shape[0] < w * .95: return 'has the wrong size, %s' % (a.shape,)
        solid = a[a[..., 3] > 128][:, :3]; first = kit.frames_of('petal')[0]
        return None if f < first + kit.spec.FPS / 2 or (len(solid) and np.percentile(solid.max(1), 99) >= 12) else 'is empty or black'
    if a.shape[:2] != (H, W): return 'has the wrong size, %dx%d' % (a.shape[1], a.shape[0])
    top = np.sort(a[..., :3].max(-1).ravel())[-max(4, W * H // 20000):]                     # space is dark, so look at the brightest 1 in 20000 points
    return 'is black' if top.mean() < 6 else None

def main():
    import plan, argparse
    p = argparse.ArgumentParser(add_help=False); p.add_argument('--frames', default=''); a, rest = p.parse_known_args()
    r = plan.read_request(rest); missing, total = {}, 0
    for s, fs in kit.wanted(r.section, r.range, r.step).items():
        total += len(fs)
        if a.frames:
            d = os.path.join(a.frames, s); d = d if os.path.isdir(d) else a.frames; bad = [(f, w) for f in fs if (w := fault('%s/%05d.png' % (d, f), s, f, r.size))]
            for f, w in bad:
                if w != 'is missing': print('%s %05d %s' % (s, f, w))
            bad = [f for f, _ in bad]
        else: done = kit.finished(kit.frame_store(r.size, r.quality, s).list(), s, r.keep); bad = [f for f in fs if f not in done]
        if bad: missing[s] = bad
    n = sum(map(len, missing.values())); kit.say('**Check**: %d of %d frames %s.' % (total - n, total, 'are there and good' if a.frames else 'are stored in complete files. The join opens and checks every picture'))
    for s, fs in missing.items(): kit.say('- render again: %s, %d frames: %s' % (s, len(fs), kit.tell(fs)))
    if n and not a.frames: kit.say('Start the workflow again with the same choices. It renders only these.')
    sys.exit(bool(n))
if __name__ == '__main__': main()
