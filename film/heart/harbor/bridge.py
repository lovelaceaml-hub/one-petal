"""Distant bridge arch pairs and suspension fans across the East River."""
import numpy as np
import shapely as sh
from mesh import STONE, STEEL, LAMP, BEACON, ACCENT, ASPHALT, tris, triangulate
from waterfront import tubes

# Interpolate along the municipal centerline with the engineering span lengths.
ORIGIN=np.array([4004.8,1896.68])
DIRECTION=-.8057
T=np.array([np.cos(DIRECTION),np.sin(DIRECTION)])
V=np.array([-T[1],T[0]])
HSPAN=1595.5*.3048*.5
BACKSPAN=930.*.3048
ANCHOR=HSPAN+BACKSPAN
HEIGHT=276.6*.3048
GAP=33.8*.3048
SPAN_COLOR=[128,107,91]
CABLE=[110,101,96]


def loc(x,y,z):
    x,y,z=np.broadcast_arrays(x,y,z)
    xy=ORIGIN+x[...,None]*T+y[...,None]*V
    return np.concatenate([xy,z[...,None]],axis=-1)


def boxes(out,x,y,z,length,width,height,m,c,glow=0):
    out.boxes(loc(x,y,z)[...,:2],z,np.asarray(z)+height,length,width,
              DIRECTION,m,c,200,glow)


def road(x):
    d=np.abs(x)
    h=45.05-3.75*(np.minimum(HSPAN,d)/HSPAN)**2
    return h-.0348*np.maximum(d-HSPAN,0.)-.043*np.maximum(d-ANCHOR,0.)


def arch(out,x):
    z=road(x)
    boxes(out,x,0,-1.25,27.,45.,11.,STONE,[100,99,94])
    boxes(out,x,0,9.64,22.,39.,4.2,STONE,[119,116,107])
    boxes(out,x,0,13.8,16.12,34.6,z-14.,STONE,[144,132,112])
    boxes(out,x,0,z-2.9,17.6,35.4,1.76,STONE,[164,144,121])
    side=15.65
    panel=sh.box(-side,z-.71,side,HEIGHT-1.67)
    for center in (-7.03,7.03):
        u=np.linspace(-1.,1.,25)
        h=z+35.66-8.2*(1.-(1.-abs(u))**.61)
        hole=sh.Polygon([(center-GAP*.5,z-1.)]+list(zip(center+GAP*.5*u,h))+
                        [(center+GAP*.5,z-1.)])
        panel=panel.difference(hole)
    panel=sh.orient_polygons(panel)
    q=triangulate(panel)
    for s in (-1.,1.):
        p=loc(x+s*6.2,q[:,:,0],q[:,:,1])
        out.add(p if s>0 else p[:,::-1],STONE,[159,142,119],200)
    for ring in [panel.exterior,*panel.interiors]:
        y,h=np.array(ring.coords).T
        a,b=loc(x-6.2,y,h),loc(x+6.2,y,h)
        out.add(tris(np.stack([a[:-1],a[1:],b[1:],b[:-1]],axis=1)),STONE,[120,110,99],200)
    for s in (-1.,1.):
        for y in (-14.22,.0,14.22):
            boxes(out,x+s*6.42,y,z-.64,1.16,3.25,HEIGHT-z-1.26,STONE,[144,134,120])
            boxes(out,x+s*6.84,y,z+.93,.42,1.1,23.,ACCENT,[231,179,120],67)
        bands=np.arange(17.,HEIGHT-2.,3.27)
        for a in bands:
            if a<z-3:
                boxes(out,x+s*8.12,0.,a,.24,34.62,.21,STONE,[121,107,94])
            elif a>z+1 and a<z+25:
                for y in (-14.24,.0,14.24):
                    boxes(out,x+s*6.99,y,a,.11,3.20,.15,STONE,[99,96,91])
    for h,l,w in ((-2.03,14.1,32.5),(-1.58,14.68,32.89),(-.96,14.85,33.73)):
        boxes(out,x,0.,HEIGHT+h,l,w,.75,STONE,[178,165,148])
    for y in (-12.64,12.64):
        boxes(out,x,y,HEIGHT-.25,4.36,3.87,.62,STEEL,[96,91,88])
        boxes(out,x,y,HEIGHT+.37,.77,.77,.78,BEACON,[255,70,36],180)


def bridge(out):
    for x in (-HSPAN,HSPAN):
        arch(out,x)
    stations=np.linspace(-825.,825.,371)
    z=road(stations)
    def lengths(path):
        return np.stack([path[:-1],path[1:]],axis=1)
    for a,b,m,c in [(13.,.0,ASPHALT,[66,65,65]),(3.2,1.55,STONE,[148,126,99])]:
        left,right=loc(stations,a,z+b),loc(stations,-a,z+b)
        p=np.stack([right[:-1],right[1:],left[1:],left[:-1]],axis=1)
        out.add(tris(p),m,c,200)
    for y in (-12.93,12.93):
        bottom=loc(stations,y,z-3.79)
        top=loc(stations,y,z+.34)
        side=tris(np.stack([bottom[:-1],bottom[1:],top[1:],top[:-1]],axis=1))
        out.add(side if y<0. else side[:,::-1],STEEL,SPAN_COLOR,200)
        tubes(out,lengths(top),.32,STEEL,[156,137,108])
        tubes(out,lengths(bottom),.36,STEEL,[92,84,79])
        tubes(out,np.stack([bottom[:-1],top[1:]],axis=1),.19,STEEL,[129,119,104])
        crest=loc(stations,y,z+2.74)
        tubes(out,lengths(crest),.17,STEEL,[141,129,108])
        tubes(out,np.stack([top,crest],axis=1),.148,STEEL,[117,103,90])
        s=stations[::6]
        boxes(out,s,y,road(s)+2.66,.74,.62,.57,LAMP,[252,191,119],184)
    for side in (-1.,1.):
        boxes(out,side*ANCHOR,0.,.12,37.,40.,road(ANCHOR)-2.,STONE,[124,117,103])
        for j in range(1,9):
            x=side*(ANCHOR+33.7*j)
            boxes(out,x,0.,1.,5.2,25.4,road(x)-4.,STONE,[143,137,122])
    # Four curves, their vertical suspender pairs and diagonal stays.
    for y in (-12.83,-2.04,2.04,12.83):
        s=np.r_[np.linspace(-ANCHOR,-HSPAN,61)[:-1],
                np.linspace(-HSPAN,HSPAN,105)[:-1],np.linspace(HSPAN,ANCHOR,61)]
        x=np.abs(s)
        summit=HEIGHT-.12
        slack=48.7+(summit-48.7)*(x/HSPAN)**2
        t=(x-HSPAN)/BACKSPAN
        height=np.where(x>HSPAN,summit-(summit-33.04)*t-17.*t*(1.-t),slack)
        cable=loc(s,y,height)
        tubes(out,lengths(cable),.265,STEEL,CABLE,sides=6)
        deck=loc(s,y,road(s)+.94)
        supports=np.stack([cable,deck],axis=1)
        tubes(out,supports[1:-1:2],.113,STEEL,CABLE)
        for tower in (-HSPAN,HSPAN):
            x=tower+np.r_[-np.arange(32.,173.,16.),np.arange(32.,173.,16.)]
            top=loc(np.full_like(x,tower),y,summit-1.22)
            bottom=loc(x,y,road(x)+.65)
            tubes(out,np.stack([top,bottom],axis=1),.142,STEEL,CABLE)
        if abs(y)>10:
            mp=cable[::3]
            out.boxes(mp[:,:2],mp[:,2]-.27,mp[:,2]+.36,.66,.66,
                      DIRECTION,LAMP,[255,221,154],200,237)
