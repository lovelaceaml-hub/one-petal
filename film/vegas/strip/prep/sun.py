# where the photograph has shadows
import numpy as np,numba as nb,cv2,math; from common import *
@nb.njit(parallel=True,fastmath=True)
def shadow(h,az,el,m,far):
    H,W=h.shape; o=np.zeros((H,W),nb.uint8); dx=math.sin(az); dy=-math.cos(az); t=math.tan(el)*m
    for j in nb.prange(H):
        for i in range(W):
            z=h[j,i]; k=1.
            while k<far:
                x=int(i+dx*k+.5); y=int(j+dy*k+.5)
                if x<0 or y<0 or x>=W or y>=H: break
                if h[y,x]>z+t*k+.4: o[j,i]=1; break
                k+=1.
    return o
if __name__=='__main__':
    d=np.load(S+'lid1m_h.npy',mmap_mode='r'); x,y=4200,-4800; i,j=x+3500,3500-y-3000
    h=np.nan_to_num(np.asarray(d[j:j+3000,i:i+2400],'f4')); h=h.reshape(1500,2,1200,2).max((1,3))
    n=np.load(S+'naip06.npy',mmap_mode='r'); J,I=int(j/.6),int(i/.6); g=cv2.resize(np.asarray(n[1,J:J+5000,I:I+4000]),(1200,1500),interpolation=cv2.INTER_AREA).astype('f4'); lg=np.log(g+4); 
    best=[]
    for az in range(90,271,10):
        for el in (50,57,64,71,78):
            s=shadow(h,math.radians(az),math.radians(el),2.,90); q=(h<1.5); a=lg[q&(s==1)].mean(); b=lg[q&(s==0)].mean(); w=(q&(s==1)).mean(); best.append((-(b-a)*math.sqrt(w),az,el,b-a))
    best.sort(); print(best[:6]); _,A,E,_=best[0]; b2=[]
    for az in range(A-8,A+9,2):
        for el in range(E-6,E+7,2):
            s=shadow(h,math.radians(az),math.radians(el),2.,90); q=(h<1.5); w=(q&(s==1)).mean(); a=lg[q&(s==1)].mean(); b=lg[q&(s==0)].mean(); b2.append((-(b-a)*math.sqrt(w),az,el,b-a))
    b2.sort(); print(b2[:5])
