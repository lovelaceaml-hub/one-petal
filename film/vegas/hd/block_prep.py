"""The streets round the church as the cosmos part has them: colour of the ground without cars and sun shadows, measured heights, what stands where, every parked and every moving car.
Both parts of the film read the same survey (USGS 2022) and the same photograph (USDA NAIP 2024), so the join shows one place. -> data/block.npz, 480 m x 480 m at a quarter metre, and data/block_wide.npz, 1280 m x 1280 m at half a metre, both squared up with the church.
Only needed to make that file again, after cosmos/prep: ONE_PETAL_WORK=folder python block_prep.py"""
import os, sys
import numpy as np, cv2
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, '..', '..', 'cosmos', 'prep'), os.path.join(H, '..', '..')]
import near_city as N, spec
from geo import *
k = 0; p = px(k); h, kind, ref, A = N.surface(k); K = np.load(TMP+'cars.npy'); q = np.zeros((LH, LW), np.uint8); raw = A[..., :3].copy()
for x, y, t in K[:, :3]:                                  # the same steps as near_city.bake
    u, v = x/p+LW/2, LH/2-y/p
    if -20 < u < LW+20 and -20 < v < LH+20: cv2.fillPoly(q, [np.round(cv2.boxPoints(((float(u), float(v)), (5.7/p, 2.9/p), float(-np.degrees(t))))).astype(np.int32)], 1)
G5 = N.G5; q = (q > 0) & (kind != 1) & (kind != 2); w = (~q & (kind != 1) & (kind != 2)).astype(np.float32); w4 = cv2.resize(w, (LW//4, LH//4), interpolation=cv2.INTER_AREA); wb = G5(w4, 5/p/4)+1e-4
for c in range(3): f = cv2.resize(A[..., c]*w, (LW//4, LH//4), interpolation=cv2.INTER_AREA); f = cv2.resize(G5(f, 5/p/4)/wb, (LW, LH)); A[..., c] = np.where(q, np.clip(f*.92, 0, 255), A[..., c]).astype(np.uint8)
ref[q] = np.median(ref[::9, ::9][q[::9, ::9]]); h[q & (h < 2.7)] = 0; kind[q] = 0
al = N.albedo(k, A, kind, ref, h); T = N.traffic(); T = T[(abs(T[:, 0]) < 700) & (abs(T[:, 1]) < 700)]
xf = np.load(os.path.join(H, '..', 'data', 'map_to_plan.npz')); R, t = xf['R'], xf['t']; b = np.radians(float(spec.up_bearing(60))); c_, s_ = np.cos(b), np.sin(b); E0 = np.array(spec.CHURCH_ENTRANCE)
def frame_to_plan(xy): xy = np.asarray(xy, float); en = np.stack([xy[..., 0]*c_+xy[..., 1]*s_, -xy[..., 0]*s_+xy[..., 1]*c_], -1)+E0; return en@R.T+t
def plan_to_frame(P): en = (np.asarray(P, float)-t)@R-E0; return np.stack([en[..., 0]*c_-en[..., 1]*s_, en[..., 0]*s_+en[..., 1]*c_], -1)
def cut(a, HF, i=cv2.INTER_CUBIC, q=1, m=.25):
    """One layer in plan axes, HF metres each way, q by q cells averaged. Row strips, to stay small in memory."""
    n = int(2*HF/m); out = []
    for r0 in range(0, n, 640):
        X, Y = np.meshgrid(-HF+(np.arange(n)+.5)*m, HF-(np.arange(r0, min(r0+640, n))+.5)*m); F = plan_to_frame(np.stack([X, Y], -1)); mx, my = (F[..., 0]/p+LW/2-.5).astype('f4'), (LH/2-F[..., 1]/p-.5).astype('f4'); v = cv2.remap(a, mx, my, i, borderMode=cv2.BORDER_CONSTANT, borderValue=0) if a is not None else ((mx > 2) & (my > 2) & (mx < LW-3) & (my < LH-3)).astype('u1'); out.append(v if q == 1 else (cv2.resize(v, (v.shape[1]//q, v.shape[0]//q), interpolation=cv2.INTER_AREA) if i != cv2.INTER_NEAREST else v[q//2::q, q//2::q]))
    return np.concatenate(out)
def cars(K):
    P = frame_to_plan(K[:, :2]); Q = frame_to_plan(K[:, :2]+np.stack([np.cos(K[:, 2]), np.sin(K[:, 2])], 1)); d = Q-P; o = K.copy(); o[:, :2] = P; o[:, 2] = np.arctan2(d[:, 1], d[:, 0]); return o
C, T = cars(K), cars(T); Cw = C[(abs(C[:, 0]) < 640) & (abs(C[:, 1]) < 640)]; C = C[(abs(C[:, 0]) < 240) & (abs(C[:, 1]) < 240)]; T = T[(abs(T[:, 0]) < 700) & (abs(T[:, 1]) < 700)]
E8 = lambda a: np.round(np.sqrt(np.clip(a, 0, 1))*255).astype('u1'); E16 = lambda a: np.round(np.clip(a, 0, 60)*100).astype('u2'); D_ = os.path.join(H, '..', 'data'); L_, N_ = cv2.INTER_LINEAR, cv2.INTER_NEAREST
np.savez_compressed(os.path.join(D_, 'block.npz'), al=E8(cut(al, 240.)), h=E16(cut(h, 240., L_)), kind=cut(kind, 240., N_), cars=C, traffic=T)
np.savez_compressed(os.path.join(D_, 'block_wide.npz'), al=E8(cut(al, 640., q=2)), h=E16(cut(h, 640., L_, 2)), kind=cut(kind, 640., N_, 2), ok=cut(None, 640., N_, 2), cars=Cw)
print('cars', len(C), 'wide', len(Cw), 'moving', len(T), h.max())
if len(sys.argv) > 1: np.savez(sys.argv[1], raw=cut(raw, 240.), ref=cut(ref.astype('f4'), 240., L_))
