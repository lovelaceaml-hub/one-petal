# block walls between the yards, found as thin raised lines in the half metre lidar grid
import numpy as np,cv2,sys,time; from common import *
t=time.time(); out=[]
for name in ('sahara','strip'):
    d=np.load(S+name+'_r.npz'); x0,y0,x1,y1,m=d['box']; h=np.load(S+name+'_h.npy'); fp=d['fp']>0; nd=d['nd']; H,W=h.shape; h=np.nan_to_num(h.astype('f4'))
    k=((h>1.1)&(h<2.7)&(nd<16)&~(cv2.dilate(fp.astype('u1'),np.ones((3,3),'u1'))>0)).astype('u1'); blob=cv2.dilate(cv2.morphologyEx(k,cv2.MORPH_OPEN,np.ones((3,3),'u1')),np.ones((3,3),'u1')); veg=cv2.blur((h>2.9).astype('f4'),(5,5))>.3; k[(blob>0)|(veg&~fp)]=0
    for j in range(0,H,1000):
        for i in range(0,W,1000):
            q=k[j:j+1000,i:i+1000]
            if q.sum()<60: continue
            L=cv2.HoughLinesP(q*255,1,np.pi/360,16,minLineLength=16,maxLineGap=7)
            if L is None: continue
            use=q.copy(); L=L.reshape(-1,4); L=L[np.argsort(-np.hypot(L[:,2]-L[:,0],L[:,3]-L[:,1]))]
            for a,b,c,e in L:
                l=np.hypot(c-a,e-b); n=int(l)+1; X=np.linspace(a,c,n).round().astype(int); Y=np.linspace(b,e,n).round().astype(int); s=np.maximum.reduce([use[np.clip(Y+o,0,q.shape[0]-1),np.clip(X+p,0,q.shape[1]-1)] for o,p in((0,0),(1,0),(0,1),(-1,0),(0,-1))])
                if s.mean()<.55: continue
                cv2.line(use,(int(a),int(b)),(int(c),int(e)),0,3); z=h[j:j+1000,i:i+1000][Y,X]; z=z[(z>1.1)&(z<2.7)]; out.append((x0+(i+a+.5)*m,y1-(j+b+.5)*m,x0+(i+c+.5)*m,y1-(j+e+.5)*m,float(np.median(z)) if len(z) else 1.8))
    print(name,len(out),time.time()-t,flush=True)
o=np.array(out,'f4'); np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','yards.npz'),w=o); print(np.hypot(o[:,2]-o[:,0],o[:,3]-o[:,1]).sum()/1000,'km')
