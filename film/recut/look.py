"""One finishing pass for the old and new cameras, including the original scale data."""
from functools import lru_cache
from pathlib import Path
import ctypes as C
import json,os
from PIL import ImageFont,ImageDraw,Image
import cv2,numpy as np
import spec
from recut import timing

WD=Path(os.environ.get('ONE_PETAL_WORK',os.environ.get('B','.')))
FILM=Path(__file__).resolve().parents[1]
W,H=1920,1080
cv2.setNumThreads(1)
FONTS={'light':'InterDisplay-Light.otf','regular':'Inter-Regular.otf','medium':'Inter-Medium.otf'}
TSC=json.loads((FILM/'bloom/temple_scale.json').read_text())
BAR=next(q for q in spec.BARS if q[2]=='temple')
LINES={k:s for _,_,k,s in spec.TEXT}
def smooth(x,lo,hi):
    u=max(0.,min(1.,(x-lo)/(hi-lo)))
    return u*u*(3.-2.*u)
def gate(t,start,end,a=.56,b=.60):
    return smooth(t,start,start+a)*(1.-smooth(t,end-b,end))

# Exposure lift, S curve, local contrast, colour, scattering, falloff,
# amber highlights, blue shadows, extra falloff under lettering.
P={
    'pink':(.001,.065,.092,.062,.058,.037,.012,.018),
    'spring':(.004,.085,.14,.107,.092,.052,.030,.042),
    'hill':(.004,.127,.20,.185,.092,.054,.036,.052),
    'dry':(-.007,.119,.22,.208,.079,.062,.067,.051),
    'paris':(.002,.097,.173,.176,.099,.053,.034,.054),
    'water':(.001,.082,.152,.113,.134,.043,.026,.035),
    'gorge':(.036,.071,.155,.160,.121,.042,.043,.051),
    'strip':(.052,.045,.138,.165,.235,.044,.033,.051),
    'evening':(.064,.056,.124,.123,.191,.042,.037,.026),
    'stars':(.022,.022,.066,.062,.103,.012,.012,.021),
    'petals':(.007,.094,.145,.125,.104,.049,.021,.032),
    'day':(.005,.115,.117,.100,.092,.050,.029,.029)
}
CUES=[(0,'pink'),(10.1,'pink'),(13.5,'spring'),(23.,'spring'),(25.2,'hill'),
 (29.55,'hill'),(31.26,'dry'),(35.5,'dry'),(37.8,'paris'),(42.4,'paris'),
 (43.8,'water'),(45.8,'water'),(47.7,'gorge'),(50.8,'gorge'),(52.5,'strip'),
 (59.5,'strip'),(62.8,'evening'),(74.,'evening'),(77.3,'stars'),(104.9,'stars'),
 (107.1,'petals'),(109.4,'petals'),(110.5,'day'),(120.1,'day')]
@lru_cache(1)
def engine():
    dll=C.CDLL(str(WD/'finish.so'))
    dll.finish.restype=None
    dll.finish.argtypes=[C.c_int]*3+[C.c_void_p]*3
    return dll

def finish(q,i):
    t=i/24
    for (lo,a),(hi,b) in zip(CUES,CUES[1:]):
        if lo<=t<hi:break
    f=smooth(t,lo,hi)
    title=gate(t,14.68,19.12,.63,.63)+gate(t,52.4,56.32)
    extra=gate(t,20.04,23.46)
    p=np.array([u+(v-u)*f for u,v in zip(P[a],P[b])]+[.33*title+.18*extra],'f4')
    q=np.ascontiguousarray(q)
    assert q.shape==(H,W,3) and q.dtype in (np.uint8,np.uint16)
    res=np.empty_like(q,dtype='u2')
    engine().finish(W,H,q.itemsize,q.ctypes.data,res.ctypes.data,p.ctypes.data)
    return glare(res,i)

@lru_cache(50)
def font(kind,px):
    return ImageFont.truetype(str(FILM/'assets/fonts'/FONTS[kind]),px)
@lru_cache(45)
def lettering(line,kind,px,tracking=0.):
    # Generate only the printing block, retaining the baseline and side bearings.
    ss=4
    f=font(kind,px*ss)
    pad=54
    space=round(px*ss*tracking)
    w=int(np.ceil((f.getlength(line)+(len(line)-1)*space)/ss))
    h=int(1.6*px)
    img=Image.new('L',((w+2*pad)*ss,(h+2*pad)*ss),0)
    d=ImageDraw.Draw(img)
    x=pad*ss;y=(pad+px)*ss
    if space:
        for ch in line:
            d.text((x,y),ch,255,font=f,anchor='ls')
            x+=f.getlength(ch)+space
    else:d.text((x,y),line,255,font=f,anchor='ls')
    a=np.asarray(img.resize((w+pad*2,h+pad*2),Image.Resampling.LANCZOS)).astype('f4')/255
    sh=np.minimum(1.,cv2.GaussianBlur(a,(0,0),5)*.99+cv2.GaussianBlur(a,(0,0),19)*1.70)
    return a,sh,w,pad

def paint(img,x,y,a,sh,opacity,rgb=(255,250,244),shadow=.59):
    if opacity<=.0001:return
    x,y=int(round(x)),int(round(y))
    h,w=a.shape
    v=max(0,-x);u=max(0,-y);r=min(w,W-x);b=min(h,H-y)
    part=img[y+u:y+b,x+v:x+r]
    qa=a[u:b,v:r,None]*opacity
    shade=sh[u:b,v:r,None]*(shadow*opacity)
    src=part.astype('f4')
    part[:]=np.clip(src*(1.-shade)*(1.-qa)+qa*np.float32(rgb[::-1])*257.+.5,0,65535).astype('u2')
def ink(img,txt,x,y,kind,px,alpha,track=0.,align='left',rgb=(255,250,244),shadow=.59):
    if alpha<.0001:return
    a,s,w,pad=lettering(txt,kind,px,track)
    off={'left':0,'center':w*.5,'right':w}[align]
    paint(img,x-pad-off,y-pad-px,a,s,alpha,rgb,shadow)
def titles(img,i):
    t=i/24.
    a=gate(t,14.68,19.12,.63,.63)
    if a>.0001:
        ink(img,spec.TEXT[1][3],144,894,'medium',48,a)
        ft=timing.source(i)/24
        px=BAR[1]*W/np.interp(ft,TSC['t'],TSC['frame_width_m'])
        pad=18
        tile=np.zeros((pad*2+5,int(px)+2*pad+6),'f4')
        cv2.line(tile,(pad*16,(pad+1)*16),(round((pad+px)*16),(pad+1)*16),1,4,cv2.LINE_8,4)
        paint(img,144-pad,943-pad,tile,cv2.GaussianBlur(tile,(0,0),5),a)
        ink(img,BAR[0],144,1004,'medium',37,a,.062)
    a=gate(t,20.04,23.46)
    if a>.0001:ink(img,spec.TEXT[2][3],960,893,'light',81,a,align='center')
    a=gate(t,52.4,56.32)
    if a>.0001:ink(img,spec.TEXT[3][3],144,917,'medium',50,a)
    return img

# The disc emerges from the haze on the left bank of the river and is cut
# by the ironwork. These track points are in the quarter-size finder image.
@lru_cache(1)
def sunset():
    from scipy.interpolate import CubicSpline
    samples=[(904,76,10),(912,80,31),(921,87,62),(930,82,95),(940,79,129),
             (950,79,157),(960,80,167),(970,80,174),(980,78,177),(990,71,179),
             (1000,46,180),(1008,34,181),(1016,17,178)]
    t,x,y=zip(*samples)
    yy,xx=np.mgrid[0:270,0:480].astype('f4')
    return CubicSpline(t,x),CubicSpline(t,y),xx,yy

def glare(q,i):
    # Warm forward scatter, a faint horizontal streak and a pair of out-of-focus
    # reflections. All disappear when the truss blocks the direct ray.
    a=gate(i,910.,1015.,18.,15.)*(1.-.46*gate(i,922.,954.,10.,11.))
    if a<.001:return q
    xs,ys,x,y=sunset()
    cx=float(xs(i));cy=float(ys(i))
    dx=x-cx;dy=y-cy
    d=dx*dx+dy*dy
    wrap=(np.exp(-d/(2*50**2))*.042+np.exp(-d/(2*19**2))*.115
            +np.exp(-(dx/96.)**2-(dy/1.21)**2)*.079)
    f=wrap[...,None]*np.float32([.245,.616,1.])
    for k,r,tint in [(.62,26,(.020,.018,.004)),(.92,9,(.006,.013,.023)),(-.25,5,(.012,.015,.009))]:
        u=x-(240+k*(240-cx));v=y-(135+k*(135-cy))
        shape=np.clip(1.5-.96*((u/r)**2+(v/r)**2),0.,1.)
        f+=(shape*shape*(3.-2.*shape))[...,None]*np.asarray(tint,'f4')
    return cv2.add(q,cv2.resize(np.uint16(f*(a*65535.)),(W,H),interpolation=cv2.INTER_LINEAR))
