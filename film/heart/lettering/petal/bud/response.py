"""Match lens-integrated botanical edges to the grade without keying the film."""
from pathlib import Path
from argparse import ArgumentParser
import numpy as np
import cv2

cv2.setNumThreads(1)


def align(full, wood, i):
    name = f'a{i}'
    box = f'b{i}'
    x, y, step = map(int, full[box])
    u, v, scale = map(int, wood[box])
    if step != scale:
        raise ValueError(('Incompatible sample spacing', i))
    tissue = full[name].astype('f4') / np.float32(255.)
    woody = wood[name].astype('f4') / np.float32(255.)
    registered = np.zeros_like(tissue)
    a, b = max(x, u), max(y, v)
    c = min(x+tissue.shape[1], u+woody.shape[1])
    d = min(y+tissue.shape[0], v+woody.shape[0])
    if a < c and b < d:
        registered[b-y:d-y, a-x:c-x] = woody[b-v:d-v, a-u:c-u]
    return tissue, registered, step


def finish(full, wood, i):
    total, stem, step = align(full, wood, i)
    # Estimate the material from another geometry pass, never from color.
    # The weight is blurred rather than the coverage to retain fine filaments.
    amount = np.clip(stem/np.maximum(total, .08), 0., 1.)
    amount = cv2.GaussianBlur(amount, (0,0), 1.75/step,
                              borderType=cv2.BORDER_REPLICATE)
    e = np.float32(np.interp(i, [275,285,293,300,310,318,331],
                               [2.6,2.58,2.16,1.93,2.1,2.02,1.95]))
    petal = 1. - (1. - total)**e
    branch = total**np.float32(1.10)
    display = petal + (branch-petal)*amount
    return np.uint8(np.clip(np.rint(display*255.), 0, 255))


def match(raw, dark, out):
    with np.load(raw, allow_pickle=False) as full, np.load(dark, allow_pickle=False) as wood:
        corrected = {}
        for i in range(275, 332):
            corrected[f'a{i}'] = finish(full, wood, i)
            corrected[f'b{i}'] = full[f'b{i}']
    with out.open('xb') as f:
        np.savez_compressed(f, **corrected)


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('full', type=Path)
    p.add_argument('wood', type=Path)
    p.add_argument('out', type=Path)
    args = p.parse_args()
    match(args.full, args.wood, args.out)
