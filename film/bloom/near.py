"""The branch tip at the hero flower: hero flower, its four neighbours in the umbel, more umbels on the same twig. World origin = middle of the hero petal, metres."""
import math, numpy as np, bpy
from mathutils import Matrix
import flora as F, cherry as CH
EL0=math.radians(9.); RT=np.array([1.,0,0]); FW=np.array([0,math.cos(EL0),-math.sin(EL0)]); UP=np.cross(RT,FW); NN=-FW          # the lens looks along FW at the petal
def hero_pose():
    """Turns flower space (mm) so that petal 0 faces the lens, its tip up and to the right at 35 degrees."""
    c,n,d=F.hero_frame(); ds=math.cos(math.radians(35))*RT+math.sin(math.radians(35))*UP; Q=np.stack([ds,np.cross(NN,ds),NN],1)@np.stack([d,np.cross(n,d),n],1).T; return Q,-Q@c*1e-3
def w(r,u,n): return RT*r+UP*u+NN*n                     # right, up, toward the lens
def link(col,me,Q=np.eye(3),O=(0,0,0),name=None):
    X=np.eye(4); X[:3,:3]=Q; X[:3,3]=O; o=bpy.data.objects.new(name or me.name,me); col.objects.link(o); o.matrix_world=Matrix(X.tolist()); return o
COMP=[((-.030,-.012,-.0125),(-.50,-.22),3,1.,.35),((-.0005,-.033,-.0145),(.10,-.62),5,1.,.7),((.031,-.021,-.0225),(.62,-.40),8,1.,.15),((-.025,.027,-.0195),(-.45,.55),11,1.,.5)]   # place, lean, seed, openness, age
def build(col,M,mt,nh=(420,260),nc=90,hi=2):
    Q,O=hero_pose(); ax=Q[:,2]; rng=np.random.default_rng(12); node=O-ax*.0302+w(.0010,-.0035,-.002); out={}
    lay=F.layout(0,1.,True); m=F.Mesh(); F.flower(m,0,hi=hi,hero=True,only=0,ns=[nh[0]]*5,center=False); out['petal0']=link(col,F.to_blender(m,'hero_petal',M),Q,O)
    m=F.Mesh(); F.flower(m,0,hi=hi,hero=True,skip=(0,),ns=[nh[1]]*5); me=F.to_blender(m,'hero_flower',M); out['hero']=link(col,me,Q,O)
    m=F.Mesh(); toL=lambda p:(np.asarray(p)-node)*1e3; spur=F.norm(ax*.75+w(.05,.38,.10)); sq=F.Mesh(); F.scales(sq,rng,1); m.put(sq.pack(),F.frame_from(spur)); f=O-ax*.0074; base=F.norm(ax+w(.15,.25,.1)); F.stalk(m,toL(f),base*1.0,rng,hi,axis=ax)
    for (r,u,n),(tr,tu),sd,op,age in COMP:
        c=O+w(r,u,n); a=F.norm(NN+RT*tr+UP*tu); q=F.Mesh(); F.flower(q,sd,nc,1,op,age=age); m.put(q.pack(),F.frame_from(a,rng.normal(0,1,3))@F.rotz(rng.uniform(0,6.28)),toL(c)); F.stalk(m,toL(c-a*.0074),F.norm(toL(c-a*.0074))*1.0,rng,1,axis=a)
    b=F.Mesh(); F.bud(b,21,.95,1,34); a=F.norm(w(.35,.86,.25)); c=O+w(.012,.036,-.020); m.put(b.pack(),F.frame_from(a),toL(c)); F.stalk(m,toL(c-a*.0074),F.norm(toL(c-a*.0074)),rng,1,axis=a)
    # the scales point along the spur: turn them with the umbel axis
    P=m.pack(); out['umbel']=link(col,F.to_blender(P,'hero_umbel',M),np.eye(3),node); out['node']=node
    # ------------------------------------------------ the twig: comes up from the lower right behind the flower and runs out to the upper left
    p=[w(.62,-.44,-.75),w(.40,-.30,-.46),w(.205,-.165,-.215),w(.095,-.085,-.098),w(.034,-.034,-.058),node/1.-spur*.0105-0*NN,w(-.052,.024,-.053),w(-.115,.068,-.064),w(-.185,.098,-.083),w(-.262,.150,-.092)]
    from scipy.interpolate import CubicSpline; p=np.array(p); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]); cs=CubicSpline(s,p); t=np.linspace(0,s[-1],500); C=cs(t); R=np.interp(t,s,[.0115,.0088,.0062,.0049,.0042,.0038,.0033,.0028,.0023,.0017]); k0=int(np.searchsorted(t,s[2])); out['twig']=(C,R)
    link(col,CH.twig_mesh(C[k0:],R[k0:],[mt],'hero_twig',**({} if hi>1 and nc>40 else dict(k=36,ds=.0009)))); link(col,CH.twig_mesh(C[:k0+2],R[:k0+2],[mt],'hero_twig_low',k=36,ds=.0008,seed=5))
    pl=[]; q=s[2]*.55; a=.6
    while q<s[-1]-.004: # umbels along the twig, away from the hero umbel
        c=cs(q); t_=F.norm(cs(q,1)); a+=2.39996+rng.normal(0,.25); fr=F.frame_from(t_); o=fr[:,0]*math.cos(a)+fr[:,1]*math.sin(a); o=F.norm(o+.30*t_+NN*.25+np.array([0,0,.12])); d=np.linalg.norm(c-node)
        if d>.045: # a spur with one to three umbels, then a bare stretch
            rad=np.interp(q,s,[.0115,.0088,.0062,.0049,.0042,.0038,.0033,.0028,.0023,.0017])+.0075; pl.append((c+o*rad,o)); b_=np.cross(t_,o)
            for g_,pr in ((1.2,.6),(-1.3,.35)):
                if rng.random()<pr: o2=F.norm(o*math.cos(g_)+b_*math.sin(g_)+t_*rng.normal(0,.3)); pl.append((c+t_*rng.normal(0,.004)+o2*rad,o2))
        q+=rng.uniform(.045,.095) if d>.05 else .015
    pl.append((C[-1]+.004*F.norm(cs(s[-1],1)),F.norm(cs(s[-1],1)))); out['umbels']=pl; return out
