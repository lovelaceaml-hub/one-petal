"""Field of small-scale turbulence used by the nested volumes on either side of the disc."""
import cv2,numpy as np
def clouds(n=2048):
    # Render a material with fixed object coordinates. All shutter samples
    # and every pass of the lens see exactly the same small-scale structure.
    g=np.random.default_rng(4317)
    def fbm(s,v=.75):
        a=np.zeros((n,n),'f')
        weight=1.
        while s<=n:
            a+=weight*cv2.resize(g.standard_normal((s,s),dtype=np.float32),(n,n),interpolation=cv2.INTER_CUBIC)
            weight*=v
            s=int(s*2.07)
        return (a-a.mean())/a.std()
    y,x=np.mgrid[:n,:n].astype('f')/n-.5
    a=fbm(4,.60);b=fbm(5,.61)
    def warp(u,v):
        return lambda z:cv2.remap(z,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    radius=(x*x+y*y+.003)**.5
    angle=.47*np.log(radius)+.3*a+.045*b
    c,s=np.cos(angle),np.sin(angle)
    outer=warp(n*(.5+1.23*x*c+1.23*y*s+.018*b),
               n*(.5+.97*y*c-.97*x*s+.037*a))
    flow=outer(fbm(7,.79))
    coarse=outer(fbm(5,.69))
    fibers=outer(fbm(13,.83))
    inter=warp(n*(x+.5+.029*flow+.024*b),n*(y+.5+.028*coarse+.023*a))
    rim=inter(fbm(7,.73));detail=outer(fbm(43,.71))
    dense=np.clip(.35+.32*flow+.24*coarse+.10*detail,0,1.32)
    blue=np.clip(.32+.31*rim+.17*coarse+.20*fibers+.08*detail,0.,1.25)
    rose=np.clip(.12-.32*coarse+.12*flow+.26*fibers+.20*detail,0.,1.25)
    # A thin rim follows the gas over-density in the short-grain noise.
    blue=(blue*blue+.12*np.exp(-8.*(flow-.38)**2)).astype('f')
    return np.ascontiguousarray(np.dstack((dense**2,blue,rose**3)),dtype='f')
