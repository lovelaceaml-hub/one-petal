"""The light of the real scene on the petal, taken from the finished pictures of that scene, and the air between it and the lens.

The table (petal_light.npy, made once, kept in Git) holds one row for every picture of the film that has it:
  frame   number of the picture; the table reaches from the first to the last one without a gap
  light   the picture as a coarse map of light, 48 x 27, taken back through the film curve of film/bloom/film.py to scene light
  sun     way to the lamp of the scene as the lens sees it (x right, y up, z to the viewer), sunc: its strength and colour, ang: how wide it is, radians
  free    how much of the sun reaches the lens, 0 to 1: it is measured where the sun stands in the picture, so it falls when a beam of the tower or a cloud covers it
  cloud   0 in clear air, 1 when nothing but cloud is left in the picture
Make it again:  petal_light.py --make 530 817 --frames FOLDER[,FOLDER...]      (full pictures without the petal; needs OpenCV and film/world, using the table needs neither)
Several tables may lie side by side as petal_light*.npy, one for each stretch of the film.

petal_layer.py asks Surroundings (what the petal sees around it) and lamp(); assemble.py asks lay(). Between two stretches with a table, and before and after them, k passes softly to the old lamps."""
import functools, glob, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [q for q in (os.path.dirname(HERE), HERE) if q not in sys.path]
import spec
from assemble import petal_flight as FT
MW, MH = 48, 27; LUM = np.array([.2126, .7152, .0722])
ROW = np.dtype([('frame', 'i4'), ('light', 'f2', (MH, MW, 3)), ('sun', 'f4', 3), ('sunc', 'f4', 3), ('ang', 'f4'), ('free', 'f4'), ('cloud', 'f4')])
IN, OUT = 10, 24                                     # pictures over which the old lamps give way before the first row, and take over again after the last
smooth = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))
@functools.lru_cache(1)
def _curve():
    import importlib.util as I; q = I.spec_from_file_location('bloom_film', os.path.join(os.path.dirname(HERE), 'bloom', 'film.py')); m = I.module_from_spec(q); q.loader.exec_module(m); return m
def unfilm(y):
    """Display colour 0..1 back to the light that the film curve turns into it (after the exposure). The brightest whites, where the curve is flat, count as about six times white and not more."""
    F = _curve(); y = np.clip(np.asarray(y, np.float64), 0, .985); y = np.where(y <= .04045, y / 12.92, ((y + .055) / 1.055) ** 2.4); y = np.clip(y @ np.linalg.inv(F._G).T, 0, .97); return np.maximum((y * F.K / (1 - y)) ** (1 / F.C) @ np.linalg.inv(F._F).T, 0)
# ------------------------------------------------------------ reading the table
@functools.lru_cache(1)
def tables():
    if p := os.environ.get('ONE_PETAL_LIGHT'):
        table = np.load(p, allow_pickle=False)
        if table.dtype != ROW or not np.array_equal(table['frame'], np.arange(306, 1047)):
            raise ValueError('The native light pass is incomplete')
        return [table]
    return sorted((np.load(p) for p in glob.glob(os.path.join(HERE, 'petal_light*.npy'))), key=lambda a: a['frame'][0])
def at(t):
    """Light at film time t, evenly between two pictures, with k = how much it counts against the old lamps. None where no table is near."""
    f = t * spec.FPS; best = None
    for T in tables():
        a, b = int(T['frame'][0]), int(T['frame'][-1]); k = float(smooth((f - a + IN) / IN) * smooth((b + OUT - f) / OUT))
        if k > 0 and (best is None or k > best['k']):
            g = min(max(f - a, 0), b - a); i = min(int(g), max(b - a - 1, 0)); u = g - i; p, q = T[i], T[min(i + 1, b - a)]; best = {n: np.asarray(p[n], np.float64) * (1 - u) + np.asarray(q[n], np.float64) * u for n in ROW.names[1:]}; best['k'] = k; n = np.linalg.norm(best['sun']); best['sun'] = best['sun'] / max(n, 1e-9)
    if best and os.environ.get('ONE_PETAL_LIGHT') and f < 530:
        # Keep the temple HDR environment and direct sun. Only a modest
        # contribution comes from the colour of the actual ground and walls.
        best['k'] *= float(spec.smooth(f, 306, 330)*(.20+.80*spec.smooth(f, 496, 530)))
    return best
# ------------------------------------------------------------ what the petal sees
def view(t, middle):
    """Turns a way as the petal picture has it (x right, y up, z to the viewer) into the same way in the finished scene picture. middle: the petal picture is taken straight ahead although the petal stands beside the middle,
    as in this petal_layer.py; then what is behind it in the final picture has to be behind it there too. False where the small picture is a true part of the frame."""
    s = FT.state(t); C = np.diag([1., -1, -1]); R = C @ FT.turned(s) @ C
    if not middle: return R
    h = math.tan(math.radians(float(spec.hfov(t))) / 2); v = np.array([(2 * s['x'] - 1) * h, (1 - 2 * s['y']) * h * 9 / 16, -1.]); v /= np.linalg.norm(v); a = np.array([0, 0, -1.]); c = np.cross(a, v); K = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]]); return R @ (np.eye(3) + K + K @ K / (1 + a @ v))
def _soft(a, s):
    from scipy.ndimage import gaussian_filter as G; return np.stack([G(a[..., i], s, mode='nearest') for i in range(3)], -1)
def _pick(a, x, y):
    """Smooth reading of a map at x, y = 0..1"""
    H, W = a.shape[:2]; x = np.clip(x * W - .5, 0, W - 1.001); y = np.clip(y * H - .5, 0, H - 1.001); i, j = x.astype(int), y.astype(int); u, v = (x - i)[..., None], (y - j)[..., None]; return (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v
# It has to stay a pale pink petal wherever it flies. Three things see to that, all of them soft light and none of them paint:
PALE = .45                                           # 1. the light on it is drawn this far to white, as an eye does that is used to the light of a place: in red light it stays a pink petal
WARM = np.array([1.085, .93, 1.02])                  # 2. and a little to rose, because the green in it is what a cherry petal swallows
ABOVE, SHARE, MOST = 1.75, 1.5, .58                  # 3. a soft light from the side of the lens lifts it to 1.75 times the brightness behind it and 1.5 times that of the whole picture, never above .58: against sky and cloud it gets nothing
def pale(c, k=PALE): c = np.asarray(c, float); return (c * (1 - k) + (c @ LUM)[..., None] * k) * WARM
def _ball(n=240): i = np.arange(n) + .5; z = 1 - 2 * i / n; a = i * np.pi * (1 + 5 ** .5); r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], -1)
def fill(L, t, middle=True):
    """Strength of that soft light: what is missing to the brightness it should have, after the light of the place itself (thrown back and let through) is counted."""
    D = _ball(); a = around(L, t, D, middle, 0.) @ LUM; z = D[:, 2]; front, back = (a * np.maximum(z, 0)).mean() * 4, (a * np.maximum(-z, 0)).mean() * 4; v, c, _ = lamp(L, t, middle); e = float(c @ LUM) / np.pi * (.59 * max(v[2], 0) + .27 * max(-v[2], 0) + .08)
    # The fill meter looks through the middle of the petal, including on
    # an off-axis film window. The light directions still use the real lens.
    has = .59 * front + .27 * back + e; o = np.array([0, 0, -1.]) @ view(t, True).T; h = math.tan(math.radians(float(spec.hfov(t))) / 2); y = L['light'] @ LUM; from_ = _pick(_soft(np.repeat(y[..., None], 3, -1), 3.), np.array([(o[0] / -o[2] / h + 1) / 2]), np.array([.5 - o[1] / -o[2] / h * 8 / 9]))[0, 0]
    return max(0., min(MOST, max(ABOVE * from_, SHARE * y.mean())) - has) / .59 * 1.5
def around(L, t, D, middle=True, lift=None):
    """Light that reaches the petal from the ways D (n x 3, as the petal picture has them). In front: the scene picture itself. Beside it: its edges, softer with every degree. Behind the lens: what the picture says about left, right, above and below, a little darker."""
    a = L['light']; d_ = D; d = D @ view(t, middle).T; h = math.tan(math.radians(float(spec.hfov(t))) / 2); v = h * 9 / 16; z = np.maximum(-d[..., 2], 1e-3); X, Y = d[..., 0] / z / h, d[..., 1] / z / v; x, y = np.clip(X, -1, 1), np.clip(Y, -1, 1)
    e = np.stack([x * h, y * v, -np.ones_like(x)], -1); e /= np.linalg.norm(e, axis=-1, keepdims=True); off = np.degrees(np.arccos(np.clip((e * d).sum(-1), -1, 1))); q, p = (x + 1) / 2, (1 - y) / 2; o = 0.; steps = ((0, 0.), (4, 1.5), (12, 4.), (28, 9.))
    for i, (g, s) in enumerate(steps):
        lo = steps[i - 1][0] if i else -1; hi = steps[i + 1][0] if i + 1 < len(steps) else 1e9; w = np.clip(np.minimum((off - lo) / (g - lo), (hi - off) / (hi - g)), 0, 1); o = o + _pick(_soft(a, s) if s else a, q, p) * w[..., None]
    m = a.mean((0, 1)); sides = ((0, -1, a[:, :10]), (0, 1, a[:, -10:]), (1, 1, a[:6]), (1, -1, a[-6:])); far = m * .85 * (d[..., 2:] ** 2)
    for ax, sg, part in sides: far = far + (np.maximum(sg * d[..., ax], 0) ** 2)[..., None] * part.mean((0, 1)) * .9
    k = smooth((off - 6) / 60)[..., None]; o = o * (1 - k) + far * k; lift = fill(L, t, middle) if lift is None else lift
    return o + lift * (np.maximum(.94 * d_[..., 2] + .34 * d_[..., 1], 0) ** 2)[..., None] * (m / (m @ LUM) * .5 + .5)
def lamp(L, t, middle=True):
    """The sun of the scene as the petal picture has it: way to it, colour with strength, width in radians. Its strength is what is left of it behind beams and in cloud."""
    return L['sun'] @ view(t, middle), pale(L['sunc']) * float(L['free']), max(float(L['ang']), .02)
class Surroundings:
    """Shader part for Blender: mixes the old painted surroundings with the light of the table. t: node helper of film/bloom/look.py, painted: colour socket of the old surroundings. out is the colour to use."""
    H = 96
    def __init__(s, t, painted, middle=True):
        s.middle = middle; W = 2 * s.H; g = t.n.new('ShaderNodeTexCoord'); s.node = n = t.n.new('ShaderNodeTexEnvironment'); n.interpolation = 'Linear'; s.show(np.ones((s.H, W, 4), np.float32)); t.l.new(g.outputs['Generated'], n.inputs[0]); s.k = t.n.new('ShaderNodeValue'); s.out = t.mix(s.k.outputs[0], painted, n.outputs[0])
        el = ((np.arange(s.H) + .5) / s.H - .5) * np.pi; az = -((np.arange(W) + .5) / W - .5) * 2 * np.pi; s.D = np.stack([np.cos(el)[:, None] * np.cos(az), np.cos(el)[:, None] * np.sin(az), np.repeat(np.sin(el)[:, None], W, 1)], -1)
    def show(s, a):
        """A new picture every time: Cycles keeps the old one when only its points change."""
        import bpy; old = s.node.image; i = bpy.data.images.new('light of the scene', a.shape[1], a.shape[0], alpha=False, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; i.pixels.foreach_set(a.ravel()); i.update(); s.node.image = i
        if old: bpy.data.images.remove(old)
    def set(s, L, t, ev):
        s.k.outputs[0].default_value = 0. if L is None else L['k']
        if L is not None: a = np.ones((s.H, 2 * s.H, 4), np.float32); a[..., :3] = pale(around(L, t, s.D, s.middle)) / 2. ** ev; s.show(a)
# ------------------------------------------------------------ the lens
NEAR, OPEN = .05, .0011                              # nearest distance the lens can still hold sharp, and how wide it is open, metres
def softness(d):
    """Width of the soft edge as a part of the picture width, for something at distance d (metres). Nothing at 5 cm and beyond, about 1 percent at 3 cm."""
    return OPEN * max(0., 1 / d - 1 / NEAR) * .72
def soften(img, al, px):
    """Light and cover (light already times cover) as an opening px pixels wide smears them: a round, even disc with a soft rim."""
    if px < .7: return img, al
    from scipy.signal import oaconvolve; r = px / 2; m = int(math.ceil(r + 1.5)); y, x = np.mgrid[-m:m + 1, -m:m + 1]; q = np.clip((r + .75 - np.hypot(x, y)) / 1.5, 0, 1); q /= q.sum(); f = lambda c: np.maximum(oaconvolve(c, q, mode='same'), 0).astype(np.float32); return np.stack([f(img[..., i]) for i in range(3)], -1), np.minimum(f(al), 1)
# ------------------------------------------------------------ the air
CLEAR, CLOUD, WRAP = .35, 5., .24                   # veil per metre in clear air, and in the thickest cloud; how much of the light behind spills over its rim, as it does in a lens
def wisps(x, y, t):
    """Cloud is never even: soft swaths between about .5 and 1.5 that stream outward past the lens. x, y in picture widths from the middle."""
    r = np.hypot(x, y) + .06; a = np.arctan2(y, x); q = np.log(r) * 2.2 - t * 9.; return 1 + .5 * np.sin(q + 1.3 * np.sin(2 * a + .7) + .4 * np.sin(5 * a + q)) * np.sin(1.7 * a + .6 * q + 1.1)
def veil(L, d, w=1.): return 1 - np.exp(-(CLEAR + CLOUD * L['cloud'] * w) * d)
def lay(img, q, al, t):
    """Lays the petal on the scene as a lens would see both: added up as light and not as picture values, with the air of the place in front of it.
    img: scene, 0..255. q: petal over the whole picture, already times its cover al (0..1). Without a table: the plain way."""
    L = at(t); plain = lambda: img * (1 - al) + q
    if L is None or not al.any(): return plain()
    from scipy.ndimage import gaussian_filter as G; H, W = img.shape[:2]; s = FT.state(t); m = int(.03 * W); r = np.nonzero(al[..., 0].any(1))[0]; c = np.nonzero(al[..., 0].any(0))[0]; B = slice(max(0, r[0] - m), min(H, r[-1] + m + 1)), slice(max(0, c[0] - m), min(W, c[-1] + m + 1)); a = al[B]; g = 2.2
    bg = np.clip(img[B] / 255, 0, 1) ** g; p = np.clip(q[B] / 255 / np.maximum(a, 1e-4), 0, 1) ** g; h, n = a.shape[:2]
    e = max(1, W // 240); place = np.stack([G(np.clip(img[::e, ::e, i] / 255, 0, 1) ** g, .035 * W / e, mode='nearest') for i in range(3)], -1); yy, xx = np.mgrid[B]; air = _pick(place, (xx + .5) / W, (yy + .5) / H)      # colour of the place around it
    v = veil(L, FT.distance(t, s['w']), wisps((xx - W / 2) / W, (yy - H / 2) / W, t))[..., None]; p = p * (1 - v) + air * v
    f = .0045 * W; gap = G(1 - a[..., 0], f, mode='nearest')[..., None]; spill = np.stack([G(bg[..., i] * (1 - a[..., 0]), f, mode='nearest') for i in range(3)], -1); p = p * (1 - WRAP * gap) + spill * WRAP
    o = np.clip(bg * (1 - a) + p * a, 0, 1) ** (1 / g) * 255; out = plain() if L['k'] < 1 else img.copy(); out[B] = out[B] * (1 - L['k']) + o * L['k']; return out
# ------------------------------------------------------------ making the table
def _world_lamp(P, wall, paris, t, glow):
    """Use each scene's light clock. The sun just touches the water through
    the entire ocean crossing. The camera keeps its own speed and heading."""
    if t < 28:
        dust = float(wall.giza(t))
        c = np.array([1., .945, .86]) * (1-dust) + np.array([1., .915, .78]) * dust
        return (P.sundir(t), c * float(wall.sun_e(t)), .035,
                wall, t, 1.18, True)
    lt = paris.light(t)
    g = float(glow(lt))
    if g > 0:
        s = P.sundir(lt, el=20., az=-112 - float(P.HD(lt)) * .6)
        c = np.array([1., .60, .36]) * 2.2 * g
        return s, c, math.radians(26), paris, lt, 1.16, False
    if lt == t:
        s = P.sundir(t)
        el = float(P.sun_el(t))
    else:
        el = float(paris.sky('industrial_sunset_02')['sune'])
        dip = np.degrees(np.arccos(P.R / (P.R + float(P.height(t)))))
        s = P.sundir(t, el=el-dip, az=float(P.sun_az(lt)) - float(P.HD(t)))
    c = paris.sun_c(lt)
    c = c / c.max() * float(paris.sun_e(lt)) * float(smooth((el + .5) / 1.5))
    return s, c, .035, paris, lt, 1.16, True

def make(A, B, folders, out, tracked=False):
    sys.path[:0] = [os.path.join(os.path.dirname(HERE), 'world', 'pc'), os.path.join(os.path.dirname(HERE), 'world')]; import cv2, path as P, look as LK; from scipy.ndimage import gaussian_filter1d as G1, maximum_filter1d as M1
    import importlib.util
    wg = os.path.join(os.path.dirname(HERE), 'world', 'wg')
    sys.path.insert(0, wg)
    module = importlib.util.spec_from_file_location('wall_light', os.path.join(wg, 'look.py'))
    wall = importlib.util.module_from_spec(module)
    module.loader.exec_module(wall)
    cv2.setNumThreads(1)
    T = np.zeros(B - A + 1, ROW); raw = np.zeros(len(T)); light = np.zeros((len(T), MH, MW, 3)); glow = P.K(28,0, 31.0,0, 31.02,.75, 31.7,1, 32.6,.95, 33.15,.35, 33.5,0, 34.3,0)              # the afterglow lamp of film/world/pc/look.py
    for i, f in enumerate(range(A, B + 1)):
        p = next((q for q in ('%s/%05d.png' % (d, f) for d in folders) if os.path.exists(q)), None); assert p, 'picture %d is not there' % f
        t = f / spec.FPS
        a = cv2.imread(p)[::2, ::2, ::-1].astype(np.float32) / 255
        H, W = a.shape[:2]
        if tracked:
            # Store the radiance in the original basis. view() will apply the
            # turn once when the petal is rendered, even after a change of lens.
            F = W * .5 / math.tan(math.radians(float(spec.hfov(t))) / 2)
            K = np.array([[F,0,W/2],[0,F,H/2],[0,0,1]])
            M = K @ FT.turned(FT.state(t)) @ np.linalg.inv(K)
            a = cv2.warpPerspective(a, M, (W,H), borderMode=cv2.BORDER_REPLICATE)
        x = unfilm(a)
        light[i] = cv2.resize(x, (MW, MH), interpolation=cv2.INTER_AREA)
        _, Q, _ = P.camera(t, follow=False)
        T[i]['frame'] = f
        y = a @ LUM
        T[i]['cloud'] = 1 - smooth((y.std() / max(y.mean(), 1.e-6) - .02) / .13)
        # A textured cloud can have as much contrast as open sky. Keep at
        # least the known foreground veil, following the actual cloud times.
        cover = wall.edge_density(t)[0] if t < 28 else 1 - spec.smooth(t, *LK.IN)
        for bank in LK.BANKS:
            u = min((f-bank['f0'])/(bank['f1']-bank['f0']),
                    (bank['f2']-f)/(bank['f2']-bank['f1']))
            cover = max(cover, float(smooth((u-.20)/.78)))
        T[i]['cloud'] = max(T[i]['cloud'], cover)
        s, c, ang, look, lt, saturation, direct = _world_lamp(P, wall, LK, t, glow)
        # Calibrate the scene exposure against three neutral grey patches.
        v = np.array([.09, .18, .36])
        u = unfilm(look.tone(np.repeat(v[:, None], 3, 1), (float(look.contr(lt)), saturation)))
        T[i]['sun'] = q = Q @ s
        T[i]['sunc'] = c * (u / v[:, None]).mean(0) * float(look.expo(lt))
        T[i]['ang'] = ang
        T[i]['free'] = 1.
        h = math.tan(math.radians(float(spec.hfov(t))) / 2); X, Y = (q[0] / max(-q[2], 1e-3) / h + 1) / 2, .5 - q[1] / max(-q[2], 1e-3) / h * 8 / 9; raw[i] = np.nan
        if direct and q[2] < 0 and -.01 < X < 1.01 and -.02 < Y < 1.02: yy, xx = np.ogrid[:H, :W]; m = (xx - X * W) ** 2 + (yy - Y * H) ** 2 < (.024 * W) ** 2; raw[i] = np.minimum(x[m] @ LUM, 4).mean()
    # the sun against its own brightest moments near by; where it is outside the picture, or the lamp is the afterglow, it counts as free
    ok = np.isfinite(raw); best = np.where(ok, raw, 0); best = G1(M1(best, 17), 4); T['free'] = np.where(ok, smooth((raw / np.maximum(best, 1e-6) - .12) / .75), 1.); T['free'] *= 1 - .97 * smooth(T['cloud'])
    s = 1.5; T['light'] = G1(light, s, axis=0, mode='nearest'); T['free'] = G1(T['free'], 1., mode='nearest'); T['cloud'] = G1(T['cloud'], 1.2, mode='nearest')
    # A narrow sun gives way to the broad afterglow while flying through
    # cloud. Ease its direction and colour there, so the petal never switches
    # between two shadow directions on adjacent exposures.
    for join in (28., LK.CUT, LK.CUT2):
        w = 1 - smooth((np.abs(T['frame']-join*spec.FPS)-2)/4)
        for k in ('sun', 'sunc', 'ang'):
            v = T[k]
            v += (w if v.ndim==1 else w[:,None]) * (G1(v, 1.65, axis=0, mode='nearest')-v)
    T['sun'] /= np.linalg.norm(T['sun'], axis=1)[:,None]
    np.save(out, T); print('%s: pictures %d to %d, %.2f MB' % (out, A, B, os.path.getsize(out) / 1e6))
if __name__ == '__main__':
    import argparse; a = argparse.ArgumentParser(); a.add_argument('--make', nargs=2, type=int, required=True); a.add_argument('--frames', required=True); a.add_argument('--out', default=os.path.join(HERE, 'petal_light.npy')); a.add_argument('--tracked', action='store_true', help='The source cameras already follow the petal'); a = a.parse_args(); make(*a.make, a.frames.split(','), a.out, a.tracked)
