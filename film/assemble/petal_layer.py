"""The traveling petal: the very petal of the hero blossom, one small transparent picture per frame, lit by the light of each place.
Where petal_light.py has a table, the light is that of the finished scene picture itself; elsewhere the lamps of the list KT. Where it flies and how far away: petal_flight.py.
petal_layer.py --start 270 --end 1287 --step 1 --size 640x360 --list "f f f" --out DIR [--quality draft|final] [--threads N]"""
import sys,os,math,argparse; HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); sys.path[:0]=[os.path.join(ROOT,'bloom'),ROOT,HERE]
a=argparse.ArgumentParser(); a.add_argument('--start',type=int,default=270); a.add_argument('--end',type=int,default=1287); a.add_argument('--step',type=int,default=1); a.add_argument('--size',default='640x360'); a.add_argument('--list',default=''); a.add_argument('--out',required=True); a.add_argument('--quality',choices=['draft','final'],default='final'); a.add_argument('--threads',type=int,default=2); a.add_argument('--spp',type=int,default=0); a.add_argument('--force',action='store_true'); A=a.parse_args()
A.crop=None; A.shutter=0.; os.environ['NUMBA_NUM_THREADS']=str(A.threads); os.environ.setdefault('NUMBA_CACHE_DIR',os.path.join(ROOT,'bloom','__pycache__'))
import numpy as np, bpy, spec, petal_motion as PM, petal_flight as FT, petal_light as PL, bloom as B, flora as F, look as K, film as FL, shot as SH, ptex as T, post
from mathutils import Euler,Matrix,Quaternion
from PIL import Image
FW=int(A.size.split('x')[0]); os.makedirs(A.out,exist_ok=True); S=FT.S                       # one petal width in metres
sc=SH.fresh(); SH.setup(sc,64,64,A,dict(final=48,draft=12)); sc.render.film_transparent=True; sc.render.use_motion_blur=False; col=sc.collection; FI=T.ensure(F.NP,A.threads)
# the petal in its own frame: x from foot to tip, z out of the face, middle at zero. Two shapes: as it sits in the flower, and curled as a loose petal dries
k,f0,az,el,tw,z=F.layout(0,1.,True)[0]; c,n,d=F.hero_frame(); Bm=np.stack([d,np.cross(n,d),n],1); NG=300
def shape(form): m=F.Mesh(); F.petal(m,k,form,NG,az,el,tw,z,rnd=.5); P=m.pack(); P['V']=((P['V']-c)@Bm).astype(np.float32); return P
P=shape(f0); fc=F.Form(0,1.,True); fc.kx,fc.b0,fc.b1,fc.b2,fc.fold,fc.ruf,fc.cru,fc.curl,fc.gro=.075,-.22,.95,.35,1.5,1.7,1.5,1.3,.34; P1=shape(fc); mid=P1['V'].mean(0)-P['V'].mean(0); P1['V']-=mid.astype(np.float32)
me=F.to_blender(P,'petal',[K.petal_mat(q,FI,q==0,True,None,'travel') if q==0 else K.mat('unused') for q in range(1)]); o=bpy.data.objects.new('petal',me); col.objects.link(o); o.shape_key_add(name='flat'); kb=o.shape_key_add(name='pose'); kb.value=1.; o.rotation_mode='QUATERNION'
cam=SH.camera(sc,1e-4,10.); cam.data.dof.use_dof=False
def sun(name,ang): l=bpy.data.lights.new(name,'SUN'); l.angle=ang; q=bpy.data.objects.new(name,l); q.rotation_mode='QUATERNION'; col.objects.link(q); return l,q
key,keyo=sun('key',.03); s1,s1o=sun('side1',.5); s2,s2o=sun('side2',.5)
def aim(ob,v): ob.rotation_quaternion=Matrix(F.frame_from(v).tolist()).to_quaternion()
# surroundings in view space: ground, horizon and sky colours along the up direction of the picture
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; t=K.N2(w); bg=t.n['Background']; g=t.n.new('ShaderNodeTexCoord'); dt=t.n.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; t.l.new(g.outputs['Generated'],dt.inputs[0]); up=dt.inputs[1]; v=dt.outputs['Value']
CG,CH_,CS=[t.n.new('ShaderNodeRGB') for _ in range(3)]; lo=t.mix(t.smooth(v,-.42,.02),CG.outputs[0],CH_.outputs[0]); painted=t.mix(t.smooth(v,.02,.75),lo,CS.outputs[0]); real=PL.Surroundings(t,painted); t.l.new(real.out,bg.inputs[0]); bg.inputs[1].default_value=1.; sky,skyo=sun('sun of the scene',.03)
Y=(0,1,0); O=(0,0,1)
# time; way to the light in view space (x right, y up, z to viewer), its colour and strength; ground, horizon, sky colour; up
KT=[(11.25,None,(1,.885,.755),7.0,(.34,.29,.29),(.62,.60,.62),(.34,.42,.56),Y),        # morning sun among the blossoms
 (13.0,None,(1,.885,.755),7.0,(.26,.25,.17),(.80,.80,.80),(.24,.34,.52),Y),(15,None,(1,.885,.755),6.6,(.16,.17,.09),(.78,.86,.95),(.20,.30,.50),Y),
 (20.25,None,(1,.90,.78),6.6,(.13,.15,.08),(.80,.88,.96),(.20,.31,.52),Y),(21.4,None,(1,.92,.84),5.0,(.35,.38,.38),(.85,.90,.95),(.40,.50,.66),Y),
 (22.5,(.1,.75,.6),(1,1,1),1.6,(.78,.82,.86),(.95,.98,1.02),(1.05,1.08,1.12),Y),                                                    # inside the cloud
 (23.5,(-.35,.75,.5),(1,.96,.88),6.4,(.20,.19,.15),(.75,.84,.95),(.20,.32,.56),Y),(27,(-.6,.55,.4),(1,.89,.70),6.4,(.36,.29,.19),(.85,.82,.76),(.24,.33,.50),Y),
 (29.3,(-.62,.26,-.35),(1,.66,.36),6.0,(.16,.13,.12),(.95,.66,.44),(.28,.30,.44),Y),(30.8,(.05,.12,-.8),(1,.50,.32),3.2,(.10,.09,.12),(.80,.44,.38),(.22,.23,.40),Y),
 (33.5,(0,.06,-.9),(1,.56,.38),2.3,(.15,.12,.12),(.56,.34,.31),(.13,.15,.29),Y),(36,(.25,-.7,.45),(1,.72,.44),1.5,(.24,.16,.10),(.22,.15,.17),(.045,.06,.15),Y),
 (41,(-.5,-.15,-.5),(1,.66,.42),1.3,(.18,.12,.08),(.20,.14,.17),(.04,.055,.14),Y),(45,(-.35,.5,.45),(.80,.86,1),.75,(.12,.10,.10),(.15,.16,.24),(.06,.08,.17),Y),
 (48.5,(.18,.42,-.75),(1,.72,.44),2.4,(.10,.095,.11),(.17,.16,.22),(.06,.08,.16),(0,.55,.83)),(53.6,(.12,.45,-.7),(1,.72,.44),2.1,(.08,.08,.10),(.13,.13,.19),(.05,.065,.13),(0,.4,.92))]
kt=[q[0] for q in KT]
def lerp(t,i,f=None): V=np.array([np.atleast_1d(f(q) if f else q[i]) for q in KT],float); return np.array([np.interp(t,kt,V[:,j]) for j in range(V.shape[1])])
def sunview(t): p,R,U,Fv,*_=B.pose(min(t,21.4)); return np.array([post.SUN@R,post.SUN@U,-(post.SUN@Fv)])
def keydir(t):
    b=lerp(t,1,lambda q:q[1] or sunview(q[0])); return F.norm(sunview(t)) if t<=21.4 else F.norm(b)
def wave(t,k): return .5+.25*math.sin(t*2.3*k+k)+.15*math.sin(t*5.1*k+2*k)+.10*math.sin(t*9.7+3.1*k)
def orient(t):
    """As it sat in the flower, then the free flight of petal_motion.py, then resting curled on its edge."""
    q=Matrix(PM.turn(t).tolist()).to_quaternion(); rest=Euler((math.radians(-52),math.radians(14),math.radians(18)),'XYZ').to_quaternion(); g=float(spec.smooth(t,43.4,45.05))
    if q.dot(rest)<0: rest=-rest
    q=q.slerp(rest,g)
    if t>52.5: q=q.slerp(Euler((math.radians(-10),0,math.radians(18)),'XYZ').to_quaternion(),float(spec.smooth(t,52.6,53.5)))
    return q
def body(t):
    """The petal in mm: between its shape in the flower and its dry curl, bent by the air."""
    c=.42*float(spec.smooth(t,11.4,14.5))+.58*float(spec.smooth(t,42.5,45.)); return PM.bend(P['V']+c*(P1['V']-P['V']),t)
def pose(t,t0,V=None):
    """Sets shape, turn and place at time t for the picture of time t0."""
    V=body(t) if V is None else V; kb.data.foreach_set('co',(V*1e-3).astype(np.float32).ravel()); me.update_tag(); me.update(); o.rotation_quaternion=orient(t); a,b=FT.place(t) or (0,0,1),FT.place(t0) or (0,0,1); o.location=((a[0]-b[0])/b[2]*S,-(a[1]-b[1])*9/16/b[2]*S,0) if t0<52.5 else (0,0,0); o.scale=[a[2]/b[2] if t0<52.5 else 1.]*3          # coming nearer or falling back while the shutter is open counts too
SHUT=.5/spec.FPS                                       # the shutter is open for half of the time of a picture
def smear(t,n):
    """Pictures to add up for one frame, so that its fastest point moves no more than about 1.5 pixels from one to the next."""
    c=FT.place(t); at=lambda q: FT.place(q) or c; w=c[2]
    a,b=[(body(q)[::97]@np.array(orient(q).to_matrix()).T)[:,:2]*1e-3*(at(q)[2]/w)+np.array([(at(q)[0]-c[0])/w*S,-(at(q)[1]-c[1])*9/16/w*S]) for q in (t-SHUT/2,t+SHUT/2)]; d=np.hypot(*(b-a).T).max()*n/(FT.canvas(t)*S); return int(np.clip(math.ceil(d/1.5),1,20 if A.quality=='final' else 4))      # the way it travels counts as well as turning and bending
shoot=SH.Shooter(sc,0)
for f in ([int(x) for x in A.list.replace(',',' ').split()] if A.list else range(A.start,A.end,A.step)):
    t=f/spec.FPS; p=FT.place(t); fn=f'{A.out}/{f:05d}.png'
    if p is None or (os.path.exists(fn) and not A.force): continue
    aim(keyo,keydir(t)); key.color=lerp(t,2); key.energy=float(lerp(t,3)[0]); CG.outputs[0].default_value=(*lerp(t,4),1); CH_.outputs[0].default_value=(*lerp(t,5),1); CS.outputs[0].default_value=(*lerp(t,6),1); up.default_value=F.norm(lerp(t,7)).tolist()
    city=float(spec.smooth(t,34.2,35.6)*(1-spec.smooth(t,41.5,43.5))); aim(s1o,(-.85,-.1,.35)); s1.color=(1.,.34+.2*wave(t,.6),.50); s1.energy=1.5*city*wave(t,1.)+1e-6; aim(s2o,(.88,.05,.25)); s2.color=(.30,.62+.2*wave(t,.8),1.); s2.energy=1.25*city*wave(t,1.37)+1e-6      # signs of the Strip sliding past on both sides
    L=PL.at(t); k=L['k'] if L else 0.; ev=B.ev(t); real.set(L,t,ev)                            # the light of the finished scene picture, where there is one
    if L: dv,sc_,ang=PL.lamp(L,t); e=float(sc_.max())/2**ev; aim(skyo,dv); sky.color=(sc_/max(sc_.max(),1e-9)).tolist(); sky.angle=ang
    sky.energy=e*k+1e-6 if L else 1e-6; key.energy*=1-k
    dist=max(S/(p[2]*.9326),.03)*(1-k)+max(FT.distance(t),.022)*k; zoom=FT.canvas(t); cam.location=(0,0,dist); cam.data.lens=18/(zoom/2*S/dist); cam.data.clip_end=dist+1; n=max(48,int(math.ceil(p[2]*FW*zoom*(1.6 if FW<1900 else 1.2)))); sc.render.resolution_x=sc.render.resolution_y=n; m=smear(t,n) if t<52.5 else 1; sc.cycles.samples=A.spp or (max(12,int(max(12,min(40,int(16000/n)))/m**.5)) if A.quality=='final' else 6)
    img=al=0.
    for i in range(m): pose(t+((i+.5)/m-.5)*SHUT if m>1 else t,t); q=shoot.shoot(f); img=img+q[0]/m; al=al+np.clip(q[2],0,1)/m
    img,al=PL.soften(img,al,PL.softness(FT.distance(t))*k*n/(p[2]*zoom)); rgb=FL.film(img/np.maximum(al,1e-4)[...,None],ev); fade=float(np.clip((f+1-round(B.GV.HAND0*24))/(round((B.GV.HAND1-B.GV.HAND0)*24)),0,1)); fade=fade*fade*(3-2*fade)
    Image.fromarray((np.dstack([rgb,al*fade])*255+.5).astype(np.uint8),'RGBA').save(fn+'.tmp','PNG',compress_level=4); os.replace(fn+'.tmp',fn); print(f,n,m,flush=True)
sys.stdout.flush(); os._exit(0)
