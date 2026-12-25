"""Plants grown twig by twig, leaf by leaf, in several levels of leaf count. The growing code comes from ../wg/plants.py."""
from pcio import *
def nrm(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def tubes(A, B, ra, rb, k=4):
    d = nrm(B-A); h = np.where(np.abs(d[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); x = nrm(np.cross(d, h)); y = np.cross(d, x); n = len(A); V = []; 
    for P, r in ((A, ra), (B, rb)):
        for i in range(k): a = 2*np.pi*i/k; V.append(P+(x*np.cos(a)+y*np.sin(a))*np.asarray(r).reshape(-1, 1))
    V = np.stack(V, 1).reshape(-1, 3); q = np.arange(n)[:, None]*2*k; F = []
    for i in range(k): j = (i+1) % k; F += [q+[i, j, k+j], q+[i, k+j, k+i]]
    return V, np.concatenate(F)
def leaves(P, D, size, rng, up=.5, aspect=.55, fold=.25):
    """Two triangles per leaf, folded along the middle. D: direction the leaf points"""
    n = len(P); D = nrm(D+rng.normal(0, .55, (n, 3))); N = nrm(rng.normal(0, 1, (n, 3))+[0, 0, up*2]); S = nrm(np.cross(D, N)); N = np.cross(S, D); s = np.asarray(size).reshape(-1, 1)*np.exp(rng.normal(0, .22, (n, 1))); V = np.stack([P, P+D*s*.55+S*s*aspect*.5+N*s*fold*.3, P+D*s, P+D*s*.55-S*s*aspect*.5+N*s*fold*.3], 1).reshape(-1, 3); q = np.arange(n)[:, None]*4; return V, np.concatenate([q+[0, 1, 2], q+[0, 2, 3]])
def grow(rng, base, dirs, L, r, depth, kids, spread, gravity, shrink=.62, segs=3):
    """Recursive branches. Returns segments and the points along the last two orders where leaves sit."""
    A, B, RA, RB, TP, TD = [], [], [], [], [], []; F = [(np.array(b, float), nrm(np.array(d, float)), l, rr, depth) for b, d, l, rr in zip(base, dirs, L, r)]
    while F:
        p, d, l, rr, k = F.pop(); pts = [p]; st = l/segs
        for s in range(segs): d = nrm(d+rng.normal(0, .16, 3)+np.array([0, 0, gravity*st])); q = p+d*st; r0 = rr*(1-.7*s/segs); r1 = rr*(1-.7*(s+1)/segs); A.append(p); B.append(q); RA.append(r0); RB.append(r1); p = q; pts.append(p)
        if k > 0:
            for c in range(kids[depth-k]): t = rng.uniform(.25, 1)*segs; i = min(int(t), segs-1); b = pts[i]+(pts[i+1]-pts[i])*(t-i); e = nrm(d+rng.normal(0, spread, 3)); F.append((b, e, l*shrink*rng.uniform(.7, 1.25), rr*.5, k-1))
        if k <= 1: m = 3 if k == 0 else 2; t = rng.uniform(.2, 1, m)*segs; i = np.minimum(t.astype(int), segs-1); a = np.array(pts); TP += list(a[i]+(a[i+1]-a[i])*(t-i)[:, None]); TD += [d]*m
    return np.array(A), np.array(B), np.array(RA), np.array(RB), np.array(TP), np.array(TD)
def jitter(rng, n, c, s, hue, rep): return np.repeat(np.clip(np.array(c)*np.exp(rng.normal(0, s, (n, 1)))*np.exp(rng.normal(0, hue, (n, 3))), 0, 1), rep, 0)
def broadleaf(seed, lod, col=(.080, .118, .034), dense=1., flat=1.):
    """A town tree 10 units high with a crown 8 wide: trunk, three orders of branches, leaf sprays. lod 0 to 3"""
    rng = np.random.default_rng(seed); n = 9; z = np.linspace(2.6, 6.2, n); an = np.arange(n)*2.4+rng.uniform(0, .8, n); tl = np.linspace(1.15, .35, n); d = np.c_[np.cos(an)*np.sin(tl), np.sin(an)*np.sin(tl), np.cos(tl)]; b = np.c_[np.zeros((n, 2)), z]; A, B, RA, RB, TP, TD = grow(rng, b, d, np.linspace(2.5, 1.9, n), np.full(n, .085), 3, (5, 4, 3), .60, .035)
    T0, T1 = np.array([[0, 0, -.6], [.03, .02, 2.8]]), np.array([[.03, .02, 2.8], [0, 0, 6.4]]); W, F = Mesh(), Mesh(); m = RA > (.004, .012, .03, .06)[lod]
    for a, c, r, q, k in ((T0, T1, np.array([.24, .17]), np.array([.17, .08]), 7), (A[m], B[m], RA[m], RB[m], (4, 3, 3, 3)[lod])):
        if len(a): V, f = tubes(a, c, r, np.maximum(q, .006), k); W.add(V, f, jitter(rng, len(a), (.16, .135, .10), .12, .03, 2*k))
    N = int((30000, 9000, 2600, 700)[lod]*dense); sz = (.115, .21, .39, .74)[lod]; i = rng.integers(0, len(TP), N); P = TP[i]+rng.normal(0, .20, (N, 3)); c = P[:, 2]; keep = c > 1.9; P, Dd = P[keep], TD[i][keep]; V, f = leaves(P, Dd, sz, rng, up=.8, aspect=.95, fold=.2); out = np.linalg.norm((P-[0, 0, 5.8])/[4., 4., 4.2], axis=1); tone = (.62+.5*np.clip(out, 0, 1.1))[:, None]; F.add(V, f, jitter(rng, len(P), col, .17, .06, 4)*np.repeat(tone, 4, 0)); return [(W, 'bark', False), (F, 'leaf', False)]
def mats(S): S.mat('leaf', 'leaf', .75, .55, .04); S.mat('bark', 'vcol', .85, .02)
