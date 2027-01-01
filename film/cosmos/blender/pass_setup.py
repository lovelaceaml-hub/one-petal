"""Prepare original emitters for a short batch, then let the film lens expose it.
Never read images from the historical galaxy orbits or from a previous job.
"""

from pathlib import Path
import math
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
import spec


def scale(frame):
    return math.log10(spec.SPHERE_D / float(spec.sphere_frac(frame / spec.FPS)))


def requirements(frame):
    """Match the three exposure intervals in src/galaxy.h."""
    x = scale(frame)
    return (16.85 < x < 24.90, 16.85 < x < 22.75, 20.60 < x < 25.15)


def batches(numbers, limit=5):
    """Bound the native EXR footprint and the wait for the next finished frame."""
    pending = []
    galaxy = False
    for frame in numbers:
        visible = any(requirements(frame))
        if pending and (visible != galaxy or (visible and len(pending) >= limit)):
            yield pending
            pending = []
        galaxy = visible
        pending.append(frame)
    if pending:
        yield pending


def prepare(frames, root, width, height, threads, final):
    need = [requirements(frame) for frame in frames]
    if not any(any(q) for q in need):
        return
    from . import plates

    env = dict(os.environ, PETAL_FILM=str(HERE.parent.parent))
    discs = [str(f) for f, req in zip(frames, need) if req[0]]
    if discs:
        # The Cycles pass uses one sample grid per output pixel. The lens also
        # integrates subpixel stars and the web at double resolution for final.
        subprocess.run(
            [
                sys.executable,
                HERE / "galaxies.py",
                "--out",
                root,
                "--width",
                str(width),
                "--height",
                str(height),
                "--samples",
                "6" if final else "2",
                "--threads",
                str(threads),
                "--frames",
                *discs,
            ],
            check=True,
            env=env,
        )
        for f in discs:
            raw = root / ("%05d.exr" % int(f))
            plates.write_disc(raw)
            raw.unlink()
    if any(entry[2] for entry in need) and not (root / "systems.f16").exists():
        subprocess.run([sys.executable, HERE / "deep.py", root, str(threads)], check=True, env=env)
        plates.pack(root)
    for name, needed in [
        ("cloud.f32", any(q[1] for q in need)),
        ("local.f32", any(q[1] for q in need)),
        ("systems.f16", any(q[2] for q in need)),
    ]:
        if needed and not (root / name).is_file():
            raise FileNotFoundError(name)
