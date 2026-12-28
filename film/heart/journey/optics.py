"""The two city cameras share one piece of moving tissue and one optical path."""
from functools import lru_cache

import cv2
import numpy as np
from heart import route, invitation
from heart.west.harbor import project
from heart.journey import fold
from heart.journey.strip import spray

# The glass first reflects the buildings on the other shore. Pull focus
# before the horizontal rail fills the upper third of the image.
FOCUS = (1686, 1712, 79.)
THROUGH = (1694, 1718, .58)


def background(i):
    if not fold.START<=i<fold.END:
        raise ValueError('Outside the city light pass')
    if i<1660 or i>=1724:
        return route.ground(i)
    near=route.plate('port/prints',i,True)
    far=route.plate('boulevard',i)
    radius=FOCUS[2]*route.smooth(i,*FOCUS[:2])
    transmission=THROUGH[2]*route.smooth(i,*THROUGH[:2])
    return route.glass(i,near,far,extra_radius=radius,transmission=transmission)


@lru_cache(1)
def gold():
    """World-space centroid of the actual flame, weighted by face area."""
    with np.load(route.WD/'liberty/journey.npz') as file:
        tri=file['v'][file['f'][file['m']==1]].astype(float)
    tip=tri[:,:,2].max()
    tri=tri[tri[:,:,2].min(axis=1)>tip-2.1]
    if len(tri)<12:
        raise ValueError('Missing gilded faces')
    area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    center=np.average(tri.mean(axis=1),axis=0,weights=area)
    theta=np.deg2rad(33.05)
    c,s=np.cos(theta),np.sin(theta)
    return center@np.array([[c,s,0],[-s,c,0],[0,0,1]])+[0,0,49.96]


def torch(img,i):
    """A short highlight follows the flame at the return of the orchestra."""
    k=route.gate(i,1430,1490,23,17)
    if not k:
        return img
    cx,cy=project(i/24.,gold())*[1920,1080]
    x,y=max(0,int(cx)-242),max(0,int(cy)-110)
    clip=img[y:int(cy)+111,x:int(cx)+243]
    if not clip.size:
        return img
    # Real light at the projected point governs strength and visibility.
    source=img[int(cy)-9:int(cy)+10,int(cx)-9:int(cx)+10,2]
    radiance=max(0.,float(np.mean(source))/65535.-.59)
    k*=min(1.,radiance*4.2)*(.30+.70*np.exp(-((i-1462)/7.8)**2))
    yy,xx=np.ogrid[y:y+clip.shape[0],x:x+clip.shape[1]]
    xx,yy=np.float32(xx+.5-cx),np.float32(yy+.5-cy)
    r2=xx**2+yy**2
    warm=.10*np.exp(-r2/598.)+.030*np.exp(-r2/2250.)
    # Short horizontal flare, slight tilt from the lens.
    streak=np.exp(-(xx/79.)**2-((yy+.015*xx)/1.87)**2)*.128
    power=(k*(warm+streak))[:,:,None]*np.float32([.30,.71,1.])
    clip[:]=np.uint16(clip.astype('f4')+(65535.-clip)*power+.5)
    return img


# A coarse two-dimensional grid keeps the lens treatment
# independent of pixel counts, so wide and cropped checks can be compared.
@lru_cache(1)
def grid():
    y,x=np.ogrid[0:135,0:240]
    return np.float32((x+.5)/240.-.5),np.float32((y+.5)/135.-.5)


def weather(screen,i):
    """Fine atmospheric separation, below the petal in the optical stack."""
    weight=route.gate(i,1296,1997,58,49)
    if not weight:
        return screen
    dusk=route.gate(i,1296,1543,45,76)
    hudson=route.gate(i,1472,1714,71,44)
    lake=route.gate(i,1673,1997,50,45)
    # A low-resolution surround is adequate for a soft diffusion filter.
    # Take out only a little of the pink from the open sky, and hold the
    # brightest amber and magenta frontage below the highlight shoulder.
    reduced=cv2.resize(screen,(240,135),interpolation=cv2.INTER_AREA)
    color=np.float32(reduced)/255.
    b,g,r=cv2.split(color)
    luma=.18*r+.72*g+.10*b
    x,y=grid()
    elevation=np.clip(.45-y*1.45,0.,1.)
    vivid=np.clip((r-.5*(b+g))*3.3,0.,1.)
    violet=np.clip((np.minimum(r,b)-g)*3.8,0.,1.)
    haze=np.exp(-((y+.06)/.37)**2)
    scatter=np.maximum(luma-.40,0.)
    halo=cv2.GaussianBlur(scatter,(0,0),5.5)
    glow=cv2.GaussianBlur(scatter,(0,0),16.)
    mist=(.46*glow+.54*halo)*(.16*hudson+.145*lake+.029*dusk)
    shade=elevation*elevation*(.033*dusk+.025*hudson+.016*lake)
    develop=(luma[:,:,None]-color)*(.17*dusk+.10*lake+.09*violet[:,:,None]*lake)
    develop+=np.float32([.77,.87,1.])*mist[:,:,None]
    develop+=np.float32([.022,.007,-.009])*(haze*hudson*(1.-luma))[:,:,None]
    develop+=np.float32([.012,.011,.002])*(dusk*vivid)[:,:,None]
    develop-=shade[:,:,None]*color
    # The correction is smooth at the scale of a street, never a window
    # or a hand. A single full-size read avoids multiple rounding passes.
    delta=cv2.resize(np.float32(develop*(255.*weight)),(1920,1080),interpolation=cv2.INTER_CUBIC)
    return cv2.add(screen,delta,dtype=cv2.CV_8U)


def make(i,previous,exposure=None):
    folder='flight/fold'
    base=spray.apply(weather(background(i),i),i)
    if i>=1997:
        # Use the actual retained foreground and finishing at the aerial.
        folder='flight/tissue'
    elif not (fold.CACHE/f'{i:05d}.png').is_file():
        if exposure is None:
            raise ValueError(('Missing relit exposure',i))
        exposure.save(base,i)
    lit=route.tissue(i,base,folder)
    img=route.grade(lit,i)
    if i<1420:
        img=invitation.harbor(img,i,route.WD/folder)
    if i>1937:
        f=route.smooth(i,1937,1974)
        match=invitation.twilight(img,i,route.WD/folder)
        img=cv2.addWeighted(img,1.-f,match,f,0.)
    if i<1334:
        # Haze reveals the farther shore. Keep the last old wave and the
        # first new one in the same place at exactly the same film time.
        m=route.smooth(i,1296,1334)
        img=cv2.addWeighted(previous(i),1.-m,img,m,0.)
    return torch(img,i)
