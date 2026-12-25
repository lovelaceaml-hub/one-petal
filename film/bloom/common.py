"""Blender set-up shared by both sections."""
import bpy, os, math, numpy as np, tempfile
from post import read_exr
def nodes(m): m.use_nodes=True; return m.node_tree,m.node_tree.nodes,m.node_tree.links
class NT:
    """Tiny helper to write shader math in one line."""
    def __init__(s,m): s.t,s.n,s.l=nodes(m)
    def new(s,ty,**inp):
        n=s.n.new(ty)
        for k,v in inp.items(): s.set(n,k,v)
        return n
    def set(s,n,k,v):
        i=n.inputs[int(k[1:])] if k[0]=='i' and k[1:].isdigit() else n.inputs[k.replace('_',' ')]
        if hasattr(v,'links') or hasattr(v,'is_output'): s.l.new(v,i)
        else: i.default_value=v
    def math(s,op,a,b=0.,c=0.,clamp=False):
        n=s.n.new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
        for i,v in enumerate((a,b,c)):
            if hasattr(v,'is_output'): s.l.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    def mixc(s,f,a,b,blend='MIX'):
        n=s.n.new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=blend
        for i,v in ((0,f),(6,a),(7,b)):
            if hasattr(v,'is_output'): s.l.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v if i==0 else (*v,1) if len(v)==3 else v
        return n.outputs[2]
    def ramp(s,f,stops,interp='EASE'):
        n=s.n.new('ShaderNodeValToRGB'); e=n.color_ramp.elements; n.color_ramp.interpolation=interp
        while len(e)<len(stops): e.new(.5)
        for q,(p,c) in zip(e,stops): q.position=p; q.color=(*c,1) if len(c)==3 else c
        s.l.new(f,n.inputs[0]); return n.outputs[0]
    def smooth(s,x,a,b):
        n=s.n.new('ShaderNodeMapRange'); n.interpolation_type='SMOOTHSTEP'; s.l.new(x,n.inputs[0]); n.inputs[1].default_value=a; n.inputs[2].default_value=b; return n.outputs[0]
def mat(name): 
    m=bpy.data.materials.new(name); m.use_nodes=True; return m
def simple(name,col,rough=.7,metal=0.,attr=False,spec=.3):
    m=mat(name); t=NT(m); b=t.n['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Specular IOR Level'].default_value=spec
    if attr: v=t.new('ShaderNodeAttribute'); v.attribute_name='Col'; t.l.new(t.mixc(1.,col,v.outputs[0],'MULTIPLY'),b.inputs['Base Color'])
    return m
def petal_nodes(t,colors,veins=.5,cells=None):
    """Petal colour from the uv map: blush at the base, near white body, faint veins that fan from base to tip."""
    uv=t.new('ShaderNodeUVMap'); uv.uv_map='UVMap'; sp=t.new('ShaderNodeSeparateXYZ',i0=uv.outputs[0]); s=sp.outputs[1]; v=t.math('SUBTRACT',t.math('MULTIPLY',sp.outputs[0],2.),1.)
    col=t.ramp(s,colors); vein=None
    if veins>0:
        nz=t.new('ShaderNodeTexNoise',Scale=7.,Detail=2.); nz.noise_dimensions='2D'; t.l.new(uv.outputs[0],nz.inputs['Vector']); wob=t.math('MULTIPLY',t.math('MULTIPLY',t.math('SUBTRACT',nz.outputs[0],.5),.13),t.smooth(t.math('ABSOLUTE',v),.03,.30))   # the middle threads run straight, so the join frame is always the same
        w=t.math('ADD',t.math('ADD',v,wob),1.); 
        l1=t.smooth(t.math('ABSOLUTE',t.math('SUBTRACT',t.math('FRACT',t.math('ADD',t.math('MULTIPLY',w,7.),.5)),.5)),.36,.5); l2=t.smooth(t.math('ABSOLUTE',t.math('SUBTRACT',t.math('FRACT',t.math('MULTIPLY',w,24.5)),.5)),.30,.5)
        vein=t.math('ADD',t.math('MULTIPLY',l1,.62),t.math('MULTIPLY',l2,t.math('ADD',.10,t.math('MULTIPLY',s,.20))),clamp=True)
        col=t.mixc(t.math('MULTIPLY',vein,veins),col,(.80,.50,.60))
    if cells is not None:
        vo=t.new('ShaderNodeTexVoronoi',Scale=360.); vo.voronoi_dimensions='2D'; vo.feature='F1'; t.l.new(uv.outputs[0],vo.inputs['Vector']); cd=t.new('ShaderNodeCameraData'); val=t.new('ShaderNodeMath'); val.operation='MULTIPLY'; val.inputs[1].default_value=cells; t.l.new(t.math('SUBTRACT',1.,t.smooth(cd.outputs[2],.001,.006)),val.inputs[0])
        k=t.math('SUBTRACT',1.03,t.math('MULTIPLY',vo.outputs[0],val.outputs[0])); cc=t.new('ShaderNodeCombineColor',i0=k,i1=k,i2=k); col=t.mixc(1.,col,cc.outputs[0],'MULTIPLY')
    return col,s,v,vein
def leaf_shader(t,col,trans=.35,emis=None):
    d=t.new('ShaderNodeBsdfDiffuse',i0=col); r=t.new('ShaderNodeBsdfTranslucent',i0=col); m=t.new('ShaderNodeMixShader',i0=trans); t.l.new(d.outputs[0],m.inputs[1]); t.l.new(r.outputs[0],m.inputs[2]); o=m.outputs[0]
    if emis is not None: e=t.new('ShaderNodeEmission',i0=emis[0],i1=emis[1]); q=t.new('ShaderNodeAddShader'); t.l.new(o,q.inputs[0]); t.l.new(e.outputs[0],q.inputs[1]); o=q.outputs[0]
    t.l.new(o,t.n['Material Output'].inputs[0])
def cycles(sc,RW,RH,threads,spp,bounces=3):
    sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=False; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_quality='BALANCED'; c.denoising_prefilter='ACCURATE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.max_bounces=bounces; c.diffuse_bounces=1; c.glossy_bounces=2; c.transmission_bounces=2; c.transparent_max_bounces=4; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=3; c.sample_clamp_direct=8; c.seed=7; c.sampling_pattern='TABULATED_SOBOL'; c.use_light_tree=False
    r=sc.render; r.resolution_x=RW; r.resolution_y=RH; r.resolution_percentage=100; r.use_persistent_data=True; r.threads_mode='FIXED'; r.threads=threads; r.use_compositing=False; r.use_sequencer=False
    im=r.image_settings; im.media_type='MULTI_LAYER_IMAGE' if hasattr(im,'media_type') else None; im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='32'; im.exr_codec='NONE'
    if hasattr(im,'use_exr_interleave'): im.use_exr_interleave=True
    sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
class Shooter:
    def __init__(s,sc,mist):
        s.sc=sc; s.mist=mist; s.tmp=os.path.join('/dev/shm' if os.path.isdir('/dev/shm') else tempfile.gettempdir(),'petal_bloom_%d.exr'%os.getpid())
        vl=sc.view_layers[0]; vl.use_pass_combined=True; vl.use_pass_mist=mist>0
        if mist>0: m=sc.world.mist_settings; m.start=0; m.depth=mist; m.falloff='LINEAR'
    def shoot(s,f):
        s.sc.frame_set(f); s.sc.render.filepath=s.tmp; bpy.ops.render.render(write_still=True); fn=s.tmp if os.path.exists(s.tmp) else s.tmp+'.exr'
        e=read_exr(fn); os.remove(fn); g=lambda n:next(v for k,v in e.items() if k.endswith(n)); im=np.stack([g('Combined.R'),g('Combined.G'),g('Combined.B')],-1)
        im[:2]=im[2]; im[-2:]=im[-3]; im[:,:2]=im[:,2:3]; im[:,-2:]=im[:,-3:-2]   # the denoiser tints the outer two pixels
        return im,(g('Mist.Z')*s.mist if s.mist>0 else None)
