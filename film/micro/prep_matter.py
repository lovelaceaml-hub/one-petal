"""One time helper: turns public domain (CC0) structures of the Protein Data Bank into film/micro/matter.json, the atoms this scene is built from.
usage: prep_matter.py FOLDER      FOLDER holds SUC BGC FRU LMR POV _ideal.sdf (as SUC.sdf ...) and 2B5F.pdb 6WLB.pdb 5KSD.pdb from files.rcsb.org
Lengths in the file are whole picometres. Lipid tails are bent at random about their single bonds, as warm tails are."""
import json, os, sys
import numpy as np
D = sys.argv[1]; out = {}; g = np.random.default_rng(7)
def put(k, el, X): X = np.asarray(X); out[k] = dict(el=''.join(el), pm=np.round(X * 1000).astype(int).ravel().tolist()); print(k, len(el), 'atoms, size nm', np.ptp(X, 0).round(2))
def sdf(n):
    L = open(f'{D}/{n}.sdf').read().split('\n'); na, nb = int(L[3][:3]), int(L[3][3:6]); A = L[4:4 + na]
    return [a[31:34].strip()[0] for a in A], np.array([[float(a[i * 10:i * 10 + 10]) for i in range(3)] for a in A]) / 10, [(int(b[:3]) - 1, int(b[3:6]) - 1, int(b[6:9])) for b in L[4 + na:4 + na + nb]]
def frame(X):                                         # longest axis along x, thinnest along z
    Y = X - X.mean(0); V = np.linalg.svd(Y, full_matrices=False)[2]; V[2] = np.cross(V[0], V[1]); return Y @ V.T
for n in ('SUC', 'BGC', 'FRU', 'LMR'): el, X, _ = sdf(n); put(n, el, frame(X))
# ---- lipid: POPC, hydrogens of the tails kept, tails re bent, head towards +z
el, X, B = sdf('POV'); n = len(el); adj = [set() for _ in range(n)]
for a, b, _ in B: adj[a].add(b); adj[b].add(a)
P = [i for i in range(n) if el[i] == 'P'][0]; heavy = [i for i in range(n) if el[i] != 'H']
ha = lambda i: [j for j in adj[i] if el[j] != 'H']
carb = [i for i in heavy if el[i] == 'C' and sum(el[j] == 'O' for j in ha(i)) == 2]           # the two ester carbons, where the tails begin
def side(a, b):
    s, q = {b}, [b]
    for x in q:
        for y in adj[x]:
            if y not in s and y != a: s.add(y); q.append(y)
    return sorted(s)
tails = []
for c in carb:
    ch, prev = [c], next(j for j in ha(c) if el[j] == 'O' and len(ha(j)) == 2)
    while True:
        nx = [j for j in ha(ch[-1]) if j != prev and el[j] == 'C']
        if not nx: break
        prev = ch[-1]; ch.append(nx[0])
    tails.append(ch)
print('tails', [len(t) for t in tails]); dbl = {frozenset(b[:2]) for b in B if b[2] == 2}
def turn(X, a, b, t):
    s = side(a, b); k = X[b] - X[a]; k = k / np.linalg.norm(k); v = X[s] - X[b]; Y = X.copy(); Y[s] = X[b] + v * np.cos(t) + np.cross(k, v) * np.sin(t) + np.outer(v @ k, k) * (1 - np.cos(t)); return Y
def dih(X, a, b, c, d): b0, b1, b2 = X[a] - X[b], X[c] - X[b], X[d] - X[c]; b1 = b1 / np.linalg.norm(b1); v = b0 - b0 @ b1 * b1; w = b2 - b2 @ b1 * b1; return np.arctan2(np.cross(b1, v) @ w, v @ w)
glyc = [next(j for j in ha(next(j for j in ha(c) if el[j] == 'O' and len(ha(j)) == 2)) if j != c) for c in carb]
headb = [(a, b) for a, b, k in B if k == 1 and el[a] != 'H' and el[b] != 'H' and not any(a in t[1:] or b in t[1:] for t in tails) and len(ha(a)) > 1 and len(ha(b)) > 1]
allH = np.array(heavy); tset = {i for t in tails for i in t}
def score(X):
    Y = X - X[glyc].mean(0); z = Y[:, 2]; r = np.hypot(Y[:, 0], Y[:, 1]); D2 = np.linalg.norm(X[allH][:, None] - X[allH][None], axis=2); np.fill_diagonal(D2, 9); cl = np.clip(.31 - D2[D2 > .27], 0, 1).sum() + 8 * np.clip(.27 - D2[(D2 < .27) & (D2 > .262)], 0, 1).sum()
    t = np.array([i for i in tset]); h = np.array([i for i in heavy if i not in tset]); far = np.clip(.262 - D2, 0, 1); nb = (far > 0).sum()
    return -np.clip(r[allH] - .52, 0, 9).sum() * 6 - np.clip(z[t] + .02, 0, 9).sum() * 6 - np.clip(-z[h] - .1, 0, 9).sum() * 10 + .8 * (-z[[q[-1] for q in tails]]).sum() - 3 * cl - .35 * nb
for k in range(20):
    best = None
    for _ in range(3):
        Y = X.copy()
        for t in tails:
            for i in range(1, len(t) - 2):
                if frozenset(t[i:i + 2]) in dbl: continue
                want = np.pi if g.random() < .74 else g.choice([-1, 1]) * np.radians(66)
                Y = turn(Y, t[i], t[i + 1], want + g.normal() * .18 - dih(Y, *t[i - 1:i + 3]))
        for a, b in headb: Y = turn(Y, a, b, g.uniform(-3, 3))
        def lay(Y): m = Y[[i for t in tails for i in t]].mean(0); a = Y[glyc].mean(0) - m; a /= np.linalg.norm(a); u = np.cross(a, [1, .3, .2]); u /= np.linalg.norm(u); return (Y - Y[glyc].mean(0)) @ np.array([u, np.cross(a, u), a]).T
        Y = lay(Y); s = score(Y); w = .8
        mv = headb + [(c, t[1]) for c, t in zip(carb, tails)] + [(t[i], t[i + 1]) for t in tails for i in range(1, len(t) - 2) if frozenset(t[i:i + 2]) not in dbl]
        for it in range(900):
            j = g.integers(len(mv)); a, b = mv[j]; amp = w if j < len(headb) + 2 else .12
            Z = lay(turn(Y, a, b, g.normal() * amp)); q = score(Z)
            if q > s: Y, s = Z, q
        if best is None or s > best[0]: best = (s, Y)
    Y = best[1]; put('LIP%d' % k, el, Y)
# ---- proteins that really sit in a plant plasma membrane, outer side towards +z
def pdb(n, chains=None):
    el, X, ch, rn = [], [], [], []
    for l in open(f'{D}/{n}.pdb'):
        if l.startswith('ATOM') and l[16] in ' A':
            e = l[76:78].strip() or l[12:16].strip()[0]
            if e in 'CNOS' and (chains is None or l[21] in chains): el.append(e); X.append([float(l[30 + 8 * i:38 + 8 * i]) / 10 for i in range(3)]); ch.append(l[21]); rn.append(l[17:20])
        if l.startswith('ENDMDL'): break
    return el, np.array(X), np.array(ch), np.array(rn)
greasy = ('LEU', 'ILE', 'VAL', 'PHE', 'MET', 'ALA', 'TRP', 'GLY')
def mid(X, rn, ax):                                   # height of the 3 nm slab with most greasy residues
    z = X @ ax; f = np.isin(rn, greasy) * 1. - .45; zs = np.linspace(z.min(), z.max(), 200); return max(zs, key=lambda c: f[abs(z - c) < 1.5].sum())
def upright(X, ax): ax = ax / np.linalg.norm(ax); u = np.cross(ax, [.3, 1, .2]); u /= np.linalg.norm(u); return np.array([u, np.cross(ax, u), ax])
def symaxis(X, ch):                                   # the axis that turns one chain into the next
    c = sorted(set(ch)); A, B = X[ch == c[0]], X[ch == c[1]]; m = min(len(A), len(B)); A, B = A[:m], B[:m]; U, _, V = np.linalg.svd((A - A.mean(0)).T @ (B - B.mean(0))); d = np.sign(np.linalg.det(V.T @ U.T)); R = V.T @ np.diag([1, 1, d]) @ U.T
    return np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
el, X, ch, rn = pdb('2B5F'); ax = symaxis(X, ch) if len(set(ch)) > 1 else np.array([0, 0, 1.]); R = upright(X, ax); X = (X - X.mean(0)) @ R.T; X[:, 2] -= mid(X, rn, np.array([0, 0, 1.])); 
if X[:, 2].max() > -X[:, 2].min(): X = X * [1, -1, -1]          # the longer loops of an aquaporin are inside the cell
put('AQP', el, X)
el, X, ch, rn = pdb('6WLB'); R = upright(X, symaxis(X, ch)); X = (X - X.mean(0)) @ R.T; X[:, 2] -= mid(X, rn, np.array([0, 0, 1.]))
if X[:, 2].max() > -X[:, 2].min(): X = X * [1, -1, -1]          # its large working end is inside the cell
put('CSC', el, X)
el, X, ch, rn = pdb('5KSD', 'A'); V = np.linalg.svd(X - X.mean(0), full_matrices=False)[2]; R = upright(X, V[0]); X = (X - X.mean(0)) @ R.T; X[:, 2] -= mid(X, rn, np.array([0, 0, 1.]))
if X[:, 2].max() > -X[:, 2].min(): X = X * [1, -1, -1]
put('PUMP', el, X)
# ---- cellulose: one glucose of the strand that leaves the enzyme (6WLB), made a perfect two fold screw of 1.038 nm, then 18 strands on the I beta lattice in rows of 2 3 4 4 3 2
res = {}
for l in open(f'{D}/6WLB.pdb'):
    if l.startswith('HETATM') and l[17:20] == 'BGC' and l[21] == 'D' and l[12:16].strip()[0] in 'CO': res.setdefault(int(l[22:26]), {})[l[12:16].strip()] = np.array([float(l[30 + 8 * i:38 + 8 * i]) / 10 for i in range(3)])
k = sorted(res); print('glucose rows', k, sorted(res[k[2]])); o4 = [res[i]['O4'] for i in k]; names = [a for a in sorted(res[k[2]]) if a != 'O1' and a != 'H']
i = 1; ax = (o4[i + 2] - o4[i]); print('repeat in the enzyme nm', np.linalg.norm(ax)); s = np.linalg.norm(ax); ax /= s
two = np.concatenate([[res[k[j]][a] for a in names] for j in (i, i + 1)]); one = two[:len(names)]
c = two.mean(0); Y = one - c; x = Y @ ax; Yp = Y - np.outer(x, ax); ring = [names.index(a) for a in ('C1', 'C2', 'C3', 'C4', 'C5', 'O5')]
nrm = np.linalg.svd(one[ring] - one[ring].mean(0))[2][2]; nrm -= nrm @ ax * ax; nrm /= np.linalg.norm(nrm); lat = np.cross(nrm, ax)
A = np.c_[x * 1.038 / s, Yp @ lat, Yp @ nrm]; Bz = A * [1, -1, -1] + [.519, 0, 0]; E, Z = [], []
for r, m in enumerate((2, 3, 4, 4, 3, 2)):
    for q in range(m):
        for P0 in (A, Bz):
            Z.append(P0 + [(.26 if r % 2 else 0), (q - (m - 1) / 2) * .82, (r - 2.5) * .39]); E += [a[0] for a in names]
Z = np.concatenate(Z); Z[:, 0] %= 1.038; put('CELL', E, Z)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'matter.json'), 'w'), separators=(',', ':'))
