# larger buildings outside the two fine areas: true outline, one height
import numpy as np,pickle,shapely,time; from common import *; from outline import regular,earcut
t=time.time(); B=pickle.load(open(S+'bld.pkl','rb')); g=B['g']; A=shapely.area(g); c=shapely.centroid(g); X,Y=shapely.get_x(c),shapely.get_y(c); hs=np.array([num(a) for a in B['height']]); HS=np.load(S+'houses.npy')[:,8].astype(int); used=np.zeros(len(g),bool); used[HS]=1
inb=((X>4300)&(X<7700)&(Y>-6600)&(Y<800))|((X>-900)&(X<4300)&(Y>-1400)&(Y<800)); k=np.nonzero(~used&~inb&(A>120)&(X>-15000)&(X<11000)&(Y>-9000)&(Y<16000)&((A>400)|((X>-9000)&(Y<8000))))[0]; print(len(k)); h=np.load(S+'lid1m_h.npy',mmap_mode='r'); G=np.load(S+'ground2.npy',mmap_mode='r'); out=[]
for i in k:
    p=g[i]; p=max(p.geoms,key=lambda q:q.area) if p.geom_type!='Polygon' else p; R=regular(np.asarray(p.exterior.coords)[:-1],.8)
    if len(R)<3: continue
    p=shapely.Polygon(R)
    if not p.is_valid or p.area<60: continue
    p=shapely.geometry.polygon.orient(p); z=hs[i] or 6.; q=p.representative_point(); gz=np.nan
    if -3490<X[i]<9190 and -6990<Y[i]<3490:
        b=p.bounds; s=h[max(int(3500-b[3]),0):int(3500-b[1])+1,max(int(b[0]+3500),0):int(b[2]+3500)+1].astype('f4'); s=s[~np.isnan(s)]; s=s[s>2.]
        if len(s)<20: continue
        z=float(np.percentile(s,60)); gz=float(G[int(np.clip((3500-q.y)/2,0,5249)),int(np.clip((q.x+3500)/2,0,6349))])
    R,T=earcut(p); out.append(dict(R=R,T=T,h=z,base=0.,g=gz,bid=int(i),a=p.area,kind=0))
pickle.dump(out,open(S+'far_poly.pkl','wb')); print(len(out),time.time()-t)
