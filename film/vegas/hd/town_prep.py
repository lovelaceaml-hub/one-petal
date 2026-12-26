"""Turns the measured heights of data/block.npz into clean buildings: straight outlines, walls where the height jumps, true roof planes. -> data/town.npz
Only needed to make that file again, after block_prep.py: python town_prep.py [picture.png]
Each part: outline (metres, plan axes, anticlockwise), kind 0 flat 1 pitched 2 canopy on posts, base height of the top edge, roof planes, colour of roof, and the machines found standing on it."""
import os, sys, math
import numpy as np, cv2
from scipy.ndimage import label, distance_transform_edt, gaussian_filter, median_filter, find_objects, binary_erosion, uniform_filter
from shapely.geometry import Polygon
from shapely import affinity
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', ''); M, HF = .25, 240.
def outline(m, x0, y1, ang):
    """Straight-sided outline of a mask. ang: direction of the building's own axes."""
    n = 4; mm = cv2.resize(m.astype('u1')*255, None, fx=n, fy=n, interpolation=cv2.INTER_CUBIC); mm = cv2.GaussianBlur(np.pad(mm, 24), (0, 0), 4.2); cs, _ = cv2.findContours((mm > 127).astype('u1'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs: return None
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(float)-24; p = np.stack([x0+(c[:, 0]+.5)*M/n, y1-(c[:, 1]+.5)*M/n], 1); R = np.array([[math.cos(ang), math.sin(ang)], [-math.sin(ang), math.cos(ang)]]); q = p@R.T; k = cv2.approxPolyDP((q*100).round().astype(np.int32)[:, None], 85., True)[:, 0]/100.; N = len(k)
    if N < 3: return None
    E = []                                               # each side as a line: axis it runs along (0 x, 1 y, 2 free), offset, length
    idx = [int(np.argmin(np.abs(q-v).sum(1))) for v in k]
    for i in range(N):
        a, b = k[i], k[(i+1) % N]; i0, i1 = idx[i], idx[(i+1) % N]; seg = q[i0:i1+1] if i1 >= i0 else np.concatenate([q[i0:], q[:i1+1]]); L = float(np.linalg.norm(b-a)); t = math.degrees(math.atan2(abs(b[1]-a[1]), abs(b[0]-a[0]))); s = seg[len(seg)//6:len(seg)-len(seg)//6] if len(seg) > 12 else seg
        if t < 28: E.append([0, float(np.median(s[:, 1])), L, None])
        elif t > 62: E.append([1, float(np.median(s[:, 0])), L, None])
        elif L > 2.6: E.append([2, None, L, (a, b)])
    ch = True
    while ch and len(E) > 3:                              # neighbours along the same axis: one line if they nearly agree, otherwise a step between them
        ch = False
        for i in range(len(E)):
            a, b = E[i], E[(i+1) % len(E)]
            if a[0] == b[0] != 2 and abs(a[1]-b[1]) < .9: w = a[2]+b[2]; E[i] = [a[0], (a[1]*a[2]+b[1]*b[2])/w, w, None]; E.pop((i+1) % len(E)); ch = True; break
            if E[i][0] != 2 and E[i][2] < .7: E.pop(i); ch = True; break
    if len(E) < 3: return None
    P = []
    for i in range(len(E)):
        a, b = E[i], E[(i+1) % len(E)]
        def line(e): return (np.array([0., e[1]]), np.array([1., 0.])) if e[0] == 0 else (np.array([e[1], 0.]), np.array([0., 1.])) if e[0] == 1 else (e[3][0], (e[3][1]-e[3][0])/e[2])
        if a[0] == b[0] != 2:                             # two parallel sides: the step stands where the outline crosses over
            j = idx[(i+1) % N] if len(E) == N else None; d = np.abs(q[:, 1-a[0]]-(a[1]+b[1])/2); c0 = q[int(np.argmin(d+(0 if j is None else .02*np.abs(np.arange(len(q))-j))))]; v = c0[a[0]]; P += [np.array([v, a[1]]) if a[0] == 0 else np.array([a[1], v]), np.array([v, b[1]]) if a[0] == 0 else np.array([b[1], v])]; continue
        (p0, d0), (p1, d1) = line(a), line(b); A = np.array([d0, -d1]).T
        if abs(np.linalg.det(A)) < .15: continue
        P.append(p0+d0*np.linalg.solve(A, p1-p0)[0])
    if len(P) < 3: return None
    g = Polygon(np.array(P)@R)
    if not g.is_valid: g = g.buffer(0)
    if g.is_empty: return None
    if g.geom_type != 'Polygon': g = max(g.geoms, key=lambda s: s.area)
    g = Polygon(g.exterior); A0 = m.sum()*M*M; return g if .72*A0 < g.area < 1.4*A0 else Polygon(k@R).buffer(0)
def facing(m):
    """Main direction of the sides of a mask, -45 to 45 degrees."""
    g = gaussian_filter(m.astype('f4'), 1.6); gy, gx = np.gradient(g); w = np.hypot(gx, gy); a = np.arctan2(-gy, gx); z = (w**2*np.exp(4j*a)).sum(); t = np.angle(z)/4; return 0. if abs(math.degrees(t)) < 2.2 else float(t)
def planes(z, m, ang):
    """Roof planes: for each cell a number, and per number (a, b, c) with height a x + b y + c in cell units."""
    s = gaussian_filter(np.where(m, z, 0.), 2.2)/np.maximum(gaussian_filter(m.astype('f4'), 2.2), 1e-3); gy, gx = np.gradient(s); gx, gy = gx/M, -gy/M; u = gx*math.cos(ang)+gy*math.sin(ang); v = -gx*math.sin(ang)+gy*math.cos(ang); lab = np.zeros(z.shape, int); n = 0; PL = []; inner = m & (gaussian_filter(m.astype('f4'), 1.5) > .72)
    dirc = np.where(np.hypot(u, v) < .10, 4, np.where(np.abs(u) > np.abs(v), np.where(u > 0, 0, 1), np.where(v > 0, 2, 3))); dirc = np.where(inner, dirc, -1); Y, X = np.mgrid[:z.shape[0], :z.shape[1]]
    for d in range(5):
        l, k = label(median_filter((dirc == d).astype('u1'), 5) > 0)
        for i in range(1, k+1):
            q = l == i
            if q.sum()*M*M < (5. if d < 4 else 9.): continue
            for it in range(3): A = np.stack([X[q], Y[q], np.ones(q.sum())], 1).astype(float); c, *_ = np.linalg.lstsq(A, z[q], rcond=None); r = np.abs(A@c-z[q]); qq = q.copy(); qq[q] = r < max(.12, 2.2*np.median(r)); q = qq
            sl = np.array([c[0]/M, -c[1]/M]); e = {0: (1, 0), 1: (-1, 0), 2: (0, 1), 3: (0, -1), 4: (0, 0)}[d]; w = np.array([e[0]*math.cos(ang)-e[1]*math.sin(ang), e[0]*math.sin(ang)+e[1]*math.cos(ang)]); g = float(sl@w); c0 = z[q].mean()-(g*w[0]*M*X[q].mean()-g*w[1]*M*Y[q].mean()); PL.append((g*w[0]*M, -g*w[1]*M, c0)); n += 1; lab[(l == i)] = n      # squared up with the building
    if not n: return None, None
    i = distance_transform_edt(lab == 0, return_distances=False, return_indices=True); return lab[tuple(i)], np.array(PL)
def main():
    b = np.load(D+'block.npz'); h = b['h'].astype('f4')/100; k = b['kind']; al = (b['al']/255.)**2; m = k == 1; X = -HF+(np.arange(m.shape[1])+.5)*M; Y = HF-(np.arange(m.shape[0])+.5)*M
    hm = median_filter(h, 5); own = np.zeros(m.shape, bool); own[np.ix_((Y > -14.5) & (Y < 21.8), (X > -32.6) & (X < 18.4))] = True; m &= ~own      # the church is built by hand
    hx = np.maximum(np.abs(hm[:, 2:]-hm[:, :-2]).max(initial=0) and np.abs(np.pad(hm, ((0, 0), (2, 0)))[:, :-2]-np.pad(hm, ((0, 0), (0, 2)))[:, 2:]), np.abs(np.pad(hm, ((2, 0), (0, 0)))[:-2]-np.pad(hm, ((0, 2), (0, 0)))[2:])); jump = hx > 1.0
    core, n = label(m & ~jump); ar = np.bincount(core.ravel(), minlength=n+1)*M*M; keep = ar > 8.; keep[0] = False; core = np.where(keep[core], core, 0); i = distance_transform_edt(core == 0, return_distances=False, return_indices=True); full = np.where(m, core[tuple(i)], 0); far = distance_transform_edt(core == 0) > 14; full[far] = 0; OUT = []; ob = find_objects(full)
    for l in range(1, n+1):
        if not keep[l] or ob[l-1] is None: continue
        s = ob[l-1]; s = (slice(max(s[0].start-3, 0), s[0].stop+3), slice(max(s[1].start-3, 0), s[1].stop+3)); q = full[s] == l; a = q.sum()*M*M
        if a < 9: continue
        q = cv2.morphologyEx(q.astype('u1'), cv2.MORPH_CLOSE, np.ones((5, 5), 'u1'))
        nn = label(q == 0)[0]; bg = nn[0, 0]; q = np.where((nn != bg) & (nn > 0) & (np.bincount(nn.ravel())[nn] < 160), 1, q) > 0; ang = facing(q); x0, y1 = -HF+s[1].start*M, HF-s[0].start*M; g = outline(q, x0, y1, ang)
        if g is None or g.area < 8: continue
        z = h[s]; e = binary_erosion(q, iterations=3); e = e if e.sum() > 30 else q; zs = z[e]; top = float(np.median(zs)); sm = gaussian_filter(np.where(q, hm[s], 0), 2.)/np.maximum(gaussian_filter(q.astype('f4'), 2.), 1e-3); gy, gx = np.gradient(sm); sl = np.hypot(gx, gy)[e]/M; col = np.median(al[s][e], 0); lab = pl = None; mach = []
        warm = (col[0]-col[2])/col.sum(); pitched = (np.median(sl) > .11 and np.percentile(zs, 92)-np.percentile(zs, 8) > .45)
        if pitched: lab, pl = planes(hm[s], q, ang)
        kind = 1 if pitched and pl is not None else 0
        if kind == 0:
            d = np.where(e, hm[s]-median_filter(sm, 41 if min(q.shape) > 41 else 15), 0) > .42; dl, dn = label(cv2.morphologyEx(d.astype('u1'), cv2.MORPH_OPEN, np.ones((3, 3), 'u1')))
            for j, sl_ in enumerate(find_objects(dl)):
                w = dl[sl_] == j+1; ua = w.sum()*M*M
                if 1.0 < ua < 40: yy, xx = np.nonzero(w); mach.append((x0+(sl_[1].start+xx.mean()+.5)*M, y1-(sl_[0].start+yy.mean()+.5)*M, max(w.shape[1]*M*.8, 1.), max(w.shape[0]*M*.8, 1.), float(np.percentile(z[sl_][w], 80)-top)))
        w_, l_ = sorted([g.minimum_rotated_rectangle.exterior.length/2, 0]); r = np.array(g.minimum_rotated_rectangle.exterior.coords); sd = sorted([np.linalg.norm(r[1]-r[0]), np.linalg.norm(r[2]-r[1])])
        if top < 3.9 and warm > .10 and a < 190 and sd[0] > 2.4 and (kind == 1 or a > 14): kind = 2 if kind == 1 or top < 3.4 else kind
        OUT.append(dict(p=np.array(g.exterior.coords)[:-1], kind=kind, top=top, ang=ang, col=col, lab=None if lab is None else lab.astype('u1'), pl=pl, x0=x0, y1=y1, mach=np.array(mach).reshape(-1, 5), lo=float(np.percentile(zs, 4))))
    np.savez_compressed(D+'town.npz', parts=np.array(OUT, dtype=object)); print(len(OUT), 'parts', {k_: sum(o['kind'] == k_ for o in OUT) for k_ in (0, 1, 2)}, 'machines', sum(len(o['mach']) for o in OUT))
    if len(sys.argv) > 1:
        im = (np.clip(al*1.6, 0, 1)**.4545*255).astype('u1')[..., ::-1].copy(); im = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        for o in OUT:
            q = np.round(np.stack([(o['p'][:, 0]+HF)*8, (HF-o['p'][:, 1])*8], 1)).astype(np.int32); cv2.polylines(im, [q], True, ((0, 0, 255), (0, 220, 0), (255, 60, 0))[o['kind']], 2, cv2.LINE_AA); c = q.mean(0).astype(int); cv2.putText(im, '%.1f' % o['top'], tuple(int(v) for v in c), 0, .5, (255, 0, 255), 1, cv2.LINE_AA)
            for x, y, a_, b_, hh in o['mach']: cv2.circle(im, (int((x+HF)*8), int((HF-y)*8)), 5, (255, 255, 0), 1)
        cv2.imwrite(sys.argv[1], im)
if __name__ == '__main__': main()
