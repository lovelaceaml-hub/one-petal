"""Register the original lamp exposure once on the Blender mesh."""
import numpy as np
import cv2
if __package__:
    from . import flight
else:
    import flight
from bloom.film import _F, _G, C, K
from scipy.ndimage import map_coordinates

cv2.setNumThreads(1)
WD = flight.ROOT


def inverse(q, exposure):
    # Invert the original shoulder, colour transforms and gamma.
    rgb = q.astype('f4') / 255.
    lin = np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)
    y = np.clip(lin@np.linalg.inv(_G).T,0.,.947)
    x = (y*K/(1.-y))**(1./C)
    return np.maximum(x@np.linalg.inv(_F).T*2.**(-exposure),0.).astype('f4')


def bake():
    model = np.load(WD/'model.npz')
    v = model['xyz']@model['rot'].T
    v -= model['ref'][:3]
    u = (v[:,0]/(v[:,1]*2*flight.TAN)+model['ref'][3])*1920-.5
    y = (-v[:,2]/(v[:,1]*2*flight.TAN*flight.SCALE)+model['ref'][4])*1080-.5
    src = WD.parent / 'source/layers/ending/01761.png'
    old = cv2.imread(str(src))
    if old is None:
        raise FileNotFoundError(src)
    # Clamp interpolation at the silhouette. It is the path tracer that
    # integrates the edges of the moving mesh in the final shutter.
    body = old[:,:,2]>99
    old[~body] = cv2.dilate(old,np.ones((9,9),'u1'))[~body]
    illum = inverse(old[:,:,::-1],.28)
    glow = np.stack([map_coordinates(c,[y,u],order=1,mode='nearest')
                     for c in np.moveaxis(illum,2,0)],1)
    n = model['n']@model['rot'].T
    # Reduce transfer near a tangent, where the lamp estimate has the
    # largest footprint. Keep the upper rim that was just outside the shot.
    a = np.minimum(1.,abs(n[:,1])/.25)
    k = model['mat']
    petal = (k<5)|(k>=24)
    t = np.where(petal,.74+.26*a,1.)
    tint = np.array([.60,.40,.39])
    light = (glow*t[:,None]+tint*(1.-t[:,None])).astype('f4')
    light[petal] = np.maximum(light[petal],[.141,.064,.062])
    print('Lamp range',np.percentile(light,[.1,20,80,99.9],axis=0),flush=True)
    np.save(WD/'lamp.npy',light)


if __name__=='__main__':
    bake()
