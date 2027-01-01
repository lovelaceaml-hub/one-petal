"""Test bench for the petal's flight. bench.py FLIGHT.py OUTNAME [first last]  -> OUTNAME.mp4 (with sound), OUTNAME_sheet.jpg, OUTNAME_curves.png, numbers on screen
THE OWNER HAS ANSWERED (26 December, 00:03 UTC): 'Bold near and far'. So the change of distance is large and clearly seen: at least one real close pass by the lens and at least one moment far ahead and small. Bold, but still one soft flowing line. Between a calm flight and a bold one, take the bold one.
FLIGHT.py has state(t) -> dict: x, y = middle of the petal as a part of the frame; w = its width as a part of the frame width (real petal 13 mm, so w also says how far away it is);
 pan, tilt, roll = how the camera answers, in degrees (right, up, clockwise positive), on top of the finished camera path. All smooth functions of the film time t."""
import importlib.util, os, subprocess, sys
import numpy as np, cv2
H=os.path.dirname(os.path.abspath(__file__)); F_=os.path.dirname(os.path.dirname(H)); sys.path[:0]=[F_,F_+'/assemble',F_+'/bloom',H]
import spec, petal_motion as PM
q=importlib.util.spec_from_file_location('flight',sys.argv[1]); FL=importlib.util.module_from_spec(q); q.loader.exec_module(FL)
OUT=sys.argv[2]; A,B=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (672,817); Wd,Hd=960,540; ZOOM=1.07        # the preview shows 93 percent of the picture, so the camera has room to answer
u=np.linspace(-1,1,33); v=np.linspace(-1,1,25); U,V=np.meshgrid(u,v,indexing='ij'); half=5.3*np.sqrt(np.clip(1-((U-.12)/1.12)**2,0,1))*(.35+.65*np.clip((U+1)/1.1,0,1)**.7)
P=np.stack([U*6.5-1.0*(U>.8)*np.exp(-(V/.16)**2)*(U-.8)/.2,V*half,.25*V**2*half/5],-1).reshape(-1,3); foot=np.clip((-.35-U)/.65,0,1)**1.3
def light(bg):
    """Colour of the light from left, right, above, below and from the whole picture, taken from the picture itself (linear)."""
    a=(cv2.resize(bg,(32,18),interpolation=cv2.INTER_AREA).astype(np.float32)/255)**2.2; return a[:,:10].mean((0,1)),a[:,22:].mean((0,1)),a[:7].mean((0,1)),a[11:].mean((0,1)),a.mean((0,1))
def petal(img,t,s,bg):
    n=int(max(24,s['w']*Wd*1.7)); ss=2 if n<500 else 1; M=n*ss; k=s['w']*Wd*ss/13*1.0; c=.42*float(spec.smooth(t,11.4,14.5)); Q=PM.bend(P+np.array([0,0,1.])*(c*(.09*P[:,1]**2-.05*P[:,0]**2))[:,None],t)@PM.turn(t).T; Q=Q.reshape(33,25,3)
    zc=13/(s['w']*2*np.tan(np.radians(float(spec.hfov(t)))/2)); pr=Q[...,:2]*(zc/np.maximum(zc-Q[...,2:],zc*.25))          # near parts look larger when it is close
    L,R,T,D,Al=light(bg); N=np.cross(np.gradient(Q,axis=0),np.gradient(Q,axis=1)); N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-9; N=np.where(N[...,2:]<0,-N,N)
    e=(np.clip(-N[...,:1]*.5+.5,0,1)*L+np.clip(N[...,:1]*.5+.5,0,1)*R+np.clip(N[...,1:2]*.5+.5,0,1)*1.3*T+np.clip(-N[...,1:2]*.5+.5,0,1)*.8*D)/2.1+.55*Al
    base=np.array([.60,.62,.86])*(1-foot[...,None])+np.array([.30,.22,.72])*foot[...,None]; col=e*base*1.25                                                      # BGR
    X=np.stack([M/2+pr[...,0]*k,M/2-pr[...,1]*k],-1); q=np.stack([X[:-1,:-1],X[1:,:-1],X[1:,1:],X[:-1,1:]],2).reshape(-1,4,2); z=(Q[:-1,:-1,2]+Q[1:,1:,2]).ravel(); cc=((col[:-1,:-1]+col[1:,1:])/2).reshape(-1,3)
    im=np.zeros((M,M,4),np.float32)
    for i in np.argsort(z): cv2.fillConvexPoly(im,np.round(q[i]*16).astype(np.int32),(*cc[i].tolist(),1.),cv2.LINE_8,4)
    if ss>1: im=cv2.resize(im,(n,n),interpolation=cv2.INTER_AREA)
    near=max(0,s['w']-.20)*Wd*.05; im=cv2.GaussianBlur(im,(0,0),max(.4,near))                       # closer than about 5 cm the lens can no longer hold it sharp
    x0,y0=s['x']*Wd-n/2,s['y']*Hd-n/2; Mx=np.float32([[1,0,x0],[0,1,y0]]); im=cv2.warpAffine(im,Mx,(Wd,Hd),flags=cv2.INTER_LINEAR); lin=(img/255)**2.2; return np.clip(lin*(1-im[...,3:])+im[...,:3],0,1)**(1/2.2)*255
def camera(bg,t,s):
    f=(Wd/2)/np.tan(np.radians(float(spec.hfov(t)))/2); K=np.array([[f,0,Wd/2],[0,f,Hd/2],[0,0,1.]]); a,b,c=np.radians([s['pan'],s['tilt'],s['roll']])
    Ry=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]); Rx=np.array([[1,0,0],[0,np.cos(b),-np.sin(b)],[0,np.sin(b),np.cos(b)]]); Rz=np.array([[np.cos(c),-np.sin(c),0],[np.sin(c),np.cos(c),0],[0,0,1]])
    Kz=K.copy(); Kz[0,0]*=ZOOM; Kz[1,1]*=ZOOM; Hm=Kz@(Ry@Rx.T@Rz).T@np.linalg.inv(K); return cv2.warpPerspective(bg,Hm,(Wd,Hd),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),Hm
NOTE="THE OWNER HAS ANSWERED (26 December, 00:03 UTC): 'Bold near and far'. So the change of distance is large and clearly seen: at least one real close pass by the lens and at least one moment far ahead and small. Bold, but still one soft flowing line. Between a calm flight and a bold one, take the bold one."
Z=[]; edge=0
if __name__=='__main__':
    pipe=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','%dx%d'%(Wd,Hd),'-r','24','-i','-','-ss','%.4f'%(A/24),'-t','%.4f'%((B-A+1)/24),'-i',os.environ.get('MUSIC','film/music/score.wav'),'-map','0:v','-map','1:a','-shortest','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',OUT+'.mp4'],stdin=subprocess.PIPE); th=[]
    for f in range(A,B+1):
        t=f/24; s=FL.state(t); bg=cv2.imread(H+'/bg/%05d.jpg'%f); im,Hm=camera(bg,t,s); c=cv2.perspectiveTransform(np.float32([[[0,0],[Wd,0],[Wd,Hd],[0,Hd]]]),Hm)[0]; edge+=int(cv2.pointPolygonTest(c.reshape(-1,1,2),(0,0),False)<0 or cv2.pointPolygonTest(c.reshape(-1,1,2),(Wd-1,0),False)<0 or cv2.pointPolygonTest(c.reshape(-1,1,2),(0,Hd-1),False)<0 or cv2.pointPolygonTest(c.reshape(-1,1,2),(Wd-1,Hd-1),False)<0)
        n=1 if abs(s['w'])<.03 else 3; o=0
        for j in range(n): t1=t+((j+.5)/n-.5)*.5/24; o=o+petal(im.astype(np.float32),t1,FL.state(t1),im)/n
        o=np.clip(o,0,255).astype(np.uint8); pipe.stdin.write(o.tobytes()); Z.append([t]+[s[k] for k in ('x','y','w','pan','tilt','roll')])
        if (f-A)%6==0: g=cv2.resize(o,(480,270),interpolation=cv2.INTER_AREA); cv2.putText(g,'%.2f'%t,(6,18),0,.5,(255,255,255),1,cv2.LINE_AA); th.append(g)
    pipe.stdin.close(); pipe.wait()
    while len(th)%5: th.append(np.zeros_like(th[0]))
    cv2.imwrite(OUT+'_sheet.jpg',np.vstack([np.hstack(th[i:i+5]) for i in range(0,len(th),5)])); Z=np.array(Z); v=np.gradient(Z[:,1:4],1/24,axis=0); ac=np.gradient(v,1/24,axis=0); lw=np.log(Z[:,3]); 
    print(NOTE); print('width %.3f to %.3f, that is %.0f to %.0f cm from the lens'%(Z[:,3].min(),Z[:,3].max(),1.3/(Z[:,3].max()*1.4),1.3/(Z[:,3].min()*1.4))); print('x %.2f to %.2f, y %.2f to %.2f'%(Z[:,1].min(),Z[:,1].max(),Z[:,2].min(),Z[:,2].max())); print('speed over the picture: middle %.2f, most %.2f widths a second; hardest push %.1f widths/s2; distance changes by at most a factor %.2f in a second'%(np.median(np.hypot(v[:,0],v[:,1]*9/16)),np.hypot(v[:,0],v[:,1]*9/16).max(),np.hypot(ac[:,0],ac[:,1]*9/16).max(),np.exp(np.abs(np.gradient(lw,1/24)).max()))); print('camera answer: pan %.1f tilt %.1f roll %.1f degrees at most; pictures whose edge would show: %d'%(*np.abs(Z[:,4:]).max(0),edge))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; fig,ax=plt.subplots(3,1,figsize=(11,7),sharex=True); ax[0].plot(Z[:,0],Z[:,1],label='x'); ax[0].plot(Z[:,0],Z[:,2],label='y'); ax[0].legend(); ax[1].semilogy(Z[:,0],Z[:,3],label='width'); ax[1].legend(); [ax[2].plot(Z[:,0],Z[:,i],label=n) for i,n in ((4,'pan'),(5,'tilt'),(6,'roll'))]; ax[2].legend(); fig.tight_layout(); fig.savefig(OUT+'_curves.png',dpi=80)
