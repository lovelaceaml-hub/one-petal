# open water with its mapped shore, kept only where the infrared picture says that it is wet
import numpy as np,pickle,shapely; from common import *; from outline import earcut
D=pickle.load(open(S+'water.pkl','rb')); G=np.load(S+'ground2.npy',mmap_mode='r'); n=np.load(S+'naip06.npy',mmap_mode='r'); V=[];T=[];c=0;k=0
for g,cl in zip(D['g'],D['class']):
    for p in getattr(g,'geoms',[g]):
        if p.geom_type!='Polygon' or cl in('swimming_pool','drain','stream','ditch','canal','river') or p.area<150: continue
        p=p.simplify(.5); q=p.representative_point(); b=p.bounds
        if not(-3400<b[0] and b[2]<9100 and -6900<b[1] and b[3]<3400) or not p.is_valid or p.geom_type!='Polygon': continue
        r=np.random.default_rng(1).uniform(b[:2],b[2:],(400,2)); r=r[shapely.contains_xy(p,r)]; i=((r[:,0]+3500)/.6).astype(int); j=((3500-r[:,1])/.6).astype(int); a=np.array([n[:,y,x] for y,x in zip(j,i)]).astype(float)
        if len(a)<5 or np.median(a[:,3])>95: continue
        R,t=earcut(shapely.geometry.polygon.orient(p)); v=np.concatenate(R); z=float(np.percentile([G[int((3500-y)/2),int((x+3500)/2)] for x,y in R[0]],30)); V.append(np.c_[v,np.full(len(v),z)]); T.append(t+c); c+=len(v); k+=1
np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','lakes.npz'),v=np.concatenate(V).astype('f4'),t=np.concatenate(T).astype('i4')); print(k,'waters')
