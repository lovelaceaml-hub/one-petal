# single trees: height, crown, palm or not, from lidar and infrared
import numpy as np,cv2,time; from common import *; from scipy.spatial import cKDTree; import pickle,shapely; from levels import raster
t=time.time(); h=np.nan_to_num(np.load(S+'lid1m_h.npy').astype('f4')); H,W=h.shape; n=np.load(S+'naip06.npy',mmap_mode='r')
r=cv2.resize(np.asarray(n[0]),(W,H),interpolation=cv2.INTER_AREA).astype('f4'); i=cv2.resize(np.asarray(n[3]),(W,H),interpolation=cv2.INTER_AREA).astype('f4'); nd=(i-r)/(i+r+8); v=np.load(S+'lid1m_v.npy')
B=pickle.load(open(S+'bld.pkl','rb')); g=B['g']; k=shapely.intersects(g,shapely.box(-3500,-7000,9200,3500)); fp=raster(g[k],np.ones(k.sum(),int).tolist(),-3500,3500,1.,H,W,np.uint8)>0; fpi=cv2.erode(fp.astype('u1'),np.ones((5,5),'u1'))>0
veg=(h>1.8)&(h<32)&(nd>.07)&~fpi; veg=cv2.medianBlur(veg.astype('u1'),3)>0; s=cv2.GaussianBlur(np.where(veg,h,0),(0,0),1.1); mx=(s==cv2.dilate(s,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))))&(s>1.2)&veg; y,x=np.nonzero(mx); print(len(x),time.time()-t)
T=cKDTree(np.c_[x,y]); vy,vx=np.nonzero(veg); d,q=T.query(np.c_[vx,vy],distance_upper_bound=9,workers=4); ok=np.isfinite(d); cnt=np.bincount(q[ok],minlength=len(x)); hh=np.zeros(len(x)); np.maximum.at(hh,q[ok],h[vy[ok],vx[ok]]); R=np.sqrt(np.maximum(cnt,1)/np.pi); nv=nd[y,x]
o=np.c_[x-3500+.5,3500-y-.5,hh,np.clip(R,.8,7),nv].astype('f4'); o=o[cnt>=2]; palm=(o[:,2]>5.5)&(o[:,3]<2.1); print(len(o),palm.mean(),np.percentile(o[:,2],[10,50,90]),np.percentile(o[:,3],[10,50,90]),time.time()-t); np.save(S+'trees.npy',np.c_[o,palm].astype('f4'))
