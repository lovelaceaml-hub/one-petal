"""Small double-deck commuter ferry. Hull faces along +X before placement."""
from pathlib import Path
import os
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'harbor'))
from mesh import Mesh, STEEL, STONE, ROOF, LAMP, ACCENT, BEACON, tris
from waterfront import tubes

WD = Path(os.environ['ONE_PETAL_WORK'])/'ny'


def boat():
    out = Mesh()
    white = [211,216,211]
    rubber = [26,32,41]
    blue = [19,42,72]
    silver = [154,170,182]
    amber = [255,212,145]
    pane = [60,82,101]

    def block(x,y,z,w,h,d,col,mat=STEEL,glow=0):
        out.boxes([x,y],z,z+d,w,h,0.,mat,col,401,glow)

    def line(points,r,color,m=STEEL,glow=0):
        a=np.array(points)
        tubes(out,np.stack([a[:-1],a[1:]],axis=1),r,m,color,401,glow,6)

    # Displacement hull with a raised stem, rub strake and sheer.
    section = np.array([[-13.,3.37],[-11.6,3.78],[6.5,3.78],[9.8,3.49],
                        [11.74,2.81],[13.35,1.47],[14.65,.01]])
    def ring(z,bow,scale):
        s = np.concatenate([section, section[::-1]*[1.,-1.], section[:1]])
        lift=np.clip((s[:,0]-7.)/7.,0.,1.)
        return np.column_stack([s[:,0]+bow*lift,s[:,1]*scale,z+.56*lift**1.6])

    loops = [ring(-.68,-2.9,.84),ring(.46,-1.06,.95),ring(1.62,0.,1.),
             ring(1.73,0.,1.015),ring(1.89,0.,1.015),ring(1.95,0.,1.)]
    for a,b,c in zip(loops,loops[1:],[rubber,blue,blue,rubber,white]):
        out.add(tris(np.stack([a[:-1],b[:-1],b[1:],a[1:]],axis=1)),STEEL,c,401)
    for side in (-1.,1.):
        rail = loops[-1][:7].copy()
        rail[:,1]*=side
        for z in [.33,.62,.91]:
            line(rail+[0,0,z],.034,silver)
        for p in rail:
            line([p,p+[0,0,.93]],.034,silver)
    block(-1,0,1.88,24,7.18,.145,white)
    block(-.91,0,1.94,22.1,6.92,1.05,white)
    block(-1.68,0,2.97,19.25,6.83,1.44,pane)
    block(-1.8,0,4.35,22.48,7.08,1.16,white)
    block(-1.8,0,5.48,22.8,7.26,.19,blue)
    block(.39,0,5.65,15.4,6.68,1.69,pane)
    block(.44,0,7.34,16.1,6.85,.26,white)
    rng=np.random.default_rng(317)
    for side in [-1,1]:
        for z,length,x0,y in [(3.04,19.20,-11.27,3.438),(5.78,15.30,-7.25,3.358)]:
            count=round(length/1.47)
            for j in range(count):
                x=x0+(j+.5)*length/count
                lum=int(rng.integers(67,155))
                if rng.random()<.23:lum=18
                block(x,side*y,z,length/count-.107,.065,1.23,amber,ACCENT,lum)
                block(x,side*y,z+1.18,length/count-.088,.08,.084,white,LAMP,137)
                if rng.random()<.54:
                    block(x+.21,side*(y+.04),z,.41,.034,rng.uniform(.28,.71),rubber)
                block(x+.5*length/count,side*y,z-.04,.084,.15,1.4,white)
        block(7.65,side*3.44,6.45,.21,.18,.14,[255,55,28] if side>0 else [52,235,150],BEACON,215)
        line([[-13,side*3.31,1.93],[-13,side*3.31,5.51],[-7.24,side*3.31,5.51]],.057,silver)
        for z in [2.49,3.17,3.88,4.51,5.22]:
            block(-12.7,side*3.36,z,.81,.22,.051,white)
        for x in [-11.45,7.6]:
            block(x,side*3.53,4.29,.23,.15,.14,amber,LAMP,154)
    block(8.09,0,5.81,.15,6.49,1.26,amber,ACCENT,45)
    block(4.22,0,7.61,2.42,1.7,.4,silver)
    block(4.22,0,7.95,.12,.12,1.83,white)
    block(4.22,0,9.73,.14,.14,.16,white,LAMP,230)
    block(4.22,0,8.18,1.53,.17,.12,silver)
    block(-5.13,0,7.61,2.21,1.3,.44,blue)
    block(-12.94,0,4.42,.25,.29,.22,amber,LAMP,180)
    out.save(WD/'ferry-local.npz')
    with np.load(WD/'ferry-local.npz') as data:
        mesh=dict(data)
    # The moving mesh and the analytic wake use the same course and clock.
    a=1.74
    R=np.float32([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])
    mesh['v']=np.float32(mesh['v']@R+[1800,2140,0])
    mesh['n']=mesh['n']@R
    mesh['motion']=np.float32([np.cos(a)*8.7,np.sin(a)*8.7,0])
    assert np.all(np.isfinite(mesh['v'])) and len(mesh['f'])>1200
    np.savez_compressed(WD/'ferry.npz',**mesh)
    print('Ferry',len(mesh['v']),'points',len(mesh['f']),'triangles')


if __name__ == '__main__':
    boat()
