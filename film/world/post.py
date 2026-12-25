"""World section: sky, haze, water, clouds, opening cloud, dark ridge and motion blur. Runs on the linear Blender layers."""
import numpy as np, numba as nb
from path import *
from sets import _p, _h, fbm
nj = lambda **k: nb.njit(cache=True, fastmath=True, **k)
def _tile(N=96, seed=3):                      # periodic soft cloud noise, about -1..1
    f = np.sqrt(sum(k**2 for k in np.meshgrid(*[np.fft.fftfreq(N)*N]*2, np.fft.rfftfreq(N)*N, indexing='ij'))); r = np.random.default_rng(seed); s = np.fft.rfftn(r.normal(size=(N, N, N)))
    a = np.where((f > 1.5) & (f < 34), np.maximum(f, 1)**-2.35, 0); v = np.fft.irfftn(s*a, (N, N, N)); return (v/v.std()*.42).astype(np.float32)
TILE = _tile()
@nj(inline='always')
def _s1(x, a, b):
    x = (x-a)/(b-a); x = 0. if x < 0 else 1. if x > 1 else x; return x*x*(3-2*x)
@nj()
def tri(T, x, y, z):
    N = T.shape[0]; fx = np.floor(x); fy = np.floor(y); fz = np.floor(z); i = int(fx) % N; j = int(fy) % N; k = int(fz) % N; x -= fx; y -= fy; z -= fz; i1 = (i+1) % N; j1 = (j+1) % N; k1 = (k+1) % N
    a = (T[i,j,k]*(1-x)+T[i1,j,k]*x)*(1-y)+(T[i,j1,k]*(1-x)+T[i1,j1,k]*x)*y; b = (T[i,j,k1]*(1-x)+T[i1,j,k1]*x)*(1-y)+(T[i,j1,k1]*(1-x)+T[i1,j1,k1]*x)*y; return a*(1-z)+b*z
# K: flat float array of the sky state. 0:3 top 3:6 mid 6:9 low 9:12 glow colour 12 band 13 glow 14 sun x 15 y 16 z 17 dip(rad) 18 cirrus 19 sun visible elevation deg 20 disc
@nj()
def sky(K, U, dx, dy, dz, disc, cir):
    s = dx*U[2,0]+dy*U[2,1]+dz*U[2,2]; e = (np.arcsin(min(max(s, -1.), 1.))+K[17])*57.29578; e0 = max(e, 0.)
    a = np.exp(-e0/K[12]); b = _s1(e0, 0., 17.); cg = dx*K[14]+dy*K[15]+dz*K[16]; g = np.arccos(min(max(cg, -1.), 1.))*57.29578; r = np.zeros(3)
    lob = K[13]*(.55*np.exp(-(g/8.)**2)+.42*np.exp(-(g/21.)**2)+.14*np.exp(-(g/50.)**2)); lob = min(lob, 1.); d = 0.
    if disc and K[20] > 0: d = K[20]*_s1(g, 1.55, 1.15)*_s1(e, -.05, .12)
    cl = 0.
    if cir and K[18] > .001 and e > .5:
        q = .62/(np.sin(e*.0174533)+.045); u = (dx*U[0,0]+dy*U[0,1]+dz*U[0,2])*q; v = (dx*U[1,0]+dy*U[1,1]+dz*U[1,2])*q; n = _p(u*.5+.25*v+3, v*1.1+K[21], 90)+.5*_p(u*1.2+.5*v, v*2.3+2*K[21], 91)+.25*_p(u*2.9+v, v*4.9, 92); cl = K[18]*_s1(n, -.05, .75)*_s1(e, 2., 9.)
    for i in range(3):
        c = K[3+i]*(1-b)+K[i]*b; c = c*(1-a)+K[6+i]*a; c = c+(K[9+i]-c)*lob; w = .55*K[9+i]+.45*K[6+i]; c = c+(w*1.04-c)*cl*.6; r[i] = c+(1.7*K[9+i]+.22-c)*d
    return r
@nj(parallel=True)
def shade(C, A, T, W, Z, Q, U, O, K, L, ND, hz, hk, X4, WC, wsig, WB, out, dist):
    """C land colour, A coverage, T haze transmission, W water coverage, Z planar depth. Q camera rows, U ground frame rows, O camera from the globe centre."""
    h, w = A.shape; f = ND; Rr = 50000.; o2 = O[0]*O[0]+O[1]*O[1]+O[2]*O[2]
    for y in nb.prange(h):
        for x in range(w):
            u = (x+.5-w/2)/w*f; v = (h/2-y-.5)/w*f; n = 1/np.sqrt(u*u+v*v+1); dx = (Q[0,0]*u+Q[1,0]*v-Q[2,0])*n; dy = (Q[0,1]*u+Q[1,1]*v-Q[2,1])*n; dz = (Q[0,2]*u+Q[1,2]*v-Q[2,2])*n
            a = min(A[y,x], 1.); m = min(W[y,x], a); z = Z[y,x]
            if z > 1e8 and a > .02:
                for yy in range(max(y-1, 0), min(y+2, h)):
                    for xx in range(max(x-1, 0), min(x+2, w)): z = min(z, Z[yy,xx])
            far = z/n if z < 1e8 else 1e9; dist[y,x] = far; r0 = r1 = r2 = 0.; keep = 1.; l0 = max(a-m, 1e-6)
            if X4[0] < 15000 and a > .5: 
                keep = 1-_s1(far, .7*X4[0], 1.3*X4[0]); b = O[0]*dx+O[1]*dy+O[2]*dz
                if b < 0 and b*b-o2+Rr*Rr > 0: m = a-(a-m)*keep
                else: a = m+(a-m)*keep
            la = max(a-m, 0.)
            if a < .999: s = sky(K, U, dx, dy, dz, True, True); r0 = s[0]*(1-a); r1 = s[1]*(1-a); r2 = s[2]*(1-a)
            if a > .001:
                H = sky(K, U, dx, dy, dz, False, False)
                for i in range(3): H[i] += (K[3+i]*.85-H[i])*X4[1]
                if la > .001:
                    t = (min(max(T[y,x]/l0, 1e-9), 1.))**hk; k = (1-t)*hz; q = (1-k)*keep; r0 += C[y,x,0]*q+H[0]*la*k; r1 += C[y,x,1]*q+H[1]*la*k; r2 += C[y,x,2]*q+H[2]*la*k
                if m > .001:
                    b = O[0]*dx+O[1]*dy+O[2]*dz; q = b*b-o2+Rr*Rr; tt = (-b-np.sqrt(max(q, 0.))) if q > 0 else far; px = O[0]+dx*tt; py = O[1]+dy*tt; pz = O[2]+dz*tt; nx = px/Rr; ny = py/Rr; nz = pz/Rr
                    X = px*WB[0,0]+py*WB[0,1]+pz*WB[0,2]; Y = px*WB[1,0]+py*WB[1,1]+pz*WB[1,2]; ft = tt*f/w; cv = max(-(dx*nx+dy*ny+dz*nz), .02); sx = sy = 0.; sg = wsig*wsig
                    for k in range(5):
                        lam = (170., 62., 23., 8.5, 3.2)[k]; am = (.030, .050, .075, .085, .08)[k]*wsig/.16; fd = 1/(1+(2.2*ft/cv**.5/lam)**4)
                        if fd > .02: sx += am*fd*_p(X/lam+k*7.1, Y/lam, 100+k); sy += am*fd*_p(X/lam, Y/lam+k*3.3, 120+k)
                        sg -= .35*am*am*fd
                    sg = max(sg, .0009); mx = nx-sx*WB[0,0]-sy*WB[1,0]; my = ny-sx*WB[0,1]-sy*WB[1,1]; mz = nz-sx*WB[0,2]-sy*WB[1,2]; q = 1/np.sqrt(mx*mx+my*my+mz*mz); mx *= q; my *= q; mz *= q
                    c = min(max(-(dx*mx+dy*my+dz*mz), .03), 1.); F = .02+.98*(1-min(c+.10*wsig/.16, 1.))**5; rx = dx+2*c*mx; ry = dy+2*c*my; rz = dz+2*c*mz; un = rx*nx+ry*ny+rz*nz
                    if un < .02: rx += nx*(.02-un); ry += ny*(.02-un); rz += nz*(.02-un)
                    q = .16*wsig/.16*(1-X4[2]); rx += nx*q; ry += ny*q; rz += nz*q; q = 1/np.sqrt(rx*rx+ry*ry+rz*rz); rx *= q; ry *= q; rz *= q
                    U2 = np.empty((3,3)); 
                    for i in range(3): U2[0,i] = U[0,i]; U2[1,i] = U[1,i]
                    U2[2,0] = nx; U2[2,1] = ny; U2[2,2] = nz; s = sky(K, U2, rx, ry, rz, False, False); hx = L[0]-dx; hy = L[1]-dy; hh = L[2]-dz; q = 1/np.sqrt(hx*hx+hy*hy+hh*hh); ch = max((hx*mx+hy*my+hh*mz)*q, 1e-3); tn = 1/(ch*ch)-1
                    gl = np.exp(-tn/(2*sg))*L[3]*.035/sg**.5/max(c, .12)
                    if gl > .01: gl *= .55+1.1*_s1(_p(X/31., Y/13., 140)+.6*_p(X/11., Y/5., 141)/(1+ft/9.), .0, .55)
                    kk = (1-np.exp(-tt*hk/3000.))*hz*.62
                    q = X4[2]*(.25+1.35*_s1(c, .85, .12))
                    for i in range(3): s[i] += ((.8*K[6+i]+.2*K[9+i])*1.2-s[i])*q
                    F += (.92-F)*X4[2]; F *= X4[5]
                    r0 += m*((WC[0]*(1-F)+s[0]*F+gl*K[9])*(1-kk)+H[0]*kk); r1 += m*((WC[1]*(1-F)+s[1]*F+gl*K[10])*(1-kk)+H[1]*kk); r2 += m*((WC[2]*(1-F)+s[2]*F+gl*K[11])*(1-kk)+H[2]*kk); 
                    if m > .5: dist[y,x] = tt
            if X4[3] > 0:                         # the last half second: a clean dark plain under the join sky
                e = np.arctan((v-X4[4])/np.sqrt(1+u*u))*57.29578; q = min(max((v-X4[4])/f*w+.5, 0.), 1.); g = .10*np.exp(min(e, 0.)/1.2); s = np.empty(3); e0 = max(e, 0.); aa = np.exp(-e0/K[12]); bb = _s1(e0, 0., 17.)
                for i in range(3): cc = K[3+i]*(1-bb)+K[i]*bb; s[i] = cc*(1-aa)+K[6+i]*aa
                r0 += (s[0]*q+(.0035+g*K[6])*(1-q)-r0)*X4[3]; r1 += (s[1]*q+(.0033+g*K[7])*(1-q)-r1)*X4[3]; r2 += (s[2]*q+(.0052+g*K[8])*(1-q)-r2)*X4[3]
            out[y,x,0] = r0; out[y,x,1] = r1; out[y,x,2] = r2
# cloud layer P: 0 base height 1 top height 2 y start 3 y end 4 soft edge 5 cover 6 amount 7 density 8 tile size 9 deck flag
@nj()
def dens(T, P, x, y, h):
    hh = (h-P[0])/(P[1]-P[0])
    if hh <= 0 or hh >= 1: return 0.
    m = _s1(y, P[2], P[2]+P[4])*_s1(y, P[3], P[3]-P[4])
    if m <= 0: return 0.
    s = T.shape[0]/P[8]; n = tri(T, x*s, y*s, h*s*1.25); c = P[5]*m-(1-m)*.9
    if P[9] > 0: b = (1-hh)*2.2-1.15
    else: b = -abs(hh-.35)*1.3
    v = n+c+b
    if v < -.25: return 0.
    s *= 4.3; v += .34*tri(T, x*s+11, y*s+5, h*s); return min(max(v, 0.)*2.2, 1.)*P[7]
@nj(parallel=True)
def clouds(T, P, O, Q, f, w, h, dist, S, cl, cs, H0, U, K, hk, out, step0):
    """O camera in the layer's own frame (origin on the globe surface), Q camera rows there, S sun direction there. out: r g b opacity distance"""
    Rr = 50000.; oz = O[2]+Rr; o2 = O[0]**2+O[1]**2+oz*oz; oh = np.sqrt(o2)-Rr; Ra = Rr+P[0]; Rb = Rr+P[1]
    for yy in nb.prange(h):
        for xx in range(w):
            u = (xx+.5-w/2)/w*f; v = (h/2-yy-.5)/w*f; n = 1/np.sqrt(u*u+v*v+1); dx = (Q[0,0]*u+Q[1,0]*v-Q[2,0])*n; dy = (Q[0,1]*u+Q[1,1]*v-Q[2,1])*n; dz = (Q[0,2]*u+Q[1,2]*v-Q[2,2])*n
            b = O[0]*dx+O[1]*dy+oz*dz; qb = b*b-o2+Rb*Rb
            for i in range(5): out[yy,xx,i] = 0.
            if qb <= 0: continue
            qb = np.sqrt(qb); qa = b*b-o2+Ra*Ra
            if oh > P[1]: t0 = -b-qb; t1 = (-b-np.sqrt(qa)) if qa > 0 else -b+qb
            elif oh > P[0]: t0 = 0.; t1 = (-b-np.sqrt(qa)) if qa > 0 and b < 0 else -b+qb
            else: t0 = -b+np.sqrt(max(qa, 0.)); t1 = -b+qb
            if abs(dy) < 1e-5: dy = 1e-5
            ta = (P[2]-O[1])/dy; tb = (P[3]-O[1])/dy; t0 = max(t0, min(ta, tb)); t1 = min(t1, max(ta, tb)); t0 = max(t0, 5.); t1 = min(min(t1, dist[yy,xx]), 15000.)
            if t1 <= t0: continue
            j = (52.9829189*((.06711056*xx+.00583715*yy) % 1.)) % 1.; t = t0; tr = 1.; r0 = r1 = r2 = dd = 0.; first = True
            for i in range(90):
                st = step0+t*.026; tt = t+st*(j if first else .5); first = False
                if tt > t1: break
                x = O[0]+dx*tt; y = O[1]+dy*tt; z = oz+dz*tt; r = np.sqrt(x*x+y*y+z*z); hg = r-Rr; de = dens(T, P, x, y, hg)*_s1(tt, P[10], P[11])
                if de > .001:
                    a = 1-np.exp(-de*st); s1 = dens(T, P, x+S[0]*55, y+S[1]*55, hg+S[2]*55); s2 = dens(T, P, x+S[0]*150, y+S[1]*150, hg+S[2]*150); li = np.exp(-(s1*70+s2*110)*.75); hh = (hg-P[0])/(P[1]-P[0]); am = .55+.45*min(max(hh, 0.), 1.); k = 1-np.exp(-tt*hk/3000.)
                    for c in range(3):
                        q = (cl[c]*li+cs[c]*am*(1-.55*li))*(1-k)+H0[c]*k
                        if c == 0: r0 += tr*a*q
                        elif c == 1: r1 += tr*a*q
                        else: r2 += tr*a*q
                    dd += tr*a*tt; tr *= 1-a
                    if tr < .02: break
                t += st
                if t > t1: break
            al = 1-tr; out[yy,xx,0] = r0; out[yy,xx,1] = r1; out[yy,xx,2] = r2; out[yy,xx,3] = al; out[yy,xx,4] = dd/al if al > .001 else 0.
@nj(parallel=True)
def over(I, dist, c, sc):
    h, w = dist.shape; H, W, _ = c.shape
    for y in nb.prange(h):
        for x in range(w):
            u = min(max((x+.5)*W/w-.5, 0.), W-1.001); v = min(max((y+.5)*H/h-.5, 0.), H-1.001); i = int(u); j = int(v); u -= i; v -= j; i1 = min(i+1, W-1); j1 = min(j+1, H-1); q = np.empty(5)
            for k in range(5): q[k] = (c[j,i,k]*(1-u)+c[j,i1,k]*u)*(1-v)+(c[j1,i,k]*(1-u)+c[j1,i1,k]*u)*v
            for k in range(3): I[y,x,k] = I[y,x,k]*(1-q[3])+q[k]
            if q[3] > .004 and q[4] > 1: dist[y,x] = 1/((1-q[3])/max(dist[y,x], 1.)+q[3]/q[4])
@nj(parallel=True)
def blur(I, dist, f, Q, O, Q0, O0, Q1, O1, out, nmax):
    """Streak every pixel along its own motion between shutter open (0) and close (1)."""
    h, w, _ = I.shape
    for y in nb.prange(h):
        for x in range(w):
            u = (x+.5-w/2)/w*f; v = (h/2-y-.5)/w*f; n = 1/np.sqrt(u*u+v*v+1); d = min(dist[y,x], 3e5); p = np.empty(3); s = np.empty(4)
            for k in range(3): p[k] = O[k]+(Q[0,k]*u+Q[1,k]*v-Q[2,k])*n*d
            for i in range(2):
                q = Q0 if i == 0 else Q1; o = O0 if i == 0 else O1; a = p[0]-o[0]; b = p[1]-o[1]; c = p[2]-o[2]; zz = -(a*q[2,0]+b*q[2,1]+c*q[2,2])
                if zz < 1e-3: s[2*i] = x; s[2*i+1] = y; continue
                s[2*i] = (a*q[0,0]+b*q[0,1]+c*q[0,2])/zz/f*w+w/2-.5; s[2*i+1] = h/2-.5-(a*q[1,0]+b*q[1,1]+c*q[1,2])/zz/f*w
            ax = s[0]-s[2]; ay = s[1]-s[3]; L = np.sqrt(ax*ax+ay*ay); mx = .10*w
            if L > mx: ax *= mx/L; ay *= mx/L; L = mx
            m = min(max(int(L*.9)+1, 1), nmax); j = (52.9829189*((.06711056*x+.00583715*y) % 1.)) % 1.; r0 = r1 = r2 = 0.
            if m == 1: out[y,x,0] = I[y,x,0]; out[y,x,1] = I[y,x,1]; out[y,x,2] = I[y,x,2]; continue
            for i in range(m):
                k = (i+j)/m-.5; a = min(max(x+ax*k, 0.), w-1.001); b = min(max(y+ay*k, 0.), h-1.001); i0 = int(a); j0 = int(b); a -= i0; b -= j0; i1 = min(i0+1, w-1); j1 = min(j0+1, h-1)
                wa = (1-a)*(1-b); wb = a*(1-b); wc = (1-a)*b; wd = a*b; r0 += I[j0,i0,0]*wa+I[j0,i1,0]*wb+I[j1,i0,0]*wc+I[j1,i1,0]*wd; r1 += I[j0,i0,1]*wa+I[j0,i1,1]*wb+I[j1,i0,1]*wc+I[j1,i1,1]*wd; r2 += I[j0,i0,2]*wa+I[j0,i1,2]*wb+I[j1,i0,2]*wc+I[j1,i1,2]*wd
            out[y,x,0] = r0/m; out[y,x,1] = r1/m; out[y,x,2] = r2/m
@nj(parallel=True)
def opening(I, T, t, c, V):
    """Soft cloud sheets that pass the camera and part from the middle. V sheets: start distance, speed, seed, strength"""
    h, w, _ = I.shape; N = T.shape[0]
    for y in nb.prange(h):
        for x in range(w):
            u = (x+.5-w/2)/w*1.4; v = (h/2-y-.5)/w*1.4; tr = 1.; sh = 0.
            for k in range(V.shape[0]):
                z = V[k,0]-V[k,1]*t
                if z < 6: continue
                n = tri(T, u*z*.16+V[k,2], v*z*.22+3*V[k,2], V[k,2]*7.)+.5*tri(T, u*z*.5+V[k,2], v*z*.62, V[k,2]*3.); r = np.sqrt((u-.1)**2+(v*1.5)**2); a = _s1(n+V[k,3]-t*4.0+r*.55, -.55, .75)*_s1(z, 6., 24.); tr *= 1-a; sh += a*n*tr
            for k in range(3): I[y,x,k] = I[y,x,k]*tr+c[k]*(1-tr)*(1+.05*min(max(sh, -1.), 1.)*_s1(t, 0., .06))
@nj(parallel=True)
def ridge(I, y0, glow, gc, dk, sx, st):
    h, w, _ = I.shape; asp = h/w
    for x in nb.prange(w):
        u = (x+.5)/w; e = y0+(.017*_p(u*2.3+sx, .5, 7)+.007*_p(u*6.1+sx*1.7, 1.5, 8)+.0022*_p(u*19+sx*3, 2.5, 9))*st
        for y in range(h):
            v = (y+.5)/h; g = glow*(np.exp(-((u-.52)/.19)**2-((v-.475)/.05)**2)+.45*np.exp(-((u-.52)/.36)**2-((v-.47)/.10)**2)); k = min(max((v-e)*h+.5, 0.), 1.); f = 1-.35*_s1(v, .48, .8)
            for c in range(3): I[y,x,c] = (I[y,x,c]+gc[c]*g*(1-I[y,x,c]))*(1-k)+dk[c]*f*k
@nj(parallel=True)
def finish(I, out, fr):
    h, w, _ = I.shape
    for y in nb.prange(h):
        for x in range(w):
            for c in range(3):
                v = max(I[y,x,c], 0.); v = v if v < .88 else .88+.12*(1-np.exp(-(v-.88)/.12)); v = v*12.92 if v < .0031308 else 1.055*v**(1/2.4)-.055; d = _h(x, y, 31*c+fr)*2.3283064e-10+_h(x, y, 31*c+fr+977)*2.3283064e-10-1.; out[y,x,c] = min(max(int(v*255+.5+.5*d), 0), 255)
# ---- keys that only the picture uses
cirrus = K(22,.28, 26,.40, 28.4,.8, 30.5,.85, 31.4,.5, 32.8,.25, 33.35,0, 34.3,0); disc = K(28.0,0, 28.3,1, 31.1,1, 31.2,0); haze_amt = K(22,1, 32.9,.95, 33.3,.35, 33.5,.10, 34.3,.10)
water_c = KC(22,(24,58,82), 27.6,(16,74,104), 28.6,(20,66,98), 30.6,(20,44,76), 31.5,(28,30,54), 33.3,(10,12,22), 34.3,(8,10,18)); rough = K(22,.17, 30.9,.17, 31.4,.05, 34.3,.05); glint = K(22,.5, 28,.9, 30.9,1.0, 31.05,0, 34.3,0)
land_d = K(27.6,20000, 27.88,3200, 28.15,2300, 28.36,2600, 28.56,20000, 30.25,20000, 30.5,1600, 31.02,1500, 31.38,20000); violet = K(30.85,0, 31.12,.6, 31.5,.75, 33.3,.75); wdark = K(32.9,1, 33.3,.12, 34.3,.12); sheen = K(31.3,0, 31.7,.42, 33.0,.42, 33.3,.15); plain = K(33.22,0, 33.5,1)
A_C2, A_C3 = frame(28.2), frame(31.05); _g = float(local(A_WALL, 26.55)[1])
c1_on = K(22,1, 26.4,1, 26.6,0); c2_on = K(27.45,0, 27.8,1, 28.9,1, 29.2,0); c3_on = K(30.35,0, 30.7,1, 32.0,1, 32.2,0)
LAY = [(A_WALL, c1_on, [60.,440.,1450.,_g-500,650.,.62,1.,.016,2900.,1.,60.,260.]), (A_C2, c2_on, [260.,640.,-2300.,1500.,500.,-.20,1.,.014,2300.,0.,350.,1000.]), (A_C3, c3_on, [240.,600.,-2200.,1500.,600.,-.36,1.,.012,2500.,0.,350.,1000.])]
SHEETS = np.array([[70.,170.,3.3,1.02],[130.,260.,11.7,.92],[230.,380.,23.1,.82],[380.,560.,31.9,.72]]); T_OPEN = JIN[1]+.015
def compose(t, L, w, h, shutter=.5):
    ND = 2*np.tan(np.radians(float(spec.hfov(t)))/2); O, Q, alt = camera(t); Oc = O+ORG; U = frame(t); S = sundir(t); Kk = np.zeros(22)
    Kk[0:3] = sky_top(t); Kk[3:6] = sky_mid(t); Kk[6:9] = sky_low(t); Kk[9:12] = glow_c(t); Kk[12] = band(t); Kk[13] = glow(t); Kk[14:17] = S; Kk[17] = np.arccos(min((R+float(ground_z(t)))/(R+alt), 1.)); Kk[18] = cirrus(t); Kk[19] = sun_el(t); Kk[20] = disc(t); Kk[21] = .35*(t-22)
    hk = 3000./float(haze_len(t)); I = np.empty((h, w, 3)); dist = np.empty((h, w)); LL = np.r_[S, float(glint(t))]
    shade(L['C'], L['A'], L['T'], L['W'], L['Z'], Q, U, Oc, Kk, LL, ND, float(haze_amt(t)), hk, np.array([float(land_d(t)), float(violet(t)), float(sheen(t)), float(plain(t)), (.5-.42)*VF, float(wdark(t))]), water_c(t), float(rough(t)), MIDF, I, dist)
    lc = lamp_c(t)*min(float(lamp_e(t))/3.2, 1.05); fc = fill_c(t)
    for A, on, P_ in LAY:
        k = float(on(t))
        if k <= .001: continue
        P_ = np.array(P_); P_[5] -= (1-k)*1.6; Ol = (Oc@A.T)-np.array([0, 0, R]); cw, chh = max(w//2, 320), max(h//2, 180)
        sm = min(1., .35+float(fill_e(t))); lit = lc*.93+fc*.10+Kk[6:9]*.06; shd = (fc*.62+Kk[3:6]*.38)*sm; c = np.empty((chh, cw, 5)); st = max(cw/w, .25); dl = dist[::max(h//chh, 1), ::max(w//cw, 1)][:chh, :cw].copy()
        clouds(TILE, P_, Ol, Q@A.T, ND, cw, chh, dl, sundir(t, el=max(float(sun_el(t)), 4.))@A.T, lit, shd, .5*(Kk[6:9]+Kk[3:6]), U, Kk, hk*.8, c, 26.); over(I, dist, c, 1.)
    a, b = t-shutter/2/spec.FPS, t+shutter/2/spec.FPS; O0, Q0, _ = camera(a); O1, Q1, _ = camera(b); J = np.empty_like(I); blur(I, dist, ND, Q, O, Q0, O0, Q1, O1, J, 28 if w < 1000 else 56); I = J
    if t < 23.3:
        s = SHEETS.copy()
        if t <= T_OPEN: I[:] = srgb2lin(C['cloud'])
        else: opening(I, TILE, t-T_OPEN, srgb2lin(C['cloud']), s)
    r = float(spec.smooth(t, 33.12, JOUT[0]-.05))
    if r > 0: ridge(I, 1.12+(.48-1.12)*r, .045*float(spec.smooth(t, 33.25, 33.6)), srgb2lin(C['street'])*np.array([1, .74, .55]), srgb2lin((7,7,11)), .11*(t-33.5), 1.)
    out = np.empty((h, w, 3), np.uint8); finish(I, out, int(round(t*spec.FPS))); return out
