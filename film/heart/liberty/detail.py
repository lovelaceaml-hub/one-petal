"""Restore edges and shadow breaks softened by the scale of the small bronze.

Local refinement adds no picture texture. Everything moves with the surface.
"""
import numpy as np


def ramp(x,a,b):
    t = np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def refine(v,f):
    x,y,z = v.T
    mask = (abs(x-1.29)<1.79)&(y<-1.60)&(z>29.55)&(z<33.07)
    # Split only triangles in the frontal patch. Preserve unsplit perimeter
    # edges, including edges shared with a triangle outside the current patch.
    cut = mask[f].all(1)
    coarse = f[cut]
    edges = np.stack([coarse,coarse[:,[1,2,0]]],axis=-1).reshape(-1,2)
    e, idx, count = np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,
                              return_counts=True)
    outside = count==1
    new = np.full(len(e), -1, 'i4')
    new[~outside] = np.arange(len(v),len(v)+sum(~outside))
    v = np.r_[v,v[e[~outside]].mean(1)]
    m = new[idx].reshape(-1,3)
    n = (m>=0).sum(axis=1)
    kept = [f[~cut],coarse[n==0]]
    for k in range(3):
        one = (n==1)&(m[:,k]>=0)
        if one.any():
            a,b,c = np.roll(coarse[one],-k,axis=1).T
            d = m[one,k]
            kept.extend((np.c_[a,d,c],np.c_[d,b,c]))
        two = (n==2)&(m[:,k]<0)
        if two.any():
            a,b,c = np.roll(coarse[two],-k,axis=1).T
            d,e = np.roll(m[two],-k,axis=1)[:,1:].T
            kept.extend((np.c_[a,b,d],np.c_[d,e,a],np.c_[d,c,e]))
    a,b,c = coarse[n==3].T
    d,e,g = m[n==3].T
    kept.extend((np.c_[a,d,g],np.c_[d,b,e],np.c_[g,e,c],np.c_[d,e,g]))
    return v,np.concatenate(kept).astype('i4')


def shape(v,f):
    crown_taper(v)
    clean_tablet(v)
    v,f = refine(v,f)
    v,f = refine(v,f)
    # Smooth sampling grain before opening the eyelids. Keep the forehead,
    # neck, curls and silhouette as scanned, with a gentle transition.
    x,y,z = v.T
    intensity = (ramp(1.61-abs(x-1.29),0,.46)*ramp(-y,1.79,2.30)*
                 ramp(z,29.72,30.19)*ramp(z,33.02,32.65))
    ff = f[np.any(intensity[f]>0,axis=1)]
    src = np.r_[ff.ravel(),ff.ravel()]
    dst = np.r_[ff[:,[1,2,0]].ravel(),ff[:,[2,0,1]].ravel()]
    used, idx = np.unique(src,return_inverse=True)
    w = np.bincount(idx)
    for _ in range(9):
        centre = np.column_stack([np.bincount(idx,weights=a[dst])/w for a in v.T])
        v[used] += .66*intensity[used,None]*(centre-v[used])
    x,y,z = v[used].T
    amplitude = intensity[used]
    ax = np.abs(x-1.29)

    def bell(a,w):
        return np.exp(-np.square(a/w))

    def lobe(x0,z0,rx,rz):
        return bell(ax-x0,rx)*bell(z-z0,rz)

    # The classic recessed sockets and straight nose stay part of one mesh.
    # Width and length follow the monument's dimensional schedule.
    d = .040*lobe(.77,31.56,.39,.26) + .078*lobe(.27,31.26,.112,.113)
    d += .055*lobe(.08,31.42,.156,.55)
    d -= .092*lobe(.216,31.192,.087,.036)
    d += .026*lobe(.097,31.021,.052,.084)
    d += .105*lobe(.645,32.268,.413,.109)
    d -= .056*lobe(.629,32.14,.374,.109)
    axis = (ax-.609)/.382
    line = 31.989+.025*axis
    taper = ramp(1.-np.abs(axis),-.085,.33)
    lid = np.sqrt(np.maximum(0.,1-axis*axis))
    d += taper*(.109*bell(z-line,.124) +
                .065*bell(z-line-.109*lid,.040) -
                .047*bell(z-line-.154*lid,.037) +
                .041*bell(z-line+.085*lid,.037) -
                .025*bell(z-line+.133*lid,.036))
    d += -.023*lobe(.62,32.003,.075,.074)
    d += .047*lobe(.056,30.384,.38,.176)
    width = ramp(.493-ax,0,.123)
    seam = 30.766-.045*(ax/.493)**2+.019*bell(ax-.089,.064)
    d += width*(.061*bell(z-seam-.051,.059) +
                .075*bell(z-seam+.058,.063) -
                .064*bell(z-seam,.030))
    d -= .047*lobe(.446,30.735,.07,.063)
    d -= .034*lobe(.038,30.552,.31,.060)
    v[used,1] -= d*amplitude
    return v,f


def crown_taper(v):
    """Thin the cast ray tips. Keep them separate from the raised arm."""
    start = np.asarray([
        [-.64,-1.45,33.84],[-.26,-2.04,34.48],[.57,-2.20,34.55],
        [1.33,-2.23,34.63],[2.09,-2.24,34.65],[2.84,-1.95,34.38],[3.36,-1.48,33.93]])
    source = np.asarray([
        [-2.43,-2.63,34.68],[-1.44,-3.18,35.58],[.012,-3.66,36.396],
        [1.51,-3.56,36.4],[2.92,-3.49,36.38],[4.27,-2.69,35.74],[4.78,-1.895,34.37]])
    target = np.asarray([
        [-2.71,-2.50,34.51],[-1.61,-3.34,35.53],[-.35,-3.95,36.28],
        [1.395,-4.0,36.80],[3.16,-3.62,36.3],[4.61,-2.87,35.48],[5.35,-1.87,34.25]])
    x,y,z = v.T
    q = (x>-3.1)&(x<5)&(z>33.25)&(z<37.7)&(y<-1.15)&(y>-4.05)
    w = v[q]
    move = np.zeros_like(w)
    for i,(a,b,c) in enumerate(zip(start,source,target)):
        d = b-a
        k = (w-a)@d/(d@d)
        rad = (w-a)-d*k[:,None]
        r = np.linalg.norm(rad,axis=1)
        use = ramp(k,.0,.30)*ramp(k,1.21,1.05)*(1-ramp(r,.29,.48))
        if i==0:
            use *= ramp(w[:,1],-3.13,-2.93)
        elif i==1:
            use *= ramp(w[:,0],-2.07,-1.72)
        elif i==6:
            use *= ramp(w[:,2],33.45,33.81)
        move += use[:,None]*(k[:,None]*(c-b)-rad*ramp(k[:,None],0,1.)*.51)
    v[q] += move


# Tangents of the tablet face, determined by fitting the flat regions around
# the lettering. The relief and the copper below it share the same transform.
TABLET = np.asarray([8.71679,-.68377,23.80755])
RIGHT = np.asarray([.664443,-.628230,-.404774])
UP = np.asarray([.526902,.009695,.849871])
OUT = np.asarray([-.529990,-.777967,.337457])


def clean_tablet(v):
    b = v-TABLET
    x, y, z = b@RIGHT, b@UP, b@OUT
    s = (ramp(x,-2.21,-1.98)*ramp(x,1.81,1.57)*ramp(y,.54,.21)*ramp(y,-4.38,-3.94)*
         ramp(z,-.164,-.08)*ramp(z,.125,.045))
    v -= (z*s)[:,None]*OUT


def inscription(out):
    """Extruded strokes in the tablet inscription. Dates use Roman numerals."""
    strokes = {
        'J': [[(.92,1),(.92,.27),(.84,.115),(.49,.015),(.19,.073),(.02,.265)]],
        'U': [[(.06,1),(.06,.24),(.14,.09),(.50,.01),(.87,.085),(.94,.24),(.94,1)]],
        'L': [[(.12,1),(.12,.03),(.98,.03)]],
        'Y': [[(.04,1),(.50,.51),(.95,1)],[(.5,.51),(.50,0)]],
        'I': [[(.50,1),(.50,0)],[(.16,1),(.84,1)],[(.16,0),(.84,0)]],
        'V': [[(.01,.98),(.5,.01),(.99,.98)]],
        'M': [[(.05,0),(.05,1),(.50,.34),(.96,1),(.96,0)]],
        'D': [[(.11,0),(.11,1),(.6,1),(.84,.84),(.97,.55),(.95,.35),(.78,.10),(.54,0),(.11,0)]],
        'C': [[(.99,.85),(.75,.99),(.31,.98),(.09,.79),(.04,.50),(.10,.22),(.33,.04),(.77,.03),(.99,.18)]],
        'X': [[(.07,1),(.95,0)],[(.96,1),(.04,0)]],
    }
    # Place the wide line above the diagonal fold that covers the lower corner.
    for text,baseline,width in [('JULY',-.98,1.94),('IV',-2.10,.93),('MDCCLXXVI',-3.23,2.84)]:
        size = width/len(text)
        for i,letter in enumerate(text):
            x0 = .10+(i-len(text)*.5)*size
            for trace in strokes[letter]:
                x,y = np.array(trace).T
                px = x0+size*(.115+.77*x)
                py = baseline+.55*y
                p = TABLET+RIGHT*px[:,None]+UP*py[:,None]+OUT*.012
                # Separate, overlapping strokes leave the sharp inside corners
                # intact on the M, V and L, without twisting the bevel.
                for start,end in zip(p,p[1:]):
                    d = end-start
                    d = .020*d/np.linalg.norm(d)
                    out.bar([start-d,end+d], .036, 0, 8)


def face_patina(v):
    """A light residue in the channels below the eyes and lips."""
    x,y,z = v.T
    ax = abs(x-1.29)
    k = ramp(-y,1.96,2.22)*ramp(z,29.,30.)*ramp(z,32.94,32.45)
    u = (ax-.609)/.382
    lid = np.sqrt(np.maximum(0.,1-u*u))
    ridge = np.exp(-np.square((z-31.986-.025*u-.087*lid)/.047))*ramp(1.-abs(u),-.1,.20)
    eyes = np.exp(-np.square((z-32.008)/.093)-np.square((ax-.61)/.092))
    lips = np.exp(-np.square((z-30.766+.045*(ax/.493)**2)/.052))*ramp(.496-ax,0,.145)
    nose = np.exp(-np.square((z-31.205)/.062)-np.square((ax-.218)/.087))
    return k*(ridge*.72+eyes*1.59+lips*.62+nose*.71)
