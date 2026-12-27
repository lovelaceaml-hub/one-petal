"""Geometry helpers for the mapped blocks and the finer street dressing."""
import numpy as np

STONE,WALL,ROOF,GROUND,WATER,LEAF,BARK,STEEL,GLOW,GLASS,PANEL,ROAD,MARK,MARBLE,CURTAIN,DECO,CEILING,TILE,SHRUB,CAR,GLAZING,CROWN,COPPER=range(23)
ORIGIN=np.array([5900.,-3600.,-80.],dtype='f4')
WARM=(1.,.585,.245)
GOLD=(1.,.49,.12)
WHITE=(1.,.82,.59)
ICE=(.35,.77,1.)
PINK=(1.,.064,.28)
MINT=(.05,.73,.68)
SKY=(.19,.37,1.)
PALETTE=np.array([WARM,GOLD,WHITE,ICE,PINK,MINT,SKY])
UNIT=np.array([0.,0.,1.])
PATCH=np.array([[0,1,2],[0,2,3]])
UV=np.float32([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])

def vec(d):
    return np.asarray(d,dtype='f4')

def norm(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),.00001)

def xyz(xy,z):
    return np.concatenate([xy,np.broadcast_to(z,xy.shape[:-1])[...,None]],-1)

def line(a,b,n=2):
    return np.linspace(a,b,n)

def rotate(a):
    return np.array([np.cos(a),np.sin(a),0.])

def xmul(a,d):
    return np.asarray(a)[...,None]*np.asarray(d)

def intens(c,s):
    return np.asarray(c)*np.asarray(s)[...,None]

def matrix(a):
    return np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])

class City:
    """Triangular surfaces use independent material slots and local texture units."""
    def __init__(self,directory):
        self.dir=directory
        self.output=open(directory/'mesh.bin','wb')
        self.pending=[];self.count=0
        self.lamps=[];self.trees=[]
    def flush(self):
        if self.pending:
            np.concatenate(self.pending).astype('f4').tofile(self.output)
            self.pending=[]
    def end(self):
        self.flush()
        self.output.close()
        a=np.concatenate(self.lamps).astype('f4');a[:,:3]-=ORIGIN
        a.tofile(self.dir/'lights.bin')
        t=np.concatenate(self.trees).astype('f4');t[:,:3]-=ORIGIN
        t.tofile(self.dir/'trees.bin')
        print(self.count,'triangles,',len(a),'lamps,',len(t),'trees',flush=True)
    def add(self,v,kind,c,uv=None,opt=(0,0,0,0)):
        p=vec(v)
        if not p.size:return
        p=p.reshape(-1,p.shape[-2],3)
        n,q,_=p.shape
        if uv is None:uv=UV[:q]
        uv=np.broadcast_to(uv,(n,q,2))
        mat=np.empty((n,8),'f4')
        mat[:,0]=kind;mat[:,1:4]=c;mat[:,4:]=opt
        if q==4:
            p=p[:,PATCH].reshape(-1,3,3)
            uv=uv[:,PATCH].reshape(-1,3,2)
            mat=np.repeat(mat,2,axis=0)
        assert p.shape[1]==3
        self.count+=len(p)
        self.pending.append(np.column_stack(((p-ORIGIN).reshape(-1,9),uv.reshape(-1,6),mat)).astype('f4'))
        if len(self.pending)>480 or n>7000:self.flush()
    def point(self,p,c,power=1.,spread=0.):
        p=vec(p).reshape(-1,3)
        if not len(p):return
        l=np.empty((len(p),8),'f4')
        l[:,:3]=p;l[:,3:6]=c;l[:,6]=power;l[:,7]=spread
        self.lamps.append(l)
    def tree(self,p,scale,k,theta):
        ps=vec(p).reshape(-1,3)
        if not len(ps):return
        l=np.empty((len(ps),8),'f4')
        l[:,:3]=ps;l[:,3:6]=scale;l[:,6]=k;l[:,7]=theta
        self.trees.append(l)
    def block(self,center,side,z,kind,c,angle=0.,opt=(0,0,0,0)):
        p=vec(center).reshape(-1,3)
        ex=np.broadcast_to(np.asarray(side), (len(p),2))[:,0:1]*.5
        ey=np.broadcast_to(np.asarray(side), (len(p),2))[:,1:2]*.5
        a=np.broadcast_to(angle,(len(p),))
        r=np.c_[np.cos(a),np.sin(a),a*0]
        s=np.c_[-np.sin(a),np.cos(a),a*0]
        height=xmul(np.broadcast_to(z,(len(p),)),UNIT)
        d=np.stack([p-ex*r-ey*s,p+ex*r-ey*s,p+ex*r+ey*s,p-ex*r+ey*s],1)
        t=d+height[:,None,:]
        for j in range(4):
            h=(j+1)%4
            self.add(np.stack([d[:,j],d[:,h],t[:,h],t[:,j]],1),kind,c,opt=opt)
        self.add(t,kind,c,opt=opt)
        self.add(d[:,::-1],kind,c,opt=opt)
    def pipes(self,p,q,r,kind,c,k=6,opt=(0.,0.,0.,0.),top=None):
        p,q=(vec(u).reshape(-1,3) for u in (p,q))
        if not len(p):return
        u=norm(q-p)
        s=norm(np.cross(u,np.where((np.abs(u[:,2])<.9)[:,None],UNIT,[1.,0.,0.])))
        t=np.cross(u,s)
        a=np.arange(k)*np.pi*(2./k)
        v=s[:,None]*np.cos(a)[None,:,None]+t[:,None]*np.sin(a)[None,:,None]
        v0=p[:,None,:]+v*np.broadcast_to(r,(len(p),))[:,None,None]
        v1=q[:,None,:]+v*np.broadcast_to(r if top is None else top,(len(q),))[:,None,None]
        for j in range(k):
            i=(j+1)%k
            self.add(np.stack([v0[:,j],v0[:,i],v1[:,i],v1[:,j]],1),kind,c,opt=opt)
    def path(self,p,r,kind,c,k=6,opt=(0.,0.,0.,0.)):
        self.pipes(p[:-1],p[1:],r,kind,c,k,opt)
    def tapestry(self,cx,a,w,h,id,scale=1.,bend=0.,parts=1):
        n=rotate(a); b=rotate(a+np.pi/2); x=np.linspace(-.5,.5,parts+1)
        ctr=cx+xmul(x*w,n)+xmul(bend*x*x,b)
        aa=ctr[:-1];bb=ctr[1:]
        v=np.stack([aa+UNIT*h*.5,bb+UNIT*h*.5,bb-UNIT*h*.5,aa-UNIT*h*.5],1)
        uv=np.repeat(UV[None],len(aa),0)
        uv[:,:,0]=uv[:,:,0]/parts+.5+x[:-1,None]
        self.add(v,PANEL,[scale]*3,uv,opt=(id,w,h,0.))
        return ctr
