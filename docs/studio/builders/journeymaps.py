"""Plan views drawn only from the production meshes and the local camera clocks."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json

import cv2
import numpy as np


MAPS = {
    # east and north at the centre, coverage in metres, frames to mark, ray length
    'Hudson': (800, 770, 5960, (1296,1462,1558,1643,1696), 780),
    'Liberty': (-15, -45, 701, (1416,1462,1502), 97),
    'Manhattan': (2140, 2430, 1560, (1643,1660,1696), 178),
    'Boulevard': (5870,-3615,615, (1704,1818,1912,1998), 116),
}
S = 1540
RATIO = 1.10
ASPECT = (int(S*RATIO),S)
INK, SKY, LAKE, PATH, PALE = (
    (17,34,42),(113,159,168),(14,64,80),(255,165,116),(201,220,209))
STAGE_COLORS = np.array([
    (16,39,49),(20,46,54),(25,50,59),(32,59,65),
    (39,68,73),(46,77,82),(57,87,90),(70,99,101),
    (80,111,111),(95,126,123),(119,146,140),(154,171,158),
    (179,187,170),(216,210,187),(246,230,200)],np.uint8)
LEVELS = (-1,0,2,4,7,10,16,24,36,53,78,116,175,275)


def camera(path, north):
    with path.open(newline='') as f:
        rows = list(csv.DictReader(f))
    keep='Liberty and Hudson' if north else 'Boulevard and lake'
    data={int(r['frame']):[float(r[a]) for a in
                          ['east_m','north_m','azimuth_deg','horizontal_fov_deg']]
          for r in rows if r['subject']==keep}
    first,end=(1296,1724) if north else (1660,2004)
    if list(data)!=list(range(first,end)):
        raise ValueError('Missing or out-of-order camera key')
    return data


class Plan:
    def __init__(self, name):
        self.name = name
        cx,cy,span,self.mark,self.ray = MAPS[name]
        self.scale = S/span
        self.mult = np.float32([self.scale,-self.scale])
        self.shift = np.float32(ASPECT)*.5 - np.float32([cx,cy])*self.mult
        self.paint=np.zeros(ASPECT[::-1],np.uint8)
        self.vegas=name=='Boulevard'
        self.origin=np.float32([5900.,-3600.,-80.])
        self.water=np.zeros_like(self.paint)
        self.roads=np.zeros_like(self.paint)

    def xy(self,a):
        return np.int32(np.round(np.asarray(a)*self.mult+self.shift))

    def raster(self, verts, m, delta=0):
        v = self.xy(verts[:,:,:2])
        code=np.digitize(verts[:,:,2].mean(axis=1)-delta, LEVELS)
        ok=((v.max(axis=1)>=0)&(v.min(axis=1)<np.int32(ASPECT))).all(1)
        if not np.any(ok):
            return
        v,code,m=v[ok],code[ok],m[ok]
        # Draw one height bin at a time, then use the highest observed bin.
        for i in np.unique(code):
            if i==0:
                continue
            bucket = np.zeros_like(self.paint)
            for t in v[code==i]:
                cv2.fillConvexPoly(bucket,t,int(i))
            np.maximum(self.paint,bucket,out=self.paint)
        if self.vegas:
            for t in v[m==11]:
                cv2.fillConvexPoly(self.roads,t,255)
            for t in v[m==4]:
                cv2.fillConvexPoly(self.water,t,255)

    def mesh(self, root):
        if self.vegas:
            for file in ('mesh.bin','detail3d.bin'):
                q=np.memmap(root/'strip/mesh'/file,mode='r',dtype='<f4').reshape(-1,23)
                for i in range(0,len(q),100000):
                    part=q[i:i+100000]
                    self.raster(part[:,:9].reshape(-1,3,3)+self.origin,part[:,15],-88)
        else:
            for file in ('ny/city','ny/plaza','nyc/cove','liberty/garden','liberty/journey'):
                with np.load(root/(file+'.npz')) as f:
                    v,tri,m=f['v'],f['f'],f['m']
                if file=='liberty/journey':
                    a=np.deg2rad(33.05)
                    c,s=np.cos(a),np.sin(a)
                    v=v@np.float32([[c,s,0],[-s,c,0],[0,0,1]])+np.float32([0,0,49.96])
                for i in range(0,len(tri),100000):
                    self.raster(v[tri[i:i+100000]],m[i:i+100000])

    def finish(self,cameras):
        plate=STAGE_COLORS[self.paint]
        if self.vegas:
            plate[(self.roads!=0)&(self.paint<9)]=(81,98,100)
            plate[(self.water!=0)&(self.paint<8)]=LAKE
        size=100 if self.name=='Manhattan' else 500 if self.name=='Hudson' else 50
        step=size*self.scale
        # The plan uses local east and north, never latitude and longitude.
        for dim,n in enumerate(ASPECT):
            for d in np.arange(self.shift[dim]%step,n,step).astype(int):
                a=plate[:,d:d+1] if not dim else plate[d:d+1]
                a[:]=np.uint8(a*.935+np.float32(PALE)*.065)
        def centre(i):
            return self.xy(cameras[i][:2])
        points=np.array([centre(i) for i in cameras],np.int32)
        rayline=[]
        for i in self.mark:
            x,y,az,fov=cameras[i]
            angle=np.deg2rad(az+np.linspace(-.5,.5,50)*fov)
            arc=self.xy(np.c_[x+np.sin(angle)*self.ray,y+np.cos(angle)*self.ray])
            origin=centre(i)
            if not np.all((origin>=0)&(origin<ASPECT)):
                raise ValueError((self.name,i,origin))
            rays=np.vstack([origin,arc,origin])
            mask=plate.copy()
            cv2.fillConvexPoly(mask,rays,PALE,cv2.LINE_AA)
            plate=cv2.addWeighted(mask,.12,plate,.88,0.)
            cv2.polylines(plate,[rays],True,SKY,2,cv2.LINE_AA)
            rayline.append(dict(frame=i,pixels=origin.tolist(),bearing=az,fov=fov))
        for width,color in ((11,INK),(5,PATH)):
            cv2.polylines(plate,[points],False,color,width,cv2.LINE_AA)
        for i in self.mark:
            cv2.circle(plate,centre(i),15,INK,-1,cv2.LINE_AA)
            cv2.circle(plate,centre(i),11,PATH,-1,cv2.LINE_AA)
        return plate,dict(size=ASPECT,scale=self.scale,bar_m=size,marks=rayline)


def build(work,timing,out):
    out.mkdir(parents=True,exist_ok=False)
    cv2.setNumThreads(1)
    info={}
    for name in MAPS:
        plan=Plan(name)
        plan.mesh(work)
        cams=camera(timing/'City cameras.csv',not plan.vegas)
        canvas,detail=plan.finish(cams)
        if not cv2.imwrite(str(out/(name+'.png')),canvas[:,:,::-1]):
            raise OSError(name)
        info[name]=detail
        print(name,[(r['frame'],r['pixels']) for r in detail['marks']],flush=True)
    (out/'paths.json').write_text(json.dumps(info,indent=2)+'\n')


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    for arg in ('work','timing','out'):
        ap.add_argument(arg,type=Path)
    build(**vars(ap.parse_args()))
