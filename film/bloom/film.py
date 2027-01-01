"""Film response: a smooth S curve like a cinema camera, with a little colour crosstalk so that strong light turns pale instead of garish.
Scene light in (linear Rec.709), display values 0..1 out (already sRGB encoded)."""
import numpy as np
_A=np.array([[.6274,.3293,.0433],[.0691,.9195,.0114],[.0164,.0880,.8956]]); _I=np.array([[.90,.066,.034],[.092,.841,.067],[.074,.051,.875]])      # 709 to 2020, then the crosstalk
_F=(_I@_A); _G=np.linalg.inv(_A)@np.linalg.inv(np.array([[.915,.055,.030],[.078,.866,.056],[.062,.043,.895]]))
C,MID=1.42,.18; K=MID**C*(1/MID-1)
DEPTH=[0.]                                                    # deeper shadows and a little more colour, like a richer print: 0 is the plain curve. bloom.ev(t) sets it for the moment of the frame
def deep(o,k):
    """Display values in and out. Light tones stay where they are."""
    o=o-k*o*(1-o)**3; l=(o@np.array([.2126,.7152,.0722],np.float32))[...,None]; return np.clip(l+(o-l)*(1+.45*k),0,1).astype(np.float32)
def film(rgb,ev=0.):
    if rgb.ndim==3 and len(rgb)>300: o=np.empty(rgb.shape,np.float32); [o.__setitem__(slice(q,q+256),film(rgb[q:q+256],ev)) for q in range(0,len(rgb),256)]; return o        # in strips: little memory at 4K
    s=rgb.shape; x=np.maximum(np.asarray(rgb,np.float32).reshape(-1,3)*2.**ev,0)@_F.T.astype(np.float32); x=np.maximum(x,0)**C; y=x/(x+K); y=np.clip(y@_G.T.astype(np.float32),0,1); o=np.where(y<=.0031308,12.92*y,1.055*np.power(np.maximum(y,1e-9),1/2.4)-.055).reshape(s).astype(np.float32); return deep(o,DEPTH[0]) if DEPTH[0]>0 else o
def solve(target,ev=0.):
    """Scene colour that the curve turns into the 0..255 display colour."""
    t=np.asarray(target,float)/255; x=np.array([.7,.7,.7])
    for _ in range(600): x=x*np.clip((t/np.maximum(film(x[None],ev)[0],1e-4)),.5,2)**1.1
    return x
if __name__=='__main__':
    for v in (.02,.05,.18,.5,1,1.5,2,4,8): print(v,(film(np.full((1,3),v))[0]*255).round())
    print('petal',solve((233,216,224)),'edge',solve((226,170,190)),'glow',solve((255,196,170)))
