"""Section "bloom": hero petal, flower, cluster, branch, tree, Pangyo Temple, west into cloud. 8.9 to 22.9 s."""
import bpy, math, os, numpy as np
from mathutils import Matrix, Quaternion
from scipy.interpolate import PchipInterpolator as Pc, CubicSpline
import spec, flight as FT, geom as G, post, ptex as T, flora as F, look as K, cherry as CH, near as NR, grove as GV, film as FL, shot as SH
from common import *
P0=np.array([40.,-57.,5.])                     # hero petal in building space (front centre of the temple on the ground is 0,0,0)
FWD=0.; EL0=math.radians(9.)    # the lens looks this way (from +y toward +x) and this far down at the petal
def dirv(yaw,pit): return np.array([math.sin(yaw)*math.cos(pit),math.cos(yaw)*math.cos(pit),math.sin(pit)])
def cam_axes(yaw,pit,roll=0.):
    F=dirv(yaw,pit); R=np.array([math.cos(yaw),-math.sin(yaw),0.]); U=np.cross(R,F); c,s=math.cos(roll),math.sin(roll); return R*c-U*s,U*c+R*s,F
D0=-dirv(FWD,-EL0)                             # unit vector petal to lens
T1=14.25; TF=17.0
def _dist():
    """Distance petal to lens. Follows spec.W_small up to T1, then eases to a near float at 17 s."""
    tt=np.arange(8.8,TF+.0005,.001); W=spec.W_small(tt); D=W/2/np.tan(np.radians(spec.hfov(tt))/2); i=int(np.searchsorted(tt,T1)); lv=np.gradient(np.log(D),tt)[i]
    t2=tt[i:]; v=D[i]*lv*np.exp(lv*.55*np.minimum(t2-T1,.55)*(1-.0*t2)); x=np.clip((t2-T1-.25)/(TF-T1-.25),0,1); e=(1-x)**1.75*(1+1.75*x); vv=D[i]*lv*np.exp(np.cumsum(np.where(t2-T1<.55,lv*(1-(t2-T1)/.55),0))*.001)*e+1.3*(1-e)
    D[i:]=D[i]+np.concatenate([[0],np.cumsum((vv[1:]+vv[:-1])/2*.001)]); return Pc(tt[::10],D[::10]),float(D[-1])
DIST,DF=_dist()
def _early(t):
    t=float(t); D=float(DIST(min(t,TF))); k=float(spec.smooth(t,13.9,17.6)); az=FWD-math.radians(6)*k; el=EL0+math.radians(17)*k
    return P0-dirv(az,-el)*D
_p17=_early(TF); _v17=(_early(TF)-_early(TF-.02))/.02
_KT=[17,17.55,18.2,18.85,19.5,20.25,20.9,21.5,22.1,22.9]
_KP=np.array([_p17,_p17+[-.3,1.5,.8],(39,-79.5,28),(28,-51,40.5),(20,-19,55),(27,9,74),(72,40,128),(185,101,218),(410,221,325),(880,470,465)])
_path=CubicSpline(_KT,_KP,bc_type=((1,_v17),(1,np.array([640.,340.,200.]))))
_yaw=Pc([8,12.3,13.2,14.0,15.0,16.0,17.0,17.6,18.3,18.9,19.6,20.3,21.0,21.6,24],[0,0,-1.5,-6,-16,-25.5,-29.5,-29.2,-26,-17,9,42,58,62,62])
_pit=Pc([8,12.3,13.2,14.0,15.0,16.0,17.0,17.6,18.3,18.9,19.6,20.3,21.0,21.8,22.4,24],[-9,-9,-8.5,-6.5,-2.2,-1.4,-1.6,-1.4,.2,-4.5,-11,-10.5,-7.5,-4.5,-3,-2])
_rol=Pc([8,17.5,18.6,19.5,20.2,21.0,21.9,24],[0,0,1.5,9,12,7,1.5,0])
def pose(t):
    t=float(t); p=_early(t) if t<=TF else _path(t); R,U,F=cam_axes(math.radians(float(_yaw(t))),math.radians(float(_pit(t))),math.radians(float(_rol(t)))); D=float(DIST(min(t,TF)))
    k=float(spec.smooth(t,13.9,15.0)); foc=D*(1-k)+max(D,1)*k*2.6; ap=.085*(1-float(spec.smooth(t,12.4,14.6)))*D # aperture width shrinks to nothing as the scale becomes a landscape
    return p,R,U,F,float(spec.hfov(t)),foc,ap
WH0,WH1=21.7,22.2
SUN_E,SUN_C=7.0,(1.,.885,.755)                  # low morning sun: strength and colour
SKY_E=1.0                                       # sky light
HDRI='qwantani_late_afternoon_puresky_%s.hdr'; HDRI_ROT=math.radians(-36.07)-math.atan2(post.SUN[1],post.SUN[0])       # sky photograph (CC0) and the turn that brings its sun to ours
Z1,Z2=246,306                                   # first frames of zone 1 (cluster and branch) and zone 2 (tree, lawn, temple)
MB1=346                                         # up to here the shutter is open during the render itself; later the blur is made from depth
def zone(f): return 0 if f<Z1 else 1 if f<Z2 else 2
def early(t): return _early(t)-P0
def lens(f): p,R,U,Fv,hf,_,_=pose(f/24); return p-P0,R,U,Fv,hf
class Section:
    note=''
    def __init__(s,a,RW,RH,FR):
        s.a=a; s.W,s.H=RW,RH; s.N=post.noise3(); s.M=post.cloudmap(); s.need=[f for f in FR if f/24<WH1]; s.z=None; s.FI=T.ensure(F.NP,a.threads)
        if s.need: s.start(zone(s.need[0]))
    def start(s,z):
        """Builds the part of the world that these frames can see. What is far, small or blurred there is lighter in memory, never different in place."""
        s.z=z; s.sc=sc=SH.fresh(); s.col=col=sc.collection; s.need_z=[f for f in s.need if zone(f)==z]; s.cfg=SH.setup(sc,s.W,s.H,s.a,dict(final=(16,14,10)[z],draft=3)); s.spp=sc.cycles.samples
        w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; b=nt.nodes['Background']; e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(sky_file('2k' if z<2 else '4k')); mp=nt.nodes.new('ShaderNodeMapping'); tc=nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value=(0,0,HDRI_ROT); nt.links.new(tc.outputs['Generated'],mp.inputs[0]); nt.links.new(mp.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],b.inputs[0]); b.inputs[1].default_value=SKY_E; w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=512
        l=bpy.data.lights.new('sun','SUN'); l.energy=SUN_E; l.angle=math.radians(.9); l.color=SUN_C; lo=bpy.data.objects.new('sun',l); col.objects.link(lo); lo.rotation_mode='QUATERNION'; lo.rotation_quaternion=Matrix(F.frame_from(post.SUN).tolist()).to_quaternion()
        sc.cycles.transparent_max_bounces=24 if z==2 else 8; old=set(bpy.data.materials)
        s.live=GV.build(col,early,s.FI,zone=z,far_trees=[(q[0]-P0[0],q[1]-P0[1],q[2],q[3]) for q in FAR_TREES])
        near_=set(bpy.data.materials)-old; s.temple(col);      # also in zone 0, out of sight: ground and building shape the light in the shadows
        if z<2: lighten()
        s.hz=[haze(m) for m in bpy.data.materials if m not in near_]
        fall=GV.Falling(col,s.live,z)
        s.shoot=SH.Shooter(sc,30000. if z==2 else 0); pk=SH.padk(s.W); fall.keys(sorted(s.need_z)[:1]+[f for f in range(min(s.need_z)+1,min(max(s.need_z),470)+1)],lambda f: pose(f/24)[0]-P0); co=SH.camera(sc); cam=co.data; s.cam=cam; co.rotation_mode='QUATERNION'; q0=None; fs=s.need_z
        for f in range(min(fs)-1,max(fs)+2):
            p,R,U,Fv,hf,foc,ap=pose(f/24); q=Matrix(np.stack([R,U,-Fv],1).tolist()).to_quaternion()
            if q0 is not None and q.dot(q0)<0: q.negate()
            q0=q; co.location=p-P0; co.rotation_quaternion=q; cam.lens=18/math.tan(math.radians(hf)/2)*pk; cam.dof.focus_distance=foc; cam.dof.aperture_fstop=min(max(cam.lens/1000/max(ap,1e-9),1e-6),1e6)
            for o,k in ((co,'location'),(co,'rotation_quaternion'),(cam,'lens'),(cam.dof,'focus_distance'),(cam.dof,'aperture_fstop')): o.keyframe_insert(k,frame=f)
        if 'fly' in s.live and max(fs)>=FT.STIR*24: FT.key(s.live['fly'],range(max(min(fs),int(FT.STIR*24))-1,max(fs)+2),lens)      # the loose petal: the lens sees it in the petal layer, here it throws its shadow
    def temple(s,col):
        T_=Matrix.Translation((-P0).tolist())
        g=lambda *a,**k: simple(*a,**k); M={}
        def glassm(name,deep,tint,lo_,hi_):
            m=mat(name); t=NT(m); v=t.new('ShaderNodeAttribute'); v.attribute_name='Col'; lw=t.new('ShaderNodeLayerWeight',Blend=.32); d=t.new('ShaderNodeBsdfDiffuse',i0=t.mixc(1.,deep,v.outputs[0],'MULTIPLY')); fc=t.new('ShaderNodeLayerWeight',Blend=.5); gl=t.new('ShaderNodeBsdfGlossy',i0=t.mixc(1.,t.mixc(t.smooth(fc.outputs[1],.10,.52),tint,(1.,.90,.80)),v.outputs[0],'MULTIPLY'),Roughness=.03)
            fac=t.math('ADD',lo_,t.math('MULTIPLY',lw.outputs[1],hi_-lo_)); mx=t.new('ShaderNodeMixShader',i0=fac); t.l.new(d.outputs[0],mx.inputs[1]); t.l.new(gl.outputs[0],mx.inputs[2]); t.l.new(mx.outputs[0],t.n['Material Output'].inputs[0]); return m
        M['glass']=glassm('glass',(.012,.085,.24),(.36,.62,.95),.50,.92); M['green']=glassm('green',(.02,.16,.15),(.42,.80,.74),.40,.85)
        M['white']=g('white',(.80,.81,.82),.55,attr=True); M['tan']=g('tan',(.56,.37,.25),.75); M['grey']=g('grey',(.50,.52,.55),.7); M['dark']=g('dark',(.035,.04,.05),.3); M['roof']=g('roof',(.62,.62,.60),.9); M['soffit']=g('soffit',(.60,.61,.63),.8); M['gold']=g('gold',(.50,.33,.10),.45)
        sg=mat('sign'); t=NT(sg); b=t.n['Principled BSDF']; b.inputs['Base Color'].default_value=(.92,.92,.92,1); b.inputs['Emission Color'].default_value=(1,1,1,1); b.inputs['Emission Strength'].default_value=.16; M['sign']=sg
        bl=bpy.data.collections.new('bld'); col.children.link(bl); G.temple(bl,M)
        ko=bpy.data.fonts.load('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'); en=bpy.data.fonts.load('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'); zS=G.Z0+G.H_G*.933
        G.text_mesh('하나님의교회 세계복음선교협회',ko,1.55,25.2,zS-1.72,-12.9,.12,sg,bl,off=.32,name='sign_ko',weight=.022)
        G.text_mesh('www.watv.org',en,1.25,10.4,zS-3.45,-8.4,.10,sg,bl,off=.32,name='sign_www')
        G.text_mesh('하나님의교회 세계복음선교협회',ko,.80,9.6,15.55,-7.9,.06,sg,bl,False,-3.6,.06,'portal_ko',.012); G.text_mesh('WORLD MISSION SOCIETY CHURCH OF GOD',en,.55,9.8,14.75,-8.0,.06,sg,bl,False,-3.6,.06,'portal_en')
        s.land(bl)
        for o in bl.objects: o.matrix_world=T_@o.matrix_world
    def land(s,col):
        """Plaza, road, lawn, pines, hedges, hills, city blocks and the sea."""
        r=np.random.default_rng(21)
        ground=mat('ground'); t=NT(ground); v=t.new('ShaderNodeAttribute'); v.attribute_name='Col'; tc=t.new('ShaderNodeNewGeometry'); nz=t.new('ShaderNodeTexNoise',Scale=.11,Detail=2.5); t.l.new(tc.outputs['Position'],nz.inputs['Vector']); uv=t.new('ShaderNodeUVMap'); uv.uv_map='UVMap'; ux=t.new('ShaderNodeSeparateXYZ',i0=uv.outputs[0]).outputs[0]; amp=t.math('ADD',.35,t.math('MULTIPLY',ux,2.1)); k=t.math('MAXIMUM',t.math('ADD',1.,t.math('MULTIPLY',t.math('SUBTRACT',nz.outputs[0],.5),amp)),.25); cc=t.new('ShaderNodeCombineColor',i0=k,i1=k,i2=k)
        t.l.new(t.mixc(1.,v.outputs[0],cc.outputs[0],'MULTIPLY'),t.n['Principled BSDF'].inputs['Base Color']); t.n['Principled BSDF'].inputs['Roughness'].default_value=.95; t.n['Principled BSDF'].inputs['Specular IOR Level'].default_value=.05
        bp=t.new('ShaderNodeBump',Distance=6.); t.l.new(nz.outputs[0],bp.inputs['Height']); t.l.new(t.math('MULTIPLY',ux,.8),bp.inputs['Strength']); t.l.new(bp.outputs[0],t.n['Principled BSDF'].inputs['Normal'])
        nw,ns=440,330; f=lambda n,a,b,k: (np.sinh(np.linspace(np.arcsinh(a/k),np.arcsinh(b/k),n))*k); w=f(nw,-3800,16000,260); q=f(ns,-9000,9000,260); Wg,Sg=np.meshgrid(w,q,indexing='ij'); X=Wg*G.WEST[0]+Sg*G.SOUTH[0]; Y=Wg*G.WEST[1]+Sg*G.SOUTH[1]; h,_,_,coast=G.land_h(X,Y)
        fo=np.clip((h-7)/14,0,1)[...,None]; n1=G.fbm(X/90,Y/90,61,4)[...,None]; n2=G.fbm(X/420+4,Y/420,71,3)[...,None]; forest=np.array([.175,.155,.080])*(.6+.9*n1)+np.array([.045,.07,.012])*n2; city=np.array([.30,.29,.27])*(.55+.8*n1); lawn=np.array([.25,.24,.125])*(.8+.4*n1); nr=np.exp(-(X**2+Y**2)/900**2)[...,None]; C=(city*(1-nr)+lawn*nr)*(1-fo)+forest*fo
        A=G.Acc(); A.add(np.stack([X,Y,h-.12],-1),G.grid_faces(nw,ns)[:,::-1],np.concatenate([fo,fo],-1).reshape(-1,2),0,C.reshape(-1,3)); G.obj(A.mesh('land',[ground]),col)
        sea=mat('sea'); t=NT(sea); e=t.new('ShaderNodeEmission',i0=(1.12,1.14,1.15,1),i1=1.); t.l.new(e.outputs[0],t.n['Material Output'].inputs[0]); c=G.WEST*22000; A=G.Acc(); z=-3.
        cs=[c+G.WEST*a_+G.SOUTH*b_ for a_,b_ in ((-20300,-26000),(20000,-26000),(20000,26000),(-20300,26000))]; A.add([(p[0],p[1],z) for p in cs],[(0,1,2,3)],None,0,None,False); G.obj(A.mesh('sea',[sea]),col)
        # plaza, road, kerbs
        pv=simple('pave',(.52,.50,.47),.85); rd=simple('road',(.13,.13,.135),.9); st=simple('stone',(.60,.59,.57),.8); hd=mat('hedge'); t=NT(hd); v=t.new('ShaderNodeAttribute'); v.attribute_name='Col'; t.l.new(v.outputs[0],t.n['Principled BSDF'].inputs['Base Color']); t.n['Principled BSDF'].inputs['Roughness'].default_value=.9; t.n['Principled BSDF'].inputs['Specular IOR Level'].default_value=.1
        wood=simple('pinewood',(.27,.14,.085),.85); A=G.Acc(); A.add(*G.box(-34,-27.5,-.3,36,5,.02),None,0,None,False); A.add(*G.box(-260,-41,-.3,300,-29.5,-.02),None,1,None,False); A.add(*G.box(-260,-29.5,-.3,300,-27.4,.10),None,2,None,False); A.add(*G.box(-260,-42.6,-.3,300,-41,.10),None,2,None,False); A.add(*G.box(33,-29,-.3,44,60,.0),None,1,None,False)
        for x in (-27,-21,21.5,27.5): A.add(*G.box(x-.05,-27,0,x+.05,-6,.026),None,2,None,False)
        IV,IF=G.ico(1); IV2,IF2=G.ico(2); I0,F0=G.ico(0); gr=lambda: np.array([.055,.085,.028])*r.uniform(.75,1.3)
        def blob(c,sx,sy,sz,colr,V=IV2,Fc=IF2,am=.16): d=1+r.normal(0,am,(len(V),1)); A.add(V*d*np.array([sx,sy,sz])+c,Fc,None,3,colr*(.8+.45*np.clip(V[:,2:3]*.6+.4,0,1)))
        for x0,x1,y in ((-30,-13,-24.8),(8,31,-24.8),(-30,-13,-7.2),(8,31,-6.4)): # low hedges, no flowers
            for x in np.arange(x0,x1,.95): blob(np.array([x,y+r.normal(0,.05),.42]),.68,.62,.52,gr(),IV,IF,.07)
        for x in (-11,-6.5,-1.5,3): blob(np.array([x,-25,.75]),.62,.62,.5,gr(),IV,IF,.05); A.add(*G.box(x-.35,-25.35,0,x+.35,-24.65,.45),None,2,None,False)
        for x,y,h_,lean in ((-14.5,-9.5,5.2,.6),(10.5,-11,7.8,-.8),(15.5,-9.5,9.0,.7),(20.5,-12.5,6.6,-.5),(-22,-12,5.6,.5),(27,-10.5,6.0,.4)): # sculpted pines
            u=np.linspace(0,1,9); Pn=np.stack([x+lean*np.sin(u*3.6)*1.1,y+.4*np.sin(u*4.4+x),u*h_],1); V,Fc=G.tube(Pn,np.linspace(.22,.08,9),7); A.add(V,Fc,None,4)
            for i in range(9):
                uu=.48+.52*(i/8); b0=np.array([np.interp(uu,u,Pn[:,j]) for j in range(3)]); az=i*2.4+x; ro=(1.9-1.5*(uu-.48)/.52)*h_/7.5; c=b0+np.array([math.cos(az)*ro,math.sin(az)*ro,.1+.12*r.normal()]); V,Fc=G.tube(np.array([b0-[0,0,.35],(b0+c)/2,c]),[.07,.05,.03],5); A.add(V,Fc,None,4)
                for _ in range(4): blob(c+r.normal(0,1,3)*np.array([.42,.42,.07])*h_/7.5,.85*h_/7.5,.85*h_/7.5,.27*h_/7.5,np.array([.050,.082,.024])*r.uniform(.8,1.35),IV,IF,.10)
        G.obj(A.mesh('garden',[pv,rd,st,hd,wood]),col)
        # wooded hills: brown green early spring woods in instanced patches, a few pale wild cherries
        GR=[G.grove(i+1).mesh('grove%d'%i,[hd]) for i in range(7)]; n=0; sp_=36.
        ix,iy=(q.ravel() for q in np.meshgrid(np.arange(-20,34),np.arange(-14,30),indexing='ij')); gx_=ix*sp_+(iy%2)*18+r.normal(0,5,len(ix)); gy_=iy*sp_*.88+r.normal(0,5,len(ix)); hh=lambda a_,b_: G.land_h(gx_+a_,gy_+b_)[0]; H0=hh(0,0); SX=(hh(15,0)-hh(-15,0))/30; SY=(hh(0,15)-hh(0,-15))/30
        for x,y,h0,gx,gy in zip(gx_,gy_,H0,SX,SY):
            w_=x*G.WEST[0]+y*G.WEST[1]; s_=x*G.SOUTH[0]+y*G.SOUTH[1]; hill=w_<60 and h0>3.; west=w_>=60 and abs(s_)<520 and w_<1120
            if not(hill or west) or (-150<x<112 and -160<y<50) or (-62<x<86 and y<100) or math.hypot(x,y)>900 and w_<60: continue
            m=G.frame_from(G.norm([-gx,-gy,1.]),(1,0,0))@G.rotz(r.uniform(0,6.28))*r.uniform(.9,1.15); X=np.eye(4); X[:3,:3]=m; X[:3,3]=[x,y,h0-.5]; G.obj(GR[n%7],col,Matrix(X.tolist()),'gr'); n+=1
        s.ngrove=n
        # plain grey blocks: a few near ones behind and to the right, many far ones in the valleys
        blk=mat('blocks'); t=NT(blk); v=t.new('ShaderNodeAttribute'); v.attribute_name='Col'; ge=t.new('ShaderNodeNewGeometry'); sp=t.new('ShaderNodeSeparateXYZ',i0=ge.outputs['Position']); nn=t.new('ShaderNodeSeparateXYZ',i0=ge.outputs['Normal']); cd=t.new('ShaderNodeCameraData')
        band=t.smooth(t.math('ABSOLUTE',t.math('SUBTRACT',t.math('FRACT',t.math('MULTIPLY',sp.outputs[2],1/3.)),.5)),.20,.26); near=t.math('SUBTRACT',1.,t.smooth(cd.outputs[2],250,700)); wall=t.math('SUBTRACT',1.,t.math('ABSOLUTE',nn.outputs[2])); amt=t.math('MULTIPLY',t.math('MULTIPLY',t.math('SUBTRACT',1.,band),near),t.math('MULTIPLY',wall,.42)); t.l.new(t.mixc(amt,v.outputs[0],(.16,.18,.21)),t.n['Principled BSDF'].inputs['Base Color']); t.n['Principled BSDF'].inputs['Roughness'].default_value=.8
        A=G.Acc()
        def block(x,y,a_,b_,h_,rot,c,z=0.): V,Fc=G.box(-a_/2,-b_/2,-4,a_/2,b_/2,h_); A.add(V@G.rotz(rot).T+[x,y,z],Fc,None,0,c,False)
        for x,y,h_ in ((96,-34,30),(118,6,34),(74,-150,30)): block(x,y,30,13,h_,.35,np.array([.62,.60,.58]))
        for x in np.arange(-250,300,42): # low houses and flats across the street, seen only as reflections in the glass
            for y in (-165,-205,-250,-300): block(x+r.uniform(-8,8),y+r.uniform(-8,8),r.uniform(14,26),r.uniform(12,20),r.uniform(7,15),r.uniform(-.2,.2),np.full(3,r.uniform(.17,.25))*[1,.97,.93])
        Wc=np.abs(r.normal(0,2300,9000))-500; Sc=r.normal(0,1900,9000); Xc=G.WEST[0]*Wc+G.SOUTH[0]*Sc; Yc=G.WEST[1]*Wc+G.SOUTH[1]*Sc; Hc,_,_,Co=G.land_h(Xc,Yc)
        ok=(np.hypot(Xc,Yc)>230)&(Hc<=7)&(Wc<Co-250)&~((np.abs(Sc)<640)&(Wc<1900))
        for q in np.where(ok)[0][:1500]:
            tall=r.random()<.10; block(Xc[q],Yc[q],r.uniform(16,38),r.uniform(12,20),r.uniform(26,46) if tall else r.uniform(6,18),.35+(1.5708 if r.random()<.4 else 0),np.full(3,r.uniform(.24,.42))*[1,.98,.95],Hc[q])
        G.obj(A.mesh('blocks',[blk]),col)
    def save(s,fn): bpy.ops.wm.save_as_mainfile(filepath=fn)
    # ------------------------------------------------------------ one frame
    def frame(s,f):
        t=f/24; cl=post.lin(spec.C['cloud']); s.note=''
        if t>=WH1: # full soft cloud, a hint of drifting tone within about 3 levels
            y,x=np.mgrid[0:s.H,0:s.W]/s.W; z=(t-22)*.12; v=sum(post_wave(x*k+z*k*.7+p,y*k*1.6+p*2) for k,p in ((2.1,.3),(3.7,1.9)))*.5; return SH.to8(cl*(1+.018*v[...,None]),f)
        if zone(f)!=s.z: s.start(zone(f))
        sh=getattr(s.a,'shutter',.5); inside=f<=MB1 and sh>0; s.sc.render.use_motion_blur=inside; s.live['petal0'].hide_render=t>=FT.STIR-1e-6; K.foot(2e6*float(DIST(min(t,TF)))*math.tan(math.radians(float(spec.hfov(t)))/2)/s.W)
        if 'fly' in s.live: s.live['fly'].hide_render=t<FT.STIR-1e-6; s.live['fly'].visible_camera=t<GV.HAND1-1e-6          # it stirs, foot still held, in the scene; loose, the lens sees it in the petal layer
        for v in s.hz: v.default_value=-1/haze_len(t)
        img,dist,_=s.shoot.shoot(f); img=img.astype(np.float32); p,R,U,Fv,hf,foc,ap=pose(t); tx=math.tan(math.radians(hf)/2); ty=tx*s.H/s.W; crop=getattr(s.a,'crop',None)
        if s.z==2 and t>19. and not crop: # the lens rises through soft cloud
            L=haze_len(t); dens=.030*float(spec.smooth(t,19.0,19.9)); img=post.air(img,dist.astype(np.float32),p,R,U,Fv,tx,ty,post.SUN,s.N,s.M,L,dens,0.,(cl*1.45).astype(np.float32),0)
        if not inside and sh>0 and not crop: # motion blur in the picture plane: only the lens moves, so depth plus two lens positions give the exact path of each pixel
            a,b=pose(t-sh/48),pose(t+sh/48); ta,tb=(math.tan(math.radians(q[4])/2) for q in (a,b)); k=s.H/s.W; img=post.mblur(img,dist,p,R,U,Fv,tx,ty,*a[:4],ta,ta*k,*b[:4],tb,tb*k)
        h=SH.halation(img,s.W,.02); del img,dist; k=1-float(spec.smooth(t,9.2,10.3)); kc=1-float(spec.smooth(t,9.3,11.6)); wh=float(spec.smooth(t,WH0,WH1)); P_=np.array(spec.C['petal'],np.float32)/255; g_=P_/PET0; g_=1+(g_/g_.mean()-1)*kc; out=np.empty(h.shape,np.uint8)
        for q in range(0,len(h),240): # in strips: little memory at 4K
            o=FL.film(h[q:q+240],ev(t))
            if kc>0: o=np.clip(o*g_,0,1)                                        # the join with the cell pictures: the blush stays for two seconds,
            if k>0: o=o*(1-k)+np.clip(P_+(o-PET0*g_)*.75,0,1)*k               # the brightness and softness change over sooner
            out[q:q+240]=SH.to8(post.lin(o*np.float32(255))*(1-wh)+cl*wh,f*4096+q)
        return out
def lighten():
    """While the lens is within an arm's length of the flower the house and its garden are a wash of soft colour far out of focus: needles are thinned and the far city, which nothing shows, is left out. Saves two gigabytes."""
    import bmesh; r=np.random.default_rng(6)
    for me in list(bpy.data.meshes):
        if me.name=='city_far': [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.data==me]; bpy.data.meshes.remove(me)
        elif me.name=='land': bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_center_median_weighted().to_2d().length>700],context='FACES'); bm.to_mesh(me); bm.free()
        elif me.name.startswith('pine_') and len(me.polygons)>60000: bm=bmesh.new(); bm.from_mesh(me); k=r.random(len(bm.faces))<.68; bmesh.ops.delete(bm,geom=[f for f,q in zip(bm.faces,k) if q and len(f.verts)<=4],context='FACES'); bm.to_mesh(me); bm.free()
def sky_file(size):
    """The sky photograph without its sun disc (a lamp stands in for it), at the size needed."""
    from PIL import Image; fn=os.path.join(T.CACHE,'sky_%s.exr'%size)
    if not os.path.exists(fn):
        im=bpy.data.images.load(os.path.join(GV.ASSETS,'sky',HDRI%'4k')); w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); a=np.minimum(a.reshape(h,w,4),1.7); bpy.data.images.remove(im); k=2 if size=='2k' else 1; a=a.reshape(h//k,k,w//k,k,4).mean((1,3)); o=bpy.data.images.new('t',w//k,h//k,float_buffer=True); o.colorspace_settings.name='Linear Rec.709'; o.pixels.foreach_set(a.astype(np.float32).ravel()); ts=bpy.data.scenes.new('tmp'); q=ts.render.image_settings; q.file_format='OPEN_EXR'; q.color_depth='16'; q.exr_codec='ZIP'; o.save_render(fn,scene=ts); bpy.data.scenes.remove(ts); bpy.data.images.remove(o)
    return fn
def haze_len(t): return 9000.-5200.*float(spec.smooth(t,19.8,21.4))
def haze(m):
    """Air between the lens and far things: each surface fades toward the colour of the horizon behind it, by the length of the view ray."""
    if not m.use_nodes: m.use_nodes=True
    t=K.N2(m); o=t.n.get('Material Output') or next(q for q in t.n if q.type=='OUTPUT_MATERIAL'); sh=o.inputs[0].links[0].from_socket; lp=t.n.new('ShaderNodeLightPath'); g=t.n.new('ShaderNodeNewGeometry'); s=t.new('ShaderNodeSeparateXYZ',i0=g.outputs['Incoming']); c=t.n.new('ShaderNodeCombineXYZ'); t.l.new(t.math('MULTIPLY',s.outputs[0],-1.),c.inputs[0]); t.l.new(t.math('MULTIPLY',s.outputs[1],-1.),c.inputs[1]); c.inputs[2].default_value=.05
    mp=t.n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,HDRI_ROT); t.l.new(c.outputs[0],mp.inputs[0]); e=t.n.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(sky_file('2k'),check_existing=True); t.l.new(mp.outputs[0],e.inputs[0]); em=t.n.new('ShaderNodeEmission'); t.l.new(e.outputs[0],em.inputs[0]); em.inputs[1].default_value=SKY_E*.95
    v=t.n.new('ShaderNodeValue'); v.outputs[0].default_value=-1/9000.; f=t.math('MULTIPLY',t.math('SUBTRACT',1.,t.math('EXPONENT',t.math('MULTIPLY',lp.outputs['Ray Length'],v.outputs[0]))),lp.outputs['Is Camera Ray']); x=t.n.new('ShaderNodeMixShader'); t.l.new(f,x.inputs[0]); t.l.new(sh,x.inputs[1]); t.l.new(em.outputs[0],x.inputs[2]); t.l.new(x.outputs[0],o.inputs[0]); return v.outputs[0]
def post_wave(x,y): return np.sin(x*2.1+np.sin(y*1.7)*1.1)*np.cos(y*1.9+np.sin(x*1.3))
EV=.42                                         # exposure
def ev(t):
    """Exposure of the moment: a little less light for white petals that fill the picture. Also sets how deep the shadows of the print are, from the whole flower to the tree."""
    FL.DEPTH[0]=.55*float(spec.smooth(t,10.3,11.6)*(1-spec.smooth(t,12.4,14.))); return .28+(EV-.28)*float(spec.smooth(t,11.6,13.4))
PET0=np.array([221.0,211.0,211.0],np.float32)/255             # what this scene gives at the middle of the petal in the join frames, before matching
FAR_TREES=((13.,6.,1.7,.93),(27.,7.5,3.6,1.0))  # the other cherries of the first version: place in building space, turn, size
