"""Everything alive in the first seconds of this section: the hero flower and its twig, the tree it grows on, the lawn, petals on the grass and in the air.
World origin = middle of the hero petal, metres. The foot of the hero tree is at TR."""
import bpy, math, os, time, numpy as np
from mathutils import Matrix
import ptex as T, flora as F, look as K, cherry as CH, near as NR
from near import RT,UP,NN,w
TR=np.array([.25,4.45,-5.]); TROT=2.35                  # where the hero tree stands and how it is turned
ASSETS=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'assets','cherry')
SUN=np.array([-.883*math.cos(math.radians(13)),-.469*math.cos(math.radians(13)),math.sin(math.radians(13))])
def bridge(W,C,R):
    """Carries the hero twig back to the nearest sound branch of the tree."""
    p=C[0]; d=F.norm(C[0]-C[8]); best=None
    for Q,r,_ in W:
        ok=(r>R[0]*1.05)&(r<.06)
        if not ok.any(): continue
        v=Q-p; L=np.linalg.norm(v,axis=1); cs=(v@d)/np.maximum(L,1e-9); c=np.where(ok&(L>.12),L*(1.6-cs),1e9); i=int(c.argmin())
        if best is None or c[i]<best[0]: best=(c[i],Q[i],r[i],F.norm(Q[min(i+1,len(Q)-1)]-Q[max(i-1,0)]))
    _,q,r,t=best; L=np.linalg.norm(q-p); s=np.linspace(0,1,40)[:,None]; t=t if t@(p-q)>0 else -t; a,b,c,e=q,q+t*L*.40,p+d*L*.38,p; X=(1-s)**3*a+3*s*(1-s)**2*b+3*s*s*(1-s)*c+s**3*e; X=X+np.stack([F.noise1(s[:,0]*6+k*9,70+k) for k in range(3)],1)*.035*L**.5*np.sin(s*math.pi); return X,np.linspace(min(r*.92,R[0]*1.7),R[0],40),L
def lens_clear(P,path,pd,k0=.35,k1=.05): return (np.linalg.norm(P[:,None]-path[None],axis=2)-(k0+k1*np.minimum(pd,14))[None]).min(1)
GAPS=((-17,9,4.2),(-6.5,12.5,3.4),(7,8.5,5.0),(16.5,11,3.8),(21,1.5,3.6),(11.5,-3.5,2.9),(-22,-2,3.4),(-12,-10,3.1),(3.5,-12.5,3.0),(24,-9.5,3.4),(-1,3.5,2.4))      # degrees right and up of the way the lens looks, half width
def gaps(P,thin=False):
    """Openings in the crown behind the hero flower. A real crown has them; through them the lens sees the bright house, the street and the sunlit lawn as soft discs."""
    w_=P@NR.FW; a=np.degrees(np.arctan2(P@RT,np.maximum(w_,1e-3))); b=np.degrees(np.arctan2(P@UP,np.maximum(w_,1e-3))); o=np.zeros(len(P),bool); th=np.arctan2(b,a); n=F.noise2(a/5.,b/5.,63)
    for x,y,r in GAPS: o|=np.hypot(a-x,b-y)<r*(1.+.55*n)*(.72 if thin else 1.)
    return o&(w_>.55)
def rss(): return int(dict(l.split(':',1) for l in open('/proc/self/status'))['VmRSS'].split()[0])/1e6
def build(col,early,FI,rng=None,zone=0,far_trees=(),log=print):
    """zone 0: lens within a hand of the petal. zone 1: the cluster and the branch. zone 2: the tree and the lawn."""
    # the third number stays 2 in all zones: it also steers the chance numbers, and with them the place of every neighbour
    nh,nc,hi=[((420,260),40,2),((420,260),56,2),((100,70),34,2)][zone]; F.POLLEN[1]=zone==0; F.anthers.cache_clear(); F.PLAIN[0]=zone==2; close=zone==0; grass=zone==2
    """early(t): lens place relative to the petal, used to keep its way free. Returns what the frame loop needs."""
    t0=time.time(); r=rng or np.random.default_rng(77); out={'FI':FI}; M=K.flower_mats(FI,('patch','veins',True)[zone],cells=zone<2); mt=CH.twig_mat(); nr=NR.build(col,M,mt,nh,nc,hi); log('near %.1f s %.2f GB'%(time.time()-t0,rss()),flush=True); out.update(petal0=nr['petal0'],hero=nr['hero']); node=nr['node']
    if zone==1: import flight; out['fly']=flight.build(col,[M[0],M[F.RIM0]],nh[0]); out['fly'].visible_camera=False
    W,p=CH.tree_data(4); Rz=F.rotz(TROT); W=[(C@Rz.T+TR,R,0) for C,R,_ in W]; C,O=CH.seats(p); C=C@Rz.T+TR; O=O@Rz.T; sid=CH.spur_ids(p)
    bark=CH.bark_mat(ASSETS); X,Xr,L=bridge(W,*nr['twig']); out['bridge']=L; log('bridge %.2f m'%L,flush=True)
    col.objects.link(bpy.data.objects.new('bridge',CH.wood_mesh([(X,Xr,0)],[mt],'bridge',fine=2.)))
    bs=np.array([(X[i],F.norm(np.cross(F.norm(X[i+1]-X[i-1]),r.normal(0,1,3))+[0,0,.3])) for i in range(5,39) if r.random()<.22]); 
    # the way of the lens and the way of the sun to the hero flower stay open
    path=np.concatenate([np.outer(np.geomspace(.02,1,14),NN),np.array([early(x) for x in np.linspace(12.9,15.4,30)])]); pd=np.linalg.norm(path,axis=1)
    Wk=[]
    for C_,R_,_ in W:
        if np.linalg.norm(C_-C_.mean(0),axis=1).max()+1.2>np.linalg.norm(C_.mean(0)) or gaps(C_,True).any():
            dn=C_@NN; lat=np.linalg.norm(C_-np.outer(np.maximum(dn,0),NN),axis=1); bad=(lens_clear(C_,path,pd,.30)<0)|((dn>-.05)&(lat<.09+.36*np.maximum(dn,0)))|(np.linalg.norm(C_,axis=1)<.10)|(gaps(C_,True)&(R_<.016)); i=np.where(bad)[0]
            if len(i): C_,R_=C_[:i[0]],R_[:i[0]].copy()
            if len(C_)<3: continue
            if len(i): R_=np.minimum(R_,np.linspace(R_[0],.0014,len(R_)))
        Wk.append((C_,R_,0))
    nw=len(Wk); Wk=CH.rooted(Wk); log('%d lines of wood lost their hold and went'%(nw-len(Wk)))
    out['wood']=bpy.data.objects.new('hero_wood',CH.wood_mesh(Wk,[bark],fine=[.16,.30,.62][zone])); col.objects.link(out['wood']); log('wood %.1f s %.2f GB, %d faces'%(time.time()-t0,rss(),len(out['wood'].data.polygons)),flush=True)
    def ok(C_,m=0.): dn=C_@NN; lat=np.linalg.norm(C_-np.outer(np.maximum(dn,0),NN),axis=1); su=C_@SUN; ls=np.linalg.norm(C_-np.outer(su,SUN),axis=1); return (lens_clear(C_,path,pd,.38)>0)&~((dn>-.03)&(lat<.085+.40*np.maximum(dn,0)))&~((su>0)&(ls<.07+.03*su))
    from scipy.spatial import cKDTree
    ends=cKDTree(np.concatenate([q[0] for q in Wk])); keep=ok(C)&(ends.query(C)[0]<.028)&~gaps(C); C,O,sid=C[keep],O[keep],sid[keep]; d=np.linalg.norm(C,axis=1); keep=d>.11; C,O,d,sid=C[keep],O[keep],d[keep],sid[keep]; out['n_umbel']=len(C)
    tw=[q for q in nr['umbels'] if ok(q[0][None])[0] or q[0]@NN<-.02 and np.linalg.norm(q[0])>.03]; Cn=np.concatenate([np.array([q[0] for q in tw]),bs[:,0]+bs[:,1]*.017]); On=np.concatenate([np.array([q[1] for q in tw]),bs[:,1]]); q=ok(Cn)|(Cn@NN<-.03); Cn,On=Cn[q],On[q]; dn_=np.linalg.norm(Cn,axis=1)
    F.POLLEN[0]=.3; F.anthers.cache_clear(); N1=None if zone==0 else CH.umbel_set('umbel_near',M,range(6),1,[30,24,16][zone],30,False); F.POLLEN[0]=1.; F.anthers.cache_clear(); N2=CH.umbel_set('umbel_mid',K.flower_mats(FI,False,False,name='mid'),range(20,32),False,19,26,False); N3=CH.far_set(); G2,G3=[CH.scatter_nodes(n,c) for n,c in (('b2',N2),('b3',N3))]; G1=G2 if N1 is None else CH.scatter_nodes('b1',N1)
    CH.umbels(col,'near_twig',Cn[dn_<.34],On[dn_<.34],G1 ,6,r); CH.umbels(col,'near_twig2',Cn[dn_>=.34],On[dn_>=.34],G2,12,r); CH.umbels(col,'near',C[d<.34],O[d<.34],G1 ,6,r); CH.umbels(col,'mid',C[(d>=.34)&(d<1.7)],O[(d>=.34)&(d<1.7)],G2,12,r); CH.spurs(col,'far',C[d>=1.7],O[d>=1.7],sid[d>=1.7],G3,r); log('tree %.1f s %.2f GB: %d umbels, near %d mid %d'%(time.time()-t0,rss(),len(C),(d<.34).sum()+(dn_<.34).sum(),((d>=.34)&(d<1.7)).sum()),flush=True)
    if zone and far_trees: # the other cherries: the same tree, turned and sized, lighter in twigs because they stand 60 metres away
        c=bpy.data.collections.new('cherry_far'); W0,p0=CH.tree_data(4); c.objects.link(bpy.data.objects.new('cherry_far_wood',CH.wood_mesh([q for q in W0 if q[1].max()>.007],[bark],'far_wood',fine=[.1,.1,.3][zone]))); C0,O0=CH.seats(p0); s0=CH.spur_ids(p0); q=s0%2==0; CH.spurs(c,'cherry_far_blossom',C0[q],O0[q],s0[q],G3,np.random.default_rng(3),(1.15,1.45))
        for x,y,a_,k_ in far_trees: CH.place(col,c,x,y,TR[2],a_,k_)
    if not grass: CH.plain(col,z=TR[2])
    g=np.array([(x,y) for x,y,_,_ in far_trees]+[tuple(TR[:2])]); z=TR[2]
    if grass:
        CH.lawn(col,ASSETS,-46,34,-14,14,z,r,g); CH.fallen(col,CH.loose_parts(),K.flower_mats(FI,False,False,name='loose'),-13,15,-8,14,z,r,g[-1:]); log('lawn %.1f s %.2f GB'%(time.time()-t0,rss()),flush=True)
    return out
HAND0=HAND1=270/24                                     # from this frame on the petal of the hero flower is the loose one, see flight.py
class Falling:
    """Petals on the wind: they drift with the breeze, rock from side to side and turn over. The same petal is at the same place whatever frame is asked for."""
    def __init__(s,col,live,zone,n=1100):
        s.P=[]
        if zone<1: return
        r=np.random.default_rng(31); c=CH.loose(K.flower_mats(live['FI'],False,False,name='air'),n=[14,44,30][zone],seed=340); M=[o.data for o in c.objects]
        for i in range(n): s.P.append(dict(p=r.uniform([-5.5,-19.,-5.2],[6.5,8.,4.6]),t=r.uniform(12.2,16.5),v=np.array([.42,.16,-.62])*r.uniform(.6,1.3)+r.normal(0,.08,3),a=r.uniform(.05,.16),w=r.uniform(4.5,8.),ph=r.uniform(0,6.28,4),ax=F.norm(r.normal(0,1,3)),sp=r.uniform(-7,7),o=link_(col,M[i%len(M)],'falling')))
    def at(s,q,t):
        d=t-q['t']; w=q['w']; p=q['p']+q['v']*d+q['a']*np.array([math.sin(w*d+q['ph'][0]),math.cos(w*d*.8+q['ph'][1]),.45*math.sin(2*w*d+q['ph'][2])]); from mathutils import Quaternion as Qn; u=Qn(q['ax'].tolist(),q['sp']*d+q['ph'][3])@Qn((1,0,0),.9*math.sin(w*d+q['ph'][0])); return p,u
    def keys(s,frames,lens):
        import shot as SH
        keep=[]
        for q in s.P:
            ds=min(np.linalg.norm(s.at(q,f/24)[0]-lens(f)) for f in range(246,471,3));             # over the whole flight, so that every job leaves out the same ones
            z=[s.at(q,f/24)[0][2] for f in (frames[0],frames[-1])]
            if ds<.45 or max(z)<-5 : q['o'].hide_render=True; continue
            keep.append(q); o=q['o']; o.rotation_mode='QUATERNION'; q0=None
            for f in range(frames[0]-1,frames[-1]+2):
                p,u=s.at(q,f/24)
                if q0 is not None and u.dot(q0)<0: u.negate()
                q0=u; o.location=p; o.rotation_quaternion=u; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
            SH.linear(o)
        s.P=keep
def link_(col,me,name): o=bpy.data.objects.new(name,me); col.objects.link(o); return o
