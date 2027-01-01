"""A gentle follow on the landing, with depth-dependent optical softness."""
import argparse
from pathlib import Path
from functools import lru_cache
import numpy as np
import cv2

from heart.entrance import depth_pass
from heart.fall.composite import compose,FIRST,END,LAST_OVERLAP
from heart.last import type_over,aperture,falloff
from recut.look import W,H,finish,smooth,gate,ink,LINES
from recut.morning import curve
from recut.return_home import bloom
from . import HOME

cv2.setNumThreads(1)


def camera(t):
    # Wait until the greeting has ended to follow the petal right.
    enter = smooth(t,147.19,150.65)
    settle = smooth(t,151.36,155.74)
    push = smooth(t,154.64,162.50)
    zoom = 1.224-.030*enter+.032*settle+.043*push
    left = .087+.002*enter+.061*settle+.015*push
    top = .073+.085*enter+.022*settle+.022*push
    assert left+1./zoom<1. and top+1./zoom<1.
    return left,top,zoom


def focus(t):
    # Even at its clearest point the background remains out of focus.
    reveal = smooth(t,147.70,150.48)
    land = smooth(t,153.54,156.16)
    still = smooth(t,155.82,161.92)
    return 3.21+16.36*(1.-reveal)+5.08*land+1.71*still


def stop(rgb,depth,radius,cast):
    # Oversampled emission is blurred before the shoulder of the display
    # transform. Keep bright sky glints on chrome and windows round.
    near = curve((1./np.maximum(depth,8.)-1./35.)/(1./17.-1./35.))
    # The visible part of the people lies closer than the static depth
    # of the doorway behind it. Pad its silhouette over the optical rim.
    if cast is not None:
        cover = cv2.dilate(cast,np.ones((13,13),'u1'))
        near = np.maximum(near,cover*.48)
    near = cv2.GaussianBlur(near,(0,0),radius*1.26)
    far_image = aperture(rgb,radius*.756)
    near_image = aperture(rgb,radius*1.226)
    blurred = cv2.blendLinear(far_image,near_image,1.-near,near)
    return blurred


def lettering(img,i):
    # Lower just the verse so it clears the nearer pair of feet. Preserve
    # both the approved wording and the final invitation.
    t = i/24.
    if t>=155.34:
        return type_over(img,i)
    verse = gate(t,151.40,155.34,.60,.48)
    if verse>.0001:
        alpha = falloff(False)[...,None]*verse
        tint = np.float32([7160.,4440.,3840.])
        img[:] = np.uint16(img+(tint-img)*alpha+.5)
        ink(img,LINES['verse'],112,926,'light',59,verse,shadow=.41)
        ink(img,LINES['ref'],114,989,'regular',35,verse,.036,rgb=(255,224,183),shadow=.44)
    return img


def film(rgb):
    # A soft shoulder, enough toe to separate dark suits in porch shade.
    x = np.maximum(rgb,0.)*np.float32([.736,.665,.58])
    a = x*(2.51*x+.03)/(x*(2.43*x+.59)+.14)
    a = .98*a+.016*(1.-a)
    a = cv2.pow(np.clip(a,0.,1.),1/2.22)
    return cv2.cvtColor(np.uint16(a*65535.+.5),cv2.COLOR_RGB2BGR)


class Lens:
    iris = staticmethod(focus)

    def __init__(self,root=HOME,base='originalGrounds',moving='members'):
        self.actions = root/moving
        self.plate = np.load(root/(base+'.npy'))
        # The private restore bundle can carry just Z in place of all
        # render passes. Prefer the live set when rebuilding an exposure.
        source = root/(base+'.exr')
        self.depth = (depth_pass(source) if source.is_file()
                      else np.load(root/(base+'.depth.npy'),allow_pickle=False))
        if self.depth.dtype != np.float32 or not np.isfinite(self.depth).all():
            raise ValueError('Invalid set depth')
        self.h,self.w = self.depth.shape
        assert self.plate.shape==(self.h,self.w,3)
        # Neutral gradient in the rendered physical sky. Preserve surveyed
        # silhouettes and the original location's horizon.
        n = int(self.h*.42)
        far = cv2.GaussianBlur(np.float32(self.depth[:n]>30000),(5,5),.81)
        t = np.linspace(0.,1.,n,dtype='f4')[:,None]
        sky = curve((t-.255)/.584)
        fall = np.float32([.151,.306,.591])+sky[...,None]*np.float32([.710,.669,.507])
        layer = self.plate[:n]
        layer += far[...,None]*(.774*fall-.874*layer)
        # Avoid isolated render specks dominating the iris.
        self.plate = np.minimum(np.maximum(self.plate,0.),16.)
        y,x = np.mgrid[:270,:480].astype('f4')
        roll = np.exp(-(((x/480-1.066)*1.12)**2+((y/270-.099)*.793)**2)*4.9)
        self.veil = cv2.resize(roll,(W,H),interpolation=cv2.INTER_CUBIC)
        self.size = (W,H)

    @lru_cache(3)
    def reference(self,n):
        return np.load(self.actions/('empty-%02d.npy'%n))

    def walkers(self,i):
        with np.load(self.actions/('d%04d.npz'%i)) as f:
            delta = f['rgb'].astype('f4')
            mask = f['people']
            x,y,w,h = f['offset']
            empty = self.reference(int(f['spp']))
        assert np.isfinite(delta).all() and delta.shape==empty.shape
        # Keep the entire direct response. Subtract identical empty-set
        # noise where indirect illumination changes, not on a guest's body.
        alpha = cv2.erode(mask,np.ones((3,3),'u1')).astype('f4')
        alpha = cv2.GaussianBlur(alpha,(5,5),.81)
        # On pixels occupied by people, replace the quiet set with the
        # new exposure. This stops a car edge showing through dark cloth.
        base = cv2.resize(self.plate,(w,h),interpolation=cv2.INTER_AREA)
        target = base[y:y+delta.shape[0],x:x+delta.shape[1]]
        delta += (empty-target)*alpha[...,None]
        # Reject isolated indirect fireflies. True reflections, clothing
        # and gradients keep their local colour and energy.
        amount = cv2.GaussianBlur(np.abs(delta),(5,5),.969)
        cap = .031+amount*3.6
        delta = np.clip(delta,-cap,cap)
        result = np.zeros_like(base)
        result[y:y+delta.shape[0],x:x+delta.shape[1]] = delta
        coverage = np.zeros(base.shape[:2],'f4')
        coverage[y:y+mask.shape[0],x:x+mask.shape[1]] = mask
        return result,coverage

    def background(self,i,plain=False):
        t = i/24.
        left,top,zoom = camera(t)
        def gate(q,linear=True):
            h,w = q.shape[:2]
            k = w/(zoom*self.size[0])
            # Centre-to-centre, with a prefilter when reducing the plate.
            s = q
            if linear and k>1.47:
                s = cv2.GaussianBlur(s,(5,5),.34*k)
            m = np.float64([[k,0,w*left+(k-1)*.5],[0,k,h*top+(k-1)*.5]])
            return cv2.warpAffine(s,m,self.size,flags=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR,
                                  borderMode=cv2.BORDER_REPLICATE)
        z = gate(self.depth,False)
        rgb = gate(self.plate)
        cast = None
        if i>=3535 and not plain:
            diff,matte = self.walkers(i)
            rgb += gate(diff)
            cast = gate(matte,False)
        defocused = stop(np.maximum(rgb,0.),z,self.iris(t),cast)
        pic = finish(film(defocused),i)
        veil = self.veil*(.042+.057*(1.-smooth(t,147.85,153.14)))
        return np.uint16(pic+(np.float32([52560.,60964.,65530.])-pic)*veil[...,None]+.5)

    def picture(self,i,plain=False,titles=True):
        bg = self.background(i,plain)
        img = compose(i,bg,bloom(i-912) if i<=LAST_OVERLAP else None)
        return lettering(img,i) if titles else img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--moving',default='members')
    ap.add_argument('--base',default='originalGrounds')
    ap.add_argument('--frames',nargs='+',type=int)
    ap.add_argument('--threads',type=int,default=3)
    ap.add_argument('--clean',action='store_true')
    opt = ap.parse_args()
    lens = Lens(base=opt.base,moving=opt.moving)
    if opt.frames:
        opt.out.mkdir(parents=True,exist_ok=True)
        for i in opt.frames:
            pic = lens.picture(i,titles=not opt.clean)
            assert cv2.imwrite(str(opt.out/('%05d.png'%i)),pic,[16,3])
        return
    from recut.picture import writer
    if opt.out.exists() or opt.clean:
        raise ValueError('Use the approved copy and a fresh output path')
    with writer(opt.out,END-FIRST,opt.threads) as w:
        for i in range(FIRST,END):
            pic = lens.picture(i)
            w.write(np.ascontiguousarray(pic).tobytes())
            if (i-FIRST)%24==0:
                print('Finished picture',i,flush=True)


if __name__=='__main__':
    main()
