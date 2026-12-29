"""Camera for the Las Vegas part. Metres east (x), north (y), up (z) from the church building centre.
cam(t) -> dict(pos, h heading deg, p pitch down deg, r roll deg, s vertical shift in frame heights (picture moves down), sx sideways shift in frame widths, hfov deg)."""
import os, sys
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import spec
smooth, mix = spec.smooth, spec.mix
EX, EY = spec.CHURCH_ENTRANCE; D0 = 22.57; EYE = 0.10; ASP = 16/9
TP = 39.6; DP = 2650.; BP = 282.0
# closing speed towards the church as d(ln distance)/dt, zero at 45.0 s
_r = PchipInterpolator([39.0, 39.6, 40.4, 41.2, 42.2, 43.1, 43.9, 44.45, 44.8, 45.0], [.45, .58, .74, .95, 1.22, 1.38, 1.10, .50, .12, 0.])
_ts = np.linspace(39.0, 45.0, 2401); _R = np.concatenate([[0], np.cumsum((_r(_ts[1:])+_r(_ts[:-1]))/2*np.diff(_ts))]); _R -= np.interp(TP, _ts, _R)
_k = np.log(DP/D0)/_R[-1]
_a, _b1 = 44.2, 45.0; _la = np.log(DP)-_k*np.interp(_a, _ts, _R); _tail = CubicSpline([_a, _b1], [_la, np.log(D0)], bc_type=((1, -_k*float(_r(_a))), (1, -.19)))      # the last steps do not stop at 45.0 but pass into the slow walk below
def D_app(t): return np.where(np.asarray(t) > _a, np.exp(_tail(np.clip(t, _a, _b1))), DP*np.exp(-_k*np.interp(t, _ts, _R)))
_b = PchipInterpolator([39.0, 39.6, 40.4, 41.4, 42.4, 43.3, 44.2, 44.8, 45.0], [281.2, BP, 285.6, 297.5, 320., 344., 357., 359.9, 360.])
_bs = CubicSpline(np.linspace(39, 45, 25), _b(np.linspace(39, 45, 25)), bc_type='clamped')
def B_app(t): return _bs(np.clip(t, 39.0, 45.0))
def polar(t):
    d, b = D_app(t), np.radians(B_app(t)); return np.array([EX-d*np.sin(b), EY-d*np.cos(b)])
_K = [(33.0, 8700, -7400), (33.4, 8235, -6850), (34.05, 7480, -5945), (34.6, 6905, -5235), (35.2, 6440, -4650), (35.8, 6135, -4160), (36.4, 5965, -3660), (36.95, 5815, -3110), (37.5, 5455, -2420), (38.2, 4710, -1620), (38.9, 3760, -980)]
_kt = [k[0] for k in _K]+list(np.arange(39.6, 40.9, .3)); _kp = [k[1:] for k in _K]+[tuple(polar(x)) for x in np.arange(39.6, 40.9, .3)]
_xy = CubicSpline(_kt, np.array(_kp, float))
CREST = np.array([7262., -5677.]); CREST_H = 205.; RIDGE_HEAD = 320.
_z = PchipInterpolator([33.0, 33.4, 33.9, 34.25, 34.65, 35.3, 36.4, 37.5, 38.6, 39.6], [246, 246.5, 249, 262, 281, 286, 278, 285, 315, 318])
_zs = CubicSpline(np.linspace(33, 39.6, 34), _z(np.linspace(33, 39.6, 34)))
_el = PchipInterpolator([39.0, 39.6, 40.6, 41.6, 42.6, 43.4, 44.2, 44.7, 45.0], [6.1, float(np.degrees(np.arcsin(318/DP))), 7.6, 8.4, 8.6, 7.6, 3.6, .75, 0.])
def z_app(t): return EYE+D_app(t)*np.tan(np.radians(_el(np.clip(t, 39, 45))))
_hf = CubicSpline([33.0, 33.4, 34.3, 35.1, 35.9, 36.6, 37.3, 38.1, 38.9, 39.6, 40.2], [320, 320, 320, 325, 334, 335, 322, 299, 283, 280.5, 283], bc_type='clamped')
_yh = PchipInterpolator([33.0, 34.0, 34.9, 36.5, 38.5, 40.0, 41.5, 43.0, 44.0, 44.7, 45.0], [.4155, .4155, .35, .33, .345, .36, .375, .445, .635, .785, .80])
def F(t): return .5/np.tan(np.radians(spec.hfov(t)/2))*ASP*dolly(t)      # focal length in frame heights
def Yhold(t): return mix(.80, .865, smooth(t, 45.0, 52.5))      # height of the ground line in the hold
S0 = Yhold(52.5)-.5
# The camera never stands still: it rolls on along its track all through the invitation, 22.57 m to 15 m before the entrance, and drifts half a metre to the west. Three quarters of the push in
# is this walk, the lens does the rest, so the width of the picture at the wall stays exactly W_large(t) while everything nearer and farther slides against it.
DP_ = .75; DRIFT = -.52
def dolly(t):
    t = float(t)
    if t <= 45: return 1.
    e = (float(spec.W_large(min(t, 52.5)))/24)**DP_; return e if t <= 52.5 else float(e**(1-smooth(t, 52.5, 54.1)))
def drift(t): u = np.clip((t-45)/7.5, 0, 1); return DRIFT*float(u*u*(3-2*u)*.35+.65*(1.12*u**1.6/(1+.12*u**1.6)))*(1-float(smooth(t, 52.6, 53.9)))
def lift(t):
    """Angle above the ground, distance from the entrance point."""
    x = np.clip((t-52.5)/1.7, 0, 1); x = mix(x*x*(3-2*x), float(smooth(t, 52.5, 54.2)), .5)
    return 90*float(x), float(spec.W_large(t)/2/np.tan(np.radians(spec.hfov(t)/2)))*dolly(t)
def cam(t):
    t = float(t); q = dolly(t); f = float(np.degrees(2*np.arctan(np.tan(np.radians(spec.hfov(t)/2))/q)))
    if t < 45:
        w = float(smooth(t, 39.7, 40.7)); xy = polar(t) if w >= 1 else (_xy(t) if w <= 0 else mix(_xy(t), polar(t), w))
        z = float(z_app(t)) if t >= 40.2 else mix(float(_zs(min(t, 39.6))), float(z_app(t)), float(smooth(t, 39.2, 40.2)))
        w = float(smooth(t, 39.0, 40.2)); h = mix(float(_hf(min(t, 40.2))), float(B_app(t)), w)
        yh = float(_yh(t)); pn = np.degrees(np.arctan((.5-yh)/F(t)))         # pitch that puts the horizon at yh with no shift
        p = pn*(1-float(smooth(t, 42.6, 44.4))); s = yh-.5+F(t)*np.tan(np.radians(p))
        e = .12; hd = lambda u: mix(float(_hf(np.clip(u, 33, 40.2))), float(B_app(u)), float(smooth(u, 39.0, 40.2)))
        rate = (hd(t+e)-hd(t-e))/(2*e); r = .2*rate*float(smooth(t, 34.2, 35.2))*(1-float(smooth(t, 42.2, 43.8)))
        return dict(time=t, pos=np.array([xy[0], xy[1], z]), h=h, p=float(p), r=float(r), s=float(s), hfov=f)
    o = drift(t); sx = -o/float(spec.W_large(t))
    if t < 52.5: return dict(pos=np.array([EX+o, EY-D0*q, EYE]), h=360., p=0., r=0., s=float(Yhold(t))-.5, sx=sx, hfov=f)
    el, d = lift(t); b = float(spec.up_bearing(t)); e, br = np.radians(el), np.radians(b)
    pos = np.array([EX-d*np.cos(e)*np.sin(br)+o*np.cos(br), EY-d*np.cos(e)*np.cos(br)-o*np.sin(br), EYE*np.cos(e)+d*np.sin(e)])
    return dict(pos=pos, h=360+b, p=el, r=0., s=float(S0*(1-smooth(t, 52.55, 53.75))), sx=sx, hfov=f)
def basis(c):
    h, p, r = np.radians([c['h'], c['p'], c['r']]); f = np.array([np.cos(p)*np.sin(h), np.cos(p)*np.cos(h), -np.sin(p)])
    u = np.array([np.sin(p)*np.sin(h), np.sin(p)*np.cos(h), np.cos(p)]); R = np.array([np.cos(h), -np.sin(h), 0.])
    axes = R*np.cos(r)-u*np.sin(r), u*np.cos(r)+R*np.sin(r), f
    # The church projection uses this basis too. The lens has settled before landing.
    if 'time' in c and c['time'] < spec.LAND['t0']:
        from assemble import petal_flight as track
        return track.axes(c['time'], *axes)
    return axes
if __name__ == '__main__':
    pv = None
    for t in np.arange(33.4, 55.0, .1):
        c, a, b = cam(t), cam(t-1/48), cam(t+1/48); v = np.linalg.norm(b['pos']-a['pos'])*24; vd = b['pos']-a['pos']
        d = np.hypot(c['pos'][0]-EX, c['pos'][1]-EY); be = np.degrees(np.arctan2(EX-c['pos'][0], EY-c['pos'][1])) % 360
        yh = .5+c['s']-F(t)*np.tan(np.radians(min(c['p'], 80)))
        print('%.2f pos %7.0f %7.0f %6.1f  v %5.0f trk %5.1f  h %6.1f rate %6.1f  p %5.2f r %5.1f s %6.3f yh %5.3f  D %6.0f br %5.1f fov %4.1f' % (t, *c['pos'], v, np.degrees(np.arctan2(vd[0], vd[1])) % 360, c['h'] % 360, (b['h']-a['h'])*24, c['p'], c['r'], c['s'], yh, d, be, c['hfov']))
