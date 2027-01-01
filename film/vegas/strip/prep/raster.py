# ground (2 m) and height above ground (h) grids
import os; WORK=os.environ.get('ONE_PETAL_WORK','work')+'/'
import numpy as np,cv2,sys,time
S=WORK; BASE=722.46
def fill(a,w):
    """pull and push: holes take the mean of what lies round them"""
    A=[(a*w).astype('f4')]; Wt=[w.astype('f4')]
    while min(A[-1].shape)>2: A.append(cv2.resize(A[-1],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)); Wt.append(cv2.resize(Wt[-1],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))
    r=A[-1]/np.maximum(Wt[-1],1e-6)
    for x,q in zip(A[-2::-1],Wt[-2::-1]): u=cv2.resize(r,(x.shape[1],x.shape[0]),interpolation=cv2.INTER_LINEAR); k=np.clip(q*4,0,1); r=np.where(q>0,x/np.maximum(q,1e-6),u)*k+u*(1-k)
    return r
if __name__=='__main__':
    t0=time.time(); d=np.load(S+'lid1m.npz'); g=d['g'][:10500,:12700]; bad=g>=2**30-1; g2=g.astype('f4')/100-BASE; g2[bad]=0; w=(~bad).astype('f4')
    n=lambda a:a.reshape(5250,2,6350,2).sum((1,3)); G=n(g2*w)/np.maximum(n(w),1); W=np.minimum(n(w),1)
    G=fill(G,W); 
    # a ground return far below its surroundings is an error
    m=cv2.medianBlur(G,5); o=np.abs(G-m)>3; W[o]=0; G=fill(G,W); np.save(S+'ground2.npy',G.astype('f4')); print('ground',G.min(),G.max(),time.time()-t0)
    for name in ('lid1m','strip','sahara'):
        d=np.load(S+name+'.npz'); x0,y0,x1,y1,m=d['box']; top=d['top']; H,Wd=top.shape
        X=((np.arange(Wd)+.5)*m+x0+3500)/2-.5; Y=(3500-y1+(np.arange(H)+.5)*m)/2-.5; h=np.empty((H,Wd),'f2'); mis=top<=-31000
        for j in range(0,H,1000):
            yy=Y[j:j+1000]; gr=cv2.remap(G,np.repeat(X[None].astype('f4'),len(yy),0),np.repeat(yy[:,None].astype('f4'),Wd,1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); q=top[j:j+1000].astype('f4')/100-BASE-gr; q[mis[j:j+1000]]=np.nan; h[j:j+1000]=q
        np.save(S+name+'_h.npy',h); np.save(S+name+'_v.npy',d['v']); print(name,h.shape,mis.mean(),time.time()-t0,flush=True)
