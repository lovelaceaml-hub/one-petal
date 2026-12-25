"""Star clouds and dust round the Sun from the Hubble mosaic of Messier 33 (heic1901a, CC BY 4.0). data/mwsun.u8: 11456 x 6448 x 3 bytes with smaller copies, .51 parsec per pixel; light over its own 600 parsec mean, coded 255*sqrt(ratio/24)"""
import os; os.environ['OPENCV_IO_MAX_IMAGE_PIXELS']='2000000000'; import cv2,numpy as np,time; from geo import *; cv2.setNumThreads(int(os.environ.get('NT','2'))); t0=time.time()
B=cv2.imread(DL+'gal/heic1901a_full.jpg',cv2.IMREAD_REDUCED_COLOR_2); w,h=11456,6448; B=cv2.resize(B,(w,h),interpolation=cv2.INTER_AREA)
def cover(B):
    """stars of our own Galaxy in front of Messier 33: burnt out discs with four slanting rays from the telescope. Only what shows such rays is covered, so its clusters and glowing clouds stay.
    The light under a star comes from outside its glow, the stars from a clean field beside it"""
    X=cv2.medianBlur(B.max(-1),7); G=cv2.medianBlur(B[...,1],7); m=((X>222)&(G>105)).astype(np.uint8); del G,X; n,_,st,ce=cv2.connectedComponentsWithStats(m); busy=cv2.dilate(m,np.ones((25,25),np.uint8)); found=[]; ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); H,W=m.shape; M=cv2.GaussianBlur(B[...,2].astype(np.float32),(0,0),.8); th=np.radians(np.arange(0,360,2))
    def rays(x,y,r):       # brightness round the star, folded four times: how far the four rays stand out, and at which angle
        e=(1.15*r+np.arange(4,20))[:,None]; P=cv2.remap(M,(x+e*np.cos(th)).astype(np.float32),(y+e*np.sin(th)).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); P=np.clip(P-np.median(P,1,keepdims=True),-60,60); A=P.mean(0).reshape(4,45); A=np.maximum(A,np.maximum(np.roll(A,1,1),np.roll(A,-1,1))); z=np.sort(A,0)[1:].mean(0)*.5+A.min(0)*.5; k=int(np.argmax(z)); return z[k],k*2,x,y
    for i in range(1,n):
        a=st[i,4]; x,y=ce[i]; r=np.sqrt(a/np.pi)
        if a<9 or a>9000: continue
        z,t,x,y=max(rays(x+dx,y+dy,r) for dx in(-2,0,2) for dy in(-2,0,2)) if r>4 else rays(x,y,r)
        c=B[max(0,int(y)-60):int(y)+60,max(0,int(x)-60):int(x)+60].reshape(-1,3).mean(0)
        if 45<=t<=55 and z>(20 if r<9 else 28) and c[0]-c[2]<35: found.append((x,y,r))         # a glowing blue cloud is no place to look for rays
    found.sort(key=lambda f:-f[2]); del M; c5,s5=np.cos(np.radians(50)),np.sin(np.radians(50))
    print('foreground stars',len(found),'of',n-1,'bright spots',flush=True)
    for x,y,r in found:
        q=1.8*r+8; R0=2.1*q; ln=q+8.5*r+18; e=int(max(R0*1.5,ln)+24); x0,x1,y0,y1=max(0,int(x)-e),min(W,int(x)+e),max(0,int(y)-e),min(H,int(y)+e); d=B[y0:y1,x0:x1].astype(np.float32); yy,xx=np.mgrid[y0:y1,x0:x1].astype(np.float32); u,v=np.abs((xx-x)*c5+(yy-y)*s5),np.abs((xx-x)*s5-(yy-y)*c5); wd=np.minimum(u,v); le=np.maximum(u,v); rr=np.hypot(xx-x,yy-y); hw=3.5+.30*r
        hole=np.maximum(ss((R0-rr)/(.12*R0)+1),ss((hw+3-wd)/3)*ss((ln+6-le)/6)); mk=np.maximum(ss((R0*1.02-rr)/(.5*R0)),ss((hw+2-wd)/3)*ss((ln-le)/8)); K=1-hole; low=None
        for sg in(q*1.6,q*.7,q*.32): kk=cv2.GaussianBlur(K,(0,0),sg)[...,None]; b=cv2.GaussianBlur(d*K[...,None],(0,0),sg)/np.maximum(kk,1e-4); low=b if low is None else low+(b-low)*ss((kk-.06)/.34)
        best=None; h_,w_=y1-y0,x1-x0
        for k in range(24):
            t=k*2.399; g=e*(2.1+.13*k); a,b=int(x0+g*np.cos(t)),int(y0+g*np.sin(t))
            if a<0 or b<0 or a+w_>W or b+h_>H: continue
            z=busy[b:b+h_:3,a:a+w_:3].mean()*4+abs(B[b:b+h_:6,a:a+w_:6].astype(np.float32).mean((0,1))-low.mean((0,1))).mean()/40+.01*k
            if best is None or z<best[0]: best=(z,a,b)
        if best is None: continue
        _,a,b=best; f=B[b:b+h_,a:a+w_].astype(np.float32); fl=cv2.GaussianBlur(f,(0,0),q*.6); f=np.maximum(f,0)*np.clip(low/np.maximum(fl,2),.45,2.2); mk=mk[...,None]; B[y0:y1,x0:x1]=np.clip(d*(1-mk)+f*mk+.5,0,255).astype(np.uint8)
    return B
B=cover(B)[...,::-1]; TB=np.arange(256)/255.; TB=np.where(TB<=.04045,TB/12.92,((TB+.055)/1.055)**2.4); TB=(-np.log(1-TB*.955)).astype(np.float32); print('read %.0f s'%(time.time()-t0),flush=True)
q=np.empty((h//16,w//16,3),np.float32)
for r in range(0,h//16): q[r]=TB[B[r*16:r*16+16]].reshape(16,w//16,16,3).mean((0,2))
s=600/.51/16; m=np.stack([cv2.GaussianBlur(np.minimum(q[...,c],np.percentile(q[...,c],99)),(0,0),s,borderType=cv2.BORDER_REFLECT) for c in range(3)],-1); sk=np.percentile(q,.5,axis=(0,1))*.75; print('sky',sk,'mean',m.mean((0,1))); m=np.maximum(m-sk,1e-4)
lev=[np.empty((h,w,3),np.uint8)]; a=np.empty((h//2,w//2,3),np.float32)
for r in range(0,h,496):
    n=min(496,h-r); y=(np.arange(r,r+n)+.5)/16-.5; x=(np.arange(w)+.5)/16-.5; X,Y=np.meshgrid(x.astype(np.float32),y.astype(np.float32)); M=cv2.remap(m,X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); v=np.maximum(TB[B[r:r+n]]-sk,0)/M; l=v.mean(-1,keepdims=True); v=l+(v-l)*.62; lev[0][r:r+n]=np.clip(255*np.sqrt(v/24)+np.random.default_rng(r).random(v.shape),0,255).astype(np.uint8); a[r//2:(r+n)//2]=v.reshape(n//2,2,w//2,2,3).mean((1,3))
f=open(DATA+'mwsun.u8','wb'); f.write(lev[0].tobytes()); k=1
while k<=6: f.write(np.clip(255*np.sqrt(a/24)+.5,0,255).astype(np.uint8).tobytes()); hh,ww=a.shape[0]//2*2,a.shape[1]//2*2; a=a[:hh,:ww].reshape(hh//2,2,ww//2,2,3).mean((1,3)); k+=1; print('level',k,a.shape)
print('done %.0f s'%(time.time()-t0))
