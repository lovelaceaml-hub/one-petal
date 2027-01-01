"""Tests for the free flight, landing, and the 360 transparent pictures."""
from pathlib import Path
import argparse
import hashlib

import cv2
import numpy as np

if __package__:
    from . import flight as f
    from .composite import FIRST, LAST_OVERLAP, END, FOLDER, compose
else:
    import flight as f
    from composite import FIRST, LAST_OVERLAP, END, FOLDER, compose

cv2.setNumThreads(1)


def reference():
    """Match the integer source pose measured directly in Blender."""
    from scipy.optimize import brentq
    model = np.load(f.ROOT/'model.npz')
    pose = model['ref']
    t = brentq(lambda t: f.timing.source((t-38.)*24)-1761., 147., 147.2)
    p = f.profile(t)
    assert np.allclose(p['rot'],model['rot'],atol=1.e-10)
    assert np.allclose(p['pos'],pose[:3],atol=1.e-9)
    assert np.allclose([p['x'],p['y'],p['width']],pose[3:],atol=1.e-9)
    hero = model['xyz'][model['hull']]
    world = hero@model['rot'].T
    basis = world-pose[:3]
    x = basis[:,0]/(basis[:,1]*2*f.TAN)+pose[3]
    y = -basis[:,2]/(basis[:,1]*2*f.TAN*f.SCALE)+pose[4]
    error = np.linalg.norm((np.column_stack([x,y])-f.project(p,hero))*[1920,1080],axis=1)
    assert error.max()<1.e-5
    print('Maximum projection error on model hull at source 1761, px',
          '%.6g'%error.max(),flush=True)


def support():
    el, spin, z, hull, feet, w = f.support()
    assert np.min(w)>.08 and abs(w.sum()-1.)<1.e-5
    m = f.rot(-19.,el,spin)
    assert np.max(abs(feet@m[2]+z))<1.e-5
    p = f.profile(f.HIT)
    assert abs(np.min(hull@p['rot'][2])+p['height'])<1.e-5
    print('Three support weights',np.round(w,5),'height %.4f mm'%z,flush=True)
    # Include the full deformation kernel in the test. Check every point
    # within 1 mm of the floor, including the underside of a petal rim.
    a=np.load(f.ROOT/'vertex.npy',mmap_mode='r')
    ids=np.load(f.ROOT/'model.npz')['f']
    used=np.zeros(len(a),bool)
    used[ids]=True
    mats=a[:,17].view('i4')
    keep=used&(mats!=17)&(a[:,:3]@m[2]+z<1.6)
    points=a[keep,:3].copy()
    wind=a[keep,16]
    labels=mats[keep]
    petal=(labels<5)|(labels>=24)
    k=np.where(labels>=24,labels-24,labels)
    assert np.sum((~petal)&(wind!=0.))==0
    least=5.
    for t in np.arange(f.HIT-.08,162.,.25/24.):
        p=f.profile(t)
        n=p['rot'][2]
        height=points@n+p['height']
        flex=p['flutter'][k[petal]]*wind[petal]
        height[petal]+=flex*(n@np.array([-.13,.06,1.]))
        least=min(least,float(height.min()))
        if t>f.HIT+.8:
            assert height.min()<.01
    print('Lowest supporting tissue including flex, mm %.7f'%least,flush=True)
    assert least>-.002


def path():
    assert FIRST==f.FIRST and END==f.END and FIRST<LAST_OVERLAP<END
    assert END-FIRST==360
    hull=f.support()[3]
    positions=[]
    widths=[]
    clearance=[]
    for i in range(FIRST,END):
        p=f.profile(i/24.)
        assert np.allclose(p['rot']@p['rot'].T,np.eye(3),atol=1.e-9)
        assert np.isfinite(f.packed(p)).all()
        assert 80<p['focus']<250
        local=hull@p['rot'].T
        clearance.append(np.min(local[:,2]+p['height']))
        q=f.project(p,hull)
        if i/24.>148.:
            assert np.all((q>.003)&(q<.997))
        c=np.array([[0.,0.,4.]])
        positions.append(f.project(p,c)[0]*[1920.,1080.])
        widths.append(np.ptp(q[:,0]))
    assert .27<widths[-1]<.32
    assert widths[-1]>widths[258]
    drop=np.array(clearance[:int(f.HIT*24)-FIRST+1])
    assert np.max(np.diff(drop))<0. and drop[0]>400.
    assert np.max(clearance[int(f.HIT*24)-FIRST+1:])<.561
    speed=np.diff(positions,axis=0)
    acceleration=np.linalg.norm(np.diff(speed,axis=0),axis=1)
    peak=int(np.argmax(acceleration))+FIRST+1
    assert abs(peak-f.HIT*24)<1.5
    assert np.max(np.linalg.norm(speed,axis=1))<20.
    before=acceleration[:int(f.HIT*24)-FIRST-3]
    assert before.max()<2.1
    print('Frames',len(positions),'initial headroom %.3f mm'%drop[0],
          'final width %.2f%%'%(widths[-1]*100),
          'contact frame',peak,flush=True)


def exposure(first=FIRST, end=LAST_OVERLAP+2, folder=FOLDER):
    """Check the change from the original graded exposure to the new one."""
    from recut.return_home import bloom
    neutral=np.empty((1080,1920,3),'u2')
    neutral[:]=[46370,51760,58000]
    previous=bloom(first-1-912)
    steps=[]
    for i in range(first,end):
        old=bloom(i-912) if i<=LAST_OVERLAP else None
        frame=compose(i,neutral,old,folder)
        if i==FIRST:
            assert np.array_equal(frame,old)
        steps.append(float(cv2.absdiff(frame,previous).mean()/257.))
        previous=frame
    print('Leading changes in consecutive images',np.round(steps,3),flush=True)
    assert min(steps)>.05 and max(steps)<5.5


def inspect(folder=FOLDER,out=None,first=FIRST,end=END):
    sums=[]
    coverage=[]
    steps=[]
    prev=None
    for i in range(first,end):
        source=folder/('%05d.png'%i)
        digest=hashlib.sha256(source.read_bytes()).hexdigest()
        sums.append(digest)
        a=cv2.imread(str(source),cv2.IMREAD_UNCHANGED)
        if a is None or a.shape!=(1080,1920,4) or a.dtype!=np.uint16:
            raise ValueError(source)
        alpha=a[...,3]
        assert alpha.min()==0 and alpha.max()==65535
        assert not np.any(a[:,:,:3]>alpha[:,:,None])
        ratio=float(np.mean(alpha)/65535.)
        assert .01<ratio<.63
        coverage.append(ratio)
        # A pad around the visible subject keeps the sampler's crop
        # from ever cutting into the moving outline or the stone ledge.
        assert alpha[:400,:32].max()==0
        assert alpha[:350,-32:].max()==0
        if i>=3553:
            assert alpha[0,:].max()==0
        if i>3722:
            assert alpha[-1,:].min()==65535
        thumb=cv2.resize(a,(480,270),interpolation=cv2.INTER_AREA)
        if prev is not None:
            step=float(np.mean(cv2.absdiff(thumb,prev))/257.)
            if not .003<step<14.:
                raise ValueError((i,step))
            steps.append(step)
        prev=thumb
    assert len(set(sums))==len(sums)
    assert np.max(np.abs(np.diff(coverage)))<.055
    if out:
        out.write_text(''.join('%s  %05d.png\n'%(digest,i)
                              for i,digest in enumerate(sums,first)))
    print(len(sums),'different 16-bit plates, first and last',first,end-1,
          'mean change %.4f, largest %.4f at %d'%(
              np.mean(steps),np.max(steps),np.argmax(steps)+first+1),
          'coverage range',np.round([min(coverage),max(coverage)],4),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--plates',action='store_true')
    p.add_argument('--seam',action='store_true')
    p.add_argument('--geometry',action='store_true')
    p.add_argument('--first',type=int,default=FIRST)
    p.add_argument('--end',type=int,default=END)
    p.add_argument('--folder',type=Path,default=FOLDER)
    p.add_argument('--digest',type=Path)
    a=p.parse_args()
    if a.geometry or not(a.plates or a.seam):
        reference()
        support()
        path()
    if a.seam:
        exposure(folder=a.folder)
    if a.plates:
        inspect(a.folder,a.digest,a.first,a.end)
