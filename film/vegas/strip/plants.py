"""Trees and palms of the valley as models, seen from 100 m and more: every tree a branching crown of leaf sprays, no two kinds alike."""
import math
import numpy as np
def tube(p0, p1, r0, r1, k=6):
    d = p1-p0; d = d/np.linalg.norm(d); a = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a); t = np.arange(k)*2*math.pi/k; R = np.cos(t)[:, None]*a+np.sin(t)[:, None]*b; A, B = p0+R*r0, p1+R*r1; j = (np.arange(k)+1) % k; return np.stack([A, A[j], B[j], B], 1)
def broad(seed, n=2600, squash=.8, open_=.5, pine=False):
    """Unit tree: height 1, crown radius about .5. Returns quads and a leaf flag."""
    r = np.random.default_rng(seed); Q = [tube(np.zeros(3), np.array([r.normal(0, .02), r.normal(0, .02), .34]), .022, .016)]; L = []
    m = 26 if not pine else 34; c = []
    for i in range(m):
        a = i*2.399+r.uniform(-.5, .5)
        if pine: z = .22+.74*(i+.5)/m; R = .36*(1-(z-.2)/.84)**.8; p = np.array([math.cos(a)*R*r.uniform(.2, 1), math.sin(a)*R*r.uniform(.2, 1), z]); s = .075+.09*(1-z)
        else:
            u = r.uniform(-.55, 1); w = math.sqrt(1-u*u); q = r.uniform(.45, 1.)**.6; p = np.array([math.cos(a)*w*.40*q, math.sin(a)*w*.40*q, .64+u*.33*squash*q]); s = r.uniform(.10, .17)
        c.append((p, s)); Q.append(tube(np.array([0, 0, max(.25, p[2]*.5)]), p, .009, .004, 4))
    k = n//m
    for p, s in c:
        d = r.normal(size=(k, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; d[:, 2] = np.where(d[:, 2] < -.35, -d[:, 2], d[:, 2]); o = p+d*s*r.uniform(.55, 1.05, k)[:, None]*[1, 1, .8]; e = s*r.uniform(.16, .36, k)[:, None]; t = np.cross(d, r.normal(size=(k, 3))); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.cross(d, t); t = t+d*r.normal(0, .5, (k, 1)); L.append(np.stack([o-t*e-b*e*.6, o+t*e-b*e*.7, o+t*e*.8+b*e*.6, o-t*e*.7+b*e*.7], 1))
    W, L = np.concatenate(Q), np.concatenate(L); return np.concatenate([W, L]), np.r_[np.zeros(len(W)), np.ones(len(L))]
def palm(seed, fan=True):
    """Unit palm: height 1 for 10 m. fan: the thin Washington palm, else the date palm with long fronds."""
    r = np.random.default_rng(seed); Q = []; L = []; bend = r.normal(0, .02, 2); pts = [np.array([bend[0]*t*t, bend[1]*t*t, t*.9]) for t in np.linspace(0, 1, 6)]; R0 = .017 if fan else .026
    for i in range(5): Q.append(tube(pts[i], pts[i+1], R0*(1-.09*i), R0*(1-.09*(i+1)), 7))
    top = pts[-1]; n = 34 if fan else 46; ln = .15 if fan else .30
    for i in range(n):
        a = i*2.399+r.uniform(-.2, .2); el = math.radians(r.uniform(-50, 78) if fan else r.uniform(-30, 80)); l = ln*r.uniform(.85, 1.1); h = np.array([math.cos(a), math.sin(a)]); s = np.linspace(0, 1, 6); sag = (.35 if fan else .55)*l; P = np.c_[np.outer(s*l*math.cos(el), h), s*l*math.sin(el)-sag*s*s]+top; side = np.array([-h[1], h[0], 0]); w = (.075 if fan else .034)*np.array([.05, .35, .9, 1., .75, .1])
        for j in range(5):
            for sg in (-1, 1):
                a0, a1 = P[j], P[j+1]; b0, b1 = a0+side*sg*w[j]-[0, 0, .35*w[j]], a1+side*sg*w[j+1]-[0, 0, .35*w[j+1]]; L.append([a0, a1, b1, b0] if sg > 0 else [b0, b1, a1, a0])
    if fan:                                              # the skirt of old fronds under the crown
        for i in range(26): a = r.uniform(0, 6.28); h = np.array([math.cos(a), math.sin(a), 0]); z = r.uniform(-.13, -.02); p = top+[0, 0, z]; side = np.array([-h[1], h[0], 0]); Q.append(np.array([[p+h*.012-side*.02, p+h*.012+side*.02, p+h*.042+side*.022-[0, 0, .07], p+h*.042-side*.022-[0, 0, .07]]]))
    W, L = np.concatenate(Q), np.array(L); return np.concatenate([W, L]), np.r_[np.zeros(len(W)), np.ones(len(L))]
def pole():
    """Street lamp: mast, one arm, lantern. Unit height 1 for 9 m."""
    a = tube(np.zeros(3), np.array([0, 0, .98]), .011, .007); b = tube(np.array([0, 0, .97]), np.array([.24, 0, 1.0]), .005, .004); c = tube(np.array([.23, 0, 1.0]), np.array([.31, 0, 1.0]), .012, .010); return np.concatenate([a, b, c]), np.zeros(len(a)+len(b)+len(c))
