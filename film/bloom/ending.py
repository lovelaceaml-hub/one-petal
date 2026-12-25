"""Section "ending": one soft light becomes the light inside a living blossom. 70.9 to 78.75 s. The same flower as in section bloom.
All the light comes from deep in the cup and passes through real petal tissue. No rays, no ring, nothing painted on top but the soft bloom of a lens."""
import bpy, math, numpy as np
from mathutils import Matrix
from scipy.interpolate import PchipInterpolator as Pc
import spec, post, ptex as T, flora as F, look as K, cherry as CH, film as FL, shot as SH
HF=30.                                            # calm longer lens for the still life
_lw=Pc([70.,71.2,71.9,72.6,73.3,74.2,75.5,77.,80.],np.log10([.0085,.0098,.0165,.0310,.0470,.0580,.0645,.0672,.0692]))   # frame width at the blossom, metres
REST=(.74,.50)
def shift(t): return float(spec.smooth(t,71.8,75.2))
def beat(t):
    """One soft swell per beat of the music, like a resting heart."""
    ph=(t*spec.BPM/60.)%1.; return math.exp(-((ph-.16)/.13)**2)+.35*math.exp(-((ph-.46)/.16)**2)+math.exp(-((ph-1.16)/.13)**2)
def ease(t,a,b): return float(spec.smooth(t,a,b))
SEED=23                                           # which blossom
E0=.0027                                          # strength of the inner light, watts
class Section:
    note=''
    def __init__(s,a,RW,RH,FR):
        s.sc=sc=SH.fresh(); s.col=col=sc.collection; s.W,s.H=RW,RH; s.FR=FR; s.a=a; s.cfg=SH.setup(sc,RW,RH,a,dict(final=20,draft=4)); sc.render.film_transparent=True; FI=T.ensure(F.NP,a.threads)
        w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.55,.50,.95,1); b.inputs[1].default_value=0.; s.bg=b.inputs[1]
        s.amp=[]
        def glow(t,y,e,vein,rnd):
            """Light that has travelled inside the tissue: strongest at the foot of the petal and along the veins, which carry it outward."""
            v=t.n.new('ShaderNodeValue'); v.outputs[0].default_value=0.; s.amp.append(v.outputs[0]); fall=t.ramp(y,[(0.,(.80,.80,.80)),(.14,(.50,.50,.50)),(.34,(.36,.36,.36)),(.66,(.22,.22,.22)),(1.,(.135,.135,.135))]); sp=t.new('ShaderNodeSeparateColor',i0=fall); k=t.math('MULTIPLY',sp.outputs[0],t.math('MULTIPLY',t.math('ADD',.72,t.math('MULTIPLY',t.noise(2300.,4.,.66),.56)),t.math('ADD',.36,t.math('MULTIPLY',t.math('POWER',vein,1.7),t.math('ADD',.12,t.math('MULTIPLY',t.noise(260.,2.,.5),1.15)))))); c=t.ramp(y,[(0.,(1.,.50,.33)),(.30,(1.,.40,.38)),(1.,(1.,.42,.50))]); return c,t.math('MULTIPLY',k,v.outputs[0])
        def ember(t): v=t.n.new('ShaderNodeValue'); v.outputs[0].default_value=0.; s.amp.append(v.outputs[0]); return t.mix(t.noise(700.,3.,.6),(.34,.035,.040),(.62,.14,.075)),t.math('MULTIPLY',v.outputs[0],.045)        # sepals behind the petals: a little of the light reaches them too
        M=K.flower_mats(FI,True,True,glow,'lit',at=4.2,sepal=ember); s.M=Mx=F.frame_from(F.norm([-.40,-.88,.27]),(0.1,0,1))@F.rotz(math.radians(50))
        lay=F.layout(0,1.,True); r=np.random.default_rng(SEED); L2=[]
        for i,(k,f,az,el,tw,z) in enumerate(lay): L2.append((i,F.Form(400+i*3) if i else F.Form(431),az+r.normal(0,.05),[.36,.27,.42,.31,.47][i],tw,z))
        for q in L2: q[1].flip=0.; q[1].b1=float(np.clip(q[1].b1,-.42,.02)); q[1].b2=float(np.clip(q[1].b2,-.25,.1)); q[1].fold*=1.30; q[1].ruf*=1.30; q[1].cru*=1.15
        m=F.Mesh(); q=360 if RW>2000 else 260; F.flower(m,SEED,hi=2,lay=L2,ns=[q]*5,nst=34,age=.35); s.fl=SH.link(col,F.to_blender(m,'blossom',M),Mx)
        L=Mx@np.array([0,0,-.0009]); s.L=L; s.C=Mx@np.array([0,0,.002]); ax=Mx[:,2]
        # stalk, the closed buds beside it and the twig, all to the right and behind
        node=-ax*.031+np.array([.013,.006,-.016]); m=F.Mesh(); toL=lambda p:(np.asarray(p)-node)*1e3; F.stalk(m,toL(-ax*.0074),F.norm(toL(-ax*.0074)),r,2,axis=ax); sq=F.Mesh(); F.scales(sq,r,1,5); sp=F.norm([-.55,-.1,.62]); m.put(sq.pack(),F.frame_from(sp),sc=.7)
        for c,d,sd,sz in (((.031,.018,-.014),(.62,-.10,.50),21,.92),): b_=F.Mesh(); F.bud(b_,sd,sz,1,40); d=F.norm(d); m.put(b_.pack(),F.frame_from(d),toL(c)); foot=toL(np.array(c)-d*.0074*sz); F.stalk(m,foot,F.norm(foot),r,1,axis=d)
        s.back=SH.link(col,F.to_blender(m,'stalk_and_buds',K.flower_mats(FI,True,True,None,'dim')),np.eye(3),node)
        mt=CH.twig_mat(); p=node+np.array([[.075,.030,-.030],[.050,.021,-.018],[.026,.010,-.0085],[.0075,.003,-.0035],[-.008,.0035,.0015]])-sp*.0095; from scipy.interpolate import CubicSpline; u=np.linspace(0,1,120); C=CubicSpline([0,.3,.6,.85,1],p)(u); col.objects.link(bpy.data.objects.new('twig',CH.twig_mesh(C,np.interp(u,[0,1],[.0036,.0019]),[mt],'twig',k=72,ds=.00025)))
        # the light: a small warm glow low in the cup
        l=bpy.data.lights.new('heart','POINT'); l.color=(1.,.60,.42); l.shadow_soft_size=.0013; s.light=l; o=bpy.data.objects.new('heart_light',l); o.location=L; col.objects.link(o)
        def area(n,p,c,size,to=(0,0,0)): l=bpy.data.lights.new(n,'AREA'); l.color=c; l.shape='DISK'; l.size=size; o=bpy.data.objects.new(n,l); o.location=p; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Matrix(F.frame_from(np.array(p)-np.array(to)).tolist()).to_quaternion(); col.objects.link(o); return l
        s.rim=area('rim',(.09,.12,.11),(.88,.80,1.),.06); s.fill=area('fill',(-.19,-.07,.12),(1.,.68,.72),.09)
        s.cam=SH.camera(sc,1e-4); co=s.cam; cam=co.data; cam.lens=18/math.tan(math.radians(HF)/2)
        for f in range(min(FR)-1,max(FR)+2):
            p,sx,sy,_=s.pose(f/24); co.location=p; co.rotation_euler=(math.radians(90),0,0); cam.shift_x=-(sx-.5); cam.shift_y=(sy-.5)*RH/RW; fd=float(s.L[1]-p[1])-.0015; cam.dof.focus_distance=fd; cam.dof.aperture_fstop=cam.lens/1000/max(fd*(.10*(1-ease(f/24,71.8,73.6))+.30*(1-ease(f/24,71.3,72.5))+.016),1e-7)
            for o,k in ((co,'location'),(cam,'shift_x'),(cam,'shift_y'),(cam.dof,'focus_distance'),(cam.dof,'aperture_fstop')): o.keyframe_insert(k,frame=f)
        s.shoot=SH.Shooter(sc,0)
    def pose(s,t):
        """Lens looks along +y. The aim slides from the light (exact frame centre) to the centre of the blossom at REST."""
        k=shift(t); aim=s.L*(1-k)+s.C*k; W=10**float(_lw(t)); D=W/2/math.tan(math.radians(HF)/2); return aim-np.array([0,D,0]),.5+(REST[0]-.5)*k,.5+(REST[1]-.5)*k,W
    def frame(s,f):
        t=f/24; p,sx,sy,W=s.pose(t); b=beat(t)*ease(t,72.2,73.6); on=ease(t,71.27,73.1); pul=1+.16*b
        for v in s.amp: v.default_value=1.95*on*(1+.22*b)
        s.light.energy=E0*on*pul+1e-12; s.fill.energy=.062*ease(t,71.7,73.8)+1e-12; s.rim.energy=.042*ease(t,71.9,74.)+1e-12; s.bg.default_value=.010*ease(t,71.27,72.3)
        night=post.lin(spec.C['night']); k=ease(t,71.27,72.4); d=s.L-p; q=1/(2*math.tan(math.radians(HF)/2)*d[1]); cx=sx+d[0]*q; cy=sy-d[2]*q*s.W/s.H; b_=getattr(s.a,'crop',None) or (0,0,1,1); y,x=np.mgrid[int(round(b_[1]*s.H)):int(round((b_[1]+b_[3])*s.H)),int(round(b_[0]*s.W)):int(round((b_[0]+b_[2])*s.W))].astype(np.float32); x=(x+.5)/s.W-cx; y=((y+.5)/s.H-cy)*s.H/s.W; r2=x*x+y*y
        # behind the flower: deep warm dark, a little lighter around the blossom, quiet on the left
        warm=post.lin((62,24,40)); deep=post.lin((19,9,16)); bx=.5+(REST[0]-.5)*shift(t); g_=np.exp(-((x+cx-bx)**2+(y)**2)/.115)[...,None]; back=night*(1-k)+(deep+warm*.62*g_)*k; out=back
        if t>=71.27:
            img,_,al=s.shoot.shoot(f); img=img[:len(back),:back.shape[1]].astype(np.float32); al=al[:len(back),:back.shape[1]]; disp=FL.film(SH.halation(img,s.W,.055*on),.55); lin_=post.lin(disp*255.); al=al[...,None]; cov=np.clip(al,0,1); out=lin_+back*(1-cov)
        # the point of light that the universe has become, melting into the glow of the cup
        G0=post.lin(spec.C['glow']); g=ease(t,71.35,72.9); d0=12/1920; dd=d0*(1-g)+.020*g; a=np.exp(-r2*4*math.log(2)/dd**2)[...,None]*(1-.90*g); out=out+G0*a*(1-np.clip(out/np.maximum(G0,1e-3),0,1))
        for sig,amp in ((.030,.10),(.085,.050),(.20,.022)): e=np.exp(-r2/(2*(sig*(.35+.65*g))**2))[...,None]*(np.array([1.,.52,.40])*amp*g*pul); out=out+e*(1-np.minimum(out,1))
        return SH.to8(out,f)
    def save(s,fn): bpy.ops.wm.save_as_mainfile(filepath=fn)
