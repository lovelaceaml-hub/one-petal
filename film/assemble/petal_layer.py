"""The traveling petal: the very petal of the hero blossom, one small transparent picture per frame, lit by the light of each place.
petal_layer.py --start 270 --end 1287 --step 1 --size 640x360 --list "f f f" --out DIR [--quality draft|final] [--threads N]
Frames 270 to 305 are taken inside the scene of the blossom itself: the stamens throw their shadows on the petal while it slips out from under them, and cover it where they stand in front.
After that it flies in the light of the same sky photograph, then in the light of each place. The shutter is open like in the scenes. The lens holds the petal in focus; its near and far ends go a little soft."""
import sys,os,math,argparse; HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); sys.path[:0]=[os.path.join(ROOT,'bloom'),ROOT]
a=argparse.ArgumentParser(); a.add_argument('--start',type=int,default=270); a.add_argument('--end',type=int,default=1287); a.add_argument('--step',type=int,default=1); a.add_argument('--size',default='640x360'); a.add_argument('--list',default=''); a.add_argument('--out',required=True); a.add_argument('--quality',choices=['draft','final'],default='final'); a.add_argument('--threads',type=int,default=2); a.add_argument('--spp',type=int,default=0); a.add_argument('--force',action='store_true'); A=a.parse_args()
A.crop=None; A.shutter=.5; os.environ['NUMBA_NUM_THREADS']=str(A.threads); os.environ.setdefault('NUMBA_CACHE_DIR',os.path.join(ROOT,'bloom','__pycache__'))
import numpy as np, bpy, spec, bloom as B, flora as F, look as K, film as FL, shot as SH, ptex as T, post, flight as FT, petal_motion as PM
from mathutils import Euler,Matrix,Quaternion
from PIL import Image
from assemble import petal_flight as track, petal_light as light
if os.path.isdir(os.path.join(ROOT,'bloom','temple')): import temple; temple.attach(B)                         # the same house and street as in the scene: their light falls on the petal too
FW,FH=map(int,A.size.split('x')); os.makedirs(A.out,exist_ok=True); S=FT.S
FR=[int(x) for x in A.list.replace(',',' ').split()] if A.list else list(range(A.start,A.end,A.step)); name=lambda f:f'{A.out}/{f:05d}.png'; FR=[f for f in FR if spec.petal(f/24) is not None and (A.force or not os.path.exists(name(f)))]
IN=[f for f in FR if f<306]; OUT=[f for f in FR if f>=294]; held={}                                     # taken in the scene; taken in flight; 294 to 305 are both, so that one light passes into the other
def angle(t): return float(spec.hfov(min(t, 44.6)))
def window(cam,t,hf):
    """The small part of the frame around the petal. Fixed while the shutter is open."""
    x,y,w=track.place(t); ZOOM=track.canvas(t); hf,sx,sy=FT.lens(t,hf); n=max(96 if t>45 else 48,int(math.ceil(w*FW*ZOOM*(1.6 if FW<1900 or w<.05 else 1.2 if w<.15 else 1.)))); r=cam.id_data and bpy.context.scene.render; r.resolution_x=r.resolution_y=n; z=ZOOM*w; cam.lens=18/math.tan(math.radians(hf)/2)/z; cam.shift_x=(x-.5-sx)/z; cam.shift_y=(.5+sy-y)*FH/FW/z; return n
def calm(al,n):
    """The cover of soft, blurred edges is counted in n samples a point and is grainy: evened out where it differs from its surroundings by no more than chance does. Sharp edges stay."""
    from scipy.ndimage import gaussian_filter as G; al=np.clip(al,0,1).astype(np.float32); a=G(al,1.3); a=G(np.where(np.abs(al-a)<2.2*np.sqrt(np.maximum(a*(1-a),0)/n)+.012,al,a),.6); d=np.abs(al-a); w=np.clip(1.6-d/(2.*np.sqrt(np.maximum(a*(1-a),1e-6)/n)+.010),0,1); return al*(1-w)+a*w
def finish(f,img,al,ev): al=calm(al,sc.cycles.samples); return np.dstack([FL.film(img/np.maximum(al,1e-4)[...,None],ev),al])
def save(f,q):
    """8 bit with a full level of noise, straight alpha."""
    r=np.random.default_rng(f); d=r.random(q[...,:3].shape)+r.random(q[...,:3].shape)-1; o=np.dstack([np.clip(q[...,:3]*255+.5+d,0,255),q[...,3]*255+.5]).astype(np.uint8); Image.fromarray(o,'RGBA').save(name(f)+'.tmp','PNG',compress_level=4); os.replace(name(f)+'.tmp',name(f)); print(f,q.shape[0],flush=True)
def soft(t):
    """Width of the lens opening, metres, for a petal that stays in focus: the ends of a petal lying across the view melt by about a sixth of a percent of the picture."""
    return .0016+.0012*float(spec.smooth(t,11.5,12.4))
if IN: # ------------------------------------------------ inside the scene of the blossom
    from types import SimpleNamespace; a_=SimpleNamespace(quality=A.quality,spp=A.spp,threads=A.threads,shutter=.5,crop=None); sec=B.Section(a_,FW,FH,[f for f in range(min(IN),max(IN)+1)]) ; sc=sec.sc; sc.render.film_transparent=True; fly=sec.live['fly']; cam=sec.cam; ad=cam.animation_data; ad and cam.animation_data_clear()
    near={sec.live[k] for k in ('hero',)}
    for o in sc.objects:
        if o==fly: o.visible_camera=True; o.hide_render=False
        elif o in near or o.name.startswith('hero_umbel'): o.is_holdout=True
        elif o.type not in ('CAMERA','LIGHT'): o.visible_camera=False
    sec.live['petal0'].hide_render=True; shoot=SH.Shooter(sc,0,0)
    for f in IN:
        t=f/24; p,R,U,Fv,hf,foc,ap=B.pose(t); n=window(cam,t,hf); a,_=FT.world(t,(p-B.P0,R,U,Fv,hf)); d=float((a-(p-B.P0))@Fv); cam.dof.focus_distance=d; k=float(spec.smooth(t,FT.T0,FT.RISE[1])); cam.dof.aperture_fstop=cam.lens/1000/(ap*(1-k)*min(1,.0035/max(ap,1e-9))+soft(t)*k)
        sc.cycles.samples=A.spp or (40 if A.quality=='final' else 6); K.foot(track.canvas(t)*S*1e6/n); img,_,al=shoot.shoot(f); q=finish(f,img,al,B.ev(t))
        if f in OUT: held[f]=q.astype(np.float32)
        else: save(f,q)
if not OUT: sys.stdout.flush(); os._exit(0)
# ------------------------------------------------------------ in flight: the lens stands still at the origin, everything else is given as it sees it
sc=SH.fresh(); SH.setup(sc,64,64,A,dict(final=48,draft=12)); sc.render.film_transparent=True; col=sc.collection; FI=T.ensure(F.NP,A.threads)
o=FT.build(col,[K.petal_mat(0,FI,True,True,'travel'),K.petal_mat(0,FI,True,True,'travel',rim=True)],300)
cam=SH.camera(sc,1e-4,10.); cam.data.dof.use_dof=True; cd=cam.data
def sun(name,ang): l=bpy.data.lights.new(name,'SUN'); l.angle=ang; q=bpy.data.objects.new(name,l); q.rotation_mode='QUATERNION'; col.objects.link(q); return l,q
key,keyo=sun('key',.0157); s1,s1o=sun('side1',.5); s2,s2o=sun('side2',.5)
def aim(ob,v): ob.rotation_quaternion=Matrix(F.frame_from(v).tolist()).to_quaternion()
# surroundings in view space: ground, horizon and sky colours along the up direction of the picture
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; t=K.N2(w); bg=t.n['Background']; g=t.n.new('ShaderNodeTexCoord'); dt=t.n.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; t.l.new(g.outputs['Generated'],dt.inputs[0]); up=dt.inputs[1]; v=dt.outputs['Value']
CG,CH_,CS=[t.n.new('ShaderNodeRGB') for _ in range(3)]; lo=t.mix(t.smooth(v,-.42,.02),CG.outputs[0],CH_.outputs[0]); painted=t.mix(t.smooth(v,.02,.75),lo,CS.outputs[0]); bg.inputs[1].default_value=1.
mp=t.n.new('ShaderNodeMapping'); t.l.new(g.outputs['Generated'],mp.inputs[0]); env=t.n.new('ShaderNodeTexEnvironment'); env.image=bpy.data.images.load(B.sky_file('2k')); t.l.new(mp.outputs[0],env.inputs[0]); real=t.mix(t.smooth(v,-.03,.03),CG.outputs[0],env.outputs[0]); FA=t.n.new('ShaderNodeValue'); surroundings=light.Surroundings(t,t.mix(FA.outputs[0],painted,real),middle=False); t.l.new(surroundings.out,bg.inputs[0])          # up to the cloud: the sky photograph of the scene above, the light of the ground below
Y=(0,1,0); O=(0,0,1)
# time; way to the light in view space (x right, y up, z to viewer), its colour and strength; ground, horizon, sky colour; up
KT=[(11.25,None,(1,.885,.755),7.0,(.34,.29,.29),(.62,.60,.62),(.34,.42,.56),Y),        # morning sun among the blossoms
 (13.0,None,(1,.885,.755),7.0,(.26,.25,.17),(.80,.80,.80),(.24,.34,.52),Y),(15,None,(1,.885,.755),6.6,(.16,.17,.09),(.78,.86,.95),(.20,.30,.50),Y),
 (20.25,None,(1,.90,.78),6.6,(.13,.15,.08),(.80,.88,.96),(.20,.31,.52),Y),(21.4,None,(1,.92,.84),5.0,(.35,.38,.38),(.85,.90,.95),(.40,.50,.66),Y),
 (22.5,(.1,.75,.6),(1,1,1),1.6,(.78,.82,.86),(.95,.98,1.02),(1.05,1.08,1.12),Y),                                                    # inside the cloud
 (23.5,(-.35,.75,.5),(1,.96,.88),6.4,(.20,.19,.15),(.75,.84,.95),(.20,.32,.56),Y),(27,(-.6,.55,.4),(1,.89,.70),6.4,(.36,.29,.19),(.85,.82,.76),(.24,.33,.50),Y),
 (29.3,(-.62,.26,-.35),(1,.66,.36),6.0,(.16,.13,.12),(.95,.66,.44),(.28,.30,.44),Y),(30.8,(.05,.12,-.8),(1,.50,.32),3.2,(.10,.09,.12),(.80,.44,.38),(.22,.23,.40),Y),
 (33.5,(0,.06,-.9),(1,.56,.38),2.3,(.15,.12,.12),(.56,.34,.31),(.13,.15,.29),Y),(36,(.25,-.7,.45),(1,.72,.44),1.5,(.24,.16,.10),(.22,.15,.17),(.045,.06,.15),Y),
 (40.6,(-.5,-.15,-.5),(1,.66,.42),1.3,(.18,.12,.08),(.20,.14,.17),(.04,.055,.14),Y),(42.4,(-.78,.22,-.55),(1,.70,.60),2.3,(.06,.07,.10),(.34,.28,.32),(.17,.21,.34),Y),(44.,(-.78,.28,-.5),(1,.72,.66),1.7,(.07,.08,.11),(.34,.32,.39),(.24,.29,.43),Y),
 (45,(-.3,.85,.35),(.80,.87,1),.55,(.09,.10,.13),(.30,.32,.41),(.27,.32,.46),Y),(53.6,(-.3,.85,.35),(.80,.87,1),.55,(.09,.10,.13),(.30,.32,.41),(.27,.32,.46),Y)]      # the open evening sky over the church
kt=[q[0] for q in KT]
def lerp(t,i,f=None): V=np.array([np.atleast_1d(f(q) if f else q[i]) for q in KT],float); return np.array([np.interp(t,kt,V[:,j]) for j in range(V.shape[1])])
def sunview(t): p,R,U,Fv,*_=B.pose(min(t,21.4)); return np.array([post.SUN@R,post.SUN@U,-(post.SUN@Fv)])
def keydir(t):
    b=lerp(t,1,lambda q:q[1] or sunview(q[0])); return F.norm(sunview(t)) if t<=21.4 else F.norm(b)
def wave(t,k): return .5+.25*math.sin(t*2.3*k+k)+.15*math.sin(t*5.1*k+2*k)+.10*math.sin(t*9.7+3.1*k)
# at the church: the lamps of the foyer and of the porch, from their true side, and the asphalt, of which only the shadow of the petal is seen
lamp,lampo=sun('porch',.09); lamp.color=(1,.69,.41); PORCH=np.array([-5.12,1.595,2.94])          # metres right of the entrance, north of its face, up
def sky_(t): return float(spec.mix(1.,.80,spec.smooth(t,45.4,50.))*spec.mix(1.,.235,spec.smooth(t,52.2,54.4))) if t>45 else 1.
def lamps(t): up_=lambda t0,d: float(1-math.exp(-(t-t0)/d*3.2)) if t>t0 else 0.; return .22*up_(45.62,.22)+.13*up_(46.08,.22)+.65*up_(46.55,.30)
g_=bpy.data.meshes.new('asphalt'); q=.16; g_.from_pydata([(-q,-q,0),(q,-q,0),(q,q,0),(-q,q,0)],[],[(0,1,2,3)]); gm=K.N2(bpy.data.materials.new('asphalt')); gm.n['Principled BSDF'].inputs['Base Color'].default_value=(.11,.115,.13,1); gm.n['Principled BSDF'].inputs['Roughness'].default_value=.9; g_.materials.append(bpy.data.materials['asphalt']); floor=bpy.data.objects.new('asphalt',g_); col.objects.link(floor); floor.is_shadow_catcher=True; floor.rotation_mode='QUATERNION'
scene_sun,scene_lamp=sun('sun of the scene',.03)
shoot=SH.Shooter(sc,0,0)
for f in OUT:
    t=f/24; hf=angle(t); n=window(cd,t,hf); mo=[]
    for h in (-1,0,1): u=min(max(t+h/24,FT.T0),53.5); u=u if spec.petal(u) is not None else t; mo.append((f+h,u,FT.view(u,angle(u)),FT.orient(u)))          # the petal as the lens sees it just before, at and after this moment
    FT.pose(o,mo)
    aim(keyo,keydir(t)); key.color=lerp(t,2); key.energy=float(lerp(t,3)[0]); CG.outputs[0].default_value=(*lerp(t,4),1); CH_.outputs[0].default_value=(*lerp(t,5),1); CS.outputs[0].default_value=(*lerp(t,6),1); out_=1-float(spec.smooth(t,20.9,22.)); FA.outputs[0].default_value=out_
    p_,R,U,Fv,*_=B.pose(min(t,22.2)); V=np.stack([R,U,-Fv],1); upv=F.norm(lerp(t,7)*(1-out_)+V[2]*out_); up.default_value=upv.tolist(); cz,sz=math.cos(B.HDRI_ROT),math.sin(B.HDRI_ROT); mp.inputs['Rotation'].default_value=Matrix((np.array([[cz,-sz,0],[sz,cz,0],[0,0,1.]])@V).tolist()).to_euler('XYZ')
    city=float(spec.smooth(t,34.2,35.6)*(1-spec.smooth(t,41.5,43.5))); aim(s1o,(-.85,-.1,.35)); s1.color=(1.,.34+.2*wave(t,.6),.50); s1.energy=1.5*city*wave(t,1.)+1e-6; aim(s2o,(.88,.05,.25)); s2.color=(.30,.62+.2*wave(t,.8),1.); s2.energy=1.25*city*wave(t,1.37)+1e-6      # signs of the Strip sliding past on both sides
    # The petal is an off-axis crop of the same camera, with the light
    # coming through the trusses and the cloud sampled at this exact frame.
    illumination=light.at(t)
    ev=B.ev(t)
    surroundings.set(illumination,t,ev)
    scene_sun.energy=0.
    if illumination is not None:
        v,c,ang=light.lamp(illumination,t,middle=False)
        weight=illumination['k']
        aim(scene_lamp,v)
        scene_sun.angle=ang
        scene_sun.color=(c/max(c.max(),1.e-9)).tolist()
        scene_sun.energy=float(c.max())*weight/2**ev
        if os.environ.get('ONE_PETAL_LIGHT'):
            # A real sky and a real sun already light the flower. Keep the
            # sun until cloud takes it away. At dusk the signs pick up the
            # colour and intensity of actual street and window lights.
            key.energy*=1-weight*float(spec.smooth(f, 496, 530))
            if 805 <= f < 1047:
                m=illumination['light']
                for lamp_,strip_ in ((s1,m[:, :15]),(s2,m[:, -15:])):
                    source=np.mean(strip_**1.55, axis=(0,1))**(1/1.55)
                    hue=source/max(float(source.max()), 1.e-5)
                    lamp_.color=(.50*np.array(lamp_.color)+.50*hue).tolist()
                    lamp_.energy*=float(np.clip(.38+6.*(source@light.LUM), .46, 1.14))
        else:
            key.energy*=1-weight
    floor.hide_render=not 44.9<t<52.95; lamp.energy=1e-6
    if t>43.5: # the church: up is the true way up, the light of the sky sinks, the lamps come on
        U_,h_,at_=FT.ground(t); a=FT.view(t,hf); k=float(spec.smooth(t,43.5,45.)); up.default_value=F.norm(np.array(up.default_value)*(1-k)+U_*k).tolist(); bg.inputs[1].default_value=sky_(t); key.energy*=sky_(t); aim(keyo,F.norm(keydir(t)*(1-k)+(np.stack([(1,0,0),U_,np.cross((1,0,0),U_)],1)@F.norm((-.3,.85,.35)))*k)); aim(lampo,F.norm(at_(PORCH)-a)); lamp.energy=4.2*lamps(t)+1e-6; low=FT.contact(t,a); floor.location=low-U_*(low@U_+h_+2e-5); floor.rotation_quaternion=Matrix(F.frame_from(U_+.12*F.norm(np.array((0,0,1.))-U_*U_[2])).tolist()).to_quaternion()          # asphalt is rough: seen this flat, its grain leans toward the lens and shows the shadow that a smooth floor would hide
    cd.dof.focus_distance=max(.05,float(-FT.view(t,hf)[2])) if 11.75<t<44.6 else float(-FT.view(t,hf)[2]); cd.dof.aperture_fstop=cd.lens/1000/soft(t); sc.cycles.samples=A.spp or (max(16,min(48,int(22000/n))) if A.quality=='final' else 6); K.foot(track.canvas(t)*S*1e6/n)
    img,_,al=shoot.shoot(f); q=finish(f,img,al,B.ev(t))
    if f in held: k=float(spec.smooth(f,293,306)); h=held.pop(f); q[...,:3]=h[...,:3]*(1-k)+q[...,:3]*k; q[...,3]=h[...,3]*(1-k)+q[...,3]*k
    save(f,q)
sys.stdout.flush(); os._exit(0)
