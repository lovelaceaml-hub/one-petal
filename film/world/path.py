"""World section: flight path on a stand-in globe, camera, light and sky keys. All times come from the film clock."""
import os, sys
import numpy as np
from scipy.interpolate import PchipInterpolator as P
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import spec
R = 50000.0                                   # stand-in globe radius, metres
B = spec.BOUNDS; W0, W1 = spec.SECTIONS['world']
T_WALL, T_GIZA, T_EIFFEL, T_CANYON, T_DESERT = B[6], B[7], B[8], B[9], B[10]-.35
JIN = spec.FADES[1][2:]; JOUT = spec.FADES[2][2:]
def K(*kv):
    a = np.array(kv[::2], float); v = np.array(kv[1::2], float); f = P(a, v, axis=0)
    return lambda t: f(np.clip(t, a[0], a[-1]))
# ---- speed (m/s, log interpolation), turn rate (deg/s, right positive), altitude above the sea of the globe
_lv = P(*zip(*[(t, np.log(v)) for t, v in [(21.9,110),(24.6,125),(24.95,480),(25.3,4600),(25.6,5000),(25.95,1800),(26.3,600),(27.35,440),(27.62,900),(27.95,6200),(28.32,7600),(28.66,1900),(28.95,650),(29.9,400),(30.3,430),(30.55,1700),(30.82,8000),(31.2,8000),(31.56,1500),(31.9,680),(32.8,640),(33.2,560),(33.5,300),(34.3,220)]]))
speed = lambda t: np.exp(_lv(t))
turn = K(21.9,0, 27.05,0, 27.4,-24, 27.8,-24, 28.1,0, 30.22,0, 30.45,-62, 30.8,-62, 31.05,0, 31.6,0, 31.85,26, 32.1,22, 32.4,-26, 32.75,-26, 33.05,0, 34.3,0)
height = K(21.9,186, 23.4,176, 24.3,190, 24.75,250, 25.15,860, 25.5,1450, 25.8,1080, 26.15,310, 26.5,156, 27.0,126, 27.45,124, 27.8,300, 28.2,1400, 28.45,980, 28.75,240, 29.0,76, 29.5,46, 30.0,37, 30.28,42, 30.5,150, 30.85,1100, 31.15,1500, 31.45,960, 31.75,510, 32.0,350, 32.45,262, 32.75,300, 33.1,470, 33.35,560, 33.6,548, 34.3,540)
# ---- camera: yaw right of the flight direction, horizon height in frame (from the top), bank (left bank positive)
yaw = K(21.9,-6, 23.0,-6, 24.6,-3, 25.4,0, 26.0,13, 26.6,18, 27.3,23, 27.85,6, 28.2,-14, 28.5,-13.5, 29.0,-9.5, 29.42,-9, 29.78,-3.5, 30.02,0, 30.4,0, 30.8,4, 31.3,2, 31.8,4, 32.4,-3, 33.0,0, 34.3,0)
hory = K(21.9,.30, 23.0,.29, 24.5,.33, 25.2,.30, 25.6,.27, 26.1,.33, 26.6,.345, 27.4,.35, 27.9,.31, 28.3,.29, 28.6,.42, 28.85,.62, 29.1,.78, 29.4,.84, 29.75,.86, 30.0,.93, 30.25,.84, 30.5,.50, 30.85,.36, 31.15,.35, 31.5,.28, 31.9,.21, 32.4,.24, 32.8,.31, 33.05,.41, 33.35,.52, 34.3,.525)
bank = K(21.9,2, 23.2,-3, 24.4,3, 25.2,6, 26.0,-4, 26.8,0, 27.5,11, 28.0,6, 28.6,0, 30.18,0, 30.5,30, 30.75,33, 31.1,8, 31.5,0, 31.9,-10, 32.2,-9, 32.5,11, 32.8,10, 33.2,0, 34.3,0)
# ---- sun: azimuth against the unturned route, elevation above the visible horizon
sun_az = K(21.9,-104, 24.8,-100, 26.0,-84, 27.5,-80, 28.5,-54, 30.9,-51, 32.0,-60, 33.5,-80, 34.3,-80)
sun_el = K(21.9,40, 24.8,39, 26.0,34, 27.5,31, 28.05,17, 28.5,8.5, 29.2,7, 30.2,6.2, 30.6,3.6, 30.88,1.0, 31.0,-.6, 31.4,-4, 33.5,-8, 34.3,-8)
def srgb2lin(c):
    c = np.asarray(c, float)/255.; return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
def KC(*kv):
    a = np.array(kv[::2], float); v = np.array([srgb2lin(c) for c in kv[1::2]]); f = P(a, v, axis=0)
    return lambda t: f(np.clip(t, a[0], a[-1]))
C = spec.C
sky_top = KC(22,(92,140,202), 24.8,(88,136,200), 26.2,(98,146,200), 27.6,(98,140,194), 28.4,(92,118,172), 30.2,(86,112,166), 30.9,(66,78,132), 31.5,(46,46,98), 32.6,(38,38,84), 33.45,C['dusk_top'], 34.3,C['dusk_top'])
sky_mid = KC(22,(150,186,224), 24.8,(150,186,226), 26.2,(186,202,212), 27.6,(188,196,206), 28.4,(222,190,164), 30.2,(224,190,160), 30.9,(214,140,116), 31.5,(142,88,128), 32.6,(112,72,116), 33.45,(70,58,78), 34.3,(70,58,78))
sky_low = KC(22,(208,221,233), 24.8,(212,224,234), 26.2,(238,222,192), 27.6,(240,216,176), 28.4,(255,208,142), 30.2,(255,204,136), 30.9,(255,164,92), 31.5,(238,142,108), 32.6,(226,134,112), 33.45,C['dusk_low'], 34.3,C['dusk_low'])
band = K(22,5, 26,4.5, 28.4,3.5, 30.9,2.6, 31.5,3.0, 32.6,3.0, 33.45,2.35, 34.3,2.35)       # thickness of the low band, degrees
glow = K(22,.10, 26,.14, 27.6,.2, 28.5,.55, 30.9,.7, 31.3,.38, 32.6,.18, 33.4,0, 34.3,0)     # warm glow round the sun
glow_c = KC(22,(255,246,228), 27.6,(255,236,200), 28.5,(255,214,150), 30.9,(255,150,80), 32,(255,130,96), 34.3,(255,140,90))
# ---- the lamp (matches the sun by day, then a wide soft afterglow in the canyon) and the sky fill
lamp_e = K(22,3.3, 26,3.6, 27.6,3.5, 28.5,3.0, 30.2,2.8, 30.7,1.6, 31.0,0, 31.15,0, 31.6,2.3, 32.6,2.0, 33.0,.8, 33.4,.0, 34.3,0)
lamp_c = KC(22,(255,246,232), 26,(255,236,206), 27.6,(255,230,194), 28.5,(255,206,142), 30.2,(255,198,130), 31.1,(255,150,90), 31.6,(255,186,146), 34.3,(255,176,140))
lamp_soft = K(22,.6, 30.9,.8, 31.1,14, 34.3,14)
fill_e = K(22,.62, 26,.60, 28.5,.60, 30.4,.58, 31.1,.44, 31.6,.42, 32.6,.38, 33.05,.12, 33.4,.015, 34.3,.015)
fill_c = KC(22,(176,200,236), 26,(206,208,218), 28.5,(190,194,220), 30.4,(186,188,220), 31.2,(156,140,190), 32.6,(136,116,178), 34.3,(120,110,170))
haze_len = K(22,5200, 24.8,6000, 26.2,4600, 27.6,4600, 28.1,9000, 28.5,10000, 29.0,5200, 30.2,3600, 30.5,11000, 31.05,11000, 31.35,8000, 31.9,15000, 33.0,16000, 34.3,16000)  # e-folding distance, metres
def lampdir(t):                              # azimuth in the flight frame, elevation
    H = float(HD(t)); az = float(sun_az(t))-H; el = float(sun_el(t))
    if t > 31.05: el = 24.0; az = -112-H*.6
    return az, max(el, 2.0)
ground_z = K(21.9,0, 31.3,0, 31.9,432, 34.3,432)      # height of the land that makes the horizon, for the sky bands
# ---- integrate the path on the globe (centre of the globe at the world origin during integration)
_dt = 1/480.; TT = np.arange(W0-.6, W1+.6, _dt)
def _build():
    p = np.array([0, 0, 1.]); f = np.array([0, 1., 0]); Ps = []; Fs = []; H = 0.; Hs = []
    for t in TT:
        Ps.append(p); Fs.append(f); Hs.append(H)
        w = np.radians(float(turn(t)))*_dt; r = np.cross(f, p); f = f*np.cos(w)+r*np.sin(w); H += np.degrees(w)
        a = float(speed(t))*_dt/R; p2 = p*np.cos(a)+f*np.sin(a); f = f*np.cos(a)-p*np.sin(a); p = p2/np.linalg.norm(p2); f = f-p*np.dot(f, p); f /= np.linalg.norm(f)
    return np.array(Ps), np.array(Fs), np.array(Hs)
G, F, _H = _build()
def _at(A, t): return np.array([np.interp(t, TT, A[:, i]) for i in range(3)])
def HD(t): return np.interp(t, TT, _H)

def frame(t):
    """Ground frame under the camera: right, forward, up as rows, origin point on the unit sphere times R."""
    u = _at(G, t); u /= np.linalg.norm(u); f = _at(F, t); f -= u*np.dot(f, u); f /= np.linalg.norm(f)
    return np.array([np.cross(f, u), f, u])
MIDF = frame(28.5); ORG = MIDF[2]*R           # the world origin sits on the surface half way, so 32 bit floats stay precise
def to_world(M, xyz):                         # xyz in frame M with origin on the surface
    return np.asarray(xyz) @ M + M[2]*R - ORG
def bend(x, y, h):
    """Flat set coordinates (right, forward, height) to the frame's cartesian coordinates, bent round the globe."""
    a = np.asarray(y)/R; b = np.asarray(x)/R; q = R+np.asarray(h)
    return np.stack([q*np.sin(b), q*np.cos(b)*np.sin(a), q*np.cos(b)*np.cos(a)-R], -1)
def unbend(p):
    p = np.asarray(p, float); z = p[..., 2]+R; q = np.sqrt(p[..., 0]**2+p[..., 1]**2+z*z)
    return np.stack([np.arcsin(p[..., 0]/q)*R, np.arctan2(p[..., 1], z)*R, q-R], -1)
def local(M, t):                              # path ground point in the flat coordinates of frame M
    return unbend(_at(G, t)*R @ M.T - np.array([0, 0, R]))
A_WALL, A_GIZA, A_TOWER, A_CANYON, A_SEA2 = frame(22.7), frame(26.55), frame(30.12), frame(32.3), frame(28.25)
def rot(axis, a):
    a = np.radians(a); x, y, z = axis/np.linalg.norm(axis); c, s = np.cos(a), np.sin(a)
    return np.array([[c+x*x*(1-c), x*y*(1-c)-z*s, x*z*(1-c)+y*s],[y*x*(1-c)+z*s, c+y*y*(1-c), y*z*(1-c)-x*s],[z*x*(1-c)-y*s, z*y*(1-c)+x*s, c+z*z*(1-c)]])
VF = 2*np.tan(np.radians(float(spec.hfov(27)))/2)*9/16
def camera(t, follow=True):
    """Position in world metres and rows right, up, back (Blender camera axes), plus altitude."""
    M = frame(t); r, f, u = M; h = float(height(t))
    y = np.radians(float(yaw(t))); f2 = f*np.cos(y)+r*np.sin(y); r2 = np.cross(f2, u)
    # The crest on the Las Vegas side hides more of the horizon than the
    # plateau. Bring the two visible ridges together before crossing them.
    crest = .068*float(spec.smooth(t, 32.71, 33.35))
    dip = np.arccos(R/(R+h)); pit = -dip-np.arctan((.5-float(hory(t))+crest)*VF)
    d = f2*np.cos(pit)+u*np.sin(pit); up = np.cross(r2, d)
    b = -float(bank(t)); Q = rot(d, b); r3 = Q@r2; up = Q@up
    if follow:
        from assemble.petal_flight import axes
        r3, up, d = axes(t, r3, up, d)
    return u*(R+h)-ORG, np.array([r3, up, -d]), h
def sundir(t, el=None, az=None):
    M = frame(t); a = np.radians(float(sun_az(t))-float(HD(t)) if az is None else az); h = float(height(t))
    e = np.radians(float(sun_el(t)))-np.arccos(R/(R+h)) if el is None else np.radians(el)
    return (M[1]*np.cos(a)+M[0]*np.sin(a))*np.cos(e)+M[2]*np.sin(e)
if __name__ == '__main__':
    for t in np.arange(22, 34.2, .25):
        w = local(A_WALL, t); g = local(A_GIZA, t); e = local(A_TOWER, t); c = local(A_CANYON, t)
        print('%.2f v%5.0f h%5.0f H%6.1f | wall %6.0f %6.0f | giza %6.0f %6.0f | tower %6.0f %6.0f | canyon %6.0f %6.0f' % (t, speed(t), height(t), HD(t), *w[:2], *g[:2], *e[:2], *c[:2]))
