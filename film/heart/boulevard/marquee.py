"""The continuous strip of light shared by two city billboards.

The output is RGB in display space. Coordinates are fractions of the panel,
measured from the top left. There is no text or photography on this display.
"""
import numpy as np
import cv2

def art(width=3072):
    h,w=round(width*9/16),width
    canvas=np.empty((h,w,3),np.uint8)
    # Expose two fans of fine glass fibres on a field of coloured light.
    # Work in strips so a large texture can be calculated on a small host.
    x=np.arange(w,dtype='f4')[None,:]/w+.5/w
    t=x-.46
    def sq(a):return a*a
    def gauss(a):return np.exp(-sq(a))
    c1=.61-.127*np.sin(4.86*x-1.12)-.193*np.sin(3.34*x-1.67)
    c2=.664+.085*np.sin(4.8*x-1.29)-.300*np.sin(2.71*x-.18)
    c3=.854-.165*np.sin(6*x-1.93)-.63*sq(x-.85)
    a1=.21-.282*x+.068*np.cos(4.08*x-1)
    a2=.117-.254*x+.073*np.cos(5.4*x)
    for i in range(0,h,192):
        y=np.arange(i,min(i+192,h),dtype='f4')[:,None]/h+.5/h
        rgb=np.zeros((len(y),w,3),'f4')+.002
        def add(tint,k):
            for j,r in enumerate(tint):rgb[...,j]+=r*k
        add((.017,.018,.068), .58+.48*gauss((y-.36)/.37))
        add((.52,.004,.12),gauss((x-.12)/.40)*gauss((y-.63)/.5))
        add((.028,.39,.53),gauss((x-.89)/.47)*gauss((y-.15)/.48))
        add((.285,.008,.085),gauss((x-.58)/.345)*gauss((y-.93)/.24))
        add((.245,.065,.016),gauss((x-.535)/.283)*gauss((y-.37)/.29))
        for c,span,col,hot in (
            (c2,a2,(1.,.088,.31),.75),
            (c3,-a1*.72,(.73,.067,.12),.36),
            (c1,a1,(1.,.49,.081),1.)
        ):
            # Ridges are narrow at the turn, broad on the open side.
            v=c-y
            f=np.abs(span)+.0015
            add(col,.23*hot*gauss(v/(f*.8+.05)))
            add(col,.35*hot*gauss(v/(f*.37+.009)))
            for j,d in enumerate((-.80,-.63,-.35,-.265,-.185,-.138,-.089,-.048,-.017,.021,.046,.092,.147,.23,.52)):
                e=v+span*d
                l=(1-abs(d))*.11+.009
                if j in (2,6,8,9,13):l*=3.
                s=.001*(.49+j%3*.51)+.007*f
                add(col,gauss(e/s)*l*hot*1.25)
            add((1.,.82,.53),gauss(v/(f*.077+.0011))*hot)
        add((1.,.65,.38),gauss((y-c1)/.05)*gauss(t/.22)*.7)
        add((.06,.68,.94),gauss((y-c1+a1*.44)/.069)*gauss((x-.845)/.146)*.3)
        # A soft shoulder lets champagne cores stay warm next to the whites.
        p=np.maximum(0,rgb)
        p=np.clip((p/(.88+p))**.47,0,1)
        canvas[i:i+len(y)]=np.uint8(p*255+.5)
    # Defocused specks in the graphic have no points or diffraction spikes.
    rng=np.random.default_rng(74)
    cloud=np.zeros((h,w,3),'u1')
    for _ in range(690):
        ix=int(rng.uniform(0,w))
        iy=int((c1[0,ix]+rng.normal(0,.152))*h)
        r=max(1,round(.00088*w*rng.lognormal(-.32,.76)))
        k=float(rng.uniform(.13,.67))
        cv2.circle(cloud,(ix,iy),r,(190*k,172*k,109*k),-1,cv2.LINE_AA)
    return cv2.add(canvas,cv2.GaussianBlur(cloud,(0,0),max(.48,w*.00044)))

def center(width=1920):
    """Framing of the first image on the boulevard."""
    a=art()
    h,w=round(width*9/16),width
    ij=np.ogrid[:h,:w]
    v,u=np.broadcast_arrays(*[np.float32(.125+(.5+r)*.75/d)*s-.5
                              for r,d,s in zip(ij,(h,w),a.shape)])
    return cv2.remap(a,u,v,cv2.INTER_LINEAR)
