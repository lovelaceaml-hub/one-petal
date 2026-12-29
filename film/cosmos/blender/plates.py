"""Read only the procedural Blender render results. Preserve the linear radiance."""

import sys, os
from pathlib import Path
import OpenEXR
import numpy as np


def read(path):
    f = OpenEXR.InputFile(str(path))
    try:
        box = f.header()["dataWindow"]
        w = box.max.x + 1
        h = box.max.y + 1
        a = np.stack([np.frombuffer(f.channel(c), dtype="<f2").reshape(h, w) for c in "RGB"], -1)
    finally:
        f.close()
    if not np.isfinite(a).all() or a.min() < 0:
        raise ValueError("Invalid radiance")
    return a


def write_disc(path):
    q = read(path)
    target = path.with_name("disc-" + path.stem + ".f16")
    t = target.with_suffix(".part")
    with t.open("wb") as g:
        np.array(q.shape[:2][::-1], "<i4").tofile(g)
        q.astype("<f2", copy=False).tofile(g)
    t.replace(target)


def pack(dir):
    paths = [dir / ("group%02d.exr" % i) for i in range(12)]
    if not all(p.exists() for p in paths):
        raise ValueError("Blender needs to render all twelve background models")
    types = list("SSSSSSIIEELL")  # lens colour classes, independent of morphology
    lines = []
    t = dir / "systems.part"
    with t.open("wb") as handle:
        for i, path in enumerate(paths):
            q = read(path).astype("f")
            assert q.shape == (512, 512, 3)
            q /= np.maximum(0.025, np.percentile(q.mean(-1), 99.65))
            q = np.minimum(q, 3.0)
            lines.append("%s %.8f" % (types[i], float(q.mean())))
            for j in range(6):
                q.astype("<f2").tofile(handle)
                q = (q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]) * 0.25
    (dir / "systems.txt").write_text("\n".join(lines) + "\n")
    t.replace(dir / "systems.f16")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for path in sorted(root.glob("[0-9]*.exr")):
        write_disc(path)
    if (root / "group11.exr").is_file():
        pack(root)
