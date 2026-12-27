"""Bake the hero's registered material channels and the local sky visibility."""
import ctypes as C
from pathlib import Path
import argparse
import time

import cv2
import numpy as np

if __package__:
    from . import flight
else:
    import flight

cv2.setNumThreads(1)
BASE = Path(__file__).resolve().parents[2]
BLOOM = BASE / 'bloom/cache'
WD = flight.ROOT


def read(t):
    a = cv2.imread(str(BLOOM/t), -1)
    if a is None:
        raise FileNotFoundError(t)
    return a


def fetch(img, u, v):
    # The useful part of each petal lies inside the 4K source. The fan at
    # cell scale wraps many times, at a constant physical spacing.
    n = len(u)
    z = (n+1023)//1024
    def plane(data, size):
        return np.pad(data*size-.5, (0,1024*z-n)).astype('f4').reshape(-1,1024)
    sampled = cv2.remap(img, plane(u, img.shape[1]), plane(1.-v,img.shape[0]),
                        cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return sampled.reshape((z*1024,)+sampled.shape[2:])[:n].astype('f4')


def smooth(q,a,b):
    u = np.clip((q-a)/(b-a), 0., 1.)
    return u*u*(3.-2.*u)


def mix(a,b,f):
    return np.array(a)+(np.array(b)-np.array(a))*np.asarray(f)[...,None]


def channels(m):
    # xyz, normal, diffuse and transmitted RGB, roughness, visibility, vein,
    # relief, bending weight and material number. See native struct Vertex.
    v = m['xyz']
    n = m['n']
    uv = m['uv']
    r = m['tis']
    mat = m['mat']
    out = np.zeros((len(v),18),np.float32)
    out[:,0:3] = v
    out[:,3:6] = n
    out[:,12:14] = [.42,1.]
    out.view(np.int32)[:,17] = mat
    tissue = read('cell_tile_aux_s.png')
    micro = read('cell_tile_nor.png')[:,:,::-1]
    for k in range(5):
        ids = np.where((mat==k)|(mat==24+k))[0]
        if not len(ids):
            continue
        u,y,x1,y1 = uv[ids].T
        edge,along,brown,rnd = r[ids].T
        vein = fetch(read('vein2_%02d.png'%k),u,y)/255
        rel = fetch(read('relief_%02d.png'%k),u,y)/65535
        tint = fetch(tissue,x1,y1)/255
        cell = fetch(micro,x1,y1)/255-.5
        at = out[ids].copy()
        at[:,14] = vein
        at[:,15] = rel
        base = smooth(along,0.,.25)
        blush = (1.-smooth(edge,.0,.37))*(.13+.44*rnd)
        top = mix([.555,.297,.368],[.605,.542,.573],base**.56)
        under = mix([.269,.073,.117],[.368,.294,.313],base**.68)
        top = mix(top,[.606,.417,.486],blush)
        under = mix(under,[.428,.240,.277],blush)
        top *= mix([1.,1.,1.],[.903,.737,.807],vein**.69)
        under *= (mix([1.,1.,1.],[.663,.564,.648],smooth(vein,0.,.25)) *
                  mix([1.,1.,1.],[1.91,1.80,1.63],smooth(vein,.19,.94)))
        cell_tint = (.955+.092*tint+.094*(rel-.65))[:,None]
        at[:,6:9] = mix(top,[.32,.131,.048],brown)*cell_tint
        at[:,9:12] = mix(under,[.193,.043,.013],brown)*cell_tint
        at[:,12] = .22 + .074*rel
        at[:,16] = smooth(np.hypot(*v[ids,:2].T),3.8,15.)
        # The transmitted lobe is broad. The fine raised cells are relevant
        # mostly to the softer reflected highlight.
        bump = cell[:,:2]
        at[:,3:5] += bump*.167
        weights = np.where(mat[ids]>=24,.94,1.)[:,None]
        at[:,6:12] *= weights
        out[ids] = at
    for k in range(10,24):
        f = mat==k
        if not f.any():
            continue
        red,green,blue,random = r[f].T
        gloss=.38
        if k == 10:  # filaments
            front = mix([.602,.212,.288],[.721,.620,.587],smooth(red,0.,.58))
            back = mix([.326,.133,.147],[.419,.348,.315],smooth(red,0.,.50))
            gloss=.31
        elif k==11:  # anthers
            front = mix([.514,.153,.012],[.642,.282,.021],(random+green)*.55)
            front = mix(front,[.296,.087,.018],blue*.68)
            back = mix([.49,.232,.009],[.292,.108,.008],red)
            gloss=.51
        elif k==12:  # individual pollen grains
            front = [.740,.367,.041]
            back = [.481,.211,.014]
            gloss=.46
        elif k==13:
            front = mix([.224,.323,.083],[.655,.633,.267],red)
            back = mix([.101,.156,.018],[.335,.311,.088],red)
        elif k==14:
            front = [.657,.615,.086]
            back = [.276,.241,.025]
            gloss = .18
        elif k in [15,16,20,22]:
            front = mix([.273,.041,.034],[.22,.226,.064],red)
            back = mix([.096,.014,.019],[.102,.088,.021],red)
        else:
            front = [.43,.404,.363]
            back = [.443,.421,.397]
        out[f,6:9] = front
        out[f,9:12] = back
        out[f,12] = gloss
        if k in [10,11,12,13,14]:
            out[f,16] = smooth(v[f,2],.5,5.)
    return out


def stone():
    scans = np.load(WD/'rock.npz')
    # Avoid storing several float versions of the same full-size 4K map.
    # The two photometric sources have very different granular scales.
    out = np.empty((4096,4096,4), 'u1')
    a = scans['shade_a']
    b = scans['shade_b']
    za = scans['z_a']
    zb = scans['z_b']
    def deriv(x,d):
        p = np.take(x,np.arange(y0-2,y1+2)%4096,axis=0)
        return cv2.Sobel(p, cv2.CV_32F, d, 1-d, ksize=3)[2:-2]
    rng = np.random.default_rng(3217)
    for y0 in range(0,4096,128):
        y1=y0+128
        u = slice(y0,y1)
        albedo = a[u].astype('f4')/255.
        chips = b[u].astype('f4')/255.
        # Quartz aggregate in a lightly weathered limestone slab.
        base = albedo*np.float32([.337,.333,.279])+np.float32([.174,.137,.124])
        base += chips*np.float32([.28,.258,.242])
        slope = -.0017*deriv(za,1)+.0013*deriv(za,0)
        slope += -.0031*deriv(zb,1)+.0024*deriv(zb,0)
        jitter = rng.standard_normal(slope.shape,dtype='f4')
        key = np.clip(1.+slope+.064*jitter,.42,1.33)
        base *= key[...,None]
        out[u,:,:3] = np.uint8(np.clip(base*255.+.5,0.,255.))
        flecks = np.clip((jitter+.75*slope-2.23)*1.65,0.,1.)**2
        out[u,:,3] = np.uint8(flecks*255.+.5)
    return out


class Object:
    def __init__(self, threads=1, bake=False):
        self.threads = threads
        self.lib = lib = C.CDLL(str(WD/'lens.so'))
        I=C.c_int
        P=C.c_void_p
        lib.create.argtypes = [P,I,P,I,I]
        lib.create.restype = P
        lib.drop.argtypes = [P]
        lib.drop.restype = None
        lib.bake.argtypes = [P,P,I,I]
        lib.bake.restype = None
        lib.trace.argtypes = [P,I,I,I,I,I,I,P,P,P,P,I,P,I]
        lib.trace.restype = None
        model = np.load(WD/'model.npz')
        self.v = channels(model) if bake else np.load(WD/'vertex.npy',mmap_mode='r')
        f = model['f']
        self.triangles = f
        self.ptr = lib.create(self.v.ctypes.data,len(self.v),f.ctypes.data,len(f),threads)

    def occlusion(self, count):
        ao = np.empty(len(self.v), 'f4')
        self.lib.bake(self.ptr,ao.ctypes.data,count,self.threads)
        # Three passes of a one-ring filter remove sampling noise in the vertex domain.
        f = self.triangles
        total = np.bincount(f.ravel(),minlength=len(ao))
        for _ in range(3):
            tmp = ao[f].mean(1)
            s = np.bincount(f.ravel(), np.repeat(tmp,3),minlength=len(ao))
            ao = (.16*ao+.84*s/np.maximum(1,total)).astype('f4')
        self.v[:,13] = ao

    def close(self):
        self.lib.drop(self.ptr)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--count',type=int,default=48)
    p.add_argument('--threads',type=int,default=1)
    args=p.parse_args()
    if args.count<1 or args.threads<1:
        p.error('Need a positive number of samples and threads')
    start=time.monotonic()
    obj=Object(args.threads,True)
    print('Mesh loaded in %.1f s'%(time.monotonic()-start),flush=True)
    obj.occlusion(args.count)
    obj.close()
    assert np.isfinite(obj.v).all()
    np.save(WD/'vertex.npy',obj.v)
    print('Ambient baked in %.1f s'%(time.monotonic()-start),flush=True)
    np.save(WD/'stone.npy',stone())
    print('Ready in %.1f s'%(time.monotonic()-start),flush=True)


if __name__ == '__main__':
    main()
