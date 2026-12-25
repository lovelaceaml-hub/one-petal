# regions -> clean polygons (prisms) and small height fields
import numpy as np,cv2,sys,time,pickle,shapely,math; from common import *; import mapbox_earcut as ec
from scipy.ndimage import find_objects
def dominant(P):
    d=np.diff(np.vstack([P,P[:1]]),axis=0); l=np.hypot(*d.T); a=np.arctan2(d[:,1],d[:,0]); z=(l**1.5*np.exp(4j*a)).sum(); return np.angle(z)/4, abs(z)/max((l**1.5).sum(),1e-9)
def regular(P,tol,snap=True):
    """simplify a ring and straighten its walls to the main direction of the building where they nearly follow it"""
    q=np.asarray(shapely.LinearRing(P).simplify(tol).coords)[:-1]
    if len(q)<4 or not snap: return q
    th,conf=dominant(q)
    if conf<.55: return q
    n=len(q); d=np.roll(q,-1,0)-q; l=np.hypot(*d.T); a=np.arctan2(d[:,1],d[:,0])-th; k=np.round(a/(np.pi/2)); off=np.abs(a-k*np.pi/2); s=(off<np.radians(14))&(l>1.); mid=(q+np.roll(q,-1,0))/2; dr=np.where(s[:,None],np.c_[np.cos(th+k*np.pi/2),np.sin(th+k*np.pi/2)],d/np.maximum(l,1e-6)[:,None])
    o=[]
    for i in range(n):                                   # corner between wall i-1 and wall i
        a_,b_=(i-1)%n,i; c=dr[a_][0]*dr[b_][1]-dr[a_][1]*dr[b_][0]
        if abs(c)<.2:
            if s[a_] and s[b_] and abs(c)<1e-6:
                o+=[mid[a_]+dr[a_]*np.dot(q[i]-mid[a_],dr[a_]),mid[b_]+dr[b_]*np.dot(q[i]-mid[b_],dr[b_])]
            else: o.append(q[i])
        else:
            t=((mid[b_]-mid[a_])[0]*dr[b_][1]-(mid[b_]-mid[a_])[1]*dr[b_][0])/c; p=mid[a_]+dr[a_]*t; o.append(p if np.hypot(*(p-q[i]))<2.5 else q[i])
    o=np.array(o); r=np.asarray(shapely.LinearRing(o).simplify(.05).coords)[:-1]; pg=shapely.Polygon(r) if len(r)>2 else None
    if pg is None or not pg.is_valid or abs(pg.area-shapely.Polygon(q).area)>.12*shapely.Polygon(q).area+4: return q
    return r
def rings(mk,x0,y1,m,tol,snap):
    """outer ring and holes of a mask, in metres"""
    b=cv2.copyMakeBorder(mk,1,1,1,1,cv2.BORDER_CONSTANT); b=cv2.resize(b,None,fx=2,fy=2,interpolation=cv2.INTER_NEAREST); con,hi=cv2.findContours(b,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); out=[]
    if hi is None: return out
    for k,c in enumerate(con):
        if hi[0][k][3]>=0 or len(c)<8: continue
        f=lambda c: np.c_[x0+((c[:,0,0]+.5)/2-1)*m,y1-((c[:,0,1]+.5)/2-1)*m]
        R=[regular(f(c),tol,snap)]; j=hi[0][k][2]
        if len(R[0])<3 or abs(shapely.Polygon(R[0]).area)<4: continue
        while j>=0:
            if len(con[j])>24:
                q=regular(f(con[j]),tol,snap)
                if len(q)>2 and shapely.Polygon(q).area>12: R.append(q)
            j=hi[0][j][0]
        p=shapely.Polygon(R[0],[r for r in R[1:]])
        if not p.is_valid: p=shapely.make_valid(p); p=max((g for g in getattr(p,'geoms',[p]) if g.geom_type=='Polygon'),key=lambda g:g.area,default=None)
        if p is not None and p.area>4: out.append(shapely.orient_polygons(p) if hasattr(shapely,'orient_polygons') else shapely.geometry.polygon.orient(p))
    return out
def earcut(p):
    R=[np.asarray(r.coords)[:-1] for r in [p.exterior,*p.interiors]]; v=np.concatenate(R); e=np.cumsum([len(r) for r in R]).astype('u4'); return R,ec.triangulate_float64(v,e).reshape(-1,3)
if __name__=='__main__':
    name=sys.argv[1]; t0=time.time(); d=np.load(S+name+'_r.npz'); L,g,fp,nd,v=(d[k] for k in ('L','g','fp','nd','v')); x0,y0,x1,y1,m=d['box']; H,W=L.shape
    B=pickle.load(open(S+'bld.pkl','rb')); area=shapely.area(B['g']); HS=set(np.load(S+'houses.npy')[:,8].astype(int).tolist()); G=np.load(S+'ground2.npy')
    gr=lambda x,y: float(G[min(max(int((3500-y)/2),0),5249),min(max(int((x+3500)/2),0),6349)])
    f=L.ravel()>0; l=L.ravel()[f]; n=L.max()+1; cnt=np.bincount(l,minlength=n); zz=g.ravel()[f].astype('f8'); mean=np.bincount(l,zz,n)/np.maximum(cnt,1); infp=np.bincount(l,fp.ravel()[f]>0,n)/np.maximum(cnt,1); ndv=np.bincount(l,nd.ravel()[f]>8,n)/np.maximum(cnt,1); mul=np.bincount(l,v.ravel()[f]>0,n)/np.maximum(cnt,1)
    ob=find_objects(L); med=np.zeros(n,'f4'); print('stats',time.time()-t0,flush=True); info={}
    for r in range(1,n):                                 # height and shape of every region
        s=ob[r-1]
        if s is None: continue
        k=L[s]==r; z=g[s][k]; med[r]=np.median(z); ids=fp[s][k]; ids=ids[ids>0]; bid=int(np.bincount(ids).argmax())-1 if len(ids)>len(z)*.3 else -1
        yy,xx=np.nonzero(k); A=np.c_[xx*m,yy*m,np.ones(len(xx))]
        if len(xx)>60000: q=slice(None,None,17)
        else: q=slice(None)
        c,*_=np.linalg.lstsq(A[q],z[q],rcond=None); res=np.abs(A[q]@c-z[q]); info[r]=(bid,float(np.hypot(c[0],c[1])),float(np.percentile(res,85)),float(np.percentile(np.abs(z-med[r]),85)))
    fl=med[L]; print('fit',time.time()-t0,flush=True); out=[]; fields=[]
    for r in range(1,n):
        if r not in info: continue
        bid,sl,res,dev=info[r]; a=cnt[r]*m*m
        house=bid in HS
        if house: continue
        s=ob[r-1]; w,hh=(s[1].stop-s[1].start)*m,(s[0].stop-s[0].start)*m
        if bid<0:
            if a<50 or ndv[r]>.25 or mul[r]>.45 or (a/(w*hh)<.25 and a<150): continue
            if med[r]>14 and a<120: continue            # sign boards come as their own list
        elif a<9 or (ndv[r]>.6 and a<150): continue
        y,x=max(s[0].start-3,0),max(s[1].start-3,0); sl2=(slice(y,min(s[0].stop+3,H)),slice(x,min(s[1].stop+3,W))); k=(L[sl2]==r).astype('u1'); k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,np.ones((3,3),'u1')); grow=(cv2.dilate(k,np.ones((5,5),'u1'))>0)&(fl[sl2]>med[r]+.2); kk=(k>0)|grow
        curved=((dev>1.2 and a>60) or (sl>.13 and a>70 and dev>.7)) if med[r]<24 else (dev>9 and sl>.25 and a>400); kk=kk.astype('u1'); nb=(cv2.dilate(k,np.ones((5,5),'u1'))>0)&(k==0); low=fl[sl2][nb]; low=low[low<med[r]-.3]; base=0. if not len(low) else (0. if np.mean(low<2.2)>.02 else max(float(np.percentile(low,3))-1.,0.))
        tol=.75 if a>60 else .5
        if curved and med[r]<24:                         # flat in truth, only trees and gaps at the edge bent the scan: straight walls and one level
            zz=g[s][L[s]==r]; q0,q2=np.percentile(zz,(25,75))
            if q2-q0<.7 and (np.abs(zz-med[r])<.8).mean()>.72:
                curved=False; e=lambda w: cv2.getStructuringElement(cv2.MORPH_RECT,(int(w/m)|1,)*2); o=cv2.morphologyEx(cv2.copyMakeBorder(kk,12,12,12,12,cv2.BORDER_CONSTANT),cv2.MORPH_CLOSE,e(3.5)); o=cv2.morphologyEx(o,cv2.MORPH_OPEN,e(4.))[12:-12,12:-12]
                if o.sum()>.8*kk.sum(): kk=o; tol=1.5
        for p in rings(kk,x0+x*m,y1-y*m,m,tol,True):
            c=p.representative_point(); R,T=earcut(p); 
            if not len(T): continue
            q=dict(R=R,T=T,h=float(med[r]),base=base,g=gr(c.x,c.y),bid=bid,a=float(p.area),kind=1 if curved else 0)
            if curved:                                   # keep the real surface, one sample a metre
                bx=p.bounds; gx=np.arange(bx[0],bx[2]+1,1.); gy=np.arange(bx[1],bx[3]+1,1.); mz=np.where(k>0,g[sl2],np.nan); kn=np.isnan(mz); w1=cv2.GaussianBlur((~kn).astype('f4'),(5,5),0); mz=cv2.GaussianBlur(np.nan_to_num(mz),(5,5),0)/np.maximum(w1,1e-3); mz[w1<1e-3]=med[r]; mx,my=np.meshgrid(((gx-x0)/m-x-.5).astype('f4'),((y1-gy)/m-y-.5).astype('f4')); q['Z']=cv2.remap(mz.astype('f4'),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype('f4'); q['o']=(bx[0],bx[1])
            out.append(q)
    # sign boards: narrow, high, alone
    sg=[]
    for r in range(1,n):
        if r in info and info[r][0]<0 and med[r]>9 and cnt[r]*m*m<120 and ndv[r]<.25 and mul[r]<.6:
            yy,xx=np.nonzero(L[ob[r-1]]==r); P=np.c_[xx*m,-yy*m]; c=P.mean(0); u,sv,vt=np.linalg.svd(P-c,full_matrices=False); e=np.abs((P-c)@vt.T).max(0)*2
            if e[0]>4 and e[1]<e[0]*.55: sg.append((x0+ob[r-1][1].start*m+c[0],y1-ob[r-1][0].start*m+c[1],math.atan2(vt[0][1],vt[0][0]),e[0],med[r]))
    pickle.dump(dict(P=out,signs=sg),open(S+name+'_poly.pkl','wb')); print(name,len(out),'prisms',sum(q['kind'] for q in out),'curved',sum(len(r) for q in out for r in q['R']),'corners',len(sg),'signs',time.time()-t0)
    if name=='strip':
        im=np.zeros((1600,1600,3),'u1'); f=lambda R:(((R-[5300,-3300])*[1,-1])/1200*1600*16).astype(np.int32)
        for q in sorted(out,key=lambda q:q['h']):
            k=int(min(60+q['h']*1.2,255)); cv2.fillPoly(im,[f(r) for r in q['R']],(k,k,90 if q['kind']==0 else 255),shift=4,lineType=cv2.LINE_AA); cv2.polylines(im,[f(r) for r in q['R']],True,(0,0,0),1,cv2.LINE_AA,4)
        cv2.imwrite(S+'look_outline_p.png',im)
