"""The morning church, falling flower, invitation and final clean hold.

Frames use the absolute Heart clock at 24 fps. Everything after the lens pass
is display BGR at 16 bits per channel, like the retained Daylight pictures.
"""
from functools import lru_cache
import cv2
import numpy as np

from heart import entrance
from heart.fall import composite
from recut.look import W, H, LINES, finish, gate, ink, smooth
from recut.morning import curve, daylight, desert_sky
from recut.return_home import bloom

cv2.setNumThreads(1)
FIRST, END = composite.FIRST, composite.END
FPS = 24


def camera(t):
    """Coordinates of the sensor window on the larger Cycles exposure."""
    # Pan with the drifting blossom. The church sign clears the flower
    # during the verse and the arriving pair has room on the right.
    settle = smooth(t,149.30,155.65)
    push = smooth(t,152.05,162.43)
    zoom = 1.382-.032*smooth(t,147.25,152.06)+.059*push
    left = .197+.020*settle+.009*smooth(t,154.75,162.45)
    x = left+.5/zoom
    # Lower the lens early enough to see across both rows for several
    # seconds, before the ledge rises into the lower frame.
    y = (.410+.072*smooth(t,147.25,150.52)
         +.035*smooth(t,149.40,155.61)+.007*push)
    return x,y,zoom


def focus(t):
    """Defocus in output pixels. Keep gentle softness even at the far stop."""
    far = smooth(t,147.75,150.34)
    near = smooth(t,153.40,155.68)
    detail = smooth(t,155.72,161.91)
    return 1.16+17.95*(1.-far)+5.14*near+1.47*detail


def aperture(image,sigma):
    """A softly bounded circular pupil with coverage at the rim."""
    radius = 2.*sigma
    half = int(np.ceil(radius+.62))
    y,x = np.mgrid[-half:half+1,-half:half+1]
    d = np.hypot(x,y)
    disk = curve((radius+.62-d)/1.24)
    kernel = (disk/disk.sum()).astype('f4')
    return cv2.filter2D(image,-1,kernel,borderType=cv2.BORDER_REPLICATE)


def defocus(image,sigma):
    """Integrate light across the aperture before adding the sharp flower."""
    # Cross the change of sampling density continuously. Working in squared
    # display intensity preserves bright little reflections on the vehicles.
    blend = smooth(sigma,1.46,2.79)
    if blend<1.:
        a = cv2.multiply(image,image,scale=1./65535.,dtype=cv2.CV_32F)
        a = aperture(a,sigma)
        if blend==0.:
            return np.uint16(cv2.sqrt(np.clip(a,0.,65535.))*255.998+.5)
    small = cv2.resize(image,(W//3,H//3),interpolation=cv2.INTER_AREA)
    small = cv2.multiply(small,small,scale=1./65535.,dtype=cv2.CV_32F)
    small = aperture(small,sigma/3.)
    b = cv2.resize(small,(W,H),interpolation=cv2.INTER_LINEAR)
    if blend<1.:
        b = cv2.addWeighted(a,1.-blend,b,blend,0.)
    return np.uint16(cv2.sqrt(np.clip(b,0.,65535.))*255.998+.5)


class Morning:
    def __init__(self,key='b'):
        self.scene = s = entrance.Scene(key)
        h,w = s.h,s.w
        self.clip = slice(int(.375*h),int(.85*h))
        # Conserve bright glass and roof reflections in two scales of flare.
        energy = np.maximum(0.,s.base@np.float32([.21,.72,.07])-1.46)
        energy = np.minimum(energy*.35,1.)
        energy[:int(.215*h)] = 0.
        self.glow = cv2.GaussianBlur(energy,(0,0),w*.00238)
        self.glow += cv2.GaussianBlur(energy,(0,0),w*.0066)*.40
        self.plate = np.empty((h,w,3),'u2')
        for row in range(0,h,128):
            area = slice(row,row+128)
            self.plate[area] = self.grade(s.base[area],self.glow[area])
        sky = np.clip(desert_sky(s.camera,w,h),0.,1.)
        m = sky.shape[0]
        far = cv2.GaussianBlur((s.depth[:m]>30000).astype('f4'),(3,3),.60)
        self.plate[:m] = cv2.blendLinear(self.plate[:m].astype('f4'),
                                        sky*65535.,1.-far,far).astype('u2')
        y,x = np.mgrid[:270,:480].astype('f4')
        scatter = np.exp(-(((x/480-1.065)*1.13)**2+((y/270-.095)*.73)**2)*4.6)
        self.light = cv2.resize(scatter,(W,H),interpolation=cv2.INTER_CUBIC)

    @staticmethod
    def grade(rgb,glow):
        q = daylight(rgb)+glow[...,None]*np.float32([.094,.071,.044])
        return np.uint16(np.minimum(1.,q)*65535.+.5)

    def exposure(self,t,preview=False):
        """Composite in scene light and transfer only changed pixels to the plate."""
        s = self.scene
        q = self.plate.copy()
        if t<147.26:
            return q
        # Two positions within a half-frame shutter. Movement between the
        # samples is small enough for the residual optical softness.
        u = t-147.
        r = self.clip
        if preview:
            a = s.actors(u)[r]
        else:
            dt = .14434/FPS
            a = cv2.addWeighted(s.actors(u-dt)[r],.5,s.actors(u+dt)[r],.5,0.)
        mask = cv2.cvtColor(cv2.absdiff(a,s.base[r]),cv2.COLOR_RGB2GRAY)>1.e-7
        people = self.grade(a[mask],self.glow[r][mask])
        # Keep a small, constant amount of optical softness on the moving
        # silhouettes, even when the lens resolves reflections on the cars.
        # Filtering the difference leaves the static plate undisturbed.
        if focus(t)<3.7:
            softness = 2.04*(1.-smooth(focus(t),1.45,3.70))
            if softness>.25:
                delta = np.zeros_like(a)
                delta[mask] = people.astype('f4')-q[r][mask]
                cv2.GaussianBlur(delta,(13,13),softness,dst=delta)
                cv2.add(q[r],delta,dst=q[r],dtype=cv2.CV_16U)
                return q
        q[r][mask] = people
        return q

    def picture(self,i,preview=False):
        t = i/FPS
        cx,cy,zoom = camera(t)
        k = self.scene.w/(W*zoom)
        m = np.float32([[k,0,self.scene.w*cx-.5-k*(W-1)*.5],
                        [0,k,self.scene.h*cy-.5-k*(H-1)*.5]])
        q = self.exposure(t,preview)
        q = cv2.warpAffine(q,m,(W,H),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,
                           borderMode=cv2.BORDER_REPLICATE)
        q = finish(cv2.cvtColor(q,cv2.COLOR_RGB2BGR),i)
        # Warm veiling light over the right edge eases off as the lens turns.
        fog = self.light*(.056+.054*(1.-smooth(t,147.91,152.91)))
        warm = np.float32([52240.,60300.,65534.])
        q = np.uint16(q+(warm-q)*fog[...,None]+.5)
        return defocus(q,focus(t))


@lru_cache(2)
def falloff(card):
    """A broad pool of shade that leaves the right-hand flower in sunlight."""
    y,x = np.ogrid[:H,:W]
    x = np.float32(x/W)
    y = np.float32(y/H)
    slope = (.024 if card else .032)*x
    top = .525 if card else .565
    h = curve((y-top-slope)/(.218 if card else .225))
    start,end = (.422,.623) if card else (.408,.652)
    v = (1.-.085*curve((x-.16)/.30))*(1.-curve((x-start)/(end-start)))
    return (.69*h*v).astype('f4')


def type_over(picture,i,lines=LINES):
    """Use the same approved copy and letterforms as the earlier cut."""
    t = i/FPS
    verse = gate(t,151.40,155.34,.60,.48)
    name = gate(t,155.85,160.57,.81,.64)
    addr = gate(t,156.07,160.57,.81,.64)
    invite = gate(t,157.85,160.57,.76,.64)
    amount = max(verse,name)
    if amount<=.0001:
        return picture
    card = name>0.
    y0,x1 = int(H*.52),int(W*.66)
    scrim = falloff(card)[y0:,:x1,None]*amount
    q = picture[y0:,:x1]
    tint = np.float32([7160.,4440.,3840.])
    q[:] = np.uint16(q+(tint-q)*scrim+.5)
    honey = (255,224,183)
    if verse:
        ink(picture,lines['verse'],112,876,'light',59,verse,shadow=.41)
        ink(picture,lines['ref'],114,944,'regular',35,verse,.036,rgb=honey,shadow=.44)
    if card:
        ink(picture,lines['invite'],112,787,'light',65,invite,rgb=honey,shadow=.37)
        ink(picture,lines['name'],113,873,'medium',45,name,shadow=.41)
        ink(picture,lines['cardaddr'],115,945,'regular',39,addr,.008,shadow=.46)
    return picture


def picture(scene,i,preview=False,folder=composite.FOLDER,lines=LINES):
    original = bloom(i-912) if i<=composite.LAST_OVERLAP else None
    background = scene.picture(i,preview)
    shot = composite.compose(i,background,original,folder=folder)
    return type_over(shot,i,lines)


def exit_scene(a,b):
    """Yield the half-open frame interval [a,b) on the Heart clock."""
    if not FIRST<=a<=b<=END:
        raise ValueError('The final shot runs from frame 3528 through 3887')
    if a==b:
        return
    scene = Morning()
    for i in range(a,b):
        yield i,picture(scene,i)
