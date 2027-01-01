"""Rejoin the existing Blender flight on the camera's climb.

Reproject the distant survey through the new lens, then pick up the near
plate as the cameras converge. The final six frames are the original flight
on the replacement clock. No foreground petal or type enters the reprojection.
"""
from functools import lru_cache
import numpy as np
import cv2
from heart.boulevard import lens

def retained(t,w):
    from recut.motion import bg,pair
    frame=lens.old(t)
    f=int(frame)
    u=frame-f
    if u<.002:q=bg(f)
    elif u>.998:q=bg(f+1)
    else:q=pair(f).produce(u)
    if len(q.shape)!=3 or q.dtype!=np.uint8:raise ValueError('expected the original 1080p RGB print')
    if q.shape[1]!=w:
        q=cv2.resize(q,(w,w*9//16),interpolation=cv2.INTER_AREA if q.shape[1]>w else cv2.INTER_CUBIC)
    return cv2.cvtColor(q,cv2.COLOR_BGR2RGB)

@lru_cache(2)
def aperture(w,h):
    return np.float32((np.arange(w)+.5-w*.5)/(w*.5)),np.float32((h*.5-np.arange(h)-.5)/(w*.5))[:,None]

def lower_edge(sky,city):
    # Protect the continuous colour gradient above the ridge. Only the
    # lights in the valley need the alternate view at the edge of frame.
    h=sky.shape[0]
    y=(np.arange(h,dtype='f4')+.5)/h
    f=lens.smooth((y-.208)/.119)[:,None,None]
    return np.uint8(sky*(1-f)+city*f+.5)

def rejoin(x,depth,t):
    if t<=81.67:return x
    h,w=depth.shape
    image=retained(t,w)
    if t>=83.25:return image
    camera=lens.camera(t)
    prior=lens.frame(lens.prior(lens.old(t)))
    # Transform metre depth to axial coordinates in the source camera.
    u,v=aperture(w,h)
    u=u*np.float32(camera[12])
    v=v*np.float32(camera[12])
    R1,R0=[q[3:12].reshape(3,3) for q in (camera,prior)]
    shift=np.float32(R0@(camera[:3]-prior[:3]))
    rays=np.float32(R0@R1.T)
    inv=np.sqrt(1+u*u+v*v)/np.maximum(1.,depth)
    U,V,D=[p[0]*u+p[1]*v+p[2]+s*inv for p,s in zip(rays,shift)]
    scale=np.float32(.5/prior[12])/np.maximum(D,.002)
    cx=.5+U*scale
    cy=.5-V*scale*(16./9.)
    cropped=np.minimum(.5-np.abs(cx-.5),.5-np.abs(cy-.5))
    broad=np.float32(.26-.18*lens.smooth((t-82.69)/.51))
    blend=lens.smooth((cropped+.003)/broad)
    remap=cv2.remap(image,cx*w-.5,cy*h-.5,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    time=np.float32(lens.smooth((t-81.88)/1.32))
    full=np.float32(lens.smooth((t-82.96)/.285))
    # Distant ridges and sky are established first, close roofs last.
    g=lens.smooth((t-82.09)/1.07)
    far=np.float32(13100.*np.exp(-g*3.12))
    visibility=lens.smooth((depth-far*.57)/(far*.87))
    near=np.float32(lens.smooth((t-82.85)/.395))
    blend*=np.maximum(near,time*visibility)
    blend=np.maximum(blend,full).astype('f4')
    blend=cv2.GaussianBlur(blend,(0,0),max(1.85,4.65*w/1920.))
    normal=cv2.blendLinear(x,remap,1-blend,blend)
    if full>0:
        # A narrow band on the left and bottom still belongs to the new
        # camera until the last fraction of the climb. Keep its genuine
        # lights instead of pulling pixels off the edge of the old plate.
        # Limit coverage after the optical diffusion so no clamped sample
        # is admitted. The soft edge vanishes as the two lenses coincide.
        margin=np.minimum((.5-np.abs(cx-.5))*w,(.5-np.abs(cy-.5))*h)-.5
        feather=np.float32(max(2.,w/1920.*(2.+24.*(1.-full))))
        blend*=lens.smooth(margin/feather)
        return lower_edge(normal,cv2.blendLinear(x,remap,1-blend,blend))
    return normal
