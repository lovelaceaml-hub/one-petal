"""Where the petal is in the finished picture, and how the lens answers it. The one place that petal_layer.py and assemble.py ask, so both always agree.
state(t) -> dict(x, y, w, pan, tilt, roll), or None while there is no petal.
  x, y: its middle as a part of the finished picture; w: its width as a part of the picture width (it is 13 mm wide, so w also says how far away it is).
  pan, tilt, roll: a pure turn of the lens in degrees on top of the finished camera path; to the right, up and clockwise are positive. The scene renderers turn the camera itself. look() is only for trying a flight on existing pictures.
How it turns and bends is not decided here but in petal_motion.py. To try another flight without changing this file: PETAL_FLIGHT=/path/to/flight.py, a file with a state(t) of its own."""
import functools, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [q for q in (os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'bloom')) if q not in sys.path]
import spec, petal_motion as PM
S = .013                                             # one petal width, metres
ZOOM = 1.07                                          # as long as the answer of the lens is tried on finished pictures: this much larger, so that the turned picture has no empty edge
SHUT = .5 / spec.FPS                                 # the shutter is open for half of the time of a picture
def _today(t):
    p = PM.place(t); return None if p is None else dict(x=p[0], y=p[1], w=p[2], pan=0., tilt=0., roll=0.)
@functools.lru_cache(1)
def _flight():
    p = os.environ.get('PETAL_FLIGHT')
    if not p:
        from assemble.flight_trials import flight_1
        return flight_1.state
    import importlib.util as I; q = I.spec_from_file_location('flight_on_trial', p); m = I.module_from_spec(q); q.loader.exec_module(m); return m.state
def state(t):
    if t <= 11.75 or t >= 44.6: return _today(t)
    return _flight()(t)
def place(t):
    """x, y, w alone, or None"""
    s = state(t); return None if s is None else (s['x'], s['y'], s['w'])
def distance(t, w=None): return S / ((place(t)[2] if w is None else w) * 2 * math.tan(math.radians(float(spec.hfov(t))) / 2))
def answers(ts): return any(s is not None and max(abs(s['pan']), abs(s['tilt']), abs(s['roll'])) > 1e-6 for s in map(state, ts))
def canvas(t):
    """How many petals wide the small picture of petal_layer.py is. 1.5 is enough unless it is very near, very soft or crosses its own width while the shutter is open."""
    if t <= 11.75 or t >= 44.6: return 1.5
    x, y, w = place(t); a, b = (place(q) or (x, y, w) for q in (t - SHUT / 2, t + SHUT / 2)); go = math.hypot(a[0] - b[0], (a[1] - b[1]) * 9 / 16) / w; d = distance(t, max(w, a[2], b[2])); return max(1.5, round(1.05 / (1 - min(.0055 / d, .6)) + go + .12, 3))
def turned(s):
    """Turn of the lens as a matrix. For a ray with x to the right, y down, z ahead: ray in the finished scene picture = turned(s) @ ray in the final picture."""
    a, b, c = np.radians([s['pan'], s['tilt'], s['roll']]); C, D = np.cos, np.sin
    return np.array([[C(a), 0, D(a)], [0, 1, 0], [-D(a), 0, C(a)]]) @ np.array([[1, 0, 0], [0, C(b), D(b)], [0, -D(b), C(b)]]) @ np.array([[C(c), -D(c), 0], [D(c), C(c), 0], [0, 0, 1]])
def axes(t, right, up, forward):
    """Take the flight's small delayed turn before tracing a ray. Shutter
    samples, sky, fog and foreground then all see the same lens. The approach
    ends before the church camera also starts to determine the landing."""
    if t <= 11.75 or t >= spec.LAND['t0']:
        return right, up, forward
    s = state(t)
    if s is None or not (s['pan'] or s['tilt'] or s['roll']):
        return right, up, forward
    r, down, f = turned(s).T @ np.stack([right, -up, forward])
    return r, -down, f

def look(img, t, zoom=1.):
    """The scene picture (floats, height x width x 3) as the answering lens sees it."""
    s = state(t); R = np.eye(3) if s is None else turned(s)
    if zoom == 1. and np.allclose(R, np.eye(3), atol=1e-9): return img
    from PIL import Image; H, W = img.shape[:2]; f = W / 2 / math.tan(math.radians(float(spec.hfov(t))) / 2); K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1.]]); Z = K @ np.diag([zoom, zoom, 1.])          # Pillow, because the computer that joins the film has no OpenCV
    M = K @ R @ np.linalg.inv(Z); M = (M / M[2, 2]).ravel()[:8].tolist(); return np.clip(np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(img[..., i], np.float32)).transform((W, H), Image.PERSPECTIVE, M, Image.BICUBIC)) for i in range(3)], -1), 0, 255)
