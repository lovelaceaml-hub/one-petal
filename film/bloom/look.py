"""Materials for the cherry: thin living tissue that light passes through, downy skin, pollen, bark."""
import bpy, os, numpy as np
from common import NT, mat
import ptex as T, flora as F
IMG={}
def img(fn,data=True,cub=True):
    if fn not in IMG:
        i=bpy.data.images.load(fn,check_existing=True); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; IMG[fn]=i
    return IMG[fn]
FOOT=[]                                                     # nodes that hold the size of one picture point on the petal in micrometres
def clear(): IMG.clear(); FOOT.clear()
def foot(um):
    """Tells the skin how fine the picture is: single cells when they can be seen, their average shine when they cannot."""
    for v in FOOT: v.default_value=float(um)
class N2(NT):
    def tex(s,fn,uv,data=True,interp='Linear',ext='REPEAT'):
        n=s.n.new('ShaderNodeTexImage'); n.image=img(fn,data); n.interpolation=interp; n.extension=ext; s.l.new(uv,n.inputs[0]); return n.outputs[0]
    def uvm(s,name): n=s.n.new('ShaderNodeUVMap'); n.uv_map=name; return n.outputs[0]
    def attr(s,name='tis'): n=s.n.new('ShaderNodeAttribute'); n.attribute_name=name; q=s.new('ShaderNodeSeparateColor',i0=n.outputs['Color']); return q.outputs[0],q.outputs[1],q.outputs[2],n.outputs['Alpha']
    def vscale(s,v,k): n=s.n.new('ShaderNodeVectorMath'); n.operation='SCALE'; n.inputs[0].default_value=(1,1,1); s.set(n,'i0',v); 
    def mapuv(s,uv,k,off): n=s.n.new('ShaderNodeVectorMath'); n.operation='MULTIPLY_ADD'; s.l.new(uv,n.inputs[0]); n.inputs[1].default_value=(k,k,1); n.inputs[2].default_value=(off,off,0); return n.outputs[0]
    def mix(s,f,a,b): return s.mixc(f,a,b)
    def mul(s,a,b): return s.mixc(1.,a,b,'MULTIPLY')
    def grey(s,v): c=s.n.new('ShaderNodeCombineColor'); [s.l.new(v,c.inputs[i]) for i in range(3)]; return c.outputs[0]
    def rgb(s,c): n=s.n.new('ShaderNodeRGB'); n.outputs[0].default_value=(*c,1); return n.outputs[0]
    def noise(s,scale,detail=2.,rough=.5,vec=None,coord='Object'):
        n=s.n.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Roughness'].default_value=rough
        if vec is None: c=s.n.new('ShaderNodeTexCoord'); vec=c.outputs[coord]
        s.l.new(vec,n.inputs['Vector']); return n.outputs[0]
    def tissue(s,R,Tr,normal=None,ior=1.38,rough=.4,spec=1.,emis=None,soft=None):
        """Thin sheet: part of the light is thrown back, part passes through, a waxy skin on top. soft: the normal for the light that has been inside: it spreads in the clear cells and knows little of their shape, only the shine on the skin does."""
        d=s.n.new('ShaderNodeBsdfDiffuse'); t=s.n.new('ShaderNodeBsdfTranslucent'); a=s.n.new('ShaderNodeAddShader'); g=s.n.new('ShaderNodeBsdfAnisotropic') if False else s.n.new('ShaderNodeBsdfGlossy'); fr=s.n.new('ShaderNodeFresnel'); bk=s.n.new('ShaderNodeNewGeometry').outputs['Backfacing']; s.l.new(s.math('ADD',ior,s.math('MULTIPLY',bk,1/ior-ior)),fr.inputs[0]);          # the node takes the back of a sheet for the inside of a glass body and turns it into a mirror: undone
        m=s.n.new('ShaderNodeMixShader')
        s.set(d,'i0',R if hasattr(R,'is_output') else (*R,1)); s.set(t,'i0',Tr if hasattr(Tr,'is_output') else (*Tr,1)); s.set(g,'Roughness',rough)
        if normal is not None: [s.l.new(n_,q.inputs['Normal']) for q,n_ in ((d,soft or normal),(t,soft or normal),(g,normal),(fr,normal))]
        s.l.new(d.outputs[0],a.inputs[0]); s.l.new(t.outputs[0],a.inputs[1]); s.l.new(s.math('MULTIPLY',fr.outputs[0],spec) if spec!=1. else fr.outputs[0],m.inputs[0]); s.l.new(a.outputs[0],m.inputs[1]); s.l.new(g.outputs[0],m.inputs[2]); o=m.outputs[0]
        if emis is not None: e=s.n.new('ShaderNodeEmission'); s.set(e,'i0',emis[0]); s.set(e,'i1',emis[1]); q=s.n.new('ShaderNodeAddShader'); s.l.new(o,q.inputs[0]); s.l.new(e.outputs[0],q.inputs[1]); o=q.outputs[0]
        s.l.new(o,s.n['Material Output'].inputs[0]); p=s.n.get('Principled BSDF'); s.n.remove(p) if p else None
def veintex(t,FI,k,uv,hero):
    if not hero or k>4: return t.tex(FI['veins%d'%k],uv)
    if k in (1,2,3): return t.new('ShaderNodeSeparateColor',i0=t.tex(FI['vein_pack'],uv,interp='Cubic')).outputs[k-1]
    return t.tex(FI['vein%d'%k],uv,interp='Cubic')
def petal_mat(k,FI,hero=False,cells=True,name='petal',tint=(1,1,1),far=False,rim=False,lit=False):
    """hero: petals seen from close by, 'patch' where single cells fill the picture, 'veins' the same without the picture of the cells. rim: the skin that closes the margin, light may pass its far side. lit: the ending, where all the light comes from inside the flower."""
    m=mat('%s%s_%02d'%(name,'_rim' if rim else '',k)); t=N2(m); flat=t.uvm('flat'); fan=t.uvm('fan'); e,y,br,rnd=t.attr(); oi=t.n.new('ShaderNodeObjectInfo')
    vein=t.math('ADD',.055,0.) if far else veintex(t,FI,k,flat,hero); nor=soft=None; tone=None; rough=.36
    if cells:
        px=t.n.new('ShaderNodeValue'); px.outputs[0].default_value=5.; FOOT.append(px.outputs[0]); near=t.math('SUBTRACT',1.,t.smooth(px.outputs[0],9.,34.))
        nc=t.tex(FI['cell_tile'],fan,interp='Linear'); tone=t.tex(FI['cell_tile_aux'],fan)
        if hero in ('patch','veins'): # the middle of the petal, where the lens starts, in finer pictures
            pu=t.mapuv(fan,T.TILE/(2*T.PATCH),.5-.5*T.TILE/(2*T.PATCH)); sp=t.new('ShaderNodeSeparateXYZ',i0=pu); d=t.math('MAXIMUM',t.math('ABSOLUTE',t.math('SUBTRACT',sp.outputs[0],.5)),t.math('ABSOLUTE',t.math('SUBTRACT',sp.outputs[1],.5))); inp=t.math('SUBTRACT',1.,t.smooth(d,.455,.495)); out_=t.math('SUBTRACT',1.,inp); vein=t.math('ADD',t.math('MULTIPLY',out_,vein),t.math('MULTIPLY',inp,t.tex(FI['vein_patch'],pu,interp='Cubic',ext='EXTEND')))
        if hero=='patch': nc=t.mix(inp,nc,t.tex(FI['cell_patch'],pu,interp='Cubic',ext='EXTEND')); tone=t.math('ADD',t.math('MULTIPLY',out_,tone),t.math('MULTIPLY',inp,t.tex(FI['cell_patch_aux'],pu,ext='EXTEND')))
        def nmap(a_,b_): q=t.n.new('ShaderNodeNormalMap'); q.uv_map='fan'; t.l.new(t.math('ADD',a_,t.math('MULTIPLY',near,b_)),q.inputs[0]); t.l.new(nc,q.inputs[1]); return q.outputs[0]
        rel=t.tex(FI['relief%d'%k],flat,interp='Cubic')
        def sunk(n_): q=t.n.new('ShaderNodeBump'); q.inputs['Strength'].default_value=1.; q.inputs['Distance'].default_value=1.3e-5; t.l.new(rel,q.inputs['Height']); t.l.new(n_,q.inputs['Normal']); return q.outputs[0]       # the tissue sinks softly along the larger veins
        nor=sunk(nmap(.20,.62)); soft=sunk(nmap(.13,.17)); rough=t.math('SUBTRACT',.40,t.math('MULTIPLY',near,.12))
        # when single cells are smaller than a picture point their domes still catch the light one by one: every cell leans its own way, and the skin glitters
        vo=t.n.new('ShaderNodeTexVoronoi'); t.l.new(fan,vo.inputs['Vector']); vo.inputs['Scale'].default_value=T.TILE/.046; am=t.math('MULTIPLY',t.math('SUBTRACT',1.,near),t.math('SUBTRACT',1.,t.smooth(px.outputs[0],70.,190.))); vm=lambda op,*q: (lambda n:(setattr(n,'operation',op),[t.l.new(v,n.inputs[i]) if hasattr(v,'is_output') else setattr(n.inputs[i],'default_value',v) for i,v in enumerate(q)],n)[2])(t.n.new('ShaderNodeVectorMath'))
        tl=vm('SUBTRACT',vo.outputs['Color'],(.5,.5,.5)).outputs[0]; sc=t.n.new('ShaderNodeVectorMath'); sc.operation='SCALE'; t.l.new(tl,sc.inputs[0]); t.l.new(t.math('MULTIPLY',am,.38),sc.inputs['Scale']); nor=vm('NORMALIZE',vm('ADD',nor,sc.outputs[0]).outputs[0]).outputs[0]; s2=t.n.new('ShaderNodeVectorMath'); s2.operation='SCALE'; t.l.new(sc.outputs[0],s2.inputs[0]); s2.inputs['Scale'].default_value=.45; soft=vm('NORMALIZE',vm('ADD',soft,s2.outputs[0]).outputs[0]).outputs[0]; rough=t.math('SUBTRACT',rough,t.math('MULTIPLY',am,.13))
    mv=t.math('ADD',.94,t.math('MULTIPLY',t.noise(620.,4.,.62),.12)) if not far else t.math('ADD',1.,0.)                          # tissue is not evenly thick
    # colour of light thrown back and of light let through
    R=t.ramp(y,[(0.,(.52,.27,.31)),(.09,(.575,.440,.470)),(.25,(.592,.527,.553)),(.75,(.600,.536,.563)),(1.,(.594,.512,.545))]); Tr=t.ramp(y,[(0.,(.27,.070,.095)),(.09,(.330,.180,.21)),(.26,(.360,.288,.305)),(.75,(.366,.300,.318)),(1.,(.366,.276,.302))])
    if not hero: R=t.mix(.60,R,(.612,.566,.566)); Tr=t.mix(.60,Tr,(.372,.326,.322))                                  # crowns hold many layers of tissue: nearly white, or the shade inside turns purple
    edge=t.math('SUBTRACT',1.,t.smooth(e,0.,.42)); blush=t.math('MULTIPLY',edge,t.math('ADD',.08,t.math('MULTIPLY',rnd,.42))); R=t.mix(blush,R,(.60,.44,.49)); Tr=t.mix(blush,Tr,(.44,.27,.31))
    if lit: Tr=t.mul(Tr,t.ramp(vein,[(0.,(1.,1.,1.)),(.18,(.73,.640,.660)),(.40,(.92,.80,.80)),(.70,(1.50,1.33,1.18)),(1.,(1.85,1.60,1.36))],'LINEAR')); R=t.mul(R,t.mix(vein,(1,1,1),(.95,.86,.88)))                                  # the larger veins are clear and pass a little more light, the fine net holds a little back
    else: R=t.mul(R,t.mix(vein,(1,1,1),(.915,.800,.850))); Tr=t.mul(Tr,t.mix(vein,(1,1,1),(.90,.70,.77)))
    if tone is not None:
        c=t.math('ADD',.80,t.math('MULTIPLY',tone,.42)); c=t.math('ADD',1.,t.math('MULTIPLY',t.math('SUBTRACT',c,1.),t.math('ADD',.25,t.math('MULTIPLY',near,.75)))); ct=t.math('ADD',.60,t.math('MULTIPLY',tone,.84)); ct=t.math('ADD',1.,t.math('MULTIPLY',t.math('SUBTRACT',ct,1.),t.math('ADD',.20,t.math('MULTIPLY',near,.80)))); R=t.mul(R,t.grey(c)); Tr=t.mul(Tr,t.grey(ct))          # each cell gathers the light that passes in its middle, its walls stay darker
        pg=t.noise(5200.,3.,.62); pg=t.math('MULTIPLY',t.smooth(pg,.36,.70),.42); R=t.mix(pg,R,t.mul(R,(1.01,.90,.94))); Tr=t.mix(pg,Tr,t.mul(Tr,(1.02,.86,.91)))                                                                  # colour sits unevenly in the cells
    Tr=t.mul(Tr,t.grey(mv)); R=t.mix(br,R,(.34,.16,.055)); Tr=t.mix(br,Tr,(.16,.05,.012))
    ob=t.mix(oi.outputs['Random'],(1.,.97,.985),(1.,1.,1.)); R=t.mul(t.mul(R,ob),(*tint,1)[:3]) if tint!=(1,1,1) else t.mul(R,ob)
    if rim: R=t.mul(R,(.88,.88,.88)); Tr=t.mul(Tr,(.98,.96,.96))              # two walls throw back and pass on more than one: matched, so that the margin does not stand out as a band
    t.tissue(R,Tr,nor,1.48,rough,soft=soft); rim and through(t,1.); return m
def through(t,k):
    """A closed thin body: the far wall lets light pass (k of it), or the inside of every hair and margin would be black."""
    o=t.n['Material Output']; sh=o.inputs[0].links[0].from_socket; lp=t.n.new('ShaderNodeLightPath'); tr=t.n.new('ShaderNodeBsdfTransparent'); mx=t.n.new('ShaderNodeMixShader'); t.l.new(t.math('MULTIPLY',lp.outputs['Is Shadow Ray'],k),mx.inputs[0]); t.l.new(sh,mx.inputs[1]); t.l.new(tr.outputs[0],mx.inputs[2]); t.l.new(mx.outputs[0],o.inputs[0])
def simple(name,R,Tr,rough=.45,ior=1.4,fn=None,spec=1.,pas=0.):
    m=mat(name); t=N2(m); r,g,b,a=t.attr(); nor=None
    if fn: R,Tr,nor=fn(t,r,g,b,a)
    t.tissue(R,Tr,nor,ior,rough,spec); pas>0 and through(t,pas); return m
def bump(t,h,dist,s=1.): b=t.n.new('ShaderNodeBump'); b.inputs['Distance'].default_value=dist; b.inputs['Strength'].default_value=s; t.l.new(h,b.inputs['Height']); return b.outputs[0]
def flower_mats(FI,hero=True,cells=True,name='c',far=False,at=1.,lit=False):
    """The list that matches the material numbers in flora: petals, the parts of the middle, then the margins of the petals."""
    L=[petal_mat(0,FI,False,False,name+'petal',far=True)]*F.NP if far else [petal_mat(k,FI,(hero if k==0 else bool(hero)),cells,name+'petal',lit=lit) for k in range(F.NP)]
    nz=lambda t,s,d=3.,r=.6: t.noise(s,d,r)
    def fil(t,r,g,b,a): f=t.math('MULTIPLY',t.math('SUBTRACT',1.,t.smooth(r,0.,.50)),t.math('ADD',.10,t.math('MULTIPLY',g,.8))); w_=t.math('SUBTRACT',1.,t.smooth(r,.004,.060)); return t.mix(w_,t.mix(f,(.70,.655,.625),(.62,.29,.33)),(.44,.42,.13)),t.mix(w_,t.mix(f,(.40,.350,.320),(.40,.14,.17)),(.22,.20,.04)),bump(t,nz(t,9000.,2.),5e-6,.5)
    def ant(t,r,g,b,a):
        n=nz(t,16000.,3.,.6); n2=nz(t,4200.,2.); c=t.ramp(a,[(0.,(.56,.265,.015)),(.35,(.51,.200,.010)),(.7,(.44,.140,.008)),(1.,(.58,.32,.030))],'LINEAR'); c=t.mix(t.math('MULTIPLY',g,.70),c,(.60,.275,.022)); c=t.mix(t.math('MULTIPLY',b,.55),c,(.30,.125,.030)); c=t.mix(t.math('MULTIPLY',t.smooth(n,.42,.70),.35),c,(.62,.30,.030)); c=t.mix(t.math('MULTIPLY',t.smooth(n2,.52,.75),.30),c,(.36,.13,.018)); y_=1.5 if lit else 1.; c=t.mul(c,(1.05,1.26,1.)) if lit else c; return c,t.mix(r,(.20*at,.10*at*y_,.008),(.12*at,.050*at*y_,.004)),bump(t,n,9e-6,.9)          # yellow sacs: light that has crossed them is golden
    def sty(t,r,g,b,a): return t.mix(r,(.235,.33,.085),(.50,.52,.22)),t.mix(r,(.10,.15,.02),(.32,.33,.10)),bump(t,nz(t,6000.,2.),5e-6,.5)
    def cal(t,r,g,b,a): n=nz(t,620.,4.); f=t.smooth(t.math('ADD',n,t.math('MULTIPLY',t.math('SUBTRACT',r,.5),.35)),.34,.66); return t.mix(f,(.235,.045,.050),(.195,.165,.052)),t.mix(f,(.11,.012,.012),(.10,.095,.014)),bump(t,nz(t,5200.,3.),1.6e-5,.8)
    def sep(t,r,g,b,a):
        n=nz(t,560.,4.); f=t.smooth(t.math('ADD',t.math('ADD',n,t.math('MULTIPLY',r,-.10)),t.math('MULTIPLY',g,-.24)),.18,.50); v=t.smooth(nz(t,1500.,2.),.45,.62); c=t.mix(f,(.265,.060,.062),(.205,.215,.066)); c=t.mix(t.math('MULTIPLY',v,.30),c,t.mul(c,(.72,.66,.62))); return c,t.mix(f,(.085,.022,.018),(.070,.074,.024)),bump(t,nz(t,5200.,3.),1.5e-5,.8)
    def ped(t,r,g,b,a): n=nz(t,300.,3.); f=t.smooth(t.math('ADD',n,t.math('MULTIPLY',t.math('SUBTRACT',r,.6),-.30)),.30,.60); return t.mix(f,(.33,.135,.080),(.28,.33,.10)),t.mix(f,(.16,.035,.015),(.14,.17,.032)),bump(t,nz(t,5600.,3.),1.4e-5,.8)
    def sca(t,r,g,b,a): n=nz(t,900.,4.,.65); c=t.mix(t.smooth(t.math('ADD',n,t.math('SUBTRACT',r,.5)),.35,.75),(.125,.052,.026),(.30,.215,.065)); return c,t.mix(r,(.03,.008,.003),(.13,.085,.014)),bump(t,n,5e-5,1.)
    def inn(t,r,g,b,a): n=nz(t,900.,3.); f=t.smooth(t.math('ADD',r,t.math('MULTIPLY',t.math('SUBTRACT',n,.5),.30)),.04,.42); return t.mix(f,(.36,.115,.085),(.335,.330,.085)),t.mix(f,(.13,.028,.018),(.13,.125,.020)),bump(t,nz(t,4200.,3.),9e-6,.7)
    def lea(t,r,g,b,a): n=nz(t,260.,3.); c=t.mix(t.smooth(n,.3,.7),(.150,.070,.034),(.135,.115,.034)); c=t.mix(t.math('MULTIPLY',b,.55),c,(.27,.20,.085)); return c,t.mix(b,(.30,.115,.028),(.36,.21,.05)),bump(t,b,4e-5,.8)
    M={F.FIL:('fil',.38,fil,.55),F.ANT:('ant',.55,ant,0.),F.STY:('sty',.35,sty,.35),F.CAL:('cal',.42,cal,0.),F.SEP:('sep',.42,sep,0.),F.PED:('ped',.45,ped,.25),F.SCA:('sca',.40,sca,0.),F.INN:('inn',.20,inn,0.),F.SRIM:('srim',.42,sep,1.),F.LEAF:('leaf',.34,lea,0.)}; S={F.POL:simple(name+'pol',(.68,.385,.045),(.24*at,.13*at,.012),.5,pas=.3),F.STG:simple(name+'stg',(.62,.58,.10),(.30,.27,.028),.14,1.45,pas=.3),F.HAI:simple(name+'hai',(.46,.42,.39),(.46,.42,.38),.35,1.5,pas=.75),F.RIM:L[0]}
    for i in range(F.NP,F.NM): L.append(S[i] if i in S else simple(name+M[i][0],None,None,M[i][1],fn=M[i][2],pas=M[i][3]))
    return L+([L[0]]*F.NP if far or not hero else [petal_mat(k,FI,(hero if k==0 else True),cells,name+'petal',rim=True,lit=lit) for k in range(F.NP)])
def _mapuvs(s,uv,k): n=s.n.new('ShaderNodeVectorMath'); n.operation='MULTIPLY'; s.l.new(uv,n.inputs[0]); n.inputs[1].default_value=k; return n.outputs[0]
N2.mapuvs=_mapuvs
