"""One time helper: turn the free single bonds of the pigment molecule (no bond length or ring changes) so its five rings can be read
from the front. Reads cyanidin_3_rutinoside.json, writes molecule_posed.json. Real molecules in water turn about these bonds all the time."""
import json, numpy as np
m = json.load(open('cyanidin_3_rutinoside.json')); el = [a[0] for a in m['atoms']]; X0 = np.array([a[1:4] for a in m['atoms']], float) / 10; n = len(el)
B = [(a, b) for a, b, _ in m['bonds']]; adj = [set() for _ in range(n)]
for a, b in B: adj[a].add(b); adj[b].add(a)
G = np.full((n, n), 99)
for i in range(n):
    G[i, i] = 0; q = [i]
    for a in q:
        for b in adj[a]:
            if G[i, b] == 99: G[i, b] = G[i, a] + 1; q.append(b)
def side(a, b):                                   # atoms on b's side of bond a-b
    s, q = {b}, [b]
    for x in q:
        for y in adj[x]:
            if y not in s and not (x == b and y == a): s.add(y); q.append(y)
    return sorted(s)
T = [(10, 9), (9, 8), (6, 5), (5, 4), (4, 3)]; T = [(a, b, side(a, b)) for a, b in T]
R = dict(core=(10, 11, 12, 19, 20, 21), glc=(6, 7, 8, 30, 32, 34), rha=(1, 2, 3, 36, 38, 40))
nor = lambda X, r: np.linalg.svd(X[list(r)] - X[list(r)].mean(0))[2][2]
heavy = [i for i in range(n) if el[i] != 'H']; hh = np.zeros((n, n), bool); hh[np.ix_(heavy, heavy)] = 1; iu = np.triu(np.ones((n, n), bool), 1)
near = hh & iu & (G >= 2); far = iu & (G > 3)
lim = np.where(hh, .30, .20)
def pose(th):
    X = X0.copy()
    for (a, b, s), t in zip(T, th):
        k = X[b] - X[a]; k /= np.linalg.norm(k); v = X[s] - X[b]; X[s] = X[b] + v * np.cos(t) + np.cross(k, v) * np.sin(t) + np.outer(v @ k, k) * (1 - np.cos(t))
    return X
def score(th):
    X = pose(th); v = nor(X, R['core']); D = X[:, None] - X[None]; d3 = np.linalg.norm(D, axis=2); dp = np.sqrt(np.maximum(d3 ** 2 - (D @ v) ** 2, 0))
    clash = np.clip(lim - d3, 0, 1)[far].sum(); hid = np.clip(1 - dp / .15, 0, 1)[near].sum(); op = min(abs(nor(X, R['glc']) @ v), abs(nor(X, R['rha']) @ v))
    P = X[heavy] - np.outer(X[heavy] @ v, v); sp = np.linalg.svd(P - P.mean(0))[1]; return -40 * clash - 1.2 * hid + 5 * min(op, .85) + .35 * sp[0] - .5 * sp[1]
g = np.random.default_rng(3); best = []
for _ in range(12000): th = g.uniform(-np.pi, np.pi, 5); best.append((score(th), tuple(th)))
best = sorted(best)[::-1][:12]; out = []
for s, th in best:
    th = np.array(th); w = .4
    for _ in range(900):
        c = th + g.normal(size=5) * w; q = score(c)
        if q > s: s, th = q, c
        else: w = max(.01, w * .994)
    out.append((s, tuple(th)))
s, th = max(out); X = pose(np.array(th)); v = nor(X, R['core']); P = X - X[10]
P2 = X[heavy] - np.outer(X[heavy] @ v, v); e1 = np.linalg.svd(P2 - P2.mean(0))[2][0]
if (X[:10].mean(0) - X[10:30].mean(0)) @ e1 > 0: e1 = -e1
Y = np.stack([P @ e1, P @ np.cross(v, e1), P @ v], 1)
D = np.linalg.norm(X[:, None] - X[None], axis=2)
print('score', s, 'closest far pair nm', D[far & hh].min().round(3), 'openness', {k: round(float(abs(nor(X, r) @ v)), 2) for k, r in R.items()}, 'extent nm', np.ptp(Y, 0).round(2), 'turns deg', np.degrees(th).round())
print('bond length change', max(abs(np.linalg.norm(X[a] - X[b]) - np.linalg.norm(X0[a] - X0[b])) for a, b in B))
json.dump(dict(units='nm, atom 10 at the origin, view along z', note='conformer from cyanidin_3_rutinoside.json with five free single bonds turned for a clear view', elements=el, xyz=Y.round(5).tolist()), open('molecule_posed.json', 'w'))
