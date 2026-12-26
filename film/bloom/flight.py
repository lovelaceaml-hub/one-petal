"""The one petal in the air: where it is, how it turns and how it curls, from the moment it comes loose. Used by the scene (its shadow falls on the blossoms it leaves)
and by the petal layer (film/assemble/petal_layer.py), so both always show the same petal in the same place."""
import math, functools, numpy as np, spec, flora as F, petal_motion as PM
from mathutils import Euler, Quaternion, Matrix
from assemble import petal_flight as track
S=.013                                                     # one petal width, metres
T0=270/24; STIR=T0-PM.STIR                                 # comes loose; begins to stir, its foot still held
SLIDE=(270/24,274.6/24); RISE=(271.6/24,282./24)           # first it slips out from under the stamens along its own length, then the air takes it toward the lens
TIP=math.radians(35); RND=float(np.random.default_rng(900).random())                  # the same chance number as petal 0 of the hero flower
LD=spec.LAND
def _lie(up,tip,n=(-.192,-.004,.981),x=(.980,.018,.199)):
    """Turn for the petal at rest. n, x: the way out of the plane through its rim and the way from foot to tip in that plane, in petal space; up, tip: where they shall point in view space."""
    f=lambda a,b: (lambda z,q: np.stack([q,np.cross(z,q),z],1))(F.norm(np.array(a,float)),F.norm(np.array(b,float)-F.norm(np.array(a,float))*(np.array(b,float)@F.norm(np.array(a,float))))); return Matrix((f(up,tip)@f(n,x).T).tolist()).to_quaternion()
REST=_lie((.03,.92,.39),(.93,0,-.30))                      # it leans on the grain of the asphalt with its far side a little raised, so that the lens looks into it
def orient(t):
    """Turn in view space (x right, y up, z to the viewer). Tip up and to the right at release, a slow easy tumble in flight, then it turns over once while it falls and comes to lie on the ground, rocks and is still."""
    q=Matrix(PM.turn(t).tolist()).to_quaternion()                              # the free flight: petal_motion.py
    if t<=LD['t0']: return q
    u=t-LD['down']; rock=math.radians(8.)*math.exp(-3.*u)*math.sin(9.4*u) if u>0 else 0.; rock+=math.radians(2.)*math.exp(-((t-49.1)/.45)**2)*math.sin(11*(t-49.1))          # a last breath of wind at 49 s
    rest=REST@Quaternion((.6,.8,0),rock); rest=-rest if q.dot(rest)<0 else rest
    q=q.slerp(rest,float(spec.smooth(t,43.5,LD['down'])))@Quaternion((.86,.51,0),2*math.pi*float(spec.smooth(t,43.05,LD['down']+.05)))
    if t>LD['up']: e=Euler((math.radians(32),math.radians(-24),math.radians(62)),'XYZ').to_quaternion(); e=-e if q.dot(e)<0 else e; q=q.slerp(e,float(spec.smooth(t,LD['up'],LD['gone'])))@Quaternion((.6,.8,0),1.1*math.pi*float(spec.smooth(t,LD['up'],LD['gone']+.3)))
    return q
def curl(t): return .42*float(spec.smooth(t,11.4,14.5))+.20*float(spec.smooth(t,42.5,45.))
@functools.lru_cache(4)
def attachment(n):
    """Survey the unchanged vertices which held the foot to the flower."""
    P,P1=forms(n,reference=True)
    V=P['V']
    m=V[:,0]<V[:,0].min()+.7
    return V[m],P1['V'][m]

def skin(vertices,t):
    """Fair the small area where the ripple's angle is undefined.

    The approved bend is affine in sheet depth. Moving a point 1 mm in
    depth gives the direction of the normal after the bend, independent
    of the surface ripple. Rebuild the smooth sheet from these directions
    only at the claw. Leave the motion solver and contact grid alone.
    """
    out=PM.bend(vertices,t)
    if PM.at('ripple',t)==0: return out
    radius=np.hypot(vertices[:,0]+7.,vertices[:,1])
    inside=radius<1.90
    if not np.any(inside): return out
    x,y,z=vertices[inside].astype(float).T
    def normal(points):
        upper=points.copy()
        upper[:,2]+=1.
        return PM.bend(upper,t)-PM.bend(points,t)
    # Integrate the long curve at the same stations as the original bend.
    stations=np.linspace(-1.35*PM.L,1.35*PM.L,400)
    h=stations[1]-stations[0]
    N=normal(np.column_stack((stations,0*stations,0*stations)))
    tangent=F.norm(np.column_stack((N[:,2],0*stations,-N[:,0])))
    arc=np.cumsum(tangent,axis=0)*h
    center=np.column_stack([np.interp(x,stations,c)-np.interp(0.,stations,c) for c in arc.T])
    # Across the claw the sheet has constant cupping curvature. The
    # difference of normals divided by curvature is the chord of that arc.
    pair=normal(np.array([[-7.,0.,0.],[-7.,1.,0.]]))
    angle=np.arctan2(-pair[:,1],np.hypot(pair[:,0],pair[:,2]))
    curvature=angle[1]-angle[0]
    if abs(curvature)<1.e-9: raise ValueError('Degenerate petal curvature')
    base=normal(np.column_stack((x,0*x,0*x)))
    face=PM.bend(np.column_stack((x,y,z+1.)),t)-out[inside]
    smooth=center+(base-face)/curvature+z[:,None]*face
    out[inside]+=(smooth-out[inside])*(1-spec.smooth(radius[inside],.60,1.90))[:,None]
    return out

def body(t,n=300):
    """The petal in millimetres at this moment: between its shape in the flower and its dry curl, bent by the air."""
    P,P1=forms(n); c=curl(t); rest=P['V']+c*(P1['V']-P['V'])
    V=PM.bend(rest,t) if n==70 else skin(rest,t)
    k=1-float(spec.smooth(t,T0,T0+.42))
    if k<=0 or t<=STIR: return V
    # while the foot still holds, the petal bends around it and not around its middle
    b,dry=attachment(n); a=PM.bend(b+c*(dry-b),t)
    ca,cb=a.mean(0),b.mean(0); u,_,v=np.linalg.svd((a-ca).T@(b-cb)); Q=Matrix((v.T@np.diag([1,1,np.sign(np.linalg.det(v.T@u.T))])@u.T).tolist()).to_quaternion(); q=np.array(Quaternion().slerp(Q,k).to_matrix()); p=ca+(cb-ca)*k; return (V-ca)@q.T+p
def lens(t,hf=50.):
    """Angle of view (degrees) and place of the middle of the lens in the picture (fractions of the frame, from the middle): at the church the picture is shifted as in film/vegas/path.py."""
    if t<=LD['t0']: return hf,0.,0.
    g=float(spec.smooth(t,LD['t0'],44.6)); c=spec._church(t); return hf+(float(c[7])-hf)*g,float(c[5])*g,float(c[6])*g
def ground(t):
    """At the church: the way up and the height of the lens over the asphalt where the petal lies, in view space, in the scale of the petal. A place there: (metres right of the entrance, north of it, up) to view space."""
    c=spec._church(t); V=np.stack([c[1],c[2],-c[3]]); m=S/LD['size']; o=np.array([*spec.CHURCH_ENTRANCE,0.]); return V[:,2],float(c[0][2]-LD['ground'])*m,lambda p: V@(o+np.asarray(p,float)-c[0])*m
@functools.lru_cache(64)
def _low(t,n=70): return body(t,n)*1e-3@np.array(orient(t).to_matrix()).T          # its points in view space, around its middle
def contact(t,at):
    """The lowest point of the petal in view space."""
    up,h,_=ground(t); q=_low(t); e=q@up; k=np.exp(-(e-e.min())/2.5e-4); return at+(q*k[:,None]).sum(0)/k.sum()
def rest_on(t,at):
    """Lifts or lowers the petal by the last hair's breadth, so that its lowest point touches the ground while it lies there and never goes below it."""
    if t<45.2: return at
    up,h,_=ground(t); low=float((_low(t)@up).min()+at@up)+h; k=float(spec.smooth(t,LD['down']-.35,LD['down'])*(1-spec.smooth(t,LD['up'],LD['up']+.15))); d=-low*k; return at+up*(d+max(0.,-(low+d)))
def view(t,hf,k=9/16):
    """Place in view space: right, up, toward the viewer (negative: in front of the lens), metres. From the path in spec.py. hf: angle of view in degrees."""
    x,y,w=track.place(t); hf,sx,sy=lens(t,hf); tx=math.tan(math.radians(hf)/2); d=S/(w*2*tx); return rest_on(t,np.array([(2*(x-sx)-1)*tx*d,(1+2*sy-2*y)*tx*k*d,-d]))
def world(t,cam):
    """Place (relative to the hero petal in its flower) and turn in the world. cam: lens place relative to the hero petal, right, up, forward, angle of view."""
    p,R,U,Fv,hf=cam; V=np.stack([R,U,-Fv],1); q=np.array(orient(t).to_matrix())
    if t<RISE[1]:
        import near as NR; tip=math.cos(TIP)*NR.RT+math.sin(TIP)*NR.UP; s=float(spec.smooth(t,*SLIDE)); b=tip*.0056*s+NR.NN*.0011*s
        # The attached petal already casts a moving shadow. Its screen track
        # starts later. Until lift the position belongs entirely to the flower.
        if t<=RISE[0]: return b,V@q
        k=float(spec.smooth(t,*RISE))
        return b*(1-k)+(p+V@view(t,hf))*k,V@q
    return p+V@view(t,hf),V@q
@functools.lru_cache(4)
def forms(n=300,reference=False):
    """Two shapes of the petal around its middle (x from foot to tip, z out of the face), millimetres: as it sits in the flower, and curled as a loose petal dries."""
    k,f0,az,el,tw,z=F.layout(0,1.,True)[0]; c,nn,d=F.hero_frame(); Bm=np.stack([d,np.cross(nn,d),nn],1)
    def shape(form):
        # The original 70-point contact grid controls the landing.
        form.continuous_rim=not reference and n!=70
        m=F.Mesh(); F.petal(m,k,form,n,az,el,tw,z,rnd=RND); P=m.pack()
        P['V']=((P['V']-c)@Bm).astype(np.float32)
        return P
    P=shape(f0); fc=F.Form(0,1.,True); fc.kx,fc.b0,fc.b1,fc.b2,fc.fold,fc.ruf,fc.cru,fc.curl,fc.gro=.075,-.22,.95,.35,1.35,1.2,1.3,1.3,.26; P1=shape(fc); P1['V']-=(P1['V'].mean(0)-P['V'].mean(0)).astype(np.float32); return P,P1
def build(col,mats,n=300,name='one_petal'):
    """mats: the petal and its margin."""
    import bpy; P=dict(forms(n)[0]); P['M']=np.where(P['M']==0,0,1).astype(np.int32); me=F.to_blender(P,name,mats); o=bpy.data.objects.new(name,me); col.objects.link(o); o.rotation_mode='QUATERNION'; o['n']=n; return o
def pose(o,keys):
    """Place, turn and shape for a few moments; between two of them the petal moves and bends evenly, also while the shutter is open. keys: frame, time, place, turn."""
    import shot as SH
    o.animation_data_clear(); o.shape_key_clear(); o.shape_key_add(name='flat'); me=o.data; q0=None
    for i,(f,t,a,q) in enumerate(keys):
        if q0 is not None and q.dot(q0)<0: q.negate()
        q0=q; o.location=a; o.rotation_quaternion=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
        kb=o.shape_key_add(name='%d'%f); kb.data.foreach_set('co',(body(t,o['n'])*1e-3).astype(np.float32).ravel())
        for j in (i-1,i,i+1):
            if 0<=j<len(keys): kb.value=float(j==i); kb.keyframe_insert('value',frame=keys[j][0])
    SH.linear(o,me.shape_keys)
def key(o,frames,cam):
    """The petal in the world for these frames. cam(f) gives the lens as world() wants it."""
    K_=[]
    for f in frames: t=f/24; a,M=world(t,cam(f)); K_.append((f,t,a,Matrix(M.tolist()).to_quaternion()))
    pose(o,K_)
