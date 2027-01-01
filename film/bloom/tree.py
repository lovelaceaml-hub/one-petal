"""A grown Somei-yoshino: branches that reach for light and never cross, real taper, spur shoots, and flower balls on all the young wood. Metres, foot of the trunk at 0,0,0."""
import math, os, hashlib, numpy as np
from scipy.spatial import cKDTree
from flora import norm, frame_from, rotz, noise2, tube, sstep
def envelope(P,sd):
    """Crown: wide, low, lumpy, open underneath. Positive inside."""
    c=np.array([.2,1.1,5.6]); q=(P-c)/np.array([6.1,5.5,4.9]); q[:,2]=np.where(P[:,2]<c[2],(P[:,2]-c[2])/3.6,q[:,2]); r=np.linalg.norm(q,axis=1); d=q/np.maximum(r,1e-9)[:,None]; l=.16*noise2(d[:,0]*2.3+sd,d[:,1]*2.3+d[:,2]*1.7,sd)+.10*noise2(d[:,0]*5+sd,d[:,1]*5+d[:,2]*4,sd+1); under=2.1+1.1*np.exp(-(np.hypot(P[:,0],P[:,1])/2.6)**2); return np.minimum(1+l-r,(P[:,2]-under)*.5)
def skeleton(seed=4,extra=None,step=.15,nat=4600,infl=2.2,kill=.47):
    r=np.random.default_rng(seed); A=[]
    while sum(map(len,A))<nat: P=r.uniform([-7.5,-6,1.8],[7.8,8,11.4],(6000,3)); e=envelope(P,seed); k=(e>0)&(r.random(6000)<np.exp(-np.maximum(e,0)*2.6)*.92+.08); A.append(P[k])
    A=np.concatenate(A)[:nat]
    if extra is not None: A=np.concatenate([A,extra])
    P=[np.array([0,0,-.25])]; par=[-1]; dr=[np.array([0,0,1.])]
    for z,x,y in ((.0,0,0),(.30,.02,.01),(.60,.035,.04),(.90,.02,.075),(1.20,-.03,.085),(1.50,-.075,.06),(1.78,-.085,.02),(2.02,-.06,-.02),(2.24,-.025,-.03)): P.append(np.array([x,y,z])); par.append(len(P)-2); dr.append(np.array([0,0,1.]))
    top=len(P)-1; a0=r.uniform(0,6.28)
    def limb(pi,az,el,L,split):
        """A thick limb: it leaves at an angle, bends in kinks where side limbs were lost, and forks again."""
        q=P[pi].copy(); m=int(L/step); k=r.integers(2,5)
        for j in range(m):
            if j==k: az+=r.normal(0,.34); el+=r.normal(.02,.20); k+=int(r.integers(2,5))
            el=min(max(el,.12),1.25); d=np.array([math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el)]); q=q+d*step; P.append(q.copy()); par.append(pi); dr.append(d); pi=len(P)-1
        if split:
            for sg in (-1,1): limb(pi,az+sg*r.uniform(.32,.62),el+r.normal(-.05,.14),r.uniform(.6,1.2),split-1)
    limb(top-2,a0,math.radians(34),1.5,1)                    # one low limb, then three from the head of a clear trunk
    for i in range(3): limb(top-(i==1),a0+2*math.pi*(i+1)/4+r.normal(0,.2),math.radians(r.uniform(38,60)),r.uniform(.9,1.5),1+(i==1))
    alive=np.ones(len(A),bool)
    for it in range(170):
        N=np.array(P); kd=cKDTree(N); ia=np.where(alive)[0]
        if len(ia)<20: break
        d,i=kd.query(A[ia],distance_upper_bound=infl); ok=np.isfinite(d)
        if not ok.any(): break
        ia=ia[ok]; i=i[ok]; v=norm(A[ia]-N[i]); S=np.zeros((len(P),3)); np.add.at(S,i,v); g=np.unique(i); nd=norm(norm(S[g])+.55*np.array(dr)[g]+r.normal(0,.24,(len(g),3))+np.array([0,0,.02])); newp=N[g]+nd*step
        dd,_=kd.query(newp); k=dd>step*.42
        if not k.any(): break
        for a_,b_,c_ in zip(g[k],newp[k],nd[k]): P.append(b_); par.append(int(a_)); dr.append(c_)
        d2,_=cKDTree(newp[k]).query(A[ia],distance_upper_bound=kill); alive[ia[np.isfinite(d2)]]=False
    P=np.array(P); par=np.array(par); n=len(P); J=r.normal(0,.030,(n,3)); J[:9]=0; J=np.where((par>=0)[:,None],.7*J+.3*J[np.maximum(par,0)],J); P=P+J; ex=2.35;            # wood is never straight: small angular bends at every few hands
    w=np.zeros(n); rt=.0026; kids=[[] for _ in range(n)]
    for i in range(1,n): kids[par[i]].append(i)
    for i in range(n-1,-1,-1): w[i]=(sum(w[j] for j in kids[i]) if kids[i] else rt**ex)+(.00085**ex if w[i]>=0 else 0)
    R=w**(1/ex); tr=.225; f=np.log(tr/rt)/np.log(R[1]/rt); R=rt*(R/rt)**f; return P,par,kids,R
def chains(P,kids,R):
    """Follows the thickest child, so every branch is one smooth line."""
    out=[]; st=[(0,-1)]
    while st:
        i,p=st.pop(); c=[] if p<0 else [p]; c.append(i)
        while kids[i]:
            k=sorted(kids[i],key=lambda j:-R[j]); st+= [(j,i) for j in k[1:]]; i=k[0]; c.append(i)
        out.append((c,p>=0))
    return out
def smooth_line(P,R,m,r,gn):
    """Catmull Rom through the points, m steps each, with small knots and bends."""
    n=len(P); Q=np.concatenate([2*P[:1]-P[1:2],P,2*P[-1:]-P[-2:-1]]); t=np.arange(m)/m; o=[];rr=[]
    for i in range(n-1): a,b,c,d=Q[i:i+4]; T=t[:,None]; o.append(.5*(2*b+(c-a)*T+(2*a-5*b+4*c-d)*T**2+(3*b-a-3*c+d)*T**3)); rr.append(R[i]*(1-t)+R[i+1]*t)
    C=np.concatenate(o+[P[-1:]]); rr=np.concatenate(rr+[R[-1:]]); k=len(C); w=np.stack([np.interp(np.arange(k),np.arange(k//4+3)*4.,r.normal(0,1,k//4+3)) for _ in range(3)],1); e=np.minimum(np.arange(k),4)/4.; return C+w*(gn*np.minimum(rr,.050)*e)[:,None],rr
def grow(seed=4,hero=None,extra=None,density=1.):
    """Everything about the tree as plain arrays: wood lines and flower places."""
    r=np.random.default_rng(seed+50); P,par,kids,R=skeleton(seed,extra); W=[];pl=[]; young=.0135
    def spurs(C,Rr,t0=.0,gap=.072):
        s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); L=s[-1]; q=t0+r.uniform(.01,.04); a=r.uniform(0,6.28); Tn=norm(np.gradient(C,axis=0))
        while q<L:
            c=np.array([np.interp(q,s,C[:,j]) for j in range(3)]); t=norm(np.array([np.interp(q,s,Tn[:,j]) for j in range(3)])); rr=np.interp(q,s,Rr); a+=2.39996+r.normal(0,.3); F=frame_from(t); o=F[:,0]*math.cos(a)+F[:,1]*math.sin(a); o=norm(o+.35*t+np.array([0,0,.28]))
            if r.random()<density*(.93 if rr<young*.75 else .80):
                e=min(1.,(L-q)/.25); pl.append((c,o,t,rr,e)); b=np.cross(t,o)              # older spurs carry two to four umbels, which makes the round flower balls of a full bloom
                for g_,pr in ((1.15,.70),(-1.25,.52),(2.4,.34),(-2.5,.18)):
                    if e>.30 and r.random()<pr: a2=g_+r.normal(0,.2); pl.append((c+t*r.normal(0,.006),norm(o*math.cos(a2)+b*math.sin(a2)+t*r.normal(.1,.35)),t,rr,e))
            q+=gap*r.uniform(.65,1.75)*(1. if r.random()<.86 else 2.2)          # bare stretches between the spurs
        pl.append((C[-1],Tn[-1],Tn[-1],Rr[-1],0.))
    def twig(c,d,L,r0,depth):
        n=max(4,int(L/.040)); C=[c]; d=norm(d); 
        for i in range(n): d=norm(d+r.normal(0,.125,3)+np.array([0,0,.035*(1-2.2*i/n)])); C.append(C[-1]+d*L/n)
        C=np.array(C); Rr=np.linspace(r0,.00125,n+1); C,Rr=smooth_line(C,Rr,2,r,.6); W.append((C,Rr,2)); spurs(C,Rr,.02)
        if depth and L>.22:
            for q in np.arange(.18,.92,.16):
                if r.random()<.70: i=int(q*(len(C)-1)); t=norm(C[i+1]-C[i-1]); F=frame_from(t); a=r.uniform(0,6.28); twig(C[i],t*.55+(F[:,0]*math.cos(a)+F[:,1]*math.sin(a))*.8+np.array([0,0,.12]),L*r.uniform(.28,.55),Rr[i]*.62,0)
    for c,side in chains(P,kids,R):
        C=P[c]; Rr=R[c].copy(); 
        if side: Rr[0]=min(Rr[0],Rr[1]*1.25)
        if len(c)<2: continue
        Q,rr=smooth_line(C,Rr,3 if Rr[-1]<.05 else 4,r,.42)
        if side: s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]); rr=rr*(1+.55*np.exp(-np.maximum(s-R[c[0]]*.7,0)/(1.6*rr[0]+1e-4)))
        W.append((Q,rr,0)); y=np.where(rr<young)[0]
        if len(y)>3: spurs(Q[y[0]:],rr[y[0]:])
        for i in range(2,len(Q)-1,2): # year old shoots from the thinner limbs
            if rr[i]<.024 and r.random()<.62*density**.3: t=norm(Q[i+1]-Q[i-1]); F=frame_from(t); a=r.uniform(0,6.28); twig(Q[i],t*.55+(F[:,0]*math.cos(a)+F[:,1]*math.sin(a))*.85+np.array([0,0,.22]),r.uniform(.14,.62),min(rr[i]*.62,.0042),1)
        if rr[-1]<.006: t=norm(Q[-1]-Q[-3]); twig(Q[-1],t,r.uniform(.15,.5),rr[-1]*.9,1)
    pl_=dict(c=np.array([p[0] for p in pl]),o=np.array([p[1] for p in pl]),t=np.array([p[2] for p in pl]),r=np.array([p[3] for p in pl]),e=np.array([p[4] for p in pl])); return W,pl_
if __name__=='__main__':
    import time; t=time.time(); W,p=grow(4); print('%.1f s'%(time.time()-t),len(W),'lines',sum(np.linalg.norm(np.diff(w[0],axis=0),axis=1).sum() for w in W),'m',len(p['c']),'spurs',max(w[1].max() for w in W))
    from PIL import Image,ImageDraw
    im=Image.new('RGB',(1500,1000),'white'); d=ImageDraw.Draw(im); 
    for v,(ox) in ((0,375),(1,1125)):
        for C,R,_ in sorted(W,key=lambda w:-w[1].max()): q=[(ox+(c[v])*55,900-c[2]*75*55/75) for c in C]; d.line(q,fill=(60,40,40),width=max(1,int(R.mean()*110)))
    im.save('../tr.png')
