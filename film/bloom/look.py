"""Materials for the cherry: thin living tissue that light passes through, downy skin, pollen, bark."""
import bpy, os, numpy as np
from common import NT, mat
import ptex as T, flora as F
IMG={}
def img(fn,data=True,cub=True):
    if fn not in IMG:
        i=bpy.data.images.load(fn,check_existing=True); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; IMG[fn]=i
    return IMG[fn]
def clear(): IMG.clear()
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
    def tissue(s,R,Tr,normal=None,ior=1.38,rough=.4,spec=1.,emis=None):
        """Thin sheet: part of the light is thrown back, part passes through, a waxy skin on top."""
        d=s.n.new('ShaderNodeBsdfDiffuse'); t=s.n.new('ShaderNodeBsdfTranslucent'); a=s.n.new('ShaderNodeAddShader'); g=s.n.new('ShaderNodeBsdfAnisotropic') if False else s.n.new('ShaderNodeBsdfGlossy'); fr=s.n.new('ShaderNodeFresnel'); fr.inputs[0].default_value=ior; m=s.n.new('ShaderNodeMixShader')
        s.set(d,'i0',R if hasattr(R,'is_output') else (*R,1)); s.set(t,'i0',Tr if hasattr(Tr,'is_output') else (*Tr,1)); s.set(g,'Roughness',rough)
        if normal is not None: [s.l.new(normal,q.inputs['Normal']) for q in (d,t,g,fr)]
        s.l.new(d.outputs[0],a.inputs[0]); s.l.new(t.outputs[0],a.inputs[1]); s.l.new(s.math('MULTIPLY',fr.outputs[0],spec) if spec!=1. else fr.outputs[0],m.inputs[0]); s.l.new(a.outputs[0],m.inputs[1]); s.l.new(g.outputs[0],m.inputs[2]); o=m.outputs[0]
        if emis is not None: e=s.n.new('ShaderNodeEmission'); s.set(e,'i0',emis[0]); s.set(e,'i1',emis[1]); q=s.n.new('ShaderNodeAddShader'); s.l.new(o,q.inputs[0]); s.l.new(e.outputs[0],q.inputs[1]); o=q.outputs[0]
        s.l.new(o,s.n['Material Output'].inputs[0]); p=s.n.get('Principled BSDF'); s.n.remove(p) if p else None
def veintex(t,FI,k,uv,hero):
    if not hero or k>4: return t.tex(FI['veins%d'%k],uv)
    if k in (1,2,3): return t.new('ShaderNodeSeparateColor',i0=t.tex(FI['vein_pack'],uv,interp='Cubic')).outputs[k-1]
    return t.tex(FI['vein%d'%k],uv,interp='Cubic')
def petal_mat(k,FI,hero=False,cells=True,glow=None,name='petal',tint=(1,1,1),far=False):
    m=mat('%s_%02d'%(name,k)); t=N2(m); flat=t.uvm('flat'); fan=t.uvm('fan'); e,y,br,rnd=t.attr(); oi=t.n.new('ShaderNodeObjectInfo')
    vein=t.math('ADD',.055,0.) if far else veintex(t,FI,k,flat,hero); nor=None; tone=None
    if cells:
        nc=t.tex(FI['cell_tile'],fan,interp='Linear'); tone=t.tex(FI['cell_tile_aux'],fan)
        if hero=='patch':
            pu=t.mapuv(fan,T.TILE/(2*T.PATCH),.5-.5*T.TILE/(2*T.PATCH)); sp=t.new('ShaderNodeSeparateXYZ',i0=pu); d=t.math('MAXIMUM',t.math('ABSOLUTE',t.math('SUBTRACT',sp.outputs[0],.5)),t.math('ABSOLUTE',t.math('SUBTRACT',sp.outputs[1],.5))); inp=t.math('SUBTRACT',1.,t.smooth(d,.455,.495))
            nc=t.mix(inp,nc,t.tex(FI['cell_patch'],pu,interp='Cubic',ext='EXTEND')); tone=t.math('ADD',t.math('MULTIPLY',t.math('SUBTRACT',1.,inp),tone),t.math('MULTIPLY',inp,t.tex(FI['cell_patch_aux'],pu,ext='EXTEND'))); vein=t.math('ADD',t.math('MULTIPLY',t.math('SUBTRACT',1.,inp),vein),t.math('MULTIPLY',inp,t.tex(FI['vein_patch'],pu,interp='Cubic',ext='EXTEND')))
        nm=t.n.new('ShaderNodeNormalMap'); nm.uv_map='fan'; nm.inputs[0].default_value=.62; t.l.new(nc,nm.inputs[1]); nor=nm.outputs[0]
        bp=t.n.new('ShaderNodeBump'); bp.invert=True; bp.inputs['Strength'].default_value=1.; bp.inputs['Distance'].default_value=4.5e-6; t.l.new(vein,bp.inputs['Height']); t.l.new(nor,bp.inputs['Normal']); nor=bp.outputs[0]
    mv=t.math('ADD',.90,t.math('MULTIPLY',t.noise(420.,3.,.6),.20)) if not far else t.math('ADD',1.,0.)                          # tissue is not evenly thick
    # colour of light thrown back and of light let through
    R=t.ramp(y,[(0.,(.56,.27,.31)),(.10,(.615,.45,.48)),(.27,(.632,.562,.590)),(.75,(.640,.574,.602)),(1.,(.634,.552,.586))]); Tr=t.ramp(y,[(0.,(.24,.050,.080)),(.10,(.285,.135,.17)),(.28,(.312,.240,.262)),(.75,(.320,.254,.275)),(1.,(.320,.232,.260))])
    if not hero: R=t.mix(.55,R,(.632,.576,.600)); Tr=t.mix(.55,Tr,(.318,.268,.286))                                  # crowns hold many layers of tissue: nearly white, or the shade inside turns purple
    rim=t.math('SUBTRACT',1.,t.smooth(e,0.,.30)); blush=t.math('MULTIPLY',rim,t.math('ADD',.15,t.math('MULTIPLY',rnd,.55))); R=t.mix(blush,R,(.62,.42,.48)); Tr=t.mix(blush,Tr,(.36,.17,.22))
    R=t.mul(R,t.mix(vein,(1,1,1),(.95,.80,.87))); Tr=t.mul(Tr,t.mix(vein,(1,1,1),(.84,.60,.71)) if glow is None else t.mix(vein,(1,1,1),(1.25,1.05,1.0)))
    if tone is not None: c=t.math('ADD',.93,t.math('MULTIPLY',tone,.14)); R=t.mul(R,t.grey(c)); Tr=t.mul(Tr,t.grey(c))
    Tr=t.mul(Tr,t.grey(mv)); R=t.mix(br,R,(.34,.16,.055)); Tr=t.mix(br,Tr,(.16,.05,.012))
    ob=t.mix(oi.outputs['Random'],(1.,.97,.985),(1.,1.,1.)); R=t.mul(t.mul(R,ob),(*tint,1)[:3]) if tint!=(1,1,1) else t.mul(R,ob)
    em=None
    if glow is not None: em=glow(t,y,e,vein,rnd); em=(em[0],em[1] if tone is None else t.math('MULTIPLY',em[1],t.math('ADD',.80,t.math('MULTIPLY',tone,.40))))
    t.tissue(R,Tr,nor,1.38,.27 if cells else .36,emis=em); return m
def simple(name,R,Tr,rough=.45,ior=1.4,fn=None,spec=1.,em=None):
    m=mat(name); t=N2(m); r,g,b,a=t.attr(); nor=None
    if fn: R,Tr,nor=fn(t,r,g,b,a)
    t.tissue(R,Tr,nor,ior,rough,spec,em(t) if em else None); return m
def bump(t,h,dist,s=1.): b=t.n.new('ShaderNodeBump'); b.inputs['Distance'].default_value=dist; b.inputs['Strength'].default_value=s; t.l.new(h,b.inputs['Height']); return b.outputs[0]
def flower_mats(FI,hero=True,cells=True,glow=None,name='c',far=False,at=1.,sepal=None):
    """The list that matches the material numbers in flora."""
    L=[petal_mat(0,FI,False,False,None,name+'petal',far=True)]*F.NP if far else [petal_mat(k,FI,(hero if k==0 else bool(hero)),cells,glow,name+'petal') for k in range(F.NP)]
    def fil(t,r,g,b,a): c=t.mix(t.math('MULTIPLY',t.math('SUBTRACT',1.,t.smooth(r,0.,.55)),g),(.66,.61,.60),(.60,.24,.30)); return c,t.mix(t.math('MULTIPLY',t.math('SUBTRACT',1.,t.smooth(r,0.,.55)),g),(.30,.25,.24),(.32,.09,.12)),bump(t,t.noise(9000.,2.),8e-6,.5)
    def ant(t,r,g,b,a): n=t.noise(5200.,4.,.65); c=t.mix(r,(.66,.42,.055),(.42,.185,.028)); c=t.mix(t.smooth(n,.35,.75),c,(.72,.42,.06)); return c,(t.mix(r,(.20,.11,.01),(.08,.03,.004)) if at==1 else t.mix(r,(.17*at,.135*at,.030*at),(.09*at,.055*at,.010*at))),bump(t,n,3.2e-5,1.)
    def sty(t,r,g,b,a): return t.mix(r,(.42,.44,.20),(.46,.46,.12)),t.mix(r,(.24,.26,.09),(.26,.25,.04)),bump(t,t.noise(6000.,2.),6e-6,.5)
    def cal(t,r,g,b,a):
        n=t.noise(620.,4.,.6); f=t.smooth(t.math('ADD',n,t.math('MULTIPLY',t.math('SUBTRACT',r,.5),.35)),.34,.66); c=t.mix(f,(.215,.034,.042),(.18,.135,.045)); return c,t.mix(f,(.06,.006,.007),(.06,.05,.008)),bump(t,t.noise(3800.,3.),2.4e-5,.8)
    def sep(t,r,g,b,a):
        n=t.noise(560.,4.,.6); f=t.smooth(t.math('ADD',t.math('ADD',n,t.math('MULTIPLY',b,-.16)),t.math('MULTIPLY',g,-.22)),.20,.52); c=t.mix(f,(.225,.032,.042),(.165,.155,.045)); return c,t.mix(f,(.11*at,.010*at,.012*at),(.10*at,.095*at,.014*at)),bump(t,t.noise(3000.,3.),2.6e-5,.8)
    def ped(t,r,g,b,a): n=t.noise(300.,3.,.6); f=t.smooth(t.math('ADD',n,t.math('MULTIPLY',t.math('SUBTRACT',r,.6),-.35)),.34,.64); c=t.mix(f,(.31,.115,.070),(.27,.29,.085)); return c,t.mix(f,(.10,.02,.01),(.09,.10,.02)),bump(t,t.noise(3600.,3.),2.0e-5,.8)
    def sca(t,r,g,b,a): n=t.noise(900.,4.,.65); c=t.mix(t.smooth(t.math('ADD',n,t.math('SUBTRACT',r,.5)),.35,.75),(.115,.045,.022),(.29,.21,.055)); return c,t.mix(r,(.02,.005,.002),(.10,.07,.01)),bump(t,n,5e-5,1.)
    def inn(t,r,g,b,a): return t.mix(t.smooth(r,.0,.5),(.40,.20,.14),(.38,.36,.10)),t.mix(r,(.14,.05,.03),(.10,.10,.02)),bump(t,t.noise(3000.,2.),1.2e-5,.6)
    M={F.FIL:('fil',.42,fil),F.ANT:('ant',.62,ant),F.STY:('sty',.35,sty),F.CAL:('cal',.42,cal),F.SEP:('sep',.42,sep),F.PED:('ped',.45,ped),F.SCA:('sca',.40,sca),F.INN:('inn',.22,inn)}; S={F.POL:simple(name+'pol',(.66,.40,.050),(.22*min(at,2),.12*min(at,2),.010),.5),F.STG:simple(name+'stg',(.46,.43,.060),(.22,.20,.015),.16,1.45),F.HAI:simple(name+'hai',(.42,.38,.36),(.40,.35,.32),.35,1.5)}
    for i in range(F.NP,F.NM): L.append(S[i] if i in S else simple(name+M[i][0],None,None,M[i][1],fn=M[i][2],em=sepal if i in (F.SEP,F.CAL) else None))
    return L
def _mapuvs(s,uv,k): n=s.n.new('ShaderNodeVectorMath'); n.operation='MULTIPLY'; s.l.new(uv,n.inputs[0]); n.inputs[1].default_value=k; return n.outputs[0]
N2.mapuvs=_mapuvs
